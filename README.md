# Hold to Transcribe

Background Windows app: **hold a hotkey** to record from your microphone, **release** to transcribe with [openai/whisper-large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo) using **faster-whisper** and **INT8** quantization.

## Features

- Runs in the **system tray** (background)
- Configurable **hotkey**, **minimum hold time** before recording starts, and **notes folder**
- Each transcription saved as **`Note-YYYY-MM-DD_HH-MM-SS.txt`**
- **Windows toast** when recording, processing, and when transcription finishes
- Runs **tray-only** (no CMD window); optional **development mode** for a console
- **whisper-large-v3-turbo** via faster-whisper INT8 — faster than large-v3 (GPU used automatically if available, falls back to CPU)

## Requirements

- Windows 10/11
- Python 3.10+
- Microphone
- ~1.5 GB disk for the model (downloaded on first run)
- **Optional:** NVIDIA GPU with CUDA 12 libraries for faster transcription

## Quick start

1. Double-click `run.bat` (creates a venv and installs dependencies), or:

```powershell
cd hold-to-transcribe
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

2. Find the tray icon → **Settings** to set hotkey, hold delay, and notes folder.
3. Hold your hotkey (default **F8**) for at least the configured milliseconds, speak, then release.

Each note is saved as its own file, e.g. `Note-2026-05-30_14-30-45.txt`. You get a Windows notification when it is ready.

**Development mode** (in Settings): shows a console for status logs. Restart the app after toggling it.

## Notes

- Some keys may require **Run as administrator** for global hooks (`keyboard` library limitation on Windows).
- First transcription waits until the model finishes loading (tray title shows status).
- The app loads the CTranslate2 conversion of whisper-large-v3-turbo (`turbo` alias → [mobiuslabsgmbh/faster-whisper-large-v3-turbo](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo)).

## Settings file

`%APPDATA%\HoldToTranscribe\settings.json`

Default model settings:

```json
{
  "model_id": "turbo",
  "compute_type": "int8",
  "device": "auto"
}
```
