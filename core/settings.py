import os
import json
from pathlib import Path
from typing import Dict, Any

class SettingsManager:
    """Manages application persistent configuration settings."""

    DEFAULT_SETTINGS = {
        "auto_translate_on_copy": True,
        "optimize_line_breaks": True,
        "always_on_top": True,
        "mini_floating_mode": False,
        "theme": "dark",
        "translation_engine": "google_free",
        "source_language": "auto",
        "target_language": "auto",
        "window_opacity": 0.95,
        "font_size": 13,
        "max_history_count": 50,
        "auto_dictionary_lookup": True,
        "orig_pane_ratio": 0.4,
        "auto_ocr": False,
    }

    def __init__(self, config_dir: Path = None):
        if config_dir is None:
            config_dir = Path.home() / ".config" / "snappaper"
        self.config_path = config_dir / "config.json"
        self.settings: Dict[str, Any] = self.DEFAULT_SETTINGS.copy()
        self.load()

    def load(self):
        """Loads settings from JSON file."""
        try:
            if self.config_path.exists():
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.settings.update(data)
        except Exception as e:
            print(f"[Settings] Error loading config: {e}")

    def save(self):
        """Saves current settings to JSON file."""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[Settings] Error saving config: {e}")

    def get(self, key: str, default=None):
        return self.settings.get(key, default)

    def set(self, key: str, value: Any):
        self.settings[key] = value
        self.save()
