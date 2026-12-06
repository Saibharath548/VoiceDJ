import os
from dotenv import load_dotenv

load_dotenv()


def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value or value.startswith("put_your_") or value.startswith("replace_with_"):
        raise RuntimeError(f"Set {name} in your .env file before starting VoiceDJ.")
    return value


def get_int_env(name: str, default: int) -> int:
    raw = os.getenv(name, str(default)).strip()
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer.") from exc


DISCORD_BOT_TOKEN = required_env("DISCORD_BOT_TOKEN")
DISCORD_COMMAND_CHANNEL_ID = get_int_env("DISCORD_COMMAND_CHANNEL_ID", 0)
JOCKIE_PREFIX = os.getenv("JOCKIE_PREFIX", "m!").strip()
LOCAL_API_KEY = required_env("LOCAL_API_KEY")
BRIDGE_HOST = os.getenv("BRIDGE_HOST", "127.0.0.1").strip()
BRIDGE_PORT = get_int_env("BRIDGE_PORT", 8765)
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base.en").strip()

if not DISCORD_COMMAND_CHANNEL_ID:
    raise RuntimeError("Set DISCORD_COMMAND_CHANNEL_ID to the target Discord text-channel ID.")
if not JOCKIE_PREFIX or len(JOCKIE_PREFIX) > 8:
    raise RuntimeError("JOCKIE_PREFIX must be between 1 and 8 characters.")
if BRIDGE_HOST not in {"127.0.0.1", "localhost"}:
    raise RuntimeError("For safety, the local bridge must bind to 127.0.0.1 or localhost.")
