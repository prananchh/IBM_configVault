#!/usr/bin/env python3
"""
Demo data creation script.

This script populates the database with sample infrastructure data for
testing and demonstration purposes. It creates:
- Sample environments (Production, Staging)
- Sample services (Web Server, Database)
- Sample configurations (nginx.conf, postgresql.conf, etc.)
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import datetime

from db.models import Course, Lesson, Module, get_session_factory, init_db
from core.logging import setup_logging
from core.config import settings

logger = setup_logging(level="INFO")


def create_demo_data() -> None:
    """Create demo course data."""
    logger.info("Creating demo data...")

    # Initialize database
    init_db()

    SessionLocal = get_session_factory()
    session = SessionLocal()

    try:
        # Check if demo data already exists
        existing = session.query(Course).filter(Course.title == "Production Environment").first()
        if existing:
            logger.info("Demo data already exists. Skipping creation.")
            print("Demo data already exists. Skipping creation.")
            return

        # Create environment
        course = Course(
            title="Production Environment",
            description="Production infrastructure environment",
            tags="production,cloud,aws",
        )
        session.add(course)
        session.flush()

        # Create services
        module1 = Module(
            course_id=course.id,
            title="Web Server",
            order=1,
        )
        session.add(module1)
        session.flush()

        module2 = Module(
            course_id=course.id,
            title="Database",
            order=2,
        )
        session.add(module2)
        session.flush()

        # Create configurations
        lesson1 = Lesson(
            module_id=module1.id,
            title="nginx.conf",
            slug="production-web-server-nginx-conf",
            file_path="/etc/nginx/nginx.conf",
            summary="Main Nginx configuration file",
            content="server {\n    listen 80;\n    server_name example.com;\n    location / {\n        proxy_pass http://localhost:8000;\n    }\n}",
            html_content="<pre><code>server {\n    listen 80;\n    server_name example.com;\n    location / {\n        proxy_pass http://localhost:8000;\n    }\n}</code></pre>",
            tags="nginx,web-server,proxy",
        )
        session.add(lesson1)

        lesson2 = Lesson(
            module_id=module1.id,
            title="ssl.conf",
            slug="production-web-server-ssl-conf",
            file_path="/etc/nginx/ssl.conf",
            summary="SSL/TLS configuration",
            content="ssl_certificate /etc/ssl/certs/server.crt;\nssl_certificate_key /etc/ssl/private/server.key;",
            html_content="<pre><code>ssl_certificate /etc/ssl/certs/server.crt;\nssl_certificate_key /etc/ssl/private/server.key;</code></pre>",
            tags="ssl,security,nginx",
        )
        session.add(lesson2)

        lesson3 = Lesson(
            module_id=module2.id,
            title="postgresql.conf",
            slug="production-database-postgresql-conf",
            file_path="/etc/postgresql/postgresql.conf",
            summary="PostgreSQL database configuration",
            content="max_connections = 100\nshared_buffers = 256MB\nlisten_addresses = 'localhost'",
            html_content="<pre><code>max_connections = 100\nshared_buffers = 256MB\nlisten_addresses = 'localhost'</code></pre>",
            tags="postgresql,database,configuration",
        )
        session.add(lesson3)

        session.commit()

        logger.info("Demo data created successfully")
        print("[OK] Demo data created successfully")
        print(f"  - Environment: {course.title}")
        print(f"  - Services: 2")
        print(f"  - Configurations: 3")

    except Exception as e:
        session.rollback()
        logger.error(f"Error creating demo data: {e}")
        print(f"[ERROR] Error creating demo data: {e}")
        sys.exit(1)
    finally:
        session.close()


if __name__ == "__main__":
    create_demo_data()

