import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
# Nạp biến từ file .env ở gốc repo (không ghi đè biến môi trường đã đặt). File .env không đưa lên git.
_ENV = ROOT / ".env"
if _ENV.exists() and os.getenv('TRUENET_DOTENV', 'on') != 'off':   # test đặt TRUENET_DOTENV=off để không nạp key thật
    for _line in _ENV.read_text(encoding="utf-8").splitlines():
        _k, _sep, _v = _line.strip().partition("=")
        if _sep and _k and not _k.startswith("#"):
            os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))
DATASET_DIR = Path(os.getenv("TRUENET_DATASET", ROOT / "data" / "dataset"))
DB_PATH = Path(os.getenv("TRUENET_DB", ROOT / "data" / "truenet.db"))
AS_OF = "2026-12-02"                       # ngày chốt theo Phụ lục A
SECOND_APPROVER_VND = 1_000_000            # đề bài 6.4
# Nhà cung cấp LLM: Claude (ANTHROPIC_API_KEY) và/hoặc Gemini (GEMINI_API_KEY hoặc GOOGLE_API_KEY).
# TRUENET_LLM_PROVIDER = auto | claude | gemini. "auto": ưu tiên Claude nếu có key, rồi Gemini.
# Khi có cả hai key, nhà cung cấp còn lại là dự phòng nếu nhà cung cấp chính lỗi.
CLAUDE_MODEL = os.getenv("TRUENET_CLAUDE_MODEL", os.getenv("TRUENET_MODEL", "claude-sonnet-5-5"))
GEMINI_MODEL = os.getenv("TRUENET_GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
_KEYS = {"claude": bool(os.getenv("ANTHROPIC_API_KEY")), "gemini": bool(GEMINI_API_KEY)}
_PREF = os.getenv("TRUENET_LLM_PROVIDER", "auto").strip().lower()
_ORDER = [_PREF] + [p for p in ("claude", "gemini") if p != _PREF] if _PREF in _KEYS else ["claude", "gemini"]
LLM_PROVIDERS = [p for p in _ORDER if _KEYS[p]] if os.getenv("TRUENET_LLM", "auto") != "off" else []
LLM_PROVIDER = LLM_PROVIDERS[0] if LLM_PROVIDERS else None
LLM_ENABLED = bool(LLM_PROVIDERS)
MODELS = {"claude": CLAUDE_MODEL, "gemini": GEMINI_MODEL}
LLM_MODEL = MODELS[LLM_PROVIDER] if LLM_PROVIDER else CLAUDE_MODEL
ENGINE_VERSION = "1.0.0"
