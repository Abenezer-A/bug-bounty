import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "bounties.db"
PORT = int(os.getenv("PORT", 8080))
HOST = os.getenv("HOST", "0.0.0.0")

# GitHub raw data feeds for comprehensive hourly synchronized targets
BOUNTY_TARGETS_DATA_BASE = "https://raw.githubusercontent.com/arkadiyt/bounty-targets-data/main/data"

# Direct platform APIs
YESWEHACK_API_URL = "https://api.yeswehack.com/programs"
HACKERONE_SEARCH_API_URL = "https://hackerone.com/programs/search"
BUGCROWD_ENGAGEMENTS_API_URL = "https://bugcrowd.com/engagements.json"
