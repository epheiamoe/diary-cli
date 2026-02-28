"""
Search functionality for Diary CLI.
"""

import fnmatch
import re
from pathlib import Path
from typing import Iterator, List, Optional, Tuple

from diary.config import get_config


class SearchError(Exception):
    """Search-related error."""
    pass


def python_grep(repo_path: Path, pattern: str,
                subpath: Optional[str] = None,
                ignore_case: bool = False,
                recursive: bool = True) -> Iterator[Tuple[Path, int, str]]:
    """
    Python implementation of grep.
    
    Args:
        repo_path: Repository root path
        pattern: Search pattern
        subpath: Optional subdirectory to search
        ignore_case: Case insensitive search
        recursive: Search recursively
    
    Yields:
        Tuples of (file_path, line_number, line_content)
    """
    flags = re.IGNORECASE if ignore_case else 0
    
    try:
        regex = re.compile(pattern, flags)
    except re.error as e:
        raise SearchError(f"Invalid regex pattern: {e}")
    
    if subpath:
        search_path = repo_path / subpath
    else:
        search_path = repo_path
    
    if not search_path.exists():
        return
    
    # Get files to search
    if recursive:
        files = search_path.rglob("*.md")
    else:
        files = search_path.glob("*.md")
    
    for file_path in files:
        # Skip private directory
        if ".private" in str(file_path):
            continue
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    if regex.search(line):
                        yield (file_path, line_num, line.rstrip())
        except (IOError, UnicodeDecodeError):
            continue


def system_grep(repo_path: Path, pattern: str,
                subpath: Optional[str] = None,
                ignore_case: bool = False,
                recursive: bool = True) -> Iterator[Tuple[Path, int, str]]:
    """
    System grep command wrapper.
    
    Args:
        repo_path: Repository root path
        pattern: Search pattern
        subpath: Optional subdirectory to search
        ignore_case: Case insensitive search
        recursive: Search recursively
    
    Yields:
        Tuples of (file_path, line_number, line_content)
    """
    import subprocess
    import os
    
    if subpath:
        search_path = repo_path / subpath
    else:
        search_path = repo_path
    
    if not search_path.exists():
        return
    
    # Build grep command
    if os.name == "nt":  # Windows
        # Use findstr on Windows
        cmd = ["findstr", "/N"]
        if ignore_case:
            cmd.append("/I")
        if recursive:
            cmd.append("/S")
        cmd.extend(["/C:" + pattern, str(search_path / "*.md")])
    else:
        # Use grep on Unix
        cmd = ["grep", "-n"]
        if ignore_case:
            cmd.append("-i")
        if recursive:
            cmd.append("-r")
        cmd.extend([pattern, str(search_path)])
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False
        )
        
        if result.returncode not in [0, 1]:  # 0 = found, 1 = not found
            # Fall back to Python implementation
            yield from python_grep(repo_path, pattern, subpath, ignore_case, recursive)
            return
        
        # Parse output
        for line in result.stdout.split("\n"):
            if not line:
                continue
            
            # Parse format: file:line:content or line:content (findstr)
            if os.name == "nt":
                # findstr format
                parts = line.split(":", 2)
                if len(parts) >= 3:
                    file_path = Path(parts[0])
                    line_num = int(parts[1])
                    content = parts[2]
                    yield (file_path, line_num, content)
            else:
                # grep format
                parts = line.split(":", 2)
                if len(parts) >= 3:
                    file_path = Path(parts[0])
                    line_num = int(parts[1])
                    content = parts[2]
                    yield (file_path, line_num, content)
    
    except FileNotFoundError:
        # Fall back to Python implementation
        yield from python_grep(repo_path, pattern, subpath, ignore_case, recursive)


def grep(repo_path: Path, pattern: str,
         subpath: Optional[str] = None,
         ignore_case: bool = False,
         recursive: bool = True) -> Iterator[Tuple[Path, int, str]]:
    """
    Search for pattern in diary files.
    
    Args:
        repo_path: Repository root path
        pattern: Search pattern
        subpath: Optional subdirectory to search
        ignore_case: Case insensitive search
        recursive: Search recursively
    
    Yields:
        Tuples of (file_path, line_number, line_content)
    """
    grep_command = get_config().get("grep_command", "auto")
    
    if grep_command == "python":
        yield from python_grep(repo_path, pattern, subpath, ignore_case, recursive)
    elif grep_command == "system":
        yield from system_grep(repo_path, pattern, subpath, ignore_case, recursive)
    else:  # auto
        # Try system grep first, fall back to Python
        try:
            yield from system_grep(repo_path, pattern, subpath, ignore_case, recursive)
        except Exception:
            yield from python_grep(repo_path, pattern, subpath, ignore_case, recursive)


def find_files(repo_path: Path, 
               pattern: Optional[str] = None,
               subpath: Optional[str] = None,
               created_after: Optional[str] = None,
               created_before: Optional[str] = None,
               modified_after: Optional[str] = None,
               modified_before: Optional[str] = None) -> Iterator[Path]:
    """
    Find diary files matching criteria.
    
    Args:
        repo_path: Repository root path
        pattern: Filename pattern (glob)
        subpath: Optional subdirectory to search
        created_after: Created after date (YYYY-MM-DD)
        created_before: Created before date (YYYY-MM-DD)
        modified_after: Modified after date (YYYY-MM-DD)
        modified_before: Modified before date (YYYY-MM-DD)
    
    Yields:
        File paths
    """
    from datetime import datetime
    
    if subpath:
        search_path = repo_path / subpath
    else:
        search_path = repo_path
    
    if not search_path.exists():
        return
    
    # Parse dates
    def parse_date(date_str: Optional[str]) -> Optional[datetime]:
        if not date_str:
            return None
        
        # Handle special keywords
        if date_str.lower() == "today":
            return datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        elif date_str.lower() == "yesterday":
            from datetime import timedelta
            return (datetime.now() - timedelta(days=1)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
        
        try:
            return datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            return None
    
    created_after_dt = parse_date(created_after)
    created_before_dt = parse_date(created_before)
    modified_after_dt = parse_date(modified_after)
    modified_before_dt = parse_date(modified_before)
    
    # Search files
    for file_path in search_path.rglob("*.md"):
        # Skip private directory
        if ".private" in str(file_path):
            continue
        
        # Check filename pattern
        if pattern and not fnmatch.fnmatch(file_path.name, pattern):
            continue
        
        # Get file stats
        stat = file_path.stat()
        created = datetime.fromtimestamp(stat.st_ctime)
        modified = datetime.fromtimestamp(stat.st_mtime)
        
        # Check date filters
        if created_after_dt and created < created_after_dt:
            continue
        if created_before_dt and created > created_before_dt:
            continue
        if modified_after_dt and modified < modified_after_dt:
            continue
        if modified_before_dt and modified > modified_before_dt:
            continue
        
        yield file_path


def search_by_tag(repo_path: Path, tag: str,
                  subpath: Optional[str] = None) -> Iterator[Path]:
    """
    Search for files by tag.
    
    Args:
        repo_path: Repository root path
        tag: Tag to search for
        subpath: Optional subdirectory to search
    
    Yields:
        File paths
    """
    from diary.tags import get_tags
    
    if subpath:
        search_path = repo_path / subpath
    else:
        search_path = repo_path
    
    if not search_path.exists():
        return
    
    for file_path in search_path.rglob("*.md"):
        # Skip private directory
        if ".private" in str(file_path):
            continue
        
        try:
            tags = get_tags(file_path)
            if tag in tags:
                yield file_path
        except Exception:
            continue
