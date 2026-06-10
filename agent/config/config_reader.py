import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

_config: dict = {}


def _load_yaml() -> None:
    global _config
    path = Path(__file__).parent.parent.parent / "config" / "config.yaml"
    if not path.exists():
        raise FileNotFoundError(f"config.yaml not found at {path}")
    with open(path) as f:
        _config = yaml.safe_load(f) or {}


_load_yaml()


class ConfigReader:

    @staticmethod
    def get(key: str) -> str:
        env_val = os.getenv(key.upper())
        if env_val:
            return env_val
        yaml_val = _config.get(key)
        if yaml_val is None:
            raise RuntimeError(f"Config key not found: '{key}'")
        return str(yaml_val)

    @staticmethod
    def get_or_default(key: str, default: str) -> str:
        try:
            return ConfigReader.get(key)
        except RuntimeError:
            return default
