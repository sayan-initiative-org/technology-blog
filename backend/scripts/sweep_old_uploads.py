"""
Delete uploaded files older than 30 days from the uploads directory.

Runs daily via Fly.io cron (see backend/fly.toml). Pure filesystem operation —
does not connect to the database. The contributor-upload feature stamps
extracted JSON into Postgres at upload time, so the original file is no longer
needed once an article has been reviewed/published.
"""

from __future__ import annotations

import logging
import os
import sys
import time
from pathlib import Path

LOG_FORMAT = "%(asctime)s %(levelname)s %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT, stream=sys.stdout)
log = logging.getLogger("sweep_old_uploads")

RETENTION_DAYS = int(os.environ.get("UPLOAD_RETENTION_DAYS", "30"))
UPLOADS_DIR = Path(os.environ.get("UPLOADS_DIR", "/data/uploads"))


def main() -> int:
    if not UPLOADS_DIR.exists():
        log.info("Uploads dir %s does not exist — nothing to sweep.", UPLOADS_DIR)
        return 0

    cutoff = time.time() - (RETENTION_DAYS * 86400)
    deleted = 0
    skipped = 0
    errors = 0

    for path in UPLOADS_DIR.rglob("*"):
        if not path.is_file():
            continue
        try:
            if path.stat().st_mtime < cutoff:
                path.unlink()
                deleted += 1
            else:
                skipped += 1
        except OSError as exc:
            errors += 1
            log.warning("Failed to delete %s: %s", path, exc)

    log.info(
        "Sweep complete in %s — deleted=%d kept=%d errors=%d (retention=%d days)",
        UPLOADS_DIR, deleted, skipped, errors, RETENTION_DAYS,
    )
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
