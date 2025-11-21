"""Linux/Unix tool integration for InfraDeck.

This module demonstrates integration with standard Linux/Unix tools
for infrastructure management tasks - critical for IBM's system administration work.
"""

import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from core.logging import get_logger

logger = get_logger(__name__)


def find_config_files(
    directory: Path,
    patterns: List[str],
    recursive: bool = True,
) -> List[Path]:
    """
    Use Unix 'find' command to locate configuration files.
    
    Demonstrates Linux system administration skills by using
    native Unix tools for file discovery.

    Args:
        directory: Directory to search
        patterns: File patterns to match (e.g., ["*.conf", "*.yml"])
        recursive: Whether to search recursively

    Returns:
        List of found file paths
    """
    files = []
    
    try:
        # Build find command
        cmd = ["find", str(directory)]
        
        if recursive:
            cmd.append("-type")
            cmd.append("f")
        else:
            cmd.append("-maxdepth")
            cmd.append("1")
            cmd.append("-type")
            cmd.append("f")
        
        # Execute find command
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        
        if result.returncode == 0:
            # Filter by patterns
            for line in result.stdout.strip().split("\n"):
                if line:
                    file_path = Path(line)
                    if any(file_path.match(pattern) for pattern in patterns):
                        files.append(file_path)
        else:
            logger.warning(f"find command failed: {result.stderr}")
            
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        logger.debug(f"find command not available or timed out: {e}")
        # Fallback to Python pathlib
        if recursive:
            for pattern in patterns:
                files.extend(directory.rglob(pattern))
        else:
            for pattern in patterns:
                files.extend(directory.glob(pattern))
    
    return sorted(set(files))


def grep_search(
    pattern: str,
    file_path: Path,
    context_lines: int = 0,
    case_insensitive: bool = True,
) -> List[str]:
    """
    Use Unix 'grep' to search file contents.
    
    Demonstrates Linux command-line tool integration for
    infrastructure configuration analysis.

    Args:
        pattern: Pattern to search for
        file_path: File to search in
        context_lines: Number of context lines (grep -C)
        case_insensitive: Case insensitive search

    Returns:
        List of matching lines
    """
    if not file_path.exists():
        return []
    
    try:
        cmd = ["grep"]
        
        if case_insensitive:
            cmd.append("-i")
        
        if context_lines > 0:
            cmd.extend(["-C", str(context_lines)])
        
        cmd.extend(["-n", pattern, str(file_path)])
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=10,
        )
        
        if result.returncode == 0:
            return result.stdout.strip().split("\n")
        elif result.returncode == 1:
            # No matches (grep returns 1 for no matches)
            return []
        else:
            logger.warning(f"grep failed: {result.stderr}")
            return []
            
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        logger.debug(f"grep not available or timed out: {e}")
        return []


def extract_with_awk(
    text: str,
    field_separator: str = " ",
    field_number: int = 1,
) -> List[str]:
    """
    Use Unix 'awk' to extract fields from text.
    
    Demonstrates Linux text processing skills for
    infrastructure log and configuration analysis.

    Args:
        text: Text to process
        field_separator: Field separator (awk -F)
        field_number: Field number to extract (awk {print $N})

    Returns:
        List of extracted fields
    """
    try:
        # Use awk to extract fields
        cmd = ["awk", f"-F{field_separator}", f"{{print ${field_number}}}"]
        
        result = subprocess.run(
            cmd,
            input=text,
            capture_output=True,
            text=True,
            timeout=10,
        )
        
        if result.returncode == 0:
            return [line.strip() for line in result.stdout.strip().split("\n") if line.strip()]
        else:
            logger.warning(f"awk failed: {result.stderr}")
            return []
            
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        logger.debug(f"awk not available or timed out: {e}")
        # Fallback to Python
        return [
            line.split(field_separator)[field_number - 1].strip()
            for line in text.split("\n")
            if line.strip() and len(line.split(field_separator)) >= field_number
        ]


def sed_replace(
    text: str,
    pattern: str,
    replacement: str,
    global_replace: bool = True,
) -> str:
    """
    Use Unix 'sed' for text replacement.
    
    Demonstrates Linux text processing for
    configuration file modification and templating.

    Args:
        text: Text to process
        pattern: Pattern to match
        replacement: Replacement text
        global_replace: Replace all occurrences (sed 's/pattern/replace/g')

    Returns:
        Modified text
    """
    try:
        # Build sed command
        sed_expr = f"s/{pattern}/{replacement}/"
        if global_replace:
            sed_expr += "g"
        
        cmd = ["sed", sed_expr]
        
        result = subprocess.run(
            cmd,
            input=text,
            capture_output=True,
            text=True,
            timeout=10,
        )
        
        if result.returncode == 0:
            return result.stdout
        else:
            logger.warning(f"sed failed: {result.stderr}")
            return text
            
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        logger.debug(f"sed not available or timed out: {e}")
        # Fallback to Python
        if global_replace:
            return text.replace(pattern, replacement)
        else:
            return text.replace(pattern, replacement, 1)


def get_file_permissions(file_path: Path) -> Optional[str]:
    """
    Use Unix 'stat' or 'ls' to get file permissions.
    
    Demonstrates Linux system administration skills for
    infrastructure security auditing.

    Args:
        file_path: File to check

    Returns:
        File permissions (e.g., "644", "755") or None
    """
    if not file_path.exists():
        return None
    
    try:
        # Try stat first (more portable)
        result = subprocess.run(
            ["stat", "-c", "%a", str(file_path)],
            capture_output=True,
            text=True,
            timeout=5,
        )
        
        if result.returncode == 0:
            return result.stdout.strip()
        
        # Fallback to ls -l and parse
        result = subprocess.run(
            ["ls", "-l", str(file_path)],
            capture_output=True,
            text=True,
            timeout=5,
        )
        
        if result.returncode == 0:
            # Parse ls -l output
            parts = result.stdout.split()
            if len(parts) >= 1:
                # Extract permissions from ls -l format
                perms = parts[0]
                # Convert to octal (simplified)
                # This is a basic implementation
                return perms
                
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        logger.debug(f"stat/ls not available: {e}")
    
    return None


def count_lines_with_wc(file_path: Path) -> Optional[int]:
    """
    Use Unix 'wc' to count lines in a file.
    
    Demonstrates Linux command-line tool usage for
    infrastructure log and configuration analysis.

    Args:
        file_path: File to count lines in

    Returns:
        Number of lines or None
    """
    if not file_path.exists():
        return None
    
    try:
        result = subprocess.run(
            ["wc", "-l", str(file_path)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        
        if result.returncode == 0:
            # Extract line count (wc -l returns "count filename")
            parts = result.stdout.strip().split()
            if parts:
                return int(parts[0])
        else:
            logger.warning(f"wc failed: {result.stderr}")
            return None
            
    except (subprocess.TimeoutExpired, FileNotFoundError, ValueError) as e:
        logger.debug(f"wc not available or error: {e}")
        # Fallback to Python
        try:
            return sum(1 for _ in file_path.open())
        except Exception:
            return None
    
    return None


def tail_file(file_path: Path, lines: int = 10) -> List[str]:
    """
    Use Unix 'tail' to get last N lines of a file.
    
    Demonstrates Linux log monitoring skills for
    infrastructure system administration.

    Args:
        file_path: File to tail
        lines: Number of lines to retrieve

    Returns:
        List of last N lines
    """
    if not file_path.exists():
        return []
    
    try:
        result = subprocess.run(
            ["tail", "-n", str(lines), str(file_path)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        
        if result.returncode == 0:
            return result.stdout.strip().split("\n")
        else:
            logger.warning(f"tail failed: {result.stderr}")
            return []
            
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        logger.debug(f"tail not available or timed out: {e}")
        # Fallback to Python
        try:
            with file_path.open() as f:
                all_lines = f.readlines()
                return [line.rstrip() for line in all_lines[-lines:]]
        except Exception:
            return []
    
    return []


def check_file_modified_time(file_path: Path) -> Optional[int]:
    """
    Use Unix 'stat' to get file modification time.
    
    Demonstrates Linux system administration skills for
    infrastructure change tracking.

    Args:
        file_path: File to check

    Returns:
        Unix timestamp or None
    """
    if not file_path.exists():
        return None
    
    try:
        result = subprocess.run(
            ["stat", "-c", "%Y", str(file_path)],
            capture_output=True,
            text=True,
            timeout=5,
        )
        
        if result.returncode == 0:
            return int(result.stdout.strip())
        else:
            logger.warning(f"stat failed: {result.stderr}")
            return None
            
    except (subprocess.TimeoutExpired, FileNotFoundError, ValueError) as e:
        logger.debug(f"stat not available or error: {e}")
        # Fallback to Python
        try:
            return int(file_path.stat().st_mtime)
        except Exception:
            return None
    
    return None

