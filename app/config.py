import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = Path(os.getenv("TRUENET_DATASET", ROOT / "data" / "dataset"))
DB_PATH = Path(os.getenv("TRUENET_DB", ROOT / "data" / "truenet.db"))
AS_OF = "2026-12-02"                       # ngày chốt theo Phụ lục A
SECOND_APPROVER_VND = 1_000_000            # đề bài 6.4
LLM_MODEL = os.getenv("TRUENET_MODEL", "claude-sonnet-5-5")
LLM_ENABLED = bool(os.getenv("ANTHROPIC_API_KEY")) and os.getenv("TRUENET_LLM", "auto") != "off"
ENGINE_VERSION = "1.0.0"
