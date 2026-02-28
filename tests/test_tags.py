"""
Tests for tag module.
"""

import tempfile
from pathlib import Path

import pytest

from diary.tags import (
    add_tag,
    build_frontmatter,
    get_tags,
    parse_frontmatter,
    remove_tag,
    set_tags,
)


class TestTags:
    """Test tag functionality."""

    def test_parse_frontmatter(self):
        """Test parsing frontmatter."""
        content = """---
tags: [tag1, tag2]
date: 2025-03-21
---

# Diary Entry

Content here.
"""
        frontmatter, remaining = parse_frontmatter(content)
        
        assert frontmatter["tags"] == ["tag1", "tag2"]
        # PyYAML may parse date as datetime.date object
        assert str(frontmatter["date"]) == "2025-03-21"
        assert remaining.startswith("# Diary Entry")

    def test_parse_no_frontmatter(self):
        """Test parsing content without frontmatter."""
        content = "# Diary Entry\n\nContent here."
        frontmatter, remaining = parse_frontmatter(content)
        
        assert frontmatter == {}
        assert remaining == content

    def test_build_frontmatter(self):
        """Test building frontmatter."""
        frontmatter = {"tags": ["tag1", "tag2"], "date": "2025-03-21"}
        result = build_frontmatter(frontmatter)
        
        assert result.startswith("---\n")
        assert "tags:" in result
        assert "date:" in result
        assert result.endswith("---\n\n")

    def test_get_tags(self):
        """Test getting tags from file."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".md") as f:
            f.write("""---
tags: [tag1, tag2]
---

# Content
""")
            file_path = Path(f.name)
        
        try:
            tags = get_tags(file_path)
            assert tags == ["tag1", "tag2"]
        finally:
            file_path.unlink(missing_ok=True)

    def test_add_tag(self):
        """Test adding tag to file."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".md") as f:
            f.write("""---
tags: [tag1]
---

# Content
""")
            file_path = Path(f.name)
        
        try:
            result = add_tag(file_path, "tag2")
            assert result is True
            
            tags = get_tags(file_path)
            assert "tag1" in tags
            assert "tag2" in tags
            
            # Adding duplicate should return False
            result = add_tag(file_path, "tag2")
            assert result is False
        finally:
            file_path.unlink(missing_ok=True)

    def test_remove_tag(self):
        """Test removing tag from file."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".md") as f:
            f.write("""---
tags: [tag1, tag2]
---

# Content
""")
            file_path = Path(f.name)
        
        try:
            result = remove_tag(file_path, "tag1")
            assert result is True
            
            tags = get_tags(file_path)
            assert "tag1" not in tags
            assert "tag2" in tags
            
            # Removing non-existent should return False
            result = remove_tag(file_path, "tag3")
            assert result is False
        finally:
            file_path.unlink(missing_ok=True)

    def test_set_tags(self):
        """Test setting tags."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".md") as f:
            f.write("# Content")
            file_path = Path(f.name)
        
        try:
            set_tags(file_path, ["new1", "new2"])
            
            tags = get_tags(file_path)
            assert tags == ["new1", "new2"]
        finally:
            file_path.unlink(missing_ok=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
