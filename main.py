"""
Hold-to-transcribe: background push-to-talk using openai/whisper-large-v3-turbo via faster-whisper (INT8).

Run: run.bat (tray only) or python main.py
Settings live in the system tray. On first run, the model downloads from Hugging Face.
"""

def main() -> None:
    from config import Settings
    from console_utils import setup_console

    settings = Settings.load()
    setup_console(settings.development_mode)

    try:
        from app import HoldToTranscribeApp
    except ImportError as exc:
        print("Missing dependency:", exc)
        print("Run: .venv\\Scripts\\python.exe -m pip install -r requirements.txt")
        raise SystemExit(1) from exc

    app = HoldToTranscribeApp(settings=settings)
    app.run()


if __name__ == "__main__":
    main()
