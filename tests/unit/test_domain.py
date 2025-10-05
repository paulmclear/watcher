"""Tests for domain entities and value objects."""

from datetime import datetime, timezone

import pytest

from regsight.domain.entities import Alert, Snapshot, Source, User, Watcher
from regsight.domain.value_objects import AlertStatus, ComparisonStrategy


class TestSource:
    """Tests for Source entity."""

    def test_source_creation(self):
        """Test creating a valid source."""
        source = Source(
            title='Test Source',
            url='https://example.com/regulation',
            description='A test regulatory source',
        )

        assert source.title == 'Test Source'
        assert source.url == 'https://example.com/regulation'
        assert source.description == 'A test regulatory source'
        assert source.uuid is not None
        assert source.created_at is not None

    def test_source_requires_valid_url(self):
        """Test that source requires a valid HTTP/HTTPS URL."""
        with pytest.raises(ValueError, match='Invalid URL'):
            Source(title='Test', url='invalid-url')

        with pytest.raises(ValueError, match='Invalid URL'):
            Source(title='Test', url='ftp://example.com')

    def test_source_accepts_http_and_https(self):
        """Test that both HTTP and HTTPS URLs are accepted."""
        http_source = Source(title='HTTP Source', url='http://example.com')
        https_source = Source(title='HTTPS Source', url='https://example.com')

        assert http_source.url == 'http://example.com'
        assert https_source.url == 'https://example.com'

    def test_source_without_description(self):
        """Test that description is optional."""
        source = Source(title='Test', url='https://example.com')
        assert source.description is None


class TestWatcher:
    """Tests for Watcher entity."""

    def test_watcher_creation(self, sample_source: Source):
        """Test creating a valid watcher."""
        watcher = Watcher(
            source=sample_source,
            comparison_strategy=ComparisonStrategy.MARKDOWN,
            enabled=True,
            ignore_patterns=['pattern1', 'pattern2'],
        )

        assert watcher.source == sample_source
        assert watcher.comparison_strategy == ComparisonStrategy.MARKDOWN
        assert watcher.enabled is True
        assert watcher.ignore_patterns == ['pattern1', 'pattern2']
        assert watcher.uuid is not None

    def test_watcher_generates_storage_key(self, sample_source: Source):
        """Test that watcher generates a storage key."""
        watcher = Watcher(
            source=sample_source, comparison_strategy=ComparisonStrategy.HTML
        )

        assert watcher.storage_key.startswith('watcher_')
        assert len(watcher.storage_key) > 10  # UUID appended

    def test_watcher_defaults(self, sample_source: Source):
        """Test watcher default values."""
        watcher = Watcher(
            source=sample_source, comparison_strategy=ComparisonStrategy.HTML
        )

        assert watcher.enabled is True
        assert watcher.ignore_patterns == []

    def test_watcher_can_be_disabled(self, sample_source: Source):
        """Test that watcher can be created as disabled."""
        watcher = Watcher(
            source=sample_source,
            comparison_strategy=ComparisonStrategy.HTML,
            enabled=False,
        )

        assert watcher.enabled is False


class TestSnapshot:
    """Tests for Snapshot entity."""

    def test_snapshot_creation(self, sample_source: Source):
        """Test creating a valid snapshot."""
        timestamp = datetime.now(timezone.utc)
        snapshot = Snapshot(
            source=sample_source,
            timestamp=timestamp,
            content_hash='abc123',
            file_path='/storage/snapshot.html',
        )

        assert snapshot.source == sample_source
        assert snapshot.timestamp == timestamp
        assert snapshot.content_hash == 'abc123'
        assert snapshot.file_path == '/storage/snapshot.html'

    def test_snapshot_comparison(self, sample_source: Source):
        """Test comparing snapshots by content hash."""
        timestamp = datetime.now(timezone.utc)

        snapshot1 = Snapshot(
            source=sample_source,
            timestamp=timestamp,
            content_hash='hash1',
            file_path='/storage/snapshot1.html',
        )

        snapshot2 = Snapshot(
            source=sample_source,
            timestamp=timestamp,
            content_hash='hash2',
            file_path='/storage/snapshot2.html',
        )

        snapshot3 = Snapshot(
            source=sample_source,
            timestamp=timestamp,
            content_hash='hash1',
            file_path='/storage/snapshot3.html',
        )

        assert snapshot1.is_different_from(snapshot2) is True
        assert snapshot1.is_different_from(snapshot3) is False


class TestAlert:
    """Tests for Alert entity."""

    def test_alert_creation(self, sample_alert: Alert):
        """Test creating a valid alert."""
        assert sample_alert.watcher is not None
        assert sample_alert.old_snapshot is not None
        assert sample_alert.new_snapshot is not None
        assert sample_alert.status == AlertStatus.NOT_STARTED
        assert sample_alert.assigned_to is None
        assert sample_alert.notes is None

    def test_alert_lifecycle_transitions(self, sample_alert: Alert):
        """Test alert status transitions."""
        # Initial state
        assert sample_alert.status == AlertStatus.NOT_STARTED

        # Mark in progress
        sample_alert.mark_in_progress(assigned_to='analyst@example.com')
        assert sample_alert.status == AlertStatus.IN_PROGRESS
        assert sample_alert.assigned_to == 'analyst@example.com'

        # Close alert
        sample_alert.close(notes='Reviewed - no action needed')
        assert sample_alert.status == AlertStatus.CLOSED
        assert sample_alert.notes == 'Reviewed - no action needed'

    def test_alert_cannot_reopen_closed(self, sample_alert: Alert):
        """Test that closed alerts cannot be reopened."""
        sample_alert.close(notes='Done')

        with pytest.raises(ValueError, match='Cannot reopen closed alert'):
            sample_alert.mark_in_progress()

    def test_alert_in_progress_without_assignment(self, sample_alert: Alert):
        """Test marking alert in progress without assignment."""
        sample_alert.mark_in_progress()
        assert sample_alert.status == AlertStatus.IN_PROGRESS
        assert sample_alert.assigned_to is None

    def test_alert_close_without_notes(self, sample_alert: Alert):
        """Test closing alert without notes."""
        sample_alert.close()
        assert sample_alert.status == AlertStatus.CLOSED
        assert sample_alert.notes is None

    def test_alert_modified_timestamp_updates(self, sample_alert: Alert):
        """Test that modified_at updates on state changes."""
        original_modified = sample_alert.modified_at

        # Wait a tiny bit to ensure timestamp differs
        import time

        time.sleep(0.01)

        sample_alert.mark_in_progress()
        assert sample_alert.modified_at > original_modified


class TestUser:
    """Tests for User entity."""

    def test_user_creation(self):
        """Test creating a valid user."""
        user = User(
            username='analyst1',
            email='analyst@example.com',
            password_hash='$2b$12$hashed_password',
        )

        assert user.username == 'analyst1'
        assert user.email == 'analyst@example.com'
        assert user.password_hash == '$2b$12$hashed_password'
        assert user.is_active is True
        assert user.uuid is not None

    def test_user_can_be_inactive(self):
        """Test creating an inactive user."""
        user = User(
            username='analyst2',
            email='analyst2@example.com',
            password_hash='hash',
            is_active=False,
        )

        assert user.is_active is False


class TestComparisonStrategy:
    """Tests for ComparisonStrategy value object."""

    def test_comparison_strategy_values(self):
        """Test that all comparison strategies are defined."""
        assert ComparisonStrategy.HTML.value == 'html'
        assert ComparisonStrategy.MARKDOWN.value == 'markdown'
        assert ComparisonStrategy.TEXT.value == 'text'

    def test_comparison_strategy_is_string(self):
        """Test that comparison strategy can be used as string."""
        strategy = ComparisonStrategy.MARKDOWN
        assert strategy.value == 'markdown'


class TestAlertStatus:
    """Tests for AlertStatus value object."""

    def test_alert_status_values(self):
        """Test that all alert statuses are defined."""
        assert AlertStatus.NOT_STARTED.value == 'not_started'
        assert AlertStatus.IN_PROGRESS.value == 'in_progress'
        assert AlertStatus.CLOSED.value == 'closed'

    def test_alert_status_is_string(self):
        """Test that alert status can be used as string."""
        status = AlertStatus.IN_PROGRESS
        assert status.value == 'in_progress'
