import os
import json
from dotenv import load_dotenv

CONFIG_FILE = "config.json"
_ENV_LOADED = False


def _ensure_env():
    global _ENV_LOADED
    if not _ENV_LOADED:
        load_dotenv()
        _ENV_LOADED = True


def load_config():
    _ensure_env()

    config = {
        "numverify_api_key": os.getenv("NUMVERIFY_API_KEY", ""),
        "github_token": os.getenv("GITHUB_TOKEN", ""),
        "verbose": os.getenv("VERBOSE", "false").lower() == "true",
    }

    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            file_cfg = json.load(f)
            for k, v in file_cfg.items():
                if v:
                    config[k] = v

    return config
