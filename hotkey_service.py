import threading
import time
from typing import Callable, Optional

import keyboard


class HoldToRecordHotkey:
    """Global hotkey: hold past activation threshold to record; release to finish."""

    def __init__(
        self,
        hotkey: str,
        activation_hold_ms: int,
        on_recording_start: Callable[[], None],
        on_recording_stop: Callable[[], None],
        on_status: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.hotkey = hotkey.strip().lower()
        self.activation_hold_ms = max(0, activation_hold_ms)
        self.on_recording_start = on_recording_start
        self.on_recording_stop = on_recording_stop
        self._on_status = on_status or (lambda _msg: None)

        self._press_time: Optional[float] = None
        self._recording = False
        self._armed = False
        self._lock = threading.Lock()
        self._watch_thread: Optional[threading.Thread] = None
        self._stop_watch = threading.Event()
        self._hooks: list = []

    def _set_status(self, message: str) -> None:
        self._on_status(message)

    def _on_press(self, _event: keyboard.KeyboardEvent) -> None:
        with self._lock:
            if self._press_time is not None:
                return
            self._press_time = time.monotonic()
            self._armed = True
            self._stop_watch.clear()
            if self._watch_thread is None or not self._watch_thread.is_alive():
                self._watch_thread = threading.Thread(
                    target=self._activation_watcher,
                    daemon=True,
                )
                self._watch_thread.start()
        if self.activation_hold_ms == 0:
            self._maybe_start_recording()

    def _activation_watcher(self) -> None:
        while not self._stop_watch.wait(0.05):
            with self._lock:
                if not self._armed or self._press_time is None:
                    return
                if self._recording:
                    continue
                held_ms = (time.monotonic() - self._press_time) * 1000
                if held_ms >= self.activation_hold_ms:
                    self._maybe_start_recording_unlocked()

    def _maybe_start_recording(self) -> None:
        with self._lock:
            self._maybe_start_recording_unlocked()

    def _maybe_start_recording_unlocked(self) -> None:
        if self._recording or self._press_time is None:
            return
        if not keyboard.is_pressed(self.hotkey):
            return
        self._recording = True
        self._set_status("Recording...")
        threading.Thread(target=self.on_recording_start, daemon=True).start()

    def _on_release(self, _event: keyboard.KeyboardEvent) -> None:
        should_stop = False
        with self._lock:
            self._stop_watch.set()
            self._armed = False
            self._press_time = None
            if self._recording:
                self._recording = False
                should_stop = True
        if should_stop:
            self._set_status("Processing...")
            threading.Thread(target=self.on_recording_stop, daemon=True).start()
        else:
            self._set_status("Idle.")

    def start(self) -> None:
        self.stop()
        try:
            self._hooks = [
                keyboard.on_press_key(self.hotkey, self._on_press, suppress=False),
                keyboard.on_release_key(self.hotkey, self._on_release, suppress=False),
            ]
        except Exception as exc:
            raise RuntimeError(
                f"Could not register hotkey '{self.hotkey}'. "
                "Try another key or run the app as Administrator."
            ) from exc
        self._set_status(f"Listening for hold on [{self.hotkey}]...")

    def stop(self) -> None:
        self._stop_watch.set()
        for hook in self._hooks:
            try:
                keyboard.unhook(hook)
            except Exception:
                pass
        self._hooks.clear()
        with self._lock:
            self._press_time = None
            self._recording = False
            self._armed = False

    def update(self, hotkey: str, activation_hold_ms: int) -> None:
        self.hotkey = hotkey.strip().lower()
        self.activation_hold_ms = max(0, activation_hold_ms)
        self.start()
