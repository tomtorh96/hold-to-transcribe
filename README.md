# Hold to Transcribe

Background Windows app: **hold a hotkey** to record from your microphone, **release** to transcribe with [openai/whisper-large-v3](https://huggingface.co/openai/whisper-large-v3), and append the text to a file.

## Features

- Runs in the **system tray** (background)
- Configurable **hotkey**, **minimum hold time** before recording starts, and **notes folder**
- Each transcription saved as **`Note-YYYY-MM-DD_HH-MM-SS.txt`**
- **Windows toast** when transcription finishes
- Runs **tray-only** (no CMD window); optional **development mode** for a console
- Uses Hugging Face **Whisper large v3** locally (GPU used automatically if available)

## Requirements

- Windows 10/11
- Python 3.10+
- Microphone
- ~3 GB disk for the model (downloaded on first run)
- **Recommended:** NVIDIA GPU with CUDA for reasonable speed on large-v3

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
- CPU-only with large-v3 is slow; consider a smaller model in settings code if needed.

## Settings file

`%APPDATA%\HoldToTranscribe\settings.json`
