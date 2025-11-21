"""Tests for file parsing utilities."""

import pytest
from pathlib import Path

from core.parsing import (
    parse_markdown_file,
    parse_json_file,
    find_content_files,
    infer_course_structure,
)


def test_parse_markdown_file_with_frontmatter(temp_dir):
    """Test parsing Markdown file with frontmatter."""
    md_file = temp_dir / "test.md"
    md_file.write_text(
        """---
title: Test Lesson
summary: A test lesson
tags: python, testing
---

# Test Content

This is the lesson content.
"""
    )

    parsed = parse_markdown_file(md_file)

    assert parsed["title"] == "Test Lesson"
    assert parsed["summary"] == "A test lesson"
    assert "python" in parsed["tags"]
    assert "test" in parsed["content"].lower()


def test_parse_markdown_file_without_frontmatter(temp_dir):
    """Test parsing Markdown file without frontmatter."""
    md_file = temp_dir / "test.md"
    md_file.write_text(
        """# Test Lesson

This is the lesson content.
"""
    )

    parsed = parse_markdown_file(md_file)

    assert "test" in parsed["title"].lower()
    assert parsed["file_path"] == str(md_file)


def test_parse_json_file(temp_dir):
    """Test parsing JSON file."""
    json_file = temp_dir / "test.json"
    json_file.write_text(
        """{
    "title": "Test Lesson",
    "summary": "A test lesson",
    "tags": ["python", "testing"],
    "content": "# Test Content\\n\\nThis is the lesson content."
}
"""
    )

    parsed = parse_json_file(json_file)

    assert parsed["title"] == "Test Lesson"
    assert parsed["summary"] == "A test lesson"
    assert "python" in parsed["tags"]
    assert "test" in parsed["content"].lower()


def test_find_content_files(temp_dir):
    """Test finding content files."""
    # Create test files
    (temp_dir / "lesson1.md").write_text("# Lesson 1")
    (temp_dir / "lesson2.md").write_text("# Lesson 2")
    (temp_dir / "lesson3.json").write_text('{"title": "Lesson 3"}')
    (temp_dir / "other.txt").write_text("Not a content file")

    files = find_content_files(temp_dir, [".md", ".json"])

    assert len(files) == 3
    assert all(f.suffix in [".md", ".json"] for f in files)


def test_infer_course_structure(temp_dir):
    """Test inferring course structure from file paths."""
    # Create nested directory structure
    course_dir = temp_dir / "python-basics" / "module1"
    course_dir.mkdir(parents=True)
    (course_dir / "lesson1.md").write_text("# Lesson 1")
    (course_dir / "lesson2.md").write_text("# Lesson 2")

    files = list(course_dir.glob("*.md"))
    structure = infer_course_structure(files, temp_dir)

    assert len(structure) == 2
    assert structure[0]["course"] == "python-basics"
    assert structure[0]["module"] == "module1"

