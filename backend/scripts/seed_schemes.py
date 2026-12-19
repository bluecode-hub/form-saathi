"""Copy the schemes from data/schemes.json and data/browse.json into DynamoDB. Safe to run again.

Deploy the backend first: an older version cannot read the browse schemes.

    python scripts/seed_schemes.py <table name>
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.aws import DynamoSchemeStore
from app.browse import read_file
from app.config import BACKEND_DIR
from app.schemes import JsonSchemeStore

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    store = DynamoSchemeStore(sys.argv[1], os.environ.get("AWS_REGION", "ap-south-1"))
    store.seed(JsonSchemeStore(BACKEND_DIR / "data" / "schemes.json").list(), read_file())
    print("Saved:", ", ".join(s.id for s in store.list()), "and", len(store.browse.list()), "to read")
