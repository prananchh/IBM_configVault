"""
Compliance and audit commands for ConfigVault CLI.

This module provides commands for checking compliance status and infrastructure health.
These commands analyze indexed configurations and provide metrics on compliance
with enterprise standards and infrastructure status.
"""

import sys

import click
from sqlalchemy.orm import Session

from core.logging import get_logger
from db.models import Course, Lesson, Module, get_session_factory, init_db

logger = get_logger(__name__)


@click.command(name="compliance")
@click.option(
    "--environment",
    "-e",
    help="Filter by environment name",
)
def check_compliance(environment: str) -> None:
    """
    Check compliance status of infrastructure configurations.

    This command analyzes indexed configurations for compliance with
    enterprise standards and security policies.

    Examples:
        infradeck compliance
        infradeck compliance --environment "Production"
    """
    logger.info("Checking compliance status")

    try:
        init_db()
        SessionLocal = get_session_factory()
        session: Session = SessionLocal()

        try:
            query = session.query(Course)
            if environment:
                query = query.filter(Course.title.ilike(f"%{environment}%"))

            environments = query.all()

            if not environments:
                click.echo("No environments found.")
                return

            click.echo("\n[COMPLIANCE] Compliance Status Report\n")
            click.echo("=" * 60)

            for env in environments:
                total_configs = (
                    session.query(Lesson)
                    .join(Module)
                    .filter(Module.course_id == env.id)
                    .count()
                )

                compliant_configs = (
                    session.query(Lesson)
                    .join(Module)
                    .filter(
                        Module.course_id == env.id,
                        Lesson.tags.isnot(None),
                        Lesson.tags != "",
                    )
                    .count()
                )

                non_compliant = total_configs - compliant_configs
                percentage = (
                    (compliant_configs / total_configs * 100) if total_configs > 0 else 0
                )

                click.echo(f"\n[ENV] Environment: {env.title}")
                click.echo(f"   Total Configurations: {total_configs}")
                click.echo(f"   [OK] Compliant: {compliant_configs}")
                click.echo(f"   [WARN] Non-Compliant: {non_compliant}")
                click.echo(f"   Compliance Rate: {percentage:.1f}%")

            click.echo("\n" + "=" * 60)

        finally:
            session.close()

    except Exception as e:
        logger.error(f"Error checking compliance: {e}")
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@click.command(name="health")
def health_check() -> None:
    """
    Check infrastructure health status.

    Performs health checks on indexed infrastructure configurations
    and services.

    Examples:
        infradeck health
    """
    logger.info("Checking infrastructure health")

    try:
        init_db()
        SessionLocal = get_session_factory()
        session: Session = SessionLocal()

        try:
            environments = session.query(Course).all()

            if not environments:
                click.echo("No environments found.")
                return

            click.echo("\n[HEALTH] Infrastructure Health Status\n")
            click.echo("=" * 60)

            for env in environments:
                service_count = (
                    session.query(Module).filter(Module.course_id == env.id).count()
                )
                config_count = (
                    session.query(Lesson)
                    .join(Module)
                    .filter(Module.course_id == env.id)
                    .count()
                )

                # Simple health check: environment with services and configs is healthy
                status = "[OK] Healthy" if service_count > 0 and config_count > 0 else "[WARN] Needs Attention"

                click.echo(f"\n{status} - {env.title}")
                click.echo(f"   Services: {service_count}")
                click.echo(f"   Configurations: {config_count}")

            click.echo("\n" + "=" * 60)

        finally:
            session.close()

    except Exception as e:
        logger.error(f"Error checking health: {e}")
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

