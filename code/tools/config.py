"""
config.py
read config from config.yaml
"""
import yaml
from pathlib import Path
from tools.paths import BASE_DIR

class Config:
    def __init__(self):
        config_path = BASE_DIR / "config" / "config.yaml"
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f) or {}

        # store absolute paths for resources so they can be found when frozen
        path_keys = {
            "routeConfig",
            "libimobiledeviceDir",
            "imageDir",
        }
        for key, value in config.items():
            if key in path_keys:
                setattr(self, key, str(Path(BASE_DIR, value)))
            else:
                setattr(self, key, value)

        # expose base directory for callers that need it
        self.base_dir = str(BASE_DIR)


config = Config()
