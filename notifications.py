import sys
from typing import Optional


def notify(title: str, message: str, *, open_path: Optional[str] = None) -> None:
    if sys.platform != "win32":
        return
    try:
        from winotify import Notification, audio

        toast = Notification(
            app_id="Hold to Transcribe",
            title=title,
            msg=message,
            duration="short",
        )
        toast.set_audio(audio.Default, loop=False)
        if open_path:
            toast.add_actions(label="Open note", launch=str(open_path))
        toast.show()
    except Exception as exc:
        print(f"[notify] Could not show notification: {exc}")
