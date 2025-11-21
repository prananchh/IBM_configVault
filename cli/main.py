"""
Main CLI entry point for ConfigVault.

This module sets up the Click command group and registers all CLI commands.
Commands are defined in cli/commands.py and cli/compliance.py.
"""

import sys
from pathlib import Path

import click

from cli import commands
from core.config import settings
from core.logging import setup_logging

# Set up logging
logger = setup_logging(level="INFO")


@click.group()
@click.version_option(version="1.0.0")
@click.option(
    "--verbose", "-v", is_flag=True, help="Enable verbose logging"
)
def cli(verbose: bool) -> None:
    """
    ConfigVault CLI - Infrastructure Configuration Management System.

    Discover, catalog, and manage infrastructure configurations across environments.
    Designed for DevOps engineers and system administrators.
    """
    if verbose:
        setup_logging(level="DEBUG")


# Register commands
cli.add_command(commands.scan)
cli.add_command(commands.list_courses)
cli.add_command(commands.search)
cli.add_command(commands.index)

# Register compliance commands
from cli import compliance
cli.add_command(compliance.check_compliance)
cli.add_command(compliance.health_check)


if __name__ == "__main__":
    cli()

