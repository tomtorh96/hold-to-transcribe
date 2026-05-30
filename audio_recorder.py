import threading
from typing import Optional

import numpy as np
import sounddevice as sd

# Larger blocks + high latency reduce "input overflow" when the CPU is busy (e.g. Whisper).
BLOCKSIZE = 4096
LATENCY = "high"


class AudioRecorder:
    def __init__(self, sample_rate: int = 16000) -> None:
        self.sample_rate = sample_rate
        self._chunks: list[np.ndarray] = []
        self._stream: Optional[sd.InputStream] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._overflow_count = 0

    def _record_loop(self) -> None:
        assert self._stream is not None
        while not self._stop_event.is_set():
            try:
                data, overflowed = self._stream.read(BLOCKSIZE)
            except sd.PortAudioError:
                break
            if overflowed:
                self._overflow_count += 1
            with self._lock:
                self._chunks.append(data.copy())

    def start(self) -> None:
        if self._stream is not None:
            return
        self._stop_event.clear()
        self._overflow_count = 0
        with self._lock:
            self._chunks.clear()
        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            blocksize=BLOCKSIZE,
            latency=LATENCY,
        )
        self._stream.start()
        self._thread = threading.Thread(target=self._record_loop, daemon=True)
        self._thread.start()

    def stop(self) -> Optional[np.ndarray]:
        if self._stream is None:
            return None
        self._stop_event.set()
        try:
            self._stream.stop()
        except sd.PortAudioError:
            pass
        if self._thread is not None:
            self._thread.join(timeout=3.0)
            self._thread = None
        try:
            self._stream.close()
        except sd.PortAudioError:
            pass
        self._stream = None
        with self._lock:
            if not self._chunks:
                return None
            audio = np.concatenate(self._chunks, axis=0)
            self._chunks.clear()
        if self._overflow_count:
            print(
                f"[audio] {self._overflow_count} buffer overflow(s) during recording "
                "(some audio may be clipped)."
            )
        return audio.flatten()
