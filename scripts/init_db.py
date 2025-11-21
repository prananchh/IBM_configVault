#!/usr/bin/env python3
"""
Database initialization script.

This script creates all database tables defined in db/models.py.
It uses SQLAlchemy's create_all() method which is suitable for development.
For production, use Alembic migrations instead.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from db.models import init_db
from core.logging import setup_logging
from core.config import settings

logger = setup_logging(level="INFO")


def main() -> None:
    """Initialize the database."""
    logger.info(f"Initializing database: {settings.db_url}")

    try:
        init_db()
        logger.info("Database initialized successfully")
        print("[OK] Database initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        print(f"[ERROR] Error initializing database: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

