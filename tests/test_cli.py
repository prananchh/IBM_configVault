"""Tests for CLI commands."""

import pytest
from pathlib import Path
from click.testing import CliRunner

from cli.main import cli


def test_cli_version():
    """Test CLI version command."""
    runner = CliRunner()
    result = runner.invoke(cli, ["--version"])

    assert result.exit_code == 0
    assert "version" in result.output.lower()


def test_cli_help():
    """Test CLI help command."""
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])

    assert result.exit_code == 0
    assert "coursedeck" in result.output.lower()
    assert "scan" in result.output.lower()
    assert "list" in result.output.lower()
    assert "search" in result.output.lower()


def test_cli_scan_nonexistent_directory():
    """Test scanning a non-existent directory."""
    runner = CliRunner()
    result = runner.invoke(cli, ["scan", "/nonexistent/path"])

    assert result.exit_code != 0


def test_cli_list_with_no_data(temp_dir):
    """Test listing courses with no data."""
    runner = CliRunner()
    result = runner.invoke(cli, ["list"])

    # Should not crash, but may show no courses message
    assert result.exit_code == 0 or "no courses" in result.output.lower()


def test_cli_search_with_no_data():
    """Test searching with no data."""
    runner = CliRunner()
    result = runner.invoke(cli, ["search", "test"])

    # Should not crash
    assert result.exit_code == 0 or "no lessons" in result.output.lower()

