"""Tests for storage services."""

import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

from regsight.infrastructure.storage.diff_generator import DiffGenerator
from regsight.infrastructure.storage.snapshot_store import SnapshotStore


class TestSnapshotStore:
    """Tests for SnapshotStore."""

    @pytest.fixture
    def temp_storage(self):
        """Create temporary storage directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def store(self, temp_storage):
        """Create SnapshotStore instance."""
        return SnapshotStore(temp_storage)

    def test_save_snapshot(self, store):
        """Test saving a snapshot."""
        watcher_uuid = 'test-watcher-123'
        content = '<html><body>Test content</body></html>'
        timestamp = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

        file_path, content_hash = store.save_snapshot(
            watcher_uuid, content, timestamp
        )

        assert file_path is not None
        assert content_hash is not None
        assert len(content_hash) == 64  # SHA256 length
        assert Path(file_path).exists()

    def test_save_snapshot_creates_watcher_directory(self, store):
        """Test that saving creates watcher-specific directory."""
        watcher_uuid = 'test-watcher-456'
        content = '<html>Test</html>'
        timestamp = datetime.now(timezone.utc)

        file_path, _ = store.save_snapshot(watcher_uuid, content, timestamp)

        watcher_dir = Path(store.base_path) / watcher_uuid
        assert watcher_dir.exists()
        assert watcher_dir.is_dir()

    def test_load_snapshot(self, store):
        """Test loading a saved snapshot."""
        watcher_uuid = 'test-watcher-789'
        content = '<html><body>Test content</body></html>'
        timestamp = datetime.now(timezone.utc)

        file_path, _ = store.save_snapshot(watcher_uuid, content, timestamp)
        loaded_content = store.load_snapshot(file_path)

        assert loaded_content == content

    def test_load_nonexistent_snapshot_raises_error(self, store):
        """Test that loading nonexistent snapshot raises error."""
        with pytest.raises(FileNotFoundError):
            store.load_snapshot('/nonexistent/path.html')

    def test_content_hash_is_consistent(self, store):
        """Test that same content produces same hash."""
        watcher_uuid = 'test-watcher'
        content = '<html>Same content</html>'
        timestamp1 = datetime(2025, 1, 1, tzinfo=timezone.utc)
        timestamp2 = datetime(2025, 1, 2, tzinfo=timezone.utc)

        _, hash1 = store.save_snapshot(watcher_uuid, content, timestamp1)
        _, hash2 = store.save_snapshot(watcher_uuid, content, timestamp2)

        assert hash1 == hash2

    def test_different_content_different_hash(self, store):
        """Test that different content produces different hash."""
        watcher_uuid = 'test-watcher'
        content1 = '<html>Content A</html>'
        content2 = '<html>Content B</html>'
        timestamp = datetime.now(timezone.utc)

        _, hash1 = store.save_snapshot(watcher_uuid, content1, timestamp)
        _, hash2 = store.save_snapshot(watcher_uuid, content2, timestamp)

        assert hash1 != hash2

    def test_delete_old_snapshots(self, store):
        """Test deleting old snapshots."""
        watcher_uuid = 'test-watcher'
        content = '<html>Test</html>'

        # Create 5 snapshots
        for i in range(5):
            timestamp = datetime(2025, 1, i + 1, tzinfo=timezone.utc)
            store.save_snapshot(watcher_uuid, f'{content}{i}', timestamp)

        # Keep only 3
        deleted = store.delete_old_snapshots(watcher_uuid, keep_count=3)

        assert deleted == 2
        assert store.get_snapshot_count(watcher_uuid) == 3

    def test_delete_old_snapshots_nonexistent_watcher(self, store):
        """Test deleting snapshots for nonexistent watcher."""
        deleted = store.delete_old_snapshots('nonexistent-watcher')
        assert deleted == 0

    def test_get_snapshot_count(self, store):
        """Test getting snapshot count."""
        watcher_uuid = 'test-watcher'
        content = '<html>Test</html>'

        assert store.get_snapshot_count(watcher_uuid) == 0

        # Add 3 snapshots
        for i in range(3):
            timestamp = datetime(2025, 1, i + 1, tzinfo=timezone.utc)
            store.save_snapshot(watcher_uuid, content, timestamp)

        assert store.get_snapshot_count(watcher_uuid) == 3

    def test_snapshot_exists(self, store):
        """Test checking if snapshot exists."""
        watcher_uuid = 'test-watcher'
        content = '<html>Test</html>'
        timestamp = datetime.now(timezone.utc)

        file_path, _ = store.save_snapshot(watcher_uuid, content, timestamp)

        assert store.snapshot_exists(file_path) is True
        assert store.snapshot_exists('/nonexistent/path.html') is False


class TestDiffGenerator:
    """Tests for DiffGenerator."""

    @pytest.fixture
    def temp_storage(self):
        """Create temporary storage directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def diff_gen(self, temp_storage):
        """Create DiffGenerator instance."""
        return DiffGenerator(temp_storage)

    def test_generate_html_diff(self, diff_gen):
        """Test generating HTML diff."""
        old_content = '<html><body>Old content</body></html>'
        new_content = '<html><body>New content</body></html>'
        alert_uuid = 'test-alert-123'

        diff_path = diff_gen.generate_html_diff(
            old_content, new_content, alert_uuid
        )

        assert diff_path is not None
        assert Path(diff_path).exists()
        assert 'test-alert-123' in diff_path

    def test_html_diff_contains_both_versions(self, diff_gen):
        """Test that HTML diff contains both versions."""
        old_content = 'Line 1\nOld line\nLine 3'
        new_content = 'Line 1\nNew line\nLine 3'
        alert_uuid = 'test-alert-456'

        diff_path = diff_gen.generate_html_diff(
            old_content, new_content, alert_uuid
        )
        diff_html = Path(diff_path).read_text()

        assert 'Previous Version' in diff_html
        assert 'Current Version' in diff_html

    def test_generate_unified_diff(self, diff_gen):
        """Test generating unified diff."""
        old_content = 'Line 1\nOld line\nLine 3'
        new_content = 'Line 1\nNew line\nLine 3'

        diff = diff_gen.generate_unified_diff(old_content, new_content)

        assert diff is not None
        assert len(diff) > 0
        assert 'previous' in diff
        assert 'current' in diff

    def test_load_diff(self, diff_gen):
        """Test loading a generated diff."""
        old_content = '<html>Old</html>'
        new_content = '<html>New</html>'
        alert_uuid = 'test-alert-789'

        diff_path = diff_gen.generate_html_diff(
            old_content, new_content, alert_uuid
        )
        loaded_diff = diff_gen.load_diff(diff_path)

        assert loaded_diff is not None
        assert len(loaded_diff) > 0

    def test_load_nonexistent_diff_raises_error(self, diff_gen):
        """Test that loading nonexistent diff raises error."""
        with pytest.raises(FileNotFoundError):
            diff_gen.load_diff('/nonexistent/diff.html')

    def test_diff_exists(self, diff_gen):
        """Test checking if diff exists."""
        old_content = '<html>Old</html>'
        new_content = '<html>New</html>'
        alert_uuid = 'test-alert-exists'

        assert diff_gen.diff_exists(alert_uuid) is False

        diff_gen.generate_html_diff(old_content, new_content, alert_uuid)

        assert diff_gen.diff_exists(alert_uuid) is True

    def test_delete_diff(self, diff_gen):
        """Test deleting a diff file."""
        old_content = '<html>Old</html>'
        new_content = '<html>New</html>'
        alert_uuid = 'test-alert-delete'

        # Create diff
        diff_gen.generate_html_diff(old_content, new_content, alert_uuid)
        assert diff_gen.diff_exists(alert_uuid) is True

        # Delete diff
        deleted = diff_gen.delete_diff(alert_uuid)
        assert deleted is True
        assert diff_gen.diff_exists(alert_uuid) is False

    def test_delete_nonexistent_diff(self, diff_gen):
        """Test deleting nonexistent diff."""
        deleted = diff_gen.delete_diff('nonexistent-alert')
        assert deleted is False
