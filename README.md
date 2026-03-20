# Shit Talker v1.3

A tribute to the classic "Shit Talker v1.2 by Jaundice" — the Windows 95 TTS prank-call app, rebuilt as a standalone HTML file that runs entirely in your browser.

## Quick Start

1. Open `index.html` in a modern browser (Chrome/Edge/Firefox)
2. Click **"Load Model Files..."** and select a folder containing a Piper ONNX model
3. Click any phrase button to hear it spoken aloud

## Getting a Model

Download a Piper voice model from [Piper releases](https://github.com/rhasspy/piper/releases) or [HuggingFace](https://huggingface.co/rhasspy/piper-voices). You need:

- `model.onnx` — the ONNX model file
- `model.onnx.json` — the Piper config (contains phoneme_id_map)
- `manifest.json` (optional) — see `models/example/manifest.json` for the format

Place these in a folder and load it via the file picker. No server needed.

## Features

- 70+ phrase buttons organized by category (Questions, Statements, Insults, Phrases)
- Custom text input with "Say it" button
- Random Insult generator
- Sound effects (Sicko noise, Quick Buzzer)
- Voice selection for multi-speaker models
- Adjustable TTS parameters (speed, noise scale)
- Win95 aesthetic
- Fully offline after initial page load (ONNX Runtime loaded from CDN)

## Pre-computing Phonemes

For better pronunciation quality on built-in phrases, generate pre-computed phoneme IDs:

```bash
pip install piper-phonemize
python tools/generate_phonemes.py path/to/model.onnx.json -o phonemes.json
```

Then paste the output into the `PRECOMPUTED_PHONEMES` constant in `index.html`.

Without pre-computed phonemes, the app falls back to character-level phonemization using the model's `phoneme_id_map`, which works but sounds more robotic.

## Model Manifest Format

```json
{
  "name": "piper-amy",
  "backend": "piper",
  "files": {
    "onnx": "model.onnx",
    "config": "model.onnx.json"
  },
  "sample_rate": 22050,
  "voices": [
    {"id": 0, "name": "Default"}
  ]
}
```

If no `manifest.json` is present, the app auto-detects `.onnx` and `.onnx.json` files.

## Architecture

- **Single HTML file** — all CSS and JS inline, zero build step
- **TTS Backend abstraction** — pluggable backends (Piper, Generic ONNX)
- **ONNX Runtime Web** — runs inference in-browser via WebAssembly
- **Web Audio API** — plays synthesized audio directly

## File Structure

```
shit-talker/
├── index.html                # The app (self-contained)
├── tools/
│   └── generate_phonemes.py  # Pre-compute phoneme IDs for phrases
├── models/
│   └── example/
│       └── manifest.json     # Example manifest
└── README.md
```
