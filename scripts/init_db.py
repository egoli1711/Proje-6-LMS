"""Initialize the LMS SQLite database and verify connectivity."""

from __future__ import annotations

import sys

from database import check_db_connection, init_db


def main() -> int:
    init_db()
    if not check_db_connection():
        print("ERROR: Database connection check failed.", file=sys.stderr)
        return 1
    print("Database initialized and connection verified successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
