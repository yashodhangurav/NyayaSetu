"""Backfill existing NyayaSetu SQL data into Cloud Firestore and verify connectivity."""

import asyncio
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.core.database import get_db_context, init_db_schema
from app.integrations.firebase_firestore import backfill_to_firestore, check_firestore_health


async def main() -> int:
    print(
        f"Checking Cloud Firestore configuration "
        f"(enabled={settings.FIRESTORE_ENABLED}, project={settings.FIREBASE_PROJECT_ID}, "
        f"database={settings.FIRESTORE_DATABASE_ID})..."
    )
    status = check_firestore_health()
    print(f"Firestore health status: {status}")

    if status.get("status") != "connected":
        print(
            "\nCannot sync yet: configure Google credentials by saving a Firebase Service Account JSON "
            "to backend/firebase-service-account.json (or setting GOOGLE_APPLICATION_CREDENTIALS), "
            "then re-run `python backend/scripts/sync_firestore.py`."
        )
        return 1

    await init_db_schema()
    async with get_db_context() as session:
        counts = await backfill_to_firestore(session)

    total = sum(counts.values())
    print(f"\nSuccessfully mirrored {total} records across {len(counts)} collections:")
    for collection, count in sorted(counts.items()):
        print(f"  - {collection}: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
