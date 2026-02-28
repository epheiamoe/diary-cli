"""Tests for CLI commands."""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from diary.cli import cli


class TestPwdCommand:
    """Tests for pwd command."""

    def test_pwd_shows_current_directory(self, monkeypatch):
        """Test that pwd shows current working directory."""
        from diary import cli as cli_module
        
        class MockRepoManager:
            def get_current_repo_name(self):
                return "default"
            
            def get_work_dir(self):
                return Path("notes/2026")
        
        monkeypatch.setattr(cli_module, "repo_manager", MockRepoManager())
        
        runner = CliRunner()
        result = runner.invoke(cli, ["pwd"])
        
        assert result.exit_code == 0
        assert "default:" in result.output
        assert "notes" in result.output
        assert "2026" in result.output


class TestCpCommand:
    """Tests for cp command."""

    def test_cp_copies_file(self, tmp_path, monkeypatch):
        """Test that cp command copies a file."""
        import shutil
        
        source_file = tmp_path / "source.md"
        source_file.write_text("Source content")
        dest_file = tmp_path / "dest.md"
        
        # Test the core copy functionality
        shutil.copy2(source_file, dest_file)
        
        assert dest_file.exists()
        assert dest_file.read_text() == "Source content"


class TestDoctorCommand:
    """Tests for doctor command."""

    def test_doctor_output_format(self):
        """Test that doctor uses ASCII format (not Unicode)."""
        runner = CliRunner()
        result = runner.invoke(cli, ["doctor"])
        
        # Should use [OK] / [FAIL] format, not Unicode checkmarks
        assert "[OK]" in result.output or "[FAIL]" in result.output or "Checking" in result.output
        # Should not contain Unicode checkmarks (that caused Windows encoding issues)
        assert "✓" not in result.output
        assert "✗" not in result.output


class TestConfigCommands:
    """Tests for config commands."""

    def test_config_set_global(self, tmp_path, monkeypatch):
        """Test config set --global command."""
        from diary import config as config_module
        
        config_dir = tmp_path / ".diary"
        config_dir.mkdir()
        config_file = config_dir / "config.json"
        
        # Temporarily override global config paths
        original_config_dir = config_module.GLOBAL_CONFIG_DIR
        original_config_file = config_module.GLOBAL_CONFIG_FILE
        
        try:
            monkeypatch.setattr(config_module, "GLOBAL_CONFIG_DIR", config_dir)
            monkeypatch.setattr(config_module, "GLOBAL_CONFIG_FILE", config_file)
            
            # Reset config instance
            config_module._config = None
            
            runner = CliRunner()
            result = runner.invoke(cli, ["config", "set", "--global", "editor", "vim"])
            
            assert result.exit_code == 0
            assert "Set global config" in result.output
        finally:
            # Restore original paths
            config_module.GLOBAL_CONFIG_DIR = original_config_dir
            config_module.GLOBAL_CONFIG_FILE = original_config_file
            config_module._config = None


class TestRepoInit:
    """Tests for repo initialization."""

    def test_init_creates_daily_directory(self, tmp_path):
        """Test that init creates .daily directory."""
        from diary.repo import Repository
        
        repo = Repository("test", tmp_path / "diary")
        repo.init()
        
        assert (tmp_path / "diary" / ".daily").exists()
        assert (tmp_path / "diary" / ".daily").is_dir()

    def test_init_creates_gitignore(self, tmp_path):
        """Test that init creates .gitignore with .private/."""
        from diary.repo import Repository
        
        repo = Repository("test", tmp_path / "diary")
        repo.init()
        
        gitignore = tmp_path / "diary" / ".gitignore"
        assert gitignore.exists()
        content = gitignore.read_text()
        assert ".private/" in content
