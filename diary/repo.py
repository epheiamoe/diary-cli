"""
Repository management for Diary CLI.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from diary.config import get_config

# Global repositories registry
REPOS_REGISTRY_FILE = Path.home() / ".diary" / "repos.json"

# Default repository name
DEFAULT_REPO_NAME = "default"

# Session state
SESSION_FILE = Path.home() / ".diary" / "session.json"


class Repository:
    """Represents a diary repository."""

    def __init__(self, name: str, path: Path):
        self.name = name
        self.path = path
        self._work_dir: Path = Path(".")

    def exists(self) -> bool:
        """Check if repository exists."""
        return self.path.exists() and (self.path / ".diary").exists()

    def init(self) -> None:
        """Initialize repository structure."""
        # Create main directories
        self.path.mkdir(parents=True, exist_ok=True)
        (self.path / ".diary").mkdir(exist_ok=True)
        (self.path / ".attachments").mkdir(exist_ok=True)
        (self.path / ".private").mkdir(exist_ok=True)
        (self.path / ".daily").mkdir(exist_ok=True)

        # Create repo config
        config_path = self.path / ".diary" / "config.json"
        if not config_path.exists():
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump({}, f, indent=2)

        # Initialize git if not exists
        git_dir = self.path / ".git"
        if not git_dir.exists():
            import subprocess
            subprocess.run(
                ["git", "init"],
                cwd=self.path,
                capture_output=True,
                check=True
            )

        # Create .gitignore
        gitignore_path = self.path / ".gitignore"
        if not gitignore_path.exists():
            with open(gitignore_path, "w", encoding="utf-8") as f:
                f.write("# Diary CLI\n")
                f.write(".diary/session\n")
                f.write(".private/\n")
                f.write("*.key\n")
                f.write("*.key.enc\n")

    def get_diary_path(self, rel_path: str, is_private: bool = False) -> Path:
        """
        Get absolute path for a diary file.
        
        Args:
            rel_path: Relative path (may start with / for absolute from repo root)
            is_private: Whether this is a private diary
        """
        # Handle absolute path from repo root
        if rel_path.startswith("/"):
            rel_path = rel_path[1:]
            base_path = self.path
        else:
            base_path = self.path / self._work_dir

        # Handle private diaries
        if is_private:
            base_path = self.path / ".private"
            # Remove .s/ prefix if present
            if rel_path.startswith(".s/"):
                rel_path = rel_path[3:]

        return base_path / rel_path

    def set_work_dir(self, work_dir: str) -> None:
        """Set working directory for this repository."""
        if work_dir.startswith("/"):
            self._work_dir = Path(work_dir[1:])
        else:
            self._work_dir = Path(work_dir)

    def get_work_dir(self) -> Path:
        """Get current working directory."""
        return self._work_dir

    def is_encrypted(self, rel_path: str) -> bool:
        """Check if a diary path is encrypted (starts with .s/)."""
        return rel_path.startswith(".s/")

    def get_encrypted_path(self, rel_path: str) -> Path:
        """Get encrypted file path for a private diary."""
        if rel_path.startswith(".s/"):
            rel_path = rel_path[3:]
        
        # Add .enc extension
        if not rel_path.endswith(".enc"):
            rel_path += ".enc"
        
        return self.path / ".private" / rel_path


class RepoManager:
    """Manages all repositories."""

    def __init__(self):
        self._repos: Dict[str, Repository] = {}
        self._current_repo: Optional[str] = None
        self._session: Dict[str, any] = {}
        self._load_registry()
        self._load_session()

    def _load_registry(self) -> None:
        """Load repositories registry."""
        if REPOS_REGISTRY_FILE.exists():
            try:
                with open(REPOS_REGISTRY_FILE, "r", encoding="utf-8") as f:
                    registry = json.load(f)
                    for name, path in registry.items():
                        self._repos[name] = Repository(name, Path(path))
            except (json.JSONDecodeError, IOError):
                pass

        # Ensure default repo exists
        if DEFAULT_REPO_NAME not in self._repos:
            default_path = Path.home() / "diary"
            self._repos[DEFAULT_REPO_NAME] = Repository(DEFAULT_REPO_NAME, default_path)
            self._save_registry()

    def _save_registry(self) -> None:
        """Save repositories registry."""
        REPOS_REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)
        registry = {name: str(repo.path) for name, repo in self._repos.items()}
        with open(REPOS_REGISTRY_FILE, "w", encoding="utf-8") as f:
            json.dump(registry, f, indent=2, ensure_ascii=False)

    def _load_session(self) -> None:
        """Load session state."""
        if SESSION_FILE.exists():
            try:
                with open(SESSION_FILE, "r", encoding="utf-8") as f:
                    self._session = json.load(f)
                    self._current_repo = self._session.get("current_repo", DEFAULT_REPO_NAME)
            except (json.JSONDecodeError, IOError):
                self._session = {}
        else:
            self._session = {}

    def _save_session(self) -> None:
        """Save session state."""
        SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
        self._session["current_repo"] = self._current_repo
        with open(SESSION_FILE, "w", encoding="utf-8") as f:
            json.dump(self._session, f, indent=2, ensure_ascii=False)

    def add_repo(self, name: str, path: Path) -> Repository:
        """Add a new repository."""
        if name in self._repos:
            raise ValueError(f"Repository '{name}' already exists")
        
        repo = Repository(name, path)
        self._repos[name] = repo
        self._save_registry()
        return repo

    def get_repo(self, name: Optional[str] = None) -> Optional[Repository]:
        """Get repository by name (or current if not specified)."""
        if name is None:
            name = self._current_repo
        
        return self._repos.get(name)

    def list_repos(self) -> List[Tuple[str, Path, bool]]:
        """List all repositories."""
        result = []
        for name, repo in self._repos.items():
            is_current = (name == self._current_repo)
            result.append((name, repo.path, is_current))
        return result

    def switch_repo(self, name: str) -> None:
        """Switch to a different repository."""
        if name not in self._repos:
            raise ValueError(f"Repository '{name}' not found")
        
        self._current_repo = name
        self._save_session()

    def get_current_repo_name(self) -> str:
        """Get current repository name."""
        return self._current_repo or DEFAULT_REPO_NAME

    def parse_path(self, path_spec: str) -> Tuple[Optional[Repository], str, bool]:
        """
        Parse a path specification.
        
        Returns:
            Tuple of (repository, relative_path, is_private)
        """
        is_private = False
        
        # Check for private prefix
        if path_spec.startswith(".s/"):
            is_private = True
        
        # Check for repo prefix
        if ":" in path_spec:
            repo_name, path = path_spec.split(":", 1)
            repo = self.get_repo(repo_name)
            if repo is None:
                raise ValueError(f"Repository '{repo_name}' not found")
            return repo, path, is_private
        
        # Use current repo
        return self.get_repo(), path_spec, is_private

    def set_work_dir(self, path_spec: str) -> None:
        """Set working directory for a repository."""
        if ":" in path_spec:
            repo_name, path = path_spec.split(":", 1)
            repo = self.get_repo(repo_name)
        else:
            repo = self.get_repo()
            path = path_spec
        
        if repo is None:
            raise ValueError("No repository selected")
        
        repo.set_work_dir(path)

    def get_work_dir(self, repo_name: Optional[str] = None) -> Path:
        """Get working directory for a repository."""
        repo = self.get_repo(repo_name)
        if repo is None:
            raise ValueError("Repository not found")
        return repo.get_work_dir()

    def is_unlocked(self, repo_name: Optional[str] = None) -> bool:
        """Check if a repository is unlocked."""
        if repo_name is None:
            repo_name = self.get_current_repo_name()
        
        repo_key = f"unlocked_{repo_name}"
        if repo_key not in self._session:
            return False
        
        # Check timeout
        timeout = get_config().get("session_timeout", 0)
        if timeout > 0:
            import time
            unlocked_at = self._session.get(f"{repo_key}_time", 0)
            if time.time() - unlocked_at > timeout:
                # Session expired
                del self._session[repo_key]
                del self._session[f"{repo_key}_time"]
                self._save_session()
                return False
        
        return True

    def unlock(self, repo_name: str, key_data: bytes) -> None:
        """Unlock a repository."""
        repo_key = f"unlocked_{repo_name}"
        import time
        import base64
        self._session[repo_key] = base64.b64encode(key_data).decode()
        self._session[f"{repo_key}_time"] = time.time()
        self._save_session()

    def get_unlock_key(self, repo_name: Optional[str] = None) -> Optional[bytes]:
        """Get unlock key for a repository."""
        if repo_name is None:
            repo_name = self.get_current_repo_name()
        
        if not self.is_unlocked(repo_name):
            return None
        
        repo_key = f"unlocked_{repo_name}"
        import base64
        return base64.b64decode(self._session[repo_key])

    def logout(self, repo_name: Optional[str] = None) -> None:
        """Logout from a repository."""
        if repo_name is None:
            repo_name = self.get_current_repo_name()
        
        repo_key = f"unlocked_{repo_name}"
        if repo_key in self._session:
            del self._session[repo_key]
        if f"{repo_key}_time" in self._session:
            del self._session[f"{repo_key}_time"]
        self._save_session()


# Global repo manager instance
_repo_manager: Optional[RepoManager] = None


def get_repo_manager() -> RepoManager:
    """Get global repository manager instance."""
    global _repo_manager
    if _repo_manager is None:
        _repo_manager = RepoManager()
    return _repo_manager


def init_repo_manager() -> None:
    """Initialize repository manager."""
    global _repo_manager
    _repo_manager = RepoManager()
