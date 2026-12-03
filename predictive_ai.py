"""LabVIEW <-> Python Predictive Maintenance Bridge.

Provides both:
  1. Legacy tuple API (`analyze_vibration`) for direct LabVIEW Python Node calls.
  2. Extended spectral + statistical feature extraction (`extract_features`,
     `analyze_vibration_detailed`) using zero external dependencies.
"""

from __future__ import annotations

import json
import math
from typing import Any, Dict, Iterable, List, Tuple


def analyze_vibration(sensor_data: Iterable[float]) -> Tuple[float, str, bool]:
    """Callable directly from LabVIEW via the native Python Node.

    Args:
        sensor_data: 1D sequence of vibration or acoustic samples from LabVIEW DAQ.

    Returns:
        Tuple of ``(anomaly_score, status_message, is_warning)``.
    """
    samples = [float(x) for x in sensor_data] if sensor_data is not None else []
    if not samples:
        return 0.0, "ERROR: No data received from LabVIEW", True

    squared_sum = sum(x * x for x in samples)
    rms = math.sqrt(squared_sum / len(samples))
    peak_to_peak = max(samples) - min(samples)
    anomaly_score = (rms * 0.7) + (peak_to_peak * 0.3)

    is_warning = False
    if anomaly_score < 2.0:
        status_message = "Machine Health: OPTIMAL"
    elif anomaly_score < 4.0:
        status_message = "Machine Health: WARNING (Check Bearings)"
        is_warning = True
    else:
        status_message = "Machine Health: CRITICAL (Imminent Failure)"
        is_warning = True

    return float(anomaly_score), str(status_message), bool(is_warning)


def _compute_dominant_freq_hz(samples: List[float], sample_rate_hz: float) -> float:
    """Estimate dominant positive frequency via Hann-windowed DFT + parabolic interpolation."""
    n = min(len(samples), 512)
    if n < 8 or sample_rate_hz <= 0:
        return 0.0

    buf = samples[:n]
    mean = sum(buf) / n
    windowed = [
        (buf[i] - mean) * (0.5 * (1.0 - math.cos((2.0 * math.pi * i) / (n - 1))))
        for i in range(n)
    ]

    half = n // 2
    mags = [0.0] * half
    for k in range(1, half):
        ang_step = -2.0 * math.pi * k / n
        re = 0.0
        im = 0.0
        for i, val in enumerate(windowed):
            ang = ang_step * i
            re += val * math.cos(ang)
            im += val * math.sin(ang)
        mags[k] = math.hypot(re, im)

    peak_k = max(range(1, half), key=lambda k: mags[k])
    refined_k = float(peak_k)
    if 1 < peak_k < half - 1:
        a, b, c = mags[peak_k - 1], mags[peak_k], mags[peak_k + 1]
        denom = a - 2.0 * b + c
        if abs(denom) > 1e-12:
            refined_k += 0.5 * (a - c) / denom

    return (refined_k * sample_rate_hz) / n


def _iso_10816_zone(rms_mms: float) -> str:
    if rms_mms < 1.40:
        return "ZONE_A"
    if rms_mms < 2.80:
        return "ZONE_B"
    if rms_mms < 4.50:
        return "ZONE_C"
    return "ZONE_D"


def extract_features(sensor_data: Iterable[float], sample_rate_hz: float = 1000.0) -> Dict[str, Any]:
    """Compute time-domain, ISO 10816-3 zone, and DFT peak metrics."""
    samples = [float(x) for x in sensor_data] if sensor_data is not None else []
    anomaly_score, status_message, is_warning = analyze_vibration(samples)
    if not samples:
        return {
            "rms": 0.0,
            "peak": 0.0,
            "peak_to_peak": 0.0,
            "crest_factor": 0.0,
            "kurtosis": 0.0,
            "dominant_freq_hz": 0.0,
            "iso_10816_zone": "ZONE_D",
            "anomaly_score": anomaly_score,
            "status_message": status_message,
            "is_warning": is_warning,
        }

    n = len(samples)
    mean = sum(samples) / n
    rms = math.sqrt(sum(x * x for x in samples) / n)
    peak = max(abs(x) for x in samples)
    peak_to_peak = max(samples) - min(samples)
    crest_factor = peak / rms if rms > 1e-12 else 0.0

    m2 = sum((x - mean) ** 2 for x in samples) / n
    m4 = sum((x - mean) ** 4 for x in samples) / n
    kurtosis = ((m4 / (m2 * m2)) - 3.0) if m2 > 1e-12 else 0.0

    dom_hz = _compute_dominant_freq_hz(samples, float(sample_rate_hz))
    return {
        "rms": round(rms, 6),
        "peak": round(peak, 6),
        "peak_to_peak": round(peak_to_peak, 6),
        "crest_factor": round(crest_factor, 6),
        "kurtosis": round(kurtosis, 6),
        "dominant_freq_hz": round(dom_hz, 3),
        "iso_10816_zone": _iso_10816_zone(rms),
        "anomaly_score": round(anomaly_score, 6),
        "status_message": status_message,
        "is_warning": is_warning,
    }


def analyze_vibration_detailed(sensor_data: Iterable[float], sample_rate_hz: float = 1000.0) -> str:
    """Return full diagnostic dictionary serialized as JSON for LabVIEW `Unflatten From JSON`."""
    return json.dumps(extract_features(sensor_data, sample_rate_hz))


if __name__ == "__main__":
    test_data = [0.1, -0.2, 0.5, -0.1, 0.0, 3.1, -2.5, 0.4]
    score, msg, warn = analyze_vibration(test_data)
    print(f"Score: {score:.2f} | Status: {msg} | Warning: {warn}")
    print("Detailed:", analyze_vibration_detailed(test_data, sample_rate_hz=1000.0))
