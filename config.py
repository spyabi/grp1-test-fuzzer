from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

SEEDS_DIR = BASE_DIR / "seeds"
FINDINGS_DIR = BASE_DIR / "findings"
QUEUE_DIR = FINDINGS_DIR / "queue"
CRASHES_DIR = FINDINGS_DIR / "crashes"
HANGS_DIR = FINDINGS_DIR / "hangs"

DEFAULT_TIMEOUT = 10.0
DEFAULT_ITERATIONS = 20
MAX_INPUT_LEN = 256