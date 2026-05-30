import threading
from typing import Callable, Optional

import numpy as np


class WhisperTranscriber:
    def __init__(
        self,
        model_id: str = "openai/whisper-large-v3",
        on_status: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.model_id = model_id
        self._on_status = on_status or (lambda _msg: None)
        self._pipe = None
        self._device: Optional[str] = None
        self._load_lock = threading.Lock()

    def _set_status(self, message: str) -> None:
        self._on_status(message)

    def load(self) -> None:
        with self._load_lock:
            if self._pipe is not None:
                return
            import torch
            from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, pipeline

            self._set_status("Loading Whisper model (first run may download several GB)...")
            if torch.cuda.is_available():
                device = "cuda:0"
                torch_dtype = torch.float16
            else:
                device = "cpu"
                torch_dtype = torch.float32

            model = AutoModelForSpeechSeq2Seq.from_pretrained(
                self.model_id,
                torch_dtype=torch_dtype,
                low_cpu_mem_usage=True,
                use_safetensors=True,
            )
            model.to(device)
            processor = AutoProcessor.from_pretrained(self.model_id)

            self._pipe = pipeline(
                "automatic-speech-recognition",
                model=model,
                tokenizer=processor.tokenizer,
                feature_extractor=processor.feature_extractor,
                torch_dtype=torch_dtype,
                device=device,
            )
            self._device = device
            self._set_status(f"Model ready on {device}.")

    def transcribe(self, audio: np.ndarray, sample_rate: int) -> str:
        if self._pipe is None:
            self.load()
        assert self._pipe is not None
        self._set_status("Transcribing...")
        result = self._pipe(
            {"array": audio, "sampling_rate": sample_rate},
            return_timestamps=False,
        )
        text = (result.get("text") or "").strip()
        self._set_status("Idle.")
        return text
