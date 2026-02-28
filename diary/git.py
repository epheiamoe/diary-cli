"""
Git integration for Diary CLI.
"""

import subprocess
from pathlib import Path
from typing import List, Optional, Tuple


class GitError(Exception):
    """Git-related error."""
    pass


def _run_git_command(repo_path: Path, args: List[str], 
                     check: bool = True,
                     capture_output: bool = True) -> subprocess.CompletedProcess:
    """Run a git command in the repository."""
    cmd = ["git"] + args
    
    result = subprocess.run(
        cmd,
        cwd=repo_path,
        capture_output=capture_output,
        text=True,
        check=False
    )
    
    if check and result.returncode != 0:
        raise GitError(f"Git command failed: {' '.join(cmd)}\n{result.stderr}")
    
    return result


def is_git_repo(path: Path) -> bool:
    """Check if path is a git repository."""
    git_dir = path / ".git"
    return git_dir.exists()


def init_repo(path: Path) -> None:
    """Initialize a git repository."""
    if not is_git_repo(path):
        _run_git_command(path, ["init"])


def add_file(repo_path: Path, file_path: Path) -> None:
    """Add a file to git staging."""
    # Get relative path from repo
    try:
        rel_path = file_path.relative_to(repo_path)
    except ValueError:
        rel_path = file_path
    
    _run_git_command(repo_path, ["add", str(rel_path)])


def add_all(repo_path: Path) -> None:
    """Add all changes to git staging."""
    _run_git_command(repo_path, ["add", "."])


def commit(repo_path: Path, message: str) -> bool:
    """
    Commit staged changes.
    
    Returns:
        True if commit was made, False if nothing to commit
    """
    # Check if there are changes to commit
    result = _run_git_command(repo_path, ["diff", "--cached", "--quiet"], check=False)
    
    if result.returncode == 0:
        # No changes staged
        return False
    
    _run_git_command(repo_path, ["commit", "-m", message])
    return True


def auto_commit(repo_path: Path, file_paths: List[Path], 
                operation: str, is_private: bool = False) -> None:
    """
    Automatically commit changes.
    
    Args:
        repo_path: Repository path
        file_paths: List of affected file paths
        operation: Operation type (created, edited, deleted, moved)
        is_private: Whether this is a private diary operation
    """
    # Add files
    for file_path in file_paths:
        add_file(repo_path, file_path)
    
    # Generate commit message
    if is_private:
        message = "Updated private diary"
    else:
        # Get relative paths
        rel_paths = []
        for file_path in file_paths:
            try:
                rel_path = file_path.relative_to(repo_path)
                rel_paths.append(str(rel_path))
            except ValueError:
                rel_paths.append(str(file_path))
        
        if len(rel_paths) == 1:
            message = f"{operation} {rel_paths[0]}"
        else:
            message = f"{operation}: {', '.join(rel_paths)}"
    
    commit(repo_path, message)


def get_status(repo_path: Path) -> str:
    """Get git status."""
    result = _run_git_command(repo_path, ["status"])
    return result.stdout


def get_log(repo_path: Path, file_path: Optional[Path] = None,
            max_count: Optional[int] = None) -> str:
    """Get git log."""
    args = ["log", "--oneline"]
    
    if max_count:
        args.extend(["-n", str(max_count)])
    
    if file_path:
        try:
            rel_path = file_path.relative_to(repo_path)
        except ValueError:
            rel_path = file_path
        args.append(str(rel_path))
    
    result = _run_git_command(repo_path, args)
    return result.stdout


def add_remote(repo_path: Path, name: str, url: str) -> None:
    """Add a remote repository."""
    _run_git_command(repo_path, ["remote", "add", name, url])


def remove_remote(repo_path: Path, name: str) -> None:
    """Remove a remote repository."""
    _run_git_command(repo_path, ["remote", "remove", name])


def set_remote_url(repo_path: Path, name: str, url: str) -> None:
    """Set remote URL."""
    _run_git_command(repo_path, ["remote", "set-url", name, url])


def list_remotes(repo_path: Path) -> List[Tuple[str, str]]:
    """List remote repositories."""
    result = _run_git_command(repo_path, ["remote", "-v"])
    
    remotes = []
    seen = set()
    
    for line in result.stdout.strip().split("\n"):
        if not line:
            continue
        parts = line.split()
        if len(parts) >= 2:
            name, url = parts[0], parts[1]
            if name not in seen:
                remotes.append((name, url))
                seen.add(name)
    
    return remotes


def pull(repo_path: Path, remote: str = "origin", 
         branch: Optional[str] = None) -> str:
    """Pull from remote repository."""
    args = ["pull", remote]
    
    if branch:
        args.append(branch)
    
    result = _run_git_command(repo_path, args, check=False)
    
    if result.returncode != 0:
        raise GitError(f"Pull failed: {result.stderr}")
    
    return result.stdout


def push(repo_path: Path, remote: str = "origin",
         branch: Optional[str] = None) -> str:
    """Push to remote repository."""
    args = ["push", remote]
    
    if branch:
        args.append(branch)
    
    result = _run_git_command(repo_path, args, check=False)
    
    if result.returncode != 0:
        raise GitError(f"Push failed: {result.stderr}")
    
    return result.stdout


def has_conflicts(repo_path: Path) -> bool:
    """Check if there are merge conflicts."""
    result = _run_git_command(repo_path, ["diff", "--name-only", "--diff-filter=U"])
    return bool(result.stdout.strip())


def get_conflicted_files(repo_path: Path) -> List[str]:
    """Get list of conflicted files."""
    result = _run_git_command(repo_path, ["diff", "--name-only", "--diff-filter=U"])
    return [f for f in result.stdout.strip().split("\n") if f]


def get_current_branch(repo_path: Path) -> str:
    """Get current branch name."""
    result = _run_git_command(repo_path, ["branch", "--show-current"])
    return result.stdout.strip()


def has_uncommitted_changes(repo_path: Path) -> bool:
    """Check if there are uncommitted changes."""
    result = _run_git_command(repo_path, ["status", "--porcelain"])
    return bool(result.stdout.strip())
