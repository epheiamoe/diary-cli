"""
Configuration management for Diary CLI.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

# Default configuration values
DEFAULT_CONFIG = {
    "editor": "vim",
    "session_timeout": 0,  # 0 means no timeout
    "git_auto_commit": True,
    "encryption": {
        "algorithm": "aes-256-gcm",
        "kdf_iterations": 100000,
    },
    "grep_command": "auto",  # auto, python, or system
}

# Config paths
GLOBAL_CONFIG_DIR = Path.home() / ".diary"
GLOBAL_CONFIG_FILE = GLOBAL_CONFIG_DIR / "config.json"
REPO_CONFIG_FILE = Path(".diary") / "config.json"


class Config:
    """Configuration manager for Diary CLI."""

    def __init__(self):
        self._global_config: Dict[str, Any] = {}
        self._repo_config: Dict[str, Any] = {}
        self._repo_path: Optional[Path] = None
        self._load_global_config()

    def _load_global_config(self) -> None:
        """Load global configuration from file."""
        if GLOBAL_CONFIG_FILE.exists():
            try:
                with open(GLOBAL_CONFIG_FILE, "r", encoding="utf-8") as f:
                    self._global_config = json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Failed to load global config: {e}")
                self._global_config = {}

    def set_repo(self, repo_path: Optional[Path]) -> None:
        """Set current repository path and load its config."""
        self._repo_path = repo_path
        self._repo_config = {}
        if repo_path:
            repo_config_path = repo_path / REPO_CONFIG_FILE
            if repo_config_path.exists():
                try:
                    with open(repo_config_path, "r", encoding="utf-8") as f:
                        self._repo_config = json.load(f)
                except (json.JSONDecodeError, IOError) as e:
                    print(f"Warning: Failed to load repo config: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value.
        Priority: repo config > global config > default
        """
        # Check repo config first
        if key in self._repo_config:
            return self._repo_config[key]
        
        # Check global config
        if key in self._global_config:
            return self._global_config[key]
        
        # Return default
        return DEFAULT_CONFIG.get(key, default)

    def get_nested(self, *keys: str, default: Any = None) -> Any:
        """Get nested configuration value."""
        # Try repo config first
        value = self._repo_config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                value = None
                break
        
        if value is not None:
            return value
        
        # Try global config
        value = self._global_config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                value = None
                break
        
        if value is not None:
            return value
        
        # Try defaults
        value = DEFAULT_CONFIG
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value

    def set_global(self, key: str, value: Any) -> None:
        """Set global configuration value."""
        self._global_config[key] = value
        self._save_global_config()

    def set_repo_config(self, key: str, value: Any) -> None:
        """Set repository configuration value."""
        if not self._repo_path:
            raise ValueError("No repository set")
        
        self._repo_config[key] = value
        self._save_repo_config()

    def _save_global_config(self) -> None:
        """Save global configuration to file."""
        GLOBAL_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(GLOBAL_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self._global_config, f, indent=2, ensure_ascii=False)

    def _save_repo_config(self) -> None:
        """Save repository configuration to file."""
        if not self._repo_path:
            return
        
        repo_config_dir = self._repo_path / ".diary"
        repo_config_dir.mkdir(parents=True, exist_ok=True)
        
        with open(repo_config_dir / "config.json", "w", encoding="utf-8") as f:
            json.dump(self._repo_config, f, indent=2, ensure_ascii=False)

    def list_all(self) -> Dict[str, Any]:
        """List all effective configuration values."""
        result = dict(DEFAULT_CONFIG)
        result.update(self._global_config)
        result.update(self._repo_config)
        return result

    def get_editor_command(self) -> list:
        """Get editor command as a list."""
        editor = self.get("editor", "vim")
        
        # Handle Windows Edit command
        if editor.lower() == "edit" and os.name == "nt":
            return ["powershell", "-Command", 
                    "Import-Module Microsoft.PowerShell.ConsoleGuiTools; Edit"]
        
        # Split editor command
        return editor.split()


# Global config instance
_config: Optional[Config] = None


def get_config() -> Config:
    """Get global configuration instance."""
    global _config
    if _config is None:
        _config = Config()
    return _config


def init_config() -> None:
    """Initialize configuration."""
    global _config
    _config = Config()
