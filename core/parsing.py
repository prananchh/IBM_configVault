"""File parsing utilities for course content."""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import markdown
    MARKDOWN_AVAILABLE = True
except ImportError:
    MARKDOWN_AVAILABLE = False


def parse_markdown_file(file_path: Path) -> Dict[str, Any]:
    """
    Parse a Markdown file and extract metadata and content.

    Expected format:
    ```markdown
    ---
    title: Lesson Title
    summary: Short description
    tags: python, programming
    ---

    # Main content here
    ```

    Args:
        file_path: Path to the Markdown file

    Returns:
        Dictionary with 'title', 'summary', 'tags', 'content', 'html'
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    content = file_path.read_text(encoding="utf-8")

    # Extract frontmatter if present
    frontmatter_match = re.match(
        r"^---\s*\n(.*?)\n---\s*\n(.*)$",
        content,
        re.DOTALL,
    )

    metadata: Dict[str, Any] = {}
    body = content

    if frontmatter_match:
        frontmatter_str = frontmatter_match.group(1)
        body = frontmatter_match.group(2)

        # Parse YAML-like frontmatter (simple key-value pairs)
        for line in frontmatter_str.strip().split("\n"):
            if ":" in line:
                key, value = line.split(":", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")

                if key == "tags":
                    metadata[key] = [
                        tag.strip() for tag in value.split(",")
                    ]
                else:
                    metadata[key] = value

    # Extract title from first heading if not in metadata
    if "title" not in metadata:
        heading_match = re.match(r"^#+\s+(.+)$", body.strip(), re.MULTILINE)
        if heading_match:
            metadata["title"] = heading_match.group(1).strip()

    # Extract summary from first paragraph if not in metadata
    if "summary" not in metadata:
        paragraph_match = re.match(
            r"^([^\n#]+(?:\n[^\n#]+)*)", body.strip()
        )
        if paragraph_match:
            summary = paragraph_match.group(1).strip()
            # Limit summary length
            metadata["summary"] = (
                summary[:200] + "..." if len(summary) > 200 else summary
            )

    # Convert Markdown to HTML
    if MARKDOWN_AVAILABLE:
        md = markdown.Markdown(
            extensions=[
                "codehilite",
                "fenced_code",
                "tables",
                "toc",
            ]
        )
        html_content = md.convert(body)
    else:
        # Fallback: use content as-is if markdown not available
        html_content = body

    return {
        "title": metadata.get("title", file_path.stem),
        "summary": metadata.get("summary", ""),
        "tags": metadata.get("tags", []),
        "content": body,
        "html": html_content,
        "file_path": str(file_path),
    }


def parse_json_file(file_path: Path) -> Dict[str, Any]:
    """
    Parse a JSON file containing course content.

    Expected format:
    {
        "title": "Lesson Title",
        "summary": "Short description",
        "tags": ["python", "programming"],
        "content": "..."
    }

    Args:
        file_path: Path to the JSON file

    Returns:
        Dictionary with parsed content
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Ensure required fields exist
    result: Dict[str, Any] = {
        "title": data.get("title", file_path.stem),
        "summary": data.get("summary", ""),
        "tags": data.get("tags", []),
        "content": data.get("content", ""),
        "file_path": str(file_path),
    }

    # Add HTML if provided, otherwise use content as-is
    result["html"] = data.get("html", result["content"])

    return result


def find_content_files(
    directory: Path, extensions: Optional[List[str]] = None
) -> List[Path]:
    """
    Find all content files in a directory recursively.

    Args:
        directory: Directory to search
        extensions: List of file extensions to include (default: ['.md', '.json'])

    Returns:
        List of file paths
    """
    if extensions is None:
        extensions = [".md", ".json"]

    files: List[Path] = []
    for ext in extensions:
        files.extend(directory.rglob(f"*{ext}"))

    return sorted(files)


def infer_course_structure(
    files: List[Path], base_dir: Path
) -> List[Dict[str, Any]]:
    """
    Infer course structure from file paths.

    Assumes structure like:
    - course_name/module_name/lesson.md

    Args:
        files: List of content file paths
        base_dir: Base directory for relative paths

    Returns:
        List of dictionaries with course, module, and file information
    """
    structure: List[Dict[str, Any]] = []

    for file_path in files:
        try:
            relative_path = file_path.relative_to(base_dir)
            parts = relative_path.parts

            # Assume structure: course/module/file.ext
            course_name = parts[0] if len(parts) > 1 else "default"
            module_name = parts[1] if len(parts) > 2 else "default"
            lesson_name = file_path.stem

            structure.append(
                {
                    "course": course_name,
                    "module": module_name,
                    "lesson": lesson_name,
                    "file_path": str(file_path),
                    "order": len(structure),
                }
            )
        except ValueError:
            # File not relative to base_dir, skip
            continue

    return structure

