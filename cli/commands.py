"""
CLI commands for ConfigVault.

This module implements the core CLI commands:
- scan: Discover configuration files in a directory
- index: Scan and store configurations in database
- list: Display all indexed environments
- search: Search configurations by keyword

All commands interact with the database through SQLAlchemy ORM.
"""

import subprocess
import sys
from pathlib import Path
from typing import List, Optional

import click
from sqlalchemy import or_, text
from sqlalchemy.orm import Session

from core.logging import get_logger
from core.parsing import (
    find_content_files,
    infer_course_structure,
    parse_json_file,
    parse_markdown_file,
)
from cli.linux_tools import (
    find_config_files,
    grep_search,
    get_file_permissions,
    check_file_modified_time,
)
from db.models import (
    Course,
    Lesson,
    Module,
    get_db_session,
    get_session_factory,
    init_db,
)

logger = get_logger(__name__)


@click.command()
@click.argument("path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--recursive", "-r", is_flag=True, help="Scan directory recursively"
)
@click.option(
    "--extensions",
    "-e",
    multiple=True,
    default=[".md", ".json"],
    help="File extensions to include",
)
def scan(path: Path, recursive: bool, extensions: tuple) -> None:
    """
    Scan a directory for infrastructure configuration files.

    This command scans the specified directory for configuration files
    (YAML, JSON, .conf, .ini files) and displays what would be indexed.

    Examples:
        infradeck scan /etc/nginx
        infradeck scan /etc --recursive
        infradeck scan /path/to/configs -e .yml -e .json
    """
    logger.info(f"Scanning directory: {path}")

    try:
        # Find content files using Unix 'find' command (demonstrates Linux skills)
        # Fallback to Python pathlib if find is not available
        if recursive:
            # Try Unix find first for better Linux integration
            patterns = [f"*{ext}" for ext in extensions]
            files = find_config_files(path, patterns, recursive=True)
            # Fallback to Python if find didn't work
            if not files:
                files = find_content_files(path, list(extensions))
        else:
            files = [
                f
                for f in path.iterdir()
                if f.is_file() and f.suffix in extensions
            ]

        if not files:
            click.echo(f"No content files found in {path}")
            sys.exit(1)

        click.echo(f"Found {len(files)} file(s)")

        # Parse and display file info
        for file_path in files:
            try:
                if file_path.suffix == ".md":
                    parsed = parse_markdown_file(file_path)
                elif file_path.suffix == ".json":
                    parsed = parse_json_file(file_path)
                else:
                    continue

                click.echo(f"  [OK] {file_path.name}: {parsed.get('title', 'Untitled')}")
            except Exception as e:
                logger.warning(f"Error parsing {file_path}: {e}")
                click.echo(f"  [ERROR] {file_path.name}: Error - {e}")

        click.echo("\nUse 'infradeck index <path>' to index these files into the inventory database.")

    except Exception as e:
        logger.error(f"Error scanning directory: {e}")
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@click.command(name="index")
@click.argument("path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--recursive", "-r", is_flag=True, help="Index directory recursively"
)
@click.option(
    "--extensions",
    "-e",
    multiple=True,
    default=[".md", ".json"],
    help="File extensions to include",
)
@click.option(
    "--clear",
    "-c",
    is_flag=True,
    help="Clear existing indexed content before indexing",
)
def index(path: Path, recursive: bool, extensions: tuple, clear: bool) -> None:
    """
    Index infrastructure configuration files into the inventory database.

    This command scans the specified directory and indexes all found
    configuration files into the database for search and management.

    Examples:
        infradeck index /etc/nginx
        infradeck index /etc --recursive --clear
    """
    logger.info(f"Indexing directory: {path}")

    try:
        # Ensure database is initialized
        init_db()

        # Find content files
        if recursive:
            files = find_content_files(path, list(extensions))
        else:
            files = [
                f
                for f in path.iterdir()
                if f.is_file() and f.suffix in extensions
            ]

        if not files:
            click.echo(f"No content files found in {path}")
            sys.exit(1)

        click.echo(f"Found {len(files)} file(s) to index")

        # Infer course structure
        structure = infer_course_structure(files, path)

        # Initialize database session
        SessionLocal = get_session_factory()
        session: Session = SessionLocal()

        try:
            # Clear existing content if requested
            if clear:
                click.echo("Clearing existing content...")
                session.query(Lesson).delete()
                session.query(Module).delete()
                session.query(Course).delete()
                session.commit()

            indexed_count = 0

            # Index each file
            for item in structure:
                course_name = item["course"]
                module_name = item["module"]
                file_path = Path(item["file_path"])

                try:
                    # Parse file
                    if file_path.suffix == ".md":
                        parsed = parse_markdown_file(file_path)
                    elif file_path.suffix == ".json":
                        parsed = parse_json_file(file_path)
                    else:
                        continue

                    # Get or create course
                    course = (
                        session.query(Course)
                        .filter(Course.title == course_name)
                        .first()
                    )
                    if not course:
                        course = Course(
                            title=course_name,
                            description=f"Course: {course_name}",
                            tags=",".join(parsed.get("tags", [])),
                        )
                        session.add(course)
                        session.flush()

                    # Get or create module
                    module = (
                        session.query(Module)
                        .filter(
                            Module.course_id == course.id,
                            Module.title == module_name,
                        )
                        .first()
                    )
                    if not module:
                        module = Module(
                            course_id=course.id,
                            title=module_name,
                            order=item.get("order", 0),
                        )
                        session.add(module)
                        session.flush()

                    # Create or update lesson
                    slug = f"{course_name}-{module_name}-{file_path.stem}".lower().replace(
                        " ", "-"
                    )
                    lesson = (
                        session.query(Lesson)
                        .filter(Lesson.slug == slug)
                        .first()
                    )

                    if lesson:
                        # Update existing lesson
                        lesson.title = parsed.get("title", file_path.stem)
                        lesson.summary = parsed.get("summary", "")
                        lesson.content = parsed.get("content", "")
                        lesson.html_content = parsed.get("html", "")
                        lesson.tags = ",".join(parsed.get("tags", []))
                        lesson.file_path = str(file_path)
                    else:
                        # Create new lesson
                        lesson = Lesson(
                            module_id=module.id,
                            title=parsed.get("title", file_path.stem),
                            slug=slug,
                            file_path=str(file_path),
                            summary=parsed.get("summary", ""),
                            content=parsed.get("content", ""),
                            html_content=parsed.get("html", ""),
                            tags=",".join(parsed.get("tags", [])),
                        )
                        session.add(lesson)

                    indexed_count += 1
                    click.echo(f"  [OK] Indexed: {file_path.name}")

                except Exception as e:
                    logger.warning(f"Error indexing {file_path}: {e}")
                    click.echo(f"  [ERROR] Error indexing {file_path.name}: {e}")

            session.commit()
            click.echo(f"\n[OK] Successfully indexed {indexed_count} file(s)")

        finally:
            session.close()

    except Exception as e:
        logger.error(f"Error indexing directory: {e}")
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@click.command(name="list")
def list_courses() -> None:
    """
    List all indexed infrastructure environments.

    This command displays all environments (e.g., Production, Staging) that have been indexed.
    """
    logger.info("Listing courses")

    try:
        init_db()
        SessionLocal = get_session_factory()
        session: Session = SessionLocal()

        try:
            courses = session.query(Course).order_by(Course.title).all()

            if not courses:
                click.echo("No environments found. Use 'infradeck index <path>' to index configurations.")
                return

            click.echo(f"\nFound {len(courses)} environment(s):\n")

            for course in courses:
                module_count = session.query(Module).filter(
                    Module.course_id == course.id
                ).count()
                lesson_count = (
                    session.query(Lesson)
                    .join(Module)
                    .filter(Module.course_id == course.id)
                    .count()
                )

                click.echo(f"  [ENV] {course.title}")
                click.echo(f"     Services: {module_count}, Configurations: {lesson_count}")
                if course.tags:
                    click.echo(f"     Tags: {course.tags}")
                click.echo()

        finally:
            session.close()

    except Exception as e:
        logger.error(f"Error listing environments: {e}")
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@click.command()
@click.argument("keyword")
@click.option(
    "--grep",
    "-g",
    is_flag=True,
    help="Use grep for additional text search (demonstrates Unix tool usage)",
)
@click.option(
    "--limit",
    "-l",
    type=int,
    default=20,
    help="Maximum number of results to return",
)
def search(keyword: str, grep: bool, limit: int) -> None:
    """
    Search for configurations by keyword.

    This command searches across indexed configuration files (titles, content, paths)
    for the specified keyword. Useful for finding where specific settings are configured.

    Examples:
        infradeck search "ssl certificate"
        infradeck search "database connection" --limit 10
        infradeck search "nginx" --grep
    """
    logger.info(f"Searching for: {keyword}")

    try:
        init_db()
        SessionLocal = get_session_factory()
        session: Session = SessionLocal()

        try:
            # Database search (SQLAlchemy)
            # Using LIKE queries - in production, consider full-text search
            search_term = f"%{keyword}%"

            lessons = (
                session.query(Lesson)
                .filter(
                    or_(
                        Lesson.title.ilike(search_term),
                        Lesson.summary.ilike(search_term),
                        Lesson.content.ilike(search_term),
                        Lesson.tags.ilike(search_term),
                    )
                )
                .limit(limit)
                .all()
            )

            if not lessons:
                click.echo(f"No configurations found matching '{keyword}'")
                return

            click.echo(f"\nFound {len(lessons)} configuration(s) matching '{keyword}':\n")

            for lesson in lessons:
                module = session.query(Module).filter(
                    Module.id == lesson.module_id
                ).first()
                course = (
                    session.query(Course)
                    .filter(Course.id == module.course_id)
                    .first()
                    if module
                    else None
                )

                click.echo(f"  [CFG] {lesson.title}")
                if course:
                    click.echo(f"     Environment: {course.title}")
                if module:
                    click.echo(f"     Service: {module.title}")
                if lesson.summary:
                    summary = (
                        lesson.summary[:100] + "..."
                        if len(lesson.summary) > 100
                        else lesson.summary
                    )
                    click.echo(f"     Summary: {summary}")
                click.echo()

            # Demonstrate Unix grep usage if requested
            # This showcases Linux system administration skills for IBM
            if grep:
                click.echo("\n--- Grep-based search (Unix tool demonstration - Linux skills) ---\n")

                try:
                    # Use Unix grep to search file contents directly
                    # Demonstrates Linux command-line tool integration
                    for lesson in lessons[:5]:  # Limit to first 5 for demo
                        file_path = Path(lesson.file_path)
                        if file_path.exists():
                            # Use our Linux tools wrapper (demonstrates Unix integration)
                            grep_lines = grep_search(keyword, file_path, context_lines=0, case_insensitive=True)
                            
                            if grep_lines:
                                click.echo(f"\n  File: {file_path.name}")
                                for line in grep_lines[:3]:  # Show first 3 matches
                                    click.echo(f"    {line}")
                                
                                # Also show file permissions (Linux sysadmin skill)
                                perms = get_file_permissions(file_path)
                                if perms:
                                    click.echo(f"    Permissions: {perms}")

                except Exception as e:
                    logger.debug(f"Grep search error: {e}")

        finally:
            session.close()

    except Exception as e:
        logger.error(f"Error searching: {e}")
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

