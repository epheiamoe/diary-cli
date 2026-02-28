#!/usr/bin/env python3
"""
Diary CLI - Main command-line interface.
"""

import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import click

from diary import __version__
from diary.attachments import attach_file, insert_attachment_into_diary, list_attachments
from diary.config import get_config, init_config
from diary.crypto import generate_key_file, prompt_password, secure_delete
from diary.doctor import print_check_results, run_all_checks
from diary.editor import edit_content, edit_encrypted_file, open_editor
from diary.git import (add_remote, auto_commit, commit, get_log, get_status,
                       init_repo, list_remotes, pull, push, remove_remote,
                       set_remote_url)
from diary.repo import (DEFAULT_REPO_NAME, RepoManager, get_repo_manager,
                        init_repo_manager)
from diary.search import find_files, grep
from diary.tags import add_tag, find_files_by_tag, get_tags, list_tags, remove_tag


# Initialize
init_config()
init_repo_manager()
repo_manager = get_repo_manager()


class RepoContext:
    """Context object for CLI commands."""
    
    def __init__(self):
        self.repo_name: Optional[str] = None


pass_repo = click.make_pass_decorator(RepoContext)


def get_repo(ctx: RepoContext):
    """Get repository from context or default."""
    return repo_manager.get_repo(ctx.repo_name)


def resolve_path(ctx: RepoContext, path_spec: str) -> tuple:
    """
    Resolve path specification.
    
    Returns:
        Tuple of (repo, absolute_path, is_private)
    """
    repo, rel_path, is_private = repo_manager.parse_path(path_spec)
    if repo is None:
        raise click.UsageError("No repository selected. Use --repo or switch to a repo.")
    
    abs_path = repo.get_diary_path(rel_path, is_private)
    return repo, abs_path, is_private


@click.group()
@click.version_option(version=__version__, prog_name="diary")
@click.option("--repo", "repo_name", help="Repository to use")
@click.pass_context
def cli(ctx, repo_name):
    """Diary CLI - A powerful diary management tool."""
    ctx.ensure_object(RepoContext)
    ctx.obj.repo_name = repo_name


# Repository Management Commands

@cli.command()
@click.argument("path", required=False, type=click.Path())
@click.option("--repo", "repo_name", help="Repository name")
@click.pass_context
def init(ctx, path, repo_name):
    """Initialize a new diary repository."""
    if path is None:
        path = Path.home() / "diary"
    else:
        path = Path(path).expanduser().resolve()
    
    if repo_name is None:
        repo_name = DEFAULT_REPO_NAME
    
    try:
        repo = repo_manager.add_repo(repo_name, path)
        repo.init()
        click.echo(f"Initialized diary repository '{repo_name}' at {path}")
    except ValueError as e:
        raise click.UsageError(str(e))


@cli.command()
@click.argument("repo_name")
def switch(repo_name):
    """Switch to a different repository."""
    try:
        repo_manager.switch_repo(repo_name)
        click.echo(f"Switched to repository '{repo_name}'")
    except ValueError as e:
        raise click.UsageError(str(e))


@cli.command()
@click.argument("path_spec")
def cd(path_spec):
    """Change working directory."""
    try:
        repo_manager.set_work_dir(path_spec)
        repo_name = repo_manager.get_current_repo_name()
        work_dir = repo_manager.get_work_dir()
        click.echo(f"Working directory: {repo_name}:{work_dir}")
    except ValueError as e:
        raise click.UsageError(str(e))


@cli.command(name="pwd")
def show_pwd():
    """Show current working directory."""
    repo_name = repo_manager.get_current_repo_name()
    work_dir = repo_manager.get_work_dir()
    click.echo(f"Working directory: {repo_name}:{work_dir}")


@cli.command()
def repos():
    """List all repositories."""
    repos = repo_manager.list_repos()
    
    if not repos:
        click.echo("No repositories found.")
        return
    
    click.echo("Repositories:")
    for name, path, is_current in repos:
        marker = "*" if is_current else " "
        click.echo(f"  {marker} {name}: {path}")


# Diary Operations Commands

@cli.command(name="list")
@click.argument("path", required=False)
@click.option("--tag", multiple=True, help="Filter by tag")
@click.option("--created-after", help="Created after date (YYYY-MM-DD)")
@click.option("--created-before", help="Created before date (YYYY-MM-DD)")
@click.option("--modified-after", help="Modified after date (YYYY-MM-DD)")
@click.option("--modified-before", help="Modified before date (YYYY-MM-DD)")
@click.pass_context
def list_cmd(ctx, path, tag, created_after, created_before, 
             modified_after, modified_before):
    """List diary entries."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    # Find files
    files = find_files(
        repo.path,
        subpath=path,
        created_after=created_after,
        created_before=created_before,
        modified_after=modified_after,
        modified_before=modified_before
    )
    
    results = list(files)  # Convert generator to list
    
    # Filter by tags if specified
    if tag:
        filtered = []
        for file_path in results:
            file_tags = get_tags(file_path)
            if any(t in file_tags for t in tag):
                filtered.append(file_path)
        results = filtered
    
    if not results:
        click.echo("No diary entries found.")
        return
    
    click.echo(f"Found {len(results)} diary entries:")
    for file_path in sorted(results):
        try:
            rel_path = file_path.relative_to(repo.path)
            tags = get_tags(file_path)
            tag_str = f" [{', '.join(tags)}]" if tags else ""
            click.echo(f"  {rel_path}{tag_str}")
        except Exception:
            click.echo(f"  {file_path}")


@cli.command()
@click.option("-m", "--message", required=True, help="Diary content")
@click.option("--path", "file_path", help="File path (default: auto-generated)")
@click.pass_context
def add(ctx, message, file_path):
    """Quickly add a diary entry."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    if file_path is None:
        # Auto-generate path
        today = datetime.now().strftime("%Y/%m/%d.md")
        file_path = today
    
    abs_path = repo.get_diary_path(file_path)
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Create content with timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    content = f"# {timestamp}\n\n{message}\n"
    
    # Write file
    with open(abs_path, "w", encoding="utf-8") as f:
        f.write(content)
    
    click.echo(f"Created {file_path}")
    
    # Auto-commit
    if get_config().get("git_auto_commit", True):
        auto_commit(repo.path, [abs_path], "created", is_private=False)


def get_daily_diary_path(repo, date_str: Optional[str] = None) -> Path:
    """Get the absolute path for a daily diary file.
    
    Args:
        repo: Repository object
        date_str: Date string in YYYY-MM-DD format, defaults to today
    
    Returns:
        Absolute path to the daily diary file
    """
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")
    file_path = f".daily/{date_str}.md"
    return repo.get_diary_path(file_path)


# Today command group
@cli.group(invoke_without_command=True)
@click.option("-m", "--message", help="Diary content (non-interactive mode)")
@click.pass_context
def today(ctx, message):
    """Daily diary commands. Run without subcommand to quickly add entry.
    
    Examples:
        diary today              # Interactive mode
        diary today -m "content" # Non-interactive mode
        diary today cat          # View today's diary
        diary today edit         # Edit today's diary
    """
    if ctx.invoked_subcommand is None:
        # Default behavior: add entry
        _today_add(ctx.obj, message)


def _today_add(repo_ctx, message):
    """Add a diary entry to today's daily diary."""
    repo = get_repo(repo_ctx)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    abs_path = get_daily_diary_path(repo)
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Get content
    if message:
        # Non-interactive mode
        content_lines = [message]
    else:
        # Interactive mode
        click.echo("Enter your diary content (type /done to finish):")
        click.echo("-" * 40)
        content_lines = []
        while True:
            try:
                line = input()
                if line.strip() == "/done":
                    break
                content_lines.append(line)
            except EOFError:
                break
            except KeyboardInterrupt:
                click.echo("\nAborted.")
                return
        
        if not content_lines:
            click.echo("No content entered.")
            return
    
    # Prepare entry content with timestamp
    timestamp = datetime.now().strftime("%H:%M:%S")
    entry_content = f"[{timestamp}]\n"
    entry_content += "\n".join(content_lines)
    entry_content += "\n"
    
    # Write to file (append mode)
    file_exists = abs_path.exists()
    with open(abs_path, "a", encoding="utf-8") as f:
        if file_exists:
            # Add separator if file already has content
            f.write("\n---\n\n")
        f.write(entry_content)
    
    date_str = datetime.now().strftime("%Y-%m-%d")
    click.echo(f"Saved to .daily/{date_str}.md")
    
    # Auto-commit
    if get_config().get("git_auto_commit", True):
        auto_commit(repo.path, [abs_path], "updated" if file_exists else "created", is_private=False)


@today.command(name="add")
@click.option("-m", "--message", help="Diary content (non-interactive mode)")
@click.pass_context
def today_add(ctx, message):
    """Add a diary entry to today's daily diary."""
    _today_add(ctx.obj, message)


@today.command(name="cat")
@click.argument("dates", required=False, nargs=-1)
@click.option("-n", "--lines", type=int, help="Show last N entries")
@click.option("--head", type=int, help="Show first N entries")
@click.option("--tail", type=int, help="Show last N entries")
@click.option("--start-time", help="Start time (HH:MM)")
@click.option("--end-time", help="End time (HH:MM)")
@click.pass_context
def today_cat(ctx, dates, lines, head, tail, start_time, end_time):
    """View daily diary entries.
    
    Examples:
        diary today cat              # View today's diary
        diary today cat 2026-02-27   # View specific date
        diary today cat 2026-02-27 2026-02-28  # View multiple dates
        diary today cat -n 3         # Show last 3 entries
        diary today cat --head 5     # Show first 5 entries
        diary today cat --tail 3     # Show last 3 entries
        diary today cat --start-time 09:00 --end-time 12:00  # Time range
    """
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    # Determine dates to show
    if dates:
        date_list = list(dates)
    else:
        date_list = [datetime.now().strftime("%Y-%m-%d")]
    
    # Read and process content from all specified dates
    all_entries = []
    for date_str in date_list:
        abs_path = get_daily_diary_path(repo, date_str)
        if abs_path.exists():
            with open(abs_path, "r", encoding="utf-8") as f:
                content = f.read()
            if content.strip():
                all_entries.append((date_str, content))
    
    if not all_entries:
        click.echo("No diary entries found.")
        return
    
    # Process entries
    output_parts = []
    for date_str, content in all_entries:
        entries = _parse_daily_entries(content)
        
        # Filter by time range if specified
        if start_time or end_time:
            entries = _filter_entries_by_time(entries, start_time, end_time)
        
        # Apply head/tail/lines filtering
        if head is not None:
            entries = entries[:head]
        elif tail is not None:
            entries = entries[-tail:]
        elif lines is not None:
            entries = entries[-lines:]
        
        if entries:
            output_parts.append(_format_daily_output(date_str, entries))
    
    if output_parts:
        click.echo("\n\n".join(output_parts))
    else:
        click.echo("No diary entries found matching criteria.")


def _parse_daily_entries(content: str) -> list:
    """Parse daily diary content into entries.
    
    Returns list of (timestamp, content) tuples.
    """
    entries = []
    parts = content.split("\n---\n")
    
    for part in parts:
        part = part.strip()
        if not part:
            continue
        
        lines = part.split("\n")
        if not lines:
            continue
        
        # Extract timestamp from first line if it exists
        first_line = lines[0]
        if first_line.startswith("[") and "]" in first_line:
            timestamp = first_line[1:first_line.index("]")]
            entry_content = "\n".join(lines[1:]).strip()
        else:
            timestamp = None
            entry_content = part
        
        entries.append((timestamp, entry_content))
    
    return entries


def _filter_entries_by_time(entries: list, start_time: Optional[str], end_time: Optional[str]) -> list:
    """Filter entries by time range."""
    filtered = []
    
    for timestamp, content in entries:
        if timestamp is None:
            continue
        
        try:
            # Parse entry time to seconds since midnight for comparison
            entry_parts = timestamp.split(":")
            entry_seconds = int(entry_parts[0]) * 3600 + int(entry_parts[1]) * 60 + int(entry_parts[2])
            
            if start_time:
                start_parts = start_time.split(":")
                if len(start_parts) == 2:
                    # HH:MM format, assume 00 seconds
                    start_seconds = int(start_parts[0]) * 3600 + int(start_parts[1]) * 60
                else:
                    start_seconds = int(start_parts[0]) * 3600 + int(start_parts[1]) * 60 + int(start_parts[2])
                if entry_seconds < start_seconds:
                    continue
            
            if end_time:
                end_parts = end_time.split(":")
                if len(end_parts) == 2:
                    # HH:MM format, assume 59 seconds for inclusive end
                    end_seconds = int(end_parts[0]) * 3600 + int(end_parts[1]) * 60 + 59
                else:
                    end_seconds = int(end_parts[0]) * 3600 + int(end_parts[1]) * 60 + int(end_parts[2])
                if entry_seconds > end_seconds:
                    continue
            
            filtered.append((timestamp, content))
        except (ValueError, IndexError):
            # Invalid timestamp format, skip
            continue
    
    return filtered


def _format_daily_output(date_str: str, entries: list) -> str:
    """Format daily entries for output."""
    lines = [f"=== {date_str} ==="]
    
    for i, (timestamp, content) in enumerate(entries):
        if i > 0:
            lines.append("")
        if timestamp:
            lines.append(f"[{timestamp}]")
        if content:
            lines.append(content)
    
    return "\n".join(lines)


@today.command(name="edit")
@click.option("-d", "--date", help="Date to edit (YYYY-MM-DD, default: today)")
@click.option("-e", "--editor", help="Editor to use (overrides config)")
@click.pass_context
def today_edit(ctx, date, editor):
    """Edit today's daily diary with your preferred editor.
    
    Examples:
        diary today edit              # Edit today's diary
        diary today edit -d 2026-02-27  # Edit specific date
        diary today edit -e vim       # Use vim editor
        diary today edit -e "code -w" # Use VS Code
    """
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    # Get file path
    abs_path = get_daily_diary_path(repo, date)
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Determine editor
    editor_cmd = editor or get_config().get("editor", "vim")
    
    # Create file if it doesn't exist
    file_exists = abs_path.exists()
    if not file_exists:
        # Initialize with empty content
        with open(abs_path, "w", encoding="utf-8") as f:
            f.write("")
    
    # Open editor
    import subprocess
    try:
        subprocess.run(editor_cmd.split() + [str(abs_path)], check=True)
    except subprocess.CalledProcessError as e:
        raise click.UsageError(f"Editor failed: {e}")
    except FileNotFoundError:
        raise click.UsageError(f"Editor not found: {editor_cmd}")
    
    # Show result
    date_str = date or datetime.now().strftime("%Y-%m-%d")
    click.echo(f"Edited .daily/{date_str}.md")
    
    # Auto-commit
    if get_config().get("git_auto_commit", True):
        auto_commit(repo.path, [abs_path], "edited", is_private=False)


@cli.command()
@click.argument("path")
@click.option("--template", help="Template to use")
@click.pass_context
def new(ctx, path, template):
    """Create a new diary and open editor."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    # Check if private
    is_private = path.startswith(".s/")
    
    if is_private and not repo_manager.is_unlocked(repo.name):
        raise click.UsageError("Repository is locked. Use 'diary session --key <keyfile>' to unlock.")
    
    abs_path = repo.get_diary_path(path, is_private)
    
    if is_private:
        # Use encrypted path
        abs_path = repo.get_encrypted_path(path)
    
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Prepare initial content
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    initial_content = f"---\ndate: {timestamp}\ntags: []\n---\n\n# {timestamp}\n\n"
    
    if template:
        # TODO: Load template
        pass
    
    if is_private:
        # Edit encrypted file
        key = repo_manager.get_unlock_key(repo.name)
        
        # Create initial encrypted file
        from diary.crypto import encrypt_data
        encrypted = encrypt_data(initial_content.encode("utf-8"), key)
        with open(abs_path, "wb") as f:
            f.write(encrypted)
        
        # Edit
        if edit_encrypted_file(abs_path, key):
            click.echo(f"Updated {path}")
        else:
            click.echo(f"No changes made to {path}")
        
        # Auto-commit
        if get_config().get("git_auto_commit", True):
            auto_commit(repo.path, [abs_path], "edited", is_private=True)
    else:
        # Edit normal file
        content = edit_content(initial_content)
        
        with open(abs_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        click.echo(f"Created {path}")
        
        # Auto-commit
        if get_config().get("git_auto_commit", True):
            auto_commit(repo.path, [abs_path], "created", is_private=False)


@cli.command()
@click.argument("path")
@click.pass_context
def edit(ctx, path):
    """Edit a diary."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    # Check if private
    is_private = path.startswith(".s/")
    
    if is_private and not repo_manager.is_unlocked(repo.name):
        raise click.UsageError("Repository is locked. Use 'diary session --key <keyfile>' to unlock.")
    
    if is_private:
        abs_path = repo.get_encrypted_path(path)
        key = repo_manager.get_unlock_key(repo.name)
        
        if not abs_path.exists():
            raise click.UsageError(f"File not found: {path}")
        
        # Edit encrypted file
        if edit_encrypted_file(abs_path, key):
            click.echo(f"Updated {path}")
            
            # Auto-commit
            if get_config().get("git_auto_commit", True):
                auto_commit(repo.path, [abs_path], "edited", is_private=True)
        else:
            click.echo(f"No changes made to {path}")
    else:
        abs_path = repo.get_diary_path(path)
        
        if not abs_path.exists():
            raise click.UsageError(f"File not found: {path}")
        
        # Edit normal file
        open_editor(abs_path)
        click.echo(f"Edited {path}")
        
        # Auto-commit
        if get_config().get("git_auto_commit", True):
            auto_commit(repo.path, [abs_path], "edited", is_private=False)


@cli.command()
@click.argument("path")
@click.pass_context
def cat(ctx, path):
    """Output diary content to stdout."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    # Check if private
    is_private = path.startswith(".s/")
    
    if is_private and not repo_manager.is_unlocked(repo.name):
        raise click.UsageError("Repository is locked. Use 'diary session --key <keyfile>' to unlock.")
    
    if is_private:
        abs_path = repo.get_encrypted_path(path)
        key = repo_manager.get_unlock_key(repo.name)
        
        if not abs_path.exists():
            raise click.UsageError(f"File not found: {path}")
        
        # Decrypt and output
        from diary.crypto import decrypt_data
        with open(abs_path, "rb") as f:
            encrypted_data = f.read()
        
        plaintext = decrypt_data(encrypted_data, key)
        click.echo(plaintext.decode("utf-8"), nl=False)
    else:
        abs_path = repo.get_diary_path(path)
        
        if not abs_path.exists():
            raise click.UsageError(f"File not found: {path}")
        
        with open(abs_path, "r", encoding="utf-8") as f:
            click.echo(f.read(), nl=False)


@cli.command()
@click.argument("path")
@click.pass_context
def show(ctx, path):
    """Display diary with metadata."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    # Check if private
    is_private = path.startswith(".s/")
    
    if is_private and not repo_manager.is_unlocked(repo.name):
        raise click.UsageError("Repository is locked. Use 'diary session --key <keyfile>' to unlock.")
    
    if is_private:
        abs_path = repo.get_encrypted_path(path)
        key = repo_manager.get_unlock_key(repo.name)
        
        if not abs_path.exists():
            raise click.UsageError(f"File not found: {path}")
        
        # Decrypt
        from diary.crypto import decrypt_data
        with open(abs_path, "rb") as f:
            encrypted_data = f.read()
        
        plaintext = decrypt_data(encrypted_data, key)
        content = plaintext.decode("utf-8")
        
        # Get file stats
        stat = abs_path.stat()
        click.echo(f"File: {path}")
        click.echo(f"Type: Private (encrypted)")
        click.echo(f"Size: {stat.st_size} bytes")
        click.echo("-" * 40)
        click.echo(content)
    else:
        abs_path = repo.get_diary_path(path)
        
        if not abs_path.exists():
            raise click.UsageError(f"File not found: {path}")
        
        # Get metadata
        tags = get_tags(abs_path)
        stat = abs_path.stat()
        
        click.echo(f"File: {path}")
        click.echo(f"Tags: {', '.join(tags) if tags else 'None'}")
        click.echo(f"Modified: {datetime.fromtimestamp(stat.st_mtime)}")
        click.echo("-" * 40)
        
        with open(abs_path, "r", encoding="utf-8") as f:
            click.echo(f.read())


@cli.command()
@click.argument("path")
@click.confirmation_option(prompt="Are you sure you want to delete this diary?")
@click.pass_context
def rm(ctx, path):
    """Delete a diary."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    # Check if private
    is_private = path.startswith(".s/")
    
    if is_private and not repo_manager.is_unlocked(repo.name):
        raise click.UsageError("Repository is locked. Use 'diary session --key <keyfile>' to unlock.")
    
    if is_private:
        abs_path = repo.get_encrypted_path(path)
    else:
        abs_path = repo.get_diary_path(path)
    
    if not abs_path.exists():
        raise click.UsageError(f"File not found: {path}")
    
    abs_path.unlink()
    click.echo(f"Deleted {path}")
    
    # Auto-commit
    if get_config().get("git_auto_commit", True):
        auto_commit(repo.path, [abs_path], "deleted", is_private=is_private)


@cli.command()
@click.argument("source")
@click.argument("dest")
@click.pass_context
def mv(ctx, source, dest):
    """Move/rename a diary."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    # Check if private
    is_private = source.startswith(".s/")
    
    if is_private and not repo_manager.is_unlocked(repo.name):
        raise click.UsageError("Repository is locked. Use 'diary session --key <keyfile>' to unlock.")
    
    if is_private:
        source_path = repo.get_encrypted_path(source)
        dest_path = repo.get_encrypted_path(dest)
    else:
        source_path = repo.get_diary_path(source)
        dest_path = repo.get_diary_path(dest)
    
    if not source_path.exists():
        raise click.UsageError(f"Source not found: {source}")
    
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    source_path.rename(dest_path)
    
    click.echo(f"Moved {source} -> {dest}")
    
    # Auto-commit
    if get_config().get("git_auto_commit", True):
        auto_commit(repo.path, [source_path, dest_path], "moved", is_private=is_private)


@cli.command()
@click.argument("source")
@click.argument("dest")
@click.pass_context
def cp(ctx, source, dest):
    """Copy a diary."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    # Check if private
    is_private = source.startswith(".s/")
    
    if is_private and not repo_manager.is_unlocked(repo.name):
        raise click.UsageError("Repository is locked. Use 'diary session --key <keyfile>' to unlock.")
    
    if is_private:
        source_path = repo.get_encrypted_path(source)
        dest_path = repo.get_encrypted_path(dest)
    else:
        source_path = repo.get_diary_path(source)
        dest_path = repo.get_diary_path(dest)
    
    if not source_path.exists():
        raise click.UsageError(f"Source not found: {source}")
    
    import shutil
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_path, dest_path)
    
    click.echo(f"Copied {source} -> {dest}")
    
    # Auto-commit
    if get_config().get("git_auto_commit", True):
        # Add the new file to git staging first
        from diary.git import add_file
        add_file(repo.path, dest_path)
        auto_commit(repo.path, [dest_path], "copied", is_private=is_private)


# Session Management Commands

@cli.command()
@click.option("--key", "keyfile", required=True, type=click.Path(exists=True),
              help="Path to key file")
@click.option("--repo", "repo_name", help="Repository to unlock")
def session(keyfile, repo_name):
    """Unlock repository for encrypted diary access."""
    if repo_name is None:
        repo_name = repo_manager.get_current_repo_name()
    
    repo = repo_manager.get_repo(repo_name)
    if repo is None:
        raise click.UsageError(f"Repository '{repo_name}' not found.")
    
    # Load key file
    from diary.crypto import load_key_file
    key_file_data = load_key_file(Path(keyfile))
    
    # Prompt for password
    password = prompt_password()
    
    # Derive key and verify
    from diary.crypto import derive_key, encrypt_data, decrypt_data
    derived_key, _ = derive_key(key_file_data, password)
    
    # Test encryption/decryption
    try:
        test_data = b"test"
        encrypted = encrypt_data(test_data, derived_key)
        decrypted = decrypt_data(encrypted, derived_key)
        assert decrypted == test_data
    except Exception as e:
        raise click.UsageError(f"Key verification failed: {e}")
    
    # Store in session
    repo_manager.unlock(repo_name, derived_key)
    
    click.echo(f"Repository '{repo_name}' unlocked.")


@cli.command()
@click.option("--repo", "repo_name", help="Repository to logout from")
def logout(repo_name):
    """Logout from repository (lock encrypted access)."""
    if repo_name is None:
        repo_name = repo_manager.get_current_repo_name()
    
    repo_manager.logout(repo_name)
    click.echo(f"Logged out from '{repo_name}'.")


# Search Commands

@cli.command()
@click.argument("pattern")
@click.argument("path", required=False)
@click.option("-i", "--ignore-case", is_flag=True, help="Case insensitive")
@click.option("-r", "--recursive", is_flag=True, default=True, help="Recursive search")
@click.pass_context
def grep_cmd(ctx, pattern, path, ignore_case, recursive):
    """Search in diary content."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    results = grep(repo.path, pattern, path, ignore_case, recursive)
    
    count = 0
    for file_path, line_num, line_content in results:
        try:
            rel_path = file_path.relative_to(repo.path)
        except ValueError:
            rel_path = file_path
        
        click.echo(f"{rel_path}:{line_num}: {line_content}")
        count += 1
    
    if count == 0:
        click.echo("No matches found.")
    else:
        click.echo(f"\n{count} matches found.")


# Tag Commands

@cli.group()
def tag():
    """Tag management commands."""
    pass


@tag.command(name="add")
@click.argument("path")
@click.argument("tag_name")
@click.pass_context
def tag_add(ctx, path, tag_name):
    """Add a tag to a diary."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    is_private = path.startswith(".s/")
    
    if is_private:
        raise click.UsageError("Tag operations are not supported for private diaries.")
    
    abs_path = repo.get_diary_path(path)
    
    if not abs_path.exists():
        raise click.UsageError(f"File not found: {path}")
    
    if add_tag(abs_path, tag_name):
        click.echo(f"Added tag '{tag_name}' to {path}")
        
        # Auto-commit
        if get_config().get("git_auto_commit", True):
            auto_commit(repo.path, [abs_path], "tagged", is_private=False)
    else:
        click.echo(f"Tag '{tag_name}' already exists on {path}")


@tag.command(name="remove")
@click.argument("path")
@click.argument("tag_name")
@click.pass_context
def tag_remove(ctx, path, tag_name):
    """Remove a tag from a diary."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    is_private = path.startswith(".s/")
    
    if is_private:
        raise click.UsageError("Tag operations are not supported for private diaries.")
    
    abs_path = repo.get_diary_path(path)
    
    if not abs_path.exists():
        raise click.UsageError(f"File not found: {path}")
    
    if remove_tag(abs_path, tag_name):
        click.echo(f"Removed tag '{tag_name}' from {path}")
        
        # Auto-commit
        if get_config().get("git_auto_commit", True):
            auto_commit(repo.path, [abs_path], "untagged", is_private=False)
    else:
        click.echo(f"Tag '{tag_name}' not found on {path}")


@tag.command(name="list")
@click.argument("path", required=False)
@click.pass_context
def tag_list(ctx, path):
    """List all tags."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    tags = list_tags(repo.path, path)
    
    if not tags:
        click.echo("No tags found.")
        return
    
    click.echo(f"Tags ({len(tags)}):")
    for tag in sorted(tags):
        click.echo(f"  - {tag}")


# Git Commands

@cli.group()
def remote():
    """Remote repository management."""
    pass


@remote.command(name="add")
@click.argument("name")
@click.argument("url")
@click.pass_context
def remote_add(ctx, name, url):
    """Add a remote repository."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    add_remote(repo.path, name, url)
    click.echo(f"Added remote '{name}' -> {url}")


@remote.command(name="remove")
@click.argument("name")
@click.pass_context
def remote_remove(ctx, name):
    """Remove a remote repository."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    remove_remote(repo.path, name)
    click.echo(f"Removed remote '{name}'")


@remote.command(name="set-url")
@click.argument("name")
@click.argument("url")
@click.pass_context
def remote_set_url(ctx, name, url):
    """Set remote URL."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    set_remote_url(repo.path, name, url)
    click.echo(f"Set URL for remote '{name}' -> {url}")


@remote.command(name="list")
@click.pass_context
def remote_list(ctx):
    """List remote repositories."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    remotes = list_remotes(repo.path)
    
    if not remotes:
        click.echo("No remotes configured.")
        return
    
    click.echo("Remotes:")
    for name, url in remotes:
        click.echo(f"  {name}: {url}")


@cli.command()
@click.option("--repo", "repo_name", help="Repository to pull")
def pull(repo_name):
    """Pull from remote repository."""
    if repo_name:
        repo = repo_manager.get_repo(repo_name)
    else:
        repo = repo_manager.get_repo()
        repo_name = repo_manager.get_current_repo_name()
    
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    try:
        output = pull(repo.path)
        click.echo(output)
    except Exception as e:
        raise click.UsageError(str(e))


@cli.command()
@click.option("--repo", "repo_name", help="Repository to push")
def push(repo_name):
    """Push to remote repository."""
    if repo_name:
        repo = repo_manager.get_repo(repo_name)
    else:
        repo = repo_manager.get_repo()
        repo_name = repo_manager.get_current_repo_name()
    
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    try:
        output = push(repo.path)
        click.echo(output)
    except Exception as e:
        raise click.UsageError(str(e))


@cli.command()
@click.pass_context
def status(ctx):
    """Show Git status."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    output = get_status(repo.path)
    click.echo(output)


@cli.command()
@click.argument("path", required=False)
@click.option("-n", "--max-count", type=int, help="Limit number of commits")
@click.pass_context
def log(ctx, path, max_count):
    """Show Git log."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    if path:
        file_path = repo.get_diary_path(path)
    else:
        file_path = None
    
    output = get_log(repo.path, file_path, max_count)
    click.echo(output)


@cli.command()
@click.argument("message", required=False)
@click.pass_context
def commit_cmd(ctx, message):
    """Manually commit changes."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    if not message:
        message = "Manual commit"
    
    if commit(repo.path, message):
        click.echo(f"Committed: {message}")
    else:
        click.echo("Nothing to commit.")


# Configuration Commands

@cli.group()
def config():
    """Configuration management."""
    pass


@config.command(name="set")
@click.option("--global", "is_global", is_flag=True, help="Set global config")
@click.option("--repo", "repo_name", help="Set repo config")
@click.argument("key")
@click.argument("value")
def config_set(is_global, repo_name, key, value):
    """Set configuration value."""
    if is_global:
        get_config().set_global(key, value)
        click.echo(f"Set global config: {key} = {value}")
    elif repo_name:
        repo = repo_manager.get_repo(repo_name)
        if repo is None:
            raise click.UsageError(f"Repository '{repo_name}' not found.")
        get_config().set_repo(key, value)
        click.echo(f"Set config for '{repo_name}': {key} = {value}")
    else:
        # Default to global
        get_config().set_global(key, value)
        click.echo(f"Set global config: {key} = {value}")


@config.command(name="list")
def config_list():
    """List all configuration values."""
    config = get_config().list_all()
    
    click.echo("Configuration:")
    for key, value in sorted(config.items()):
        click.echo(f"  {key} = {value}")


@config.command(name="get")
@click.argument("key")
def config_get(key):
    """Get configuration value."""
    value = get_config().get(key)
    click.echo(f"{key} = {value}")


# Attachment Commands

@cli.command()
@click.argument("file_path", type=click.Path(exists=True))
@click.option("--to", "diary_path", required=True, help="Diary to attach to")
@click.option("--description", help="Attachment description")
@click.pass_context
def attach(ctx, file_path, diary_path, description):
    """Attach a file to a diary."""
    repo = get_repo(ctx.obj)
    if repo is None:
        raise click.UsageError("No repository selected.")
    
    source_path = Path(file_path)
    
    # Check if diary is private
    is_private = diary_path.startswith(".s/")
    
    if is_private:
        raise click.UsageError("Attachments are not supported for private diaries.")
    
    abs_diary_path = repo.get_diary_path(diary_path)
    
    if not abs_diary_path.exists():
        raise click.UsageError(f"Diary not found: {diary_path}")
    
    # Attach file
    dest_path, markdown = attach_file(source_path, repo.path, abs_diary_path, description)
    
    # Insert into diary
    insert_attachment_into_diary(abs_diary_path, markdown)
    
    click.echo(f"Attached {source_path.name} to {diary_path}")
    
    # Auto-commit
    if get_config().get("git_auto_commit", True):
        auto_commit(repo.path, [abs_diary_path, dest_path], "attached", is_private=False)


# Utility Commands

@cli.command()
def doctor():
    """Check dependencies and configuration."""
    results = run_all_checks()
    print_check_results(results)


@cli.command()
def version():
    """Show version information."""
    click.echo(f"Diary CLI {__version__}")


# Main entry point

def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
