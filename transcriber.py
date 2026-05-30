import threading
from typing import Callable, Optional

import numpy as np


def _cuda_device_count() -> int:
    try:
        import ctranslate2

        return ctranslate2.get_cuda_device_count()
    except Exception:
        return 0


class WhisperTranscriber:
    def __init__(
        self,
        model_id: str = "turbo",
        compute_type: str = "int8",
        device: str = "auto",
        on_status: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.model_id = model_id
        self.compute_type = compute_type
        self.device = device
        self._on_status = on_status or (lambda _msg: None)
        self._model = None
        self._device_label: Optional[str] = None
        self._load_lock = threading.Lock()

    def _set_status(self, message: str) -> None:
        self._on_status(message)

    def _device_candidates(self) -> list[str]:
        preference = (self.device or "auto").strip().lower()
        if preference == "cpu":
            return ["cpu"]
        if preference == "cuda":
            return ["cuda", "cpu"]
        if _cuda_device_count() > 0:
            return ["cuda", "cpu"]
        return ["cpu"]

    def load(self) -> None:
        with self._load_lock:
            if self._model is not None:
                return
            from faster_whisper import WhisperModel

            self._set_status(
                f"Loading whisper-large-v3-turbo ({self.compute_type}) — first run may download ~1.5 GB..."
            )

            errors: list[str] = []
            for device in self._device_candidates():
                try:
                    self._model = WhisperModel(
                        self.model_id,
                        device=device,
                        compute_type=self.compute_type,
                    )
                    self._device_label = f"{device} ({self.compute_type})"
                    if device == "cpu" and _cuda_device_count() > 0:
                        self._set_status(
                            "CUDA libraries unavailable (e.g. cublas64_12.dll) — using CPU."
                        )
                    else:
                        self._set_status(f"Model ready on {self._device_label}.")
                    return
                except Exception as exc:
                    errors.append(f"{device}: {exc}")

            raise RuntimeError(
                "Could not load Whisper model. " + " | ".join(errors)
            )

    def transcribe(self, audio: np.ndarray, sample_rate: int) -> str:
        if self._model is None:
            self.load()
        assert self._model is not None
        self._set_status("Transcribing...")
        if sample_rate != 16000:
            raise ValueError(f"Expected 16 kHz audio, got {sample_rate} Hz")

        segments, _info = self._model.transcribe(
            audio.astype(np.float32),
            language=None,
            vad_filter=False,
        )
        text = "".join(segment.text for segment in segments).strip()
        self._set_status("Idle.")
        return text
