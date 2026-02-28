"""
Tag management for Diary CLI using YAML frontmatter.
"""

import re
from pathlib import Path
from typing import List, Optional, Set

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


class TagError(Exception):
    """Tag-related error."""
    pass


def parse_frontmatter(content: str) -> tuple:
    """
    Parse YAML frontmatter from content.
    
    Returns:
        Tuple of (frontmatter_dict, content_without_frontmatter)
    """
    if not YAML_AVAILABLE:
        raise TagError("PyYAML is required for tag management")
    
    # Check for frontmatter
    pattern = r'^---\s*\n(.*?)\n---\s*\n'
    match = re.match(pattern, content, re.DOTALL)
    
    if match:
        try:
            frontmatter = yaml.safe_load(match.group(1)) or {}
            remaining_content = content[match.end():]
            return frontmatter, remaining_content
        except yaml.YAMLError:
            pass
    
    return {}, content


def build_frontmatter(frontmatter: dict) -> str:
    """Build YAML frontmatter string."""
    if not YAML_AVAILABLE:
        raise TagError("PyYAML is required for tag management")
    
    if not frontmatter:
        return ""
    
    yaml_content = yaml.dump(frontmatter, allow_unicode=True, 
                             default_flow_style=False, sort_keys=False)
    return f"---\n{yaml_content}---\n\n"


def get_tags(file_path: Path) -> List[str]:
    """Get tags from a diary file."""
    if not file_path.exists():
        return []
    
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    frontmatter, _ = parse_frontmatter(content)
    tags = frontmatter.get("tags", [])
    
    if isinstance(tags, str):
        return [tags]
    return list(tags) if tags else []


def add_tag(file_path: Path, tag: str) -> bool:
    """
    Add a tag to a diary file.
    
    Returns:
        True if tag was added, False if already exists
    """
    if not file_path.exists():
        raise TagError(f"File not found: {file_path}")
    
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    frontmatter, remaining_content = parse_frontmatter(content)
    
    # Get current tags
    tags = frontmatter.get("tags", [])
    if isinstance(tags, str):
        tags = [tags]
    else:
        tags = list(tags) if tags else []
    
    # Check if tag already exists
    if tag in tags:
        return False
    
    # Add tag
    tags.append(tag)
    frontmatter["tags"] = tags
    
    # Rebuild content
    new_content = build_frontmatter(frontmatter) + remaining_content
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(new_content)
    
    return True


def remove_tag(file_path: Path, tag: str) -> bool:
    """
    Remove a tag from a diary file.
    
    Returns:
        True if tag was removed, False if not found
    """
    if not file_path.exists():
        raise TagError(f"File not found: {file_path}")
    
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    frontmatter, remaining_content = parse_frontmatter(content)
    
    # Get current tags
    tags = frontmatter.get("tags", [])
    if isinstance(tags, str):
        tags = [tags]
    else:
        tags = list(tags) if tags else []
    
    # Check if tag exists
    if tag not in tags:
        return False
    
    # Remove tag
    tags.remove(tag)
    
    if tags:
        frontmatter["tags"] = tags
    else:
        del frontmatter["tags"]
    
    # Rebuild content
    new_content = build_frontmatter(frontmatter) + remaining_content
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(new_content)
    
    return True


def list_tags(repo_path: Path, subpath: Optional[str] = None) -> Set[str]:
    """
    List all tags in a repository or subdirectory.
    
    Args:
        repo_path: Repository root path
        subpath: Optional subdirectory to search
    
    Returns:
        Set of all tags
    """
    all_tags = set()
    
    if subpath:
        search_path = repo_path / subpath
    else:
        search_path = repo_path
    
    if not search_path.exists():
        return all_tags
    
    # Find all markdown files
    for md_file in search_path.rglob("*.md"):
        # Skip private directory
        if ".private" in str(md_file):
            continue
        
        try:
            tags = get_tags(md_file)
            all_tags.update(tags)
        except Exception:
            pass
    
    return all_tags


def find_files_by_tag(repo_path: Path, tag: str,
                      subpath: Optional[str] = None) -> List[Path]:
    """
    Find all files with a specific tag.
    
    Args:
        repo_path: Repository root path
        tag: Tag to search for
        subpath: Optional subdirectory to search
    
    Returns:
        List of file paths
    """
    matching_files = []
    
    if subpath:
        search_path = repo_path / subpath
    else:
        search_path = repo_path
    
    if not search_path.exists():
        return matching_files
    
    # Find all markdown files
    for md_file in search_path.rglob("*.md"):
        # Skip private directory
        if ".private" in str(md_file):
            continue
        
        try:
            tags = get_tags(md_file)
            if tag in tags:
                matching_files.append(md_file)
        except Exception:
            pass
    
    return matching_files


def set_tags(file_path: Path, tags: List[str]) -> None:
    """Set (replace) all tags for a file."""
    if not file_path.exists():
        raise TagError(f"File not found: {file_path}")
    
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    frontmatter, remaining_content = parse_frontmatter(content)
    
    if tags:
        frontmatter["tags"] = tags
    elif "tags" in frontmatter:
        del frontmatter["tags"]
    
    # Rebuild content
    new_content = build_frontmatter(frontmatter) + remaining_content
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(new_content)
