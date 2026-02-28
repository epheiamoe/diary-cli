"""
Attachment management for Diary CLI.
"""

import shutil
import uuid
from pathlib import Path
from typing import Optional, Tuple

from diary.config import get_config


class AttachmentError(Exception):
    """Attachment-related error."""
    pass


def get_attachments_dir(repo_path: Path) -> Path:
    """Get attachments directory for a repository."""
    return repo_path / ".attachments"


def generate_unique_filename(original_path: Path) -> str:
    """
    Generate a unique filename for attachment.
    
    Format: originalname_uuid.ext
    """
    stem = original_path.stem
    suffix = original_path.suffix
    unique_id = uuid.uuid4().hex[:8]
    return f"{stem}_{unique_id}{suffix}"


def is_image_file(file_path: Path) -> bool:
    """Check if file is an image."""
    image_extensions = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp"}
    return file_path.suffix.lower() in image_extensions


def is_video_file(file_path: Path) -> bool:
    """Check if file is a video."""
    video_extensions = {".mp4", ".avi", ".mov", ".wmv", ".flv", ".mkv", ".webm"}
    return file_path.suffix.lower() in video_extensions


def attach_file(source_path: Path, repo_path: Path, 
                diary_path: Path,
                description: Optional[str] = None) -> Tuple[Path, str]:
    """
    Attach a file to a diary.
    
    Args:
        source_path: Path to source file
        repo_path: Repository root path
        diary_path: Path to diary file
        description: Optional description for the attachment
    
    Returns:
        Tuple of (destination_path, markdown_link)
    """
    if not source_path.exists():
        raise AttachmentError(f"Source file not found: {source_path}")
    
    if not diary_path.exists():
        raise AttachmentError(f"Diary file not found: {diary_path}")
    
    # Get attachments directory
    attachments_dir = get_attachments_dir(repo_path)
    attachments_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filename
    dest_filename = generate_unique_filename(source_path)
    dest_path = attachments_dir / dest_filename
    
    # Copy file
    shutil.copy2(source_path, dest_path)
    
    # Generate markdown link
    # Get relative path from diary to attachments
    try:
        rel_path = dest_path.relative_to(repo_path)
    except ValueError:
        rel_path = dest_path
    
    rel_path_str = str(rel_path).replace("\\", "/")
    desc = description or source_path.stem
    
    if is_image_file(source_path):
        markdown = f"![{desc}]({rel_path_str})"
    elif is_video_file(source_path):
        markdown = f"<video src=\"{rel_path_str}\" controls></video>"
    else:
        markdown = f"[{desc}]({rel_path_str})"
    
    return dest_path, markdown


def insert_attachment_into_diary(diary_path: Path, markdown: str,
                                  position: str = "end") -> None:
    """
    Insert attachment markdown into diary.
    
    Args:
        diary_path: Path to diary file
        markdown: Markdown link to insert
        position: Where to insert ("start", "end", or "cursor")
    """
    if not diary_path.exists():
        raise AttachmentError(f"Diary file not found: {diary_path}")
    
    with open(diary_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    if position == "start":
        # Insert after frontmatter if exists
        from diary.tags import parse_frontmatter
        frontmatter, remaining = parse_frontmatter(content)
        if frontmatter:
            # Find end of frontmatter
            import re
            match = re.match(r'^---\s*\n.*?\n---\s*\n', content, re.DOTALL)
            if match:
                insert_pos = match.end()
                new_content = content[:insert_pos] + "\n" + markdown + "\n\n" + content[insert_pos:]
            else:
                new_content = markdown + "\n\n" + content
        else:
            new_content = markdown + "\n\n" + content
    else:
        # Append to end
        if content and not content.endswith("\n"):
            content += "\n\n"
        elif content and not content.endswith("\n\n"):
            content += "\n"
        new_content = content + markdown + "\n"
    
    with open(diary_path, "w", encoding="utf-8") as f:
        f.write(new_content)


def list_attachments(repo_path: Path) -> list:
    """List all attachments in a repository."""
    attachments_dir = get_attachments_dir(repo_path)
    
    if not attachments_dir.exists():
        return []
    
    attachments = []
    for file_path in attachments_dir.iterdir():
        if file_path.is_file():
            attachments.append({
                "name": file_path.name,
                "path": file_path,
                "size": file_path.stat().st_size,
            })
    
    return attachments


def delete_attachment(repo_path: Path, filename: str) -> bool:
    """Delete an attachment."""
    attachments_dir = get_attachments_dir(repo_path)
    file_path = attachments_dir / filename
    
    if file_path.exists():
        file_path.unlink()
        return True
    return False


def cleanup_orphaned_attachments(repo_path: Path) -> list:
    """
    Remove attachments that are not referenced in any diary.
    
    Returns:
        List of deleted file names
    """
    attachments_dir = get_attachments_dir(repo_path)
    
    if not attachments_dir.exists():
        return []
    
    # Get all attachment files
    attachment_files = set(f.name for f in attachments_dir.iterdir() if f.is_file())
    
    # Find all references in diaries
    referenced = set()
    
    for md_file in repo_path.rglob("*.md"):
        if ".private" in str(md_file):
            continue
        
        try:
            with open(md_file, "r", encoding="utf-8") as f:
                content = f.read()
            
            for att_name in attachment_files:
                if att_name in content:
                    referenced.add(att_name)
        except Exception:
            pass
    
    # Delete unreferenced attachments
    orphaned = attachment_files - referenced
    deleted = []
    
    for att_name in orphaned:
        att_path = attachments_dir / att_name
        if att_path.exists():
            att_path.unlink()
            deleted.append(att_name)
    
    return deleted
