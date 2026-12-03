#!/usr/bin/env python3
"""Zero-dependency newline-JSON TCP telemetry bridge for LabVIEW <-> Python.

Any LabVIEW VI using TCP Open Connection / TCP Write / TCP Read can stream
newline-delimited JSON arrays or objects (`{"samples": [...], "sample_rate_hz": 1000}`)
to port 5055 and read back full spectral + ISO 10816-3 diagnostics as JSON.
"""

from __future__ import annotations

import argparse
import json
import math
import socket
import socketserver
import threading
from typing import Tuple

from predictive_ai import extract_features


class _BridgeHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        while True:
            raw = self.rfile.readline()
            if not raw:
                break
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
                if isinstance(payload, list):
                    samples = payload
                    fs = 1000.0
                elif isinstance(payload, dict):
                    samples = payload.get("samples", [])
                    fs = float(payload.get("sample_rate_hz", 1000.0))
                else:
                    raise ValueError("Payload must be a JSON list or object with 'samples'.")
                resp = extract_features(samples, sample_rate_hz=fs)
                resp["ok"] = True
            except Exception as exc:
                resp = {"ok": False, "error": str(exc)}
            self.wfile.write((json.dumps(resp) + "\n").encode("utf-8"))
            self.wfile.flush()


class _ThreadedTcpServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_bridge_server(host: str = "127.0.0.1", port: int = 5055) -> Tuple[_ThreadedTcpServer, threading.Thread]:
    """Start TCP bridge in a background daemon thread and return `(server, thread)`."""
    server = _ThreadedTcpServer((host, port), _BridgeHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def run_demo() -> None:
    """Spin up an ephemeral loopback TCP server and stream 3 synthetic LabVIEW frames."""
    server, _ = start_bridge_server("127.0.0.1", 0)
    port = server.server_address[1]
    print(f"[DEMO] Loopback LabVIEW TCP Bridge listening on 127.0.0.1:{port}")

    fs = 1000.0
    frames = {
        "Nominal_30Hz_Sine": [0.75 * math.sin(2 * math.pi * 30.0 * i / fs) for i in range(256)],
        "Bearing_Wear_2x": [
            1.8 * math.sin(2 * math.pi * 30.0 * i / fs) + 1.4 * math.sin(2 * math.pi * 60.0 * i / fs)
            for i in range(256)
        ],
        "Critical_Spall_Impulse": [
            (7.5 if i % 40 == 0 else 0.4 * math.sin(2 * math.pi * 50.0 * i / fs))
            for i in range(256)
        ],
    }

    try:
        with socket.create_connection(("127.0.0.1", port), timeout=5.0) as sock:
            rfile = sock.makefile("r", encoding="utf-8")
            for name, samples in frames.items():
                req = json.dumps({"sample_rate_hz": fs, "samples": samples}) + "\n"
                sock.sendall(req.encode("utf-8"))
                reply = json.loads(rfile.readline())
                print(
                    f"  {name:24s} -> Zone={reply['iso_10816_zone']} | "
                    f"RMS={reply['rms']:.2f} | Kurtosis={reply['kurtosis']:.2f} | "
                    f"Peak={reply['dominant_freq_hz']:.1f} Hz | {reply['status_message']}"
                )
    finally:
        server.shutdown()
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="LabVIEW <-> Python JSON TCP Telemetry Bridge")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=5055, help="TCP port (default: 5055)")
    parser.add_argument("--demo", action="store_true", help="Run loopback self-test with synthetic waves")
    args = parser.parse_args()

    if args.demo:
        run_demo()
        return

    server, _ = start_bridge_server(args.host, args.port)
    print(f"LabVIEW TCP Bridge listening on {args.host}:{server.server_address[1]} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down bridge...")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
