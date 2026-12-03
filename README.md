<h1 align="center">⚙️ LabVIEW ↔ Python Predictive Maintenance Bridge</h1>

<p align="center">
  <a href="https://github.com/kiran10299/LabVIEW-Python-AI-Bridge/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/kiran10299/LabVIEW-Python-AI-Bridge/ci.yml?branch=master&style=for-the-badge&logo=githubactions&logoColor=white&label=CI" alt="CI Status" /></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B%20Zero--Deps-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Zero Dependencies" />
  <a href="https://kiran10299.github.io/edgevibe.html"><img src="https://img.shields.io/badge/Live%20Browser%20Lab-EdgeVibe%20FFT-10b981?style=for-the-badge" alt="Live EdgeVibe FFT" /></a>
  <a href="https://kiran10299.github.io/dataflow.html"><img src="https://img.shields.io/badge/Live%20LabVIEW-Dataflow%20Engine-f59e0b?style=for-the-badge" alt="Live Dataflow Engine" /></a>
</p>

<p align="center">
  A zero-dependency hybrid architecture demonstrating both the native <strong>LabVIEW Python Node</strong> and a multi-client <strong>Newline-JSON TCP Bridge</strong> for real-time Predictive Maintenance, ISO 10816-3 evaluation, excess kurtosis bearing spall detection, and spectral DFT analysis.
</p>

> **Try it in your browser with zero setup:** [EdgeVibe-Pro Live FFT & Spectrogram Lab](https://kiran10299.github.io/edgevibe.html) · [Dataflow Playground (LabVIEW in Browser)](https://kiran10299.github.io/dataflow.html)

---

## 🏛️ Dual Integration Architecture

```text
  OPTION A: Native LabVIEW Python Node (In-Process)
  ┌──────────────────┐   1D DBL[]    ┌──────────────────────────────────────┐
  │ LabVIEW VI       │ ────────────► │ predictive_ai.py                     │
  │ Connectivity →   │ ◄──────────── │  • analyze_vibration() -> Tuple      │
  │ Python Node      │  Tuple / JSON │  • analyze_vibration_detailed() JSON │
  └──────────────────┘               └──────────────────────────────────────┘

  OPTION B: Cross-Process TCP Bridge (Any LabVIEW Version / RT Target)
  ┌──────────────────┐  TCP :5055    ┌──────────────────────────────────────┐
  │ LabVIEW TCP VIs  │ ────────────► │ tcp_bridge_server.py                 │
  │ Open/Write/Read  │ ◄──────────── │  extract_features() -> JSON line     │
  └──────────────────┘   JSON Line   │  RMS · Crest · Kurtosis · Peak Hz    │
                                     └──────────────────────────────────────┘
```

---

## 📁 Repository Contents

| File | Purpose |
| :--- | :--- |
| `predictive_ai.py` | Core zero-dependency DSP module exposing backward-compatible `analyze_vibration()`, rich `extract_features()` (RMS, Peak-to-Peak, Crest Factor, excess Kurtosis, Hann-windowed DFT Dominant Hz, ISO 10816-3 Zone), and `analyze_vibration_detailed()` JSON serializer |
| `tcp_bridge_server.py` | Multi-threaded newline-JSON TCP server (`127.0.0.1:5055`) + `--demo` loopback benchmark streaming 3 synthetic faults |
| `tests/test_bridge.py` | Pure-stdlib `unittest` suite covering empty input, state thresholds, impulse kurtosis, 50 Hz DFT accuracy, JSON schema, and TCP loopback round-trips |
| `.github/workflows/ci.yml` | GitHub Actions matrix testing Python `3.10`, `3.11`, and `3.12` |

---

## 🛠️ Mode 1: Native LabVIEW Python Node (`Main.vi`)

1. Drop **Open Python Session**, **Python Node**, and **Close Python Session** from **Connectivity → Python**:
   - **Legacy tuple endpoint**: set Function Name to `"analyze_vibration"` and Return Type to `(Numeric DBL, String, Boolean)`.
   - **Extended JSON endpoint**: set Function Name to `"analyze_vibration_detailed"`, Return Type to `String`, and wire into **Unflatten From JSON** to extract `rms`, `kurtosis`, `crest_factor`, `dominant_freq_hz`, and `iso_10816_zone`.

## 🌐 Mode 2: TCP JSON Bridge (`tcp_bridge_server.py`)

Run the bridge server locally or verify with synthetic waveforms:

```bash
# Run built-in loopback self-test (nominal 30Hz, 2x bearing wear, spall impulse)
python tcp_bridge_server.py --demo

# Start TCP bridge for LabVIEW TCP VIs on 127.0.0.1:5055
python tcp_bridge_server.py --host 127.0.0.1 --port 5055
```

Send a newline-terminated JSON frame from LabVIEW:
```json
{"sample_rate_hz": 1000.0, "samples": [0.1, -0.2, 0.5, ...]}
```

---

## ✅ Running Tests

```bash
python -m unittest discover -s tests -v
```

---
*Created by Kiran Shivakumar · Interactive Showcase: [kiran10299.github.io](https://kiran10299.github.io/)*
