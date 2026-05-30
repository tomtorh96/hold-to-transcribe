import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Optional

import keyboard

from config import Settings


class SettingsWindow:
    def __init__(
        self,
        settings: Settings,
        on_save: Callable[[Settings], None],
        on_status: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.settings = settings
        self.on_save = on_save
        self._on_status = on_status or (lambda _msg: None)
        self.root = tk.Tk()
        self.root.title("Hold to Transcribe — Settings")
        self.root.geometry("520x380")
        self.root.resizable(False, False)

        self._hotkey_var = tk.StringVar(value=settings.hotkey)
        self._hold_var = tk.IntVar(value=settings.activation_hold_ms)
        self._output_var = tk.StringVar(value=settings.output_dir)
        self._dev_mode_var = tk.BooleanVar(value=settings.development_mode)
        self._status_var = tk.StringVar(value="")
        self._capture_hook = None

        self._build_ui()

    def _build_ui(self) -> None:
        pad = {"padx": 12, "pady": 6}
        frame = ttk.Frame(self.root, padding=12)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            frame,
            text="Hold the hotkey to record. Release to transcribe with whisper-large-v3-turbo (INT8).",
            wraplength=480,
        ).grid(row=0, column=0, columnspan=3, sticky=tk.W, **pad)

        ttk.Label(frame, text="Hotkey:").grid(row=1, column=0, sticky=tk.W, **pad)
        ttk.Entry(frame, textvariable=self._hotkey_var, width=24).grid(
            row=1, column=1, sticky=tk.W, **pad
        )
        ttk.Button(frame, text="Capture key…", command=self._capture_hotkey).grid(
            row=1, column=2, sticky=tk.W, **pad
        )

        ttk.Label(frame, text="Hold to activate (ms):").grid(
            row=2, column=0, sticky=tk.W, **pad
        )
        ttk.Spinbox(
            frame,
            from_=0,
            to=5000,
            increment=50,
            textvariable=self._hold_var,
            width=10,
        ).grid(row=2, column=1, sticky=tk.W, **pad)
        ttk.Label(
            frame,
            text="0 = start recording immediately on press.",
            foreground="#555",
        ).grid(row=2, column=2, sticky=tk.W, **pad)

        ttk.Label(frame, text="Notes folder:").grid(row=3, column=0, sticky=tk.W, **pad)
        ttk.Entry(frame, textvariable=self._output_var, width=42).grid(
            row=3, column=1, columnspan=2, sticky=tk.EW, **pad
        )
        ttk.Button(frame, text="Browse…", command=self._browse_output).grid(
            row=4, column=2, sticky=tk.E, **pad
        )
        ttk.Label(
            frame,
            text="Files are named Note-YYYY-MM-DD_HH-MM-SS.txt",
            foreground="#555",
        ).grid(row=5, column=0, columnspan=3, sticky=tk.W, padx=12)

        ttk.Checkbutton(
            frame,
            text="Development mode (show console window for logs)",
            variable=self._dev_mode_var,
        ).grid(row=6, column=0, columnspan=3, sticky=tk.W, **pad)

        ttk.Label(frame, textvariable=self._status_var, foreground="#0066aa").grid(
            row=7, column=0, columnspan=3, sticky=tk.W, **pad
        )

        btn_row = ttk.Frame(frame)
        btn_row.grid(row=8, column=0, columnspan=3, sticky=tk.E, **pad)
        ttk.Button(btn_row, text="Save & apply", command=self._save).pack(
            side=tk.RIGHT, padx=4
        )
        ttk.Button(btn_row, text="Cancel", command=self.root.destroy).pack(
            side=tk.RIGHT, padx=4
        )

        frame.columnconfigure(1, weight=1)

    def _capture_hotkey(self) -> None:
        self._status_var.set("Press the key you want (Esc to cancel)...")
        self.root.update_idletasks()

        def on_event(event: keyboard.KeyboardEvent) -> None:
            if event.event_type != "down":
                return
            if event.name == "esc":
                self.root.after(0, self._end_capture, None)
                return
            self.root.after(0, self._end_capture, event.name)

        self._capture_hook = keyboard.hook(on_event)

    def _end_capture(self, key_name: Optional[str]) -> None:
        if self._capture_hook is not None:
            keyboard.unhook(self._capture_hook)
            self._capture_hook = None
        if key_name:
            self._hotkey_var.set(key_name)
            self._status_var.set(f"Hotkey set to [{key_name}]")
        else:
            self._status_var.set("Capture cancelled.")

    def _browse_output(self) -> None:
        path = filedialog.askdirectory(
            title="Folder for note files",
            initialdir=self._output_var.get() or None,
        )
        if path:
            self._output_var.set(path)

    def _save(self) -> None:
        hotkey = self._hotkey_var.get().strip().lower()
        if not hotkey:
            messagebox.showerror("Invalid hotkey", "Please set a hotkey.")
            return
        try:
            hold_ms = int(self._hold_var.get())
        except tk.TclError:
            messagebox.showerror("Invalid value", "Hold duration must be a number.")
            return
        output = self._output_var.get().strip()
        if not output:
            messagebox.showerror("Invalid path", "Please choose a notes folder.")
            return

        updated = Settings(
            hotkey=hotkey,
            activation_hold_ms=max(0, hold_ms),
            output_dir=output,
            development_mode=bool(self._dev_mode_var.get()),
            model_id=self.settings.model_id,
            compute_type=self.settings.compute_type,
            device=self.settings.device,
            sample_rate=self.settings.sample_rate,
        )
        updated.save()
        self.settings = updated
        self.on_save(updated)
        self._on_status("Settings saved.")
        messagebox.showinfo(
            "Saved",
            "Settings applied. Restart the app if you changed development mode.",
        )
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()
