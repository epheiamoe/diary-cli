"""Tests for today diary commands."""

import os
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from diary.cli import (
    _filter_entries_by_time,
    _format_daily_output,
    _parse_daily_entries,
    get_daily_diary_path,
)
from diary.repo import Repository


class TestParseDailyEntries:
    """Tests for parsing daily diary entries."""

    def test_parse_single_entry(self):
        content = "[14:30:00]\nThis is a test entry."
        entries = _parse_daily_entries(content)
        assert len(entries) == 1
        assert entries[0][0] == "14:30:00"
        assert entries[0][1] == "This is a test entry."

    def test_parse_multiple_entries(self):
        content = """[09:00:00]
Morning entry

---

[15:30:00]
Afternoon entry

---

[20:00:00]
Evening entry"""
        entries = _parse_daily_entries(content)
        assert len(entries) == 3
        assert entries[0] == ("09:00:00", "Morning entry")
        assert entries[1] == ("15:30:00", "Afternoon entry")
        assert entries[2] == ("20:00:00", "Evening entry")

    def test_parse_entry_without_timestamp(self):
        content = "Just some content without timestamp"
        entries = _parse_daily_entries(content)
        assert len(entries) == 1
        assert entries[0][0] is None
        assert entries[0][1] == content

    def test_parse_empty_content(self):
        entries = _parse_daily_entries("")
        assert len(entries) == 0

    def test_parse_whitespace_only(self):
        entries = _parse_daily_entries("   \n\n   ")
        assert len(entries) == 0


class TestFilterEntriesByTime:
    """Tests for filtering entries by time range."""

    def test_filter_by_start_time(self):
        entries = [
            ("09:00:00", "Morning"),
            ("12:00:00", "Noon"),
            ("18:00:00", "Evening"),
        ]
        result = _filter_entries_by_time(entries, "10:00", None)
        assert len(result) == 2
        assert result[0] == ("12:00:00", "Noon")
        assert result[1] == ("18:00:00", "Evening")

    def test_filter_by_end_time(self):
        entries = [
            ("09:00:00", "Morning"),
            ("12:00:00", "Noon"),
            ("18:00:00", "Evening"),
        ]
        result = _filter_entries_by_time(entries, None, "14:00")
        assert len(result) == 2
        assert result[0] == ("09:00:00", "Morning")
        assert result[1] == ("12:00:00", "Noon")

    def test_filter_by_time_range(self):
        entries = [
            ("09:00:00", "Morning"),
            ("12:00:00", "Noon"),
            ("15:00:00", "Afternoon"),
            ("18:00:00", "Evening"),
        ]
        result = _filter_entries_by_time(entries, "10:00", "16:00")
        assert len(result) == 2
        assert result[0] == ("12:00:00", "Noon")
        assert result[1] == ("15:00:00", "Afternoon")

    def test_filter_with_none_timestamp(self):
        entries = [
            (None, "No timestamp"),
            ("12:00:00", "Noon"),
        ]
        result = _filter_entries_by_time(entries, "10:00", "14:00")
        assert len(result) == 1
        assert result[0] == ("12:00:00", "Noon")

    def test_filter_no_matches(self):
        entries = [
            ("09:00:00", "Morning"),
            ("10:00:00", "Late morning"),
        ]
        result = _filter_entries_by_time(entries, "12:00", "18:00")
        assert len(result) == 0

    def test_filter_exact_boundary(self):
        entries = [
            ("09:00:00", "Morning"),
            ("12:00:00", "Noon"),
            ("15:00:00", "Afternoon"),
        ]
        result = _filter_entries_by_time(entries, "09:00", "15:00")
        assert len(result) == 3


class TestFormatDailyOutput:
    """Tests for formatting daily output."""

    def test_format_single_entry(self):
        entries = [("14:30:00", "Test content")]
        output = _format_daily_output("2026-02-28", entries)
        assert "=== 2026-02-28 ===" in output
        assert "[14:30:00]" in output
        assert "Test content" in output

    def test_format_multiple_entries(self):
        entries = [
            ("09:00:00", "Morning"),
            ("15:00:00", "Afternoon"),
        ]
        output = _format_daily_output("2026-02-28", entries)
        lines = output.split("\n")
        assert lines[0] == "=== 2026-02-28 ==="
        assert "[09:00:00]" in output
        assert "[15:00:00]" in output

    def test_format_entry_without_timestamp(self):
        entries = [(None, "No timestamp content")]
        output = _format_daily_output("2026-02-28", entries)
        assert "=== 2026-02-28 ===" in output
        assert "No timestamp content" in output


class TestGetDailyDiaryPath:
    """Tests for getting daily diary path."""

    def test_get_path_for_today(self, tmp_path):
        repo = Repository("test", tmp_path)
        path = get_daily_diary_path(repo)
        today = datetime.now().strftime("%Y-%m-%d")
        expected = tmp_path / ".daily" / f"{today}.md"
        assert path == expected

    def test_get_path_for_specific_date(self, tmp_path):
        repo = Repository("test", tmp_path)
        path = get_daily_diary_path(repo, "2026-02-27")
        expected = tmp_path / ".daily" / "2026-02-27.md"
        assert path == expected


class TestDailyFileStructure:
    """Tests for daily diary file structure."""

    def test_daily_directory_created_on_init(self, tmp_path):
        repo = Repository("test", tmp_path)
        repo.init()
        assert (tmp_path / ".daily").exists()
        assert (tmp_path / ".daily").is_dir()

    def test_daily_file_append_format(self, tmp_path):
        """Test that entries are appended with correct separator."""
        repo = Repository("test", tmp_path)
        repo.init()
        
        daily_file = tmp_path / ".daily" / "2026-02-28.md"
        
        # Write first entry
        with open(daily_file, "w", encoding="utf-8") as f:
            f.write("[10:00:00]\nFirst entry\n")
        
        # Append second entry
        with open(daily_file, "a", encoding="utf-8") as f:
            f.write("\n---\n\n")
            f.write("[14:00:00]\nSecond entry\n")
        
        content = daily_file.read_text(encoding="utf-8")
        assert "---" in content
        assert "[10:00:00]" in content
        assert "[14:00:00]" in content


class TestTodayCommandsIntegration:
    """Integration tests for today commands."""

    def test_today_add_creates_file(self, tmp_path, monkeypatch):
        """Test that today add command creates the daily file."""
        from click.testing import CliRunner
        from diary.cli import cli

        # Setup repo
        repo_path = tmp_path / "diary"
        repo_path.mkdir()
        
        # Initialize the repo manually
        (repo_path / ".diary").mkdir()
        (repo_path / ".daily").mkdir()
        (repo_path / ".attachments").mkdir()
        (repo_path / ".private").mkdir()
        
        # Mock the repo manager to return our test repo
        from diary import cli as cli_module
        
        class MockRepo:
            def __init__(self):
                self.path = repo_path
                self.name = "test"
            
            def get_diary_path(self, path):
                return repo_path / path
        
        class MockRepoManager:
            def get_repo(self, name=None):
                return MockRepo()
            
            def get_current_repo_name(self):
                return "test"
            
            def is_unlocked(self, name=None):
                return False
        
        monkeypatch.setattr(cli_module, "repo_manager", MockRepoManager())
        
        runner = CliRunner()
        result = runner.invoke(cli, ["today", "add", "-m", "Test entry"])
        
        today = datetime.now().strftime("%Y-%m-%d")
        daily_file = repo_path / ".daily" / f"{today}.md"
        
        assert daily_file.exists()
        content = daily_file.read_text(encoding="utf-8")
        assert "Test entry" in content
