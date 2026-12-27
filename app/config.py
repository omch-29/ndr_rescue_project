import json, os
from pathlib import Path

def _load_dotenv():
    f = Path(".env")
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

_load_dotenv()

def env(name, default=""):
    return os.environ.get(name, default)

TMS_BASE_URL = env("TMS_BASE_URL", "https://d2fx6o52qv8n2b.cloudfront.net").rstrip("/")
TMS_API_KEY = env("TMS_API_KEY")            # key used by the poller / webhook
DB_PATH = env("DB_PATH", "ndr.db")
CONSOLE_TOKEN = env("CONSOLE_TOKEN")        # required to open the ops console
ENABLE_EVAL_HOOKS = env("ENABLE_EVAL_HOOKS") == "1"
POLL_SECONDS = int(env("POLL_SECONDS", "0"))  # 0 = poller off
POLL_MAX_NEW = int(env("POLL_MAX_NEW", "20"))  # new chats started per poll (no blasting)
REMINDER_MINUTES = float(env("REMINDER_MINUTES", "60"))
LLM_BASE_URL = env("LLM_BASE_URL").rstrip("/")  # any OpenAI-compatible endpoint
LLM_API_KEY = env("LLM_API_KEY")
LLM_MODEL = env("LLM_MODEL")
LLM_INR_PER_1K_TOKENS = float(env("LLM_INR_PER_1K_TOKENS", "0.05"))
CHAT_INR_PER_CONVERSATION = float(env("CHAT_INR_PER_CONVERSATION", "0.15"))  # assumption, see docs

_BRANDS = json.loads((Path(__file__).parent / "brands.json").read_text())

def brand(name):
    return {**_BRANDS["default"], **_BRANDS.get(name or "", {})}