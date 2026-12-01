"""Environment-based configuration. No credentials are stored in the code."""
from dataclasses import dataclass

from decouple import config as env

REQUIRED = ("API_ID", "API_HASH", "BOT_TOKEN", "PASTEBIN_API_KEY")
VALID_EXPIRY = ("N", "10M", "1H", "1D", "1M")
DEFAULT_EXPIRY = "1D"


class ConfigError(Exception):
    """Raised when required settings are missing or invalid. Messages never contain values."""


@dataclass(frozen=True)
class Config:
    api_id: int
    api_hash: str
    bot_token: str
    pastebin_api_key: str
    private_paste: bool
    paste_expiry: str


def _get(name):
    return (env(name, default="") or "").strip()


def load_config():
    missing = [name for name in REQUIRED if not _get(name)]
    if missing:
        raise ConfigError(
            "Missing required environment variable(s): " + ", ".join(missing) + ". See .env.example."
        )

    api_id = _get("API_ID")
    if not api_id.isdigit():
        raise ConfigError("API_ID must be a number (get it from https://my.telegram.org).")

    # The variable keeps its historical name. YES creates UNLISTED pastes, not private ones.
    private = (_get("PRIVATE_PASTE") or "NO").upper()
    if private not in ("YES", "NO"):
        raise ConfigError("PRIVATE_PASTE must be YES or NO (YES makes pastes unlisted, not private).")

    expiry = (_get("PASTE_EXPIRY") or DEFAULT_EXPIRY).upper()
    if expiry not in VALID_EXPIRY:
        raise ConfigError("PASTE_EXPIRY must be one of: " + ", ".join(VALID_EXPIRY) + ".")

    return Config(
        api_id=int(api_id),
        api_hash=_get("API_HASH"),
        bot_token=_get("BOT_TOKEN"),
        pastebin_api_key=_get("PASTEBIN_API_KEY"),
        private_paste=private == "YES",
        paste_expiry=expiry,
    )
