import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

CONFIG_DIR = Path(os.environ.get("APPDATA", Path.home())) / "HoldToTranscribe"
CONFIG_PATH = CONFIG_DIR / "settings.json"
DEFAULT_OUTPUT_DIR = CONFIG_DIR / "Notes"


@dataclass
class Settings:
    hotkey: str = "f8"
    activation_hold_ms: int = 300
    output_dir: str = str(DEFAULT_OUTPUT_DIR)
    development_mode: bool = False
    model_id: str = "turbo"
    compute_type: str = "int8"
    device: str = "auto"
    sample_rate: int = 16000

    @classmethod
    def load(cls) -> "Settings":
        if not CONFIG_PATH.exists():
            return cls()
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            data = cls._migrate_legacy_output(data)
            data = cls._migrate_legacy_model(data)
            return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        except (json.JSONDecodeError, TypeError):
            return cls()

    @staticmethod
    def _migrate_legacy_output(data: dict) -> dict:
        if "output_dir" in data:
            return data
        legacy = data.pop("output_file", None)
        if legacy:
            path = Path(legacy)
            data["output_dir"] = str(path.parent if path.suffix else path)
        return data

    @staticmethod
    def _migrate_legacy_model(data: dict) -> dict:
        legacy_models = {
            "openai/whisper-large-v3": "turbo",
            "Systran/faster-whisper-large-v3": "turbo",
        }
        model_id = data.get("model_id")
        if model_id in legacy_models:
            data["model_id"] = legacy_models[model_id]
        if "compute_type" not in data:
            data["compute_type"] = "int8"
        if "device" not in data:
            data["device"] = "auto"
        return data

    def save(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(
            json.dumps(asdict(self), indent=2),
            encoding="utf-8",
        )
