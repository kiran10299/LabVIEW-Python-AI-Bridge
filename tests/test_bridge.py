import json
import math
import socket
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from predictive_ai import analyze_vibration, analyze_vibration_detailed, extract_features
from tcp_bridge_server import start_bridge_server


class TestLabviewPythonBridge(unittest.TestCase):
    def test_empty_input_backward_compatible(self):
        score, msg, warn = analyze_vibration([])
        self.assertEqual(score, 0.0)
        self.assertEqual(msg, "ERROR: No data received from LabVIEW")
        self.assertTrue(warn)

        feat = extract_features([])
        self.assertEqual(feat["anomaly_score"], 0.0)
        self.assertTrue(feat["is_warning"])

    def test_nominal_warning_critical_states(self):
        nominal = [0.4 * math.sin(2 * math.pi * 25.0 * i / 1000.0) for i in range(128)]
        s_nom, m_nom, w_nom = analyze_vibration(nominal)
        self.assertLess(s_nom, 2.0)
        self.assertIn("OPTIMAL", m_nom)
        self.assertFalse(w_nom)

        warning = [2.6 * math.sin(2 * math.pi * 25.0 * i / 1000.0) for i in range(128)]
        s_warn, m_warn, w_warn = analyze_vibration(warning)
        self.assertGreaterEqual(s_warn, 2.0)
        self.assertLess(s_warn, 4.0)
        self.assertIn("WARNING", m_warn)
        self.assertTrue(w_warn)

        crit = [6.0 * math.sin(2 * math.pi * 25.0 * i / 1000.0) for i in range(128)]
        s_crit, m_crit, w_crit = analyze_vibration(crit)
        self.assertGreaterEqual(s_crit, 4.0)
        self.assertIn("CRITICAL", m_crit)
        self.assertTrue(w_crit)

    def test_high_kurtosis_impulse_detection(self):
        impulse_wave = [8.0 if i % 40 == 0 else 0.1 * math.sin(i) for i in range(256)]
        feat = extract_features(impulse_wave, sample_rate_hz=1000.0)
        self.assertGreater(feat["kurtosis"], 3.0)
        self.assertGreater(feat["crest_factor"], 3.0)

    def test_50hz_sine_dominant_frequency(self):
        fs = 1000.0
        sine_50hz = [1.5 * math.sin(2 * math.pi * 50.0 * i / fs) for i in range(512)]
        feat = extract_features(sine_50hz, sample_rate_hz=fs)
        self.assertAlmostEqual(feat["dominant_freq_hz"], 50.0, delta=1.0)
        self.assertEqual(feat["iso_10816_zone"], "ZONE_A")

    def test_detailed_json_payload(self):
        raw = analyze_vibration_detailed([0.2, -0.3, 0.4, -0.2, 0.1, 0.0, -0.1, 0.2], sample_rate_hz=1000.0)
        data = json.loads(raw)
        for key in (
            "rms",
            "peak",
            "peak_to_peak",
            "crest_factor",
            "kurtosis",
            "dominant_freq_hz",
            "iso_10816_zone",
            "anomaly_score",
            "status_message",
            "is_warning",
        ):
            self.assertIn(key, data)

    def test_loopback_tcp_bridge_roundtrip(self):
        server, _ = start_bridge_server("127.0.0.1", 0)
        port = server.server_address[1]
        try:
            fs = 1000.0
            wave = [2.2 * math.sin(2 * math.pi * 50.0 * i / fs) for i in range(256)]
            with socket.create_connection(("127.0.0.1", port), timeout=5.0) as sock:
                sock.sendall((json.dumps({"sample_rate_hz": fs, "samples": wave}) + "\n").encode("utf-8"))
                resp = json.loads(sock.makefile("r", encoding="utf-8").readline())
            self.assertTrue(resp["ok"])
            self.assertAlmostEqual(resp["dominant_freq_hz"], 50.0, delta=1.2)
            self.assertEqual(resp["iso_10816_zone"], "ZONE_B")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
