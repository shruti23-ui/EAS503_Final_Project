"""Project paths shared by every script."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
RAW_CSV = DATA_DIR / "youtube_mined_raw.csv"
DB_PATH = DATA_DIR / "youtube.db"
CHARTS_DIR = ROOT / "charts"
API_KEY_FILE = ROOT / "key.txt"
