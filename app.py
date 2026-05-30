import datetime
import threading
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw
from pystray import Icon, Menu, MenuItem

from audio_recorder import AudioRecorder
from config import Settings
from hotkey_service import HoldToRecordHotkey
from notifications import notify
from transcriber import WhisperTranscriber
from ui.settings_window import SettingsWindow


class HoldToTranscribeApp:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings.load()
        self._status = "Starting..."
        self._recorder = AudioRecorder(sample_rate=self.settings.sample_rate)
        self._transcriber = WhisperTranscriber(
            model_id=self.settings.model_id,
            compute_type=self.settings.compute_type,
            device=self.settings.device,
            on_status=self._set_status,
        )
        self._hotkey: Optional[HoldToRecordHotkey] = None
        self._tray: Optional[Icon] = None
        self._settings_thread: Optional[threading.Thread] = None

    def _set_status(self, message: str) -> None:
        self._status = message
        print(f"[status] {message}")
        if self._tray is not None:
            try:
                self._tray.title = f"Hold to Transcribe — {message}"
            except Exception:
                pass

    @staticmethod
    def _note_filename() -> str:
        stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        return f"Note-{stamp}.txt"

    def _save_transcription(self, text: str) -> Path | None:
        if not text:
            self._set_status("No speech detected.")
            notify("Hold to Transcribe", "No speech detected.")
            return None
        out_dir = Path(self.settings.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / self._note_filename()
        path.write_text(text + "\n", encoding="utf-8")
        self._set_status(f"Saved {path.name}")
        preview = text if len(text) <= 120 else text[:117] + "..."
        notify(
            "Transcription ready",
            f"{path.name}\n{preview}",
            open_path=str(path),
        )
        return path

    def _on_recording_start(self) -> None:
        try:
            self._recorder.start()
            self._set_status("Recording...")
            notify("Recording", "Speak now. Release the hotkey when you are done.")
        except Exception as exc:
            self._set_status(f"Microphone error: {exc}")
            notify("Recording failed", str(exc))

    def _on_recording_stop(self) -> None:
        audio = self._recorder.stop()
        if audio is None or len(audio) == 0:
            self._set_status("Recording too short.")
            notify("Hold to Transcribe", "Recording too short — try again.")
            return
        self._set_status("Processing...")
        notify("Processing audio", "Transcribing with Whisper. This may take a moment.")
        try:
            text = self._transcriber.transcribe(audio, self.settings.sample_rate)
            self._save_transcription(text)
        except Exception as exc:
            self._set_status(f"Transcription failed: {exc}")
            notify("Transcription failed", str(exc))

    def _apply_hotkey(self) -> None:
        if self._hotkey is None:
            self._hotkey = HoldToRecordHotkey(
                hotkey=self.settings.hotkey,
                activation_hold_ms=self.settings.activation_hold_ms,
                on_recording_start=self._on_recording_start,
                on_recording_stop=self._on_recording_stop,
                on_status=self._set_status,
            )
        self._hotkey.update(
            self.settings.hotkey,
            self.settings.activation_hold_ms,
        )

    def _on_settings_saved(self, settings: Settings) -> None:
        from console_utils import setup_console

        self.settings = settings
        setup_console(settings.development_mode)
        self._recorder.sample_rate = settings.sample_rate
        self._apply_hotkey()

    def _open_settings(self, _icon=None, _item=None) -> None:
        if self._settings_thread and self._settings_thread.is_alive():
            return

        def run_ui() -> None:
            window = SettingsWindow(
                self.settings,
                on_save=self._on_settings_saved,
                on_status=self._set_status,
            )
            window.run()

        self._settings_thread = threading.Thread(target=run_ui, daemon=True)
        self._settings_thread.start()

    def _quit(self, _icon=None, _item=None) -> None:
        if self._hotkey:
            self._hotkey.stop()
        if self._tray:
            self._tray.stop()

    @staticmethod
    def _create_icon_image() -> Image.Image:
        size = 64
        img = Image.new("RGBA", (size, size), (30, 120, 200, 255))
        draw = ImageDraw.Draw(img)
        draw.ellipse((14, 10, 50, 46), fill=(255, 255, 255, 255))
        draw.rectangle((28, 46, 36, 58), fill=(255, 255, 255, 255))
        return img

    def _load_model(self) -> None:
        try:
            self._transcriber.load()
        except Exception as exc:
            self._set_status(f"Model load failed: {exc}")
            notify("Model load failed", str(exc))

    def run(self) -> None:
        threading.Thread(target=self._load_model, daemon=True).start()
        self._apply_hotkey()

        menu = Menu(
            MenuItem("Settings…", self._open_settings, default=True),
            MenuItem("Quit", self._quit),
        )
        self._tray = Icon(
            "hold_to_transcribe",
            self._create_icon_image(),
            "Hold to Transcribe — starting",
            menu,
        )
        self._set_status("Running in background.")
        notify(
            "Hold to Transcribe",
            f"Listening for hold on [{self.settings.hotkey}].",
        )
        self._tray.run()
