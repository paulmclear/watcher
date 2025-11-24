"""Tests for application services."""

from datetime import datetime, timezone
from unittest.mock import Mock

import pytest

from regsight.application.alert_service import AlertService
from regsight.application.watcher_service import WatcherService
from regsight.domain.entities import Alert, Snapshot, Source, Watcher
from regsight.domain.value_objects import AlertStatus, ComparisonStrategy


class TestAlertService:
    """Tests for AlertService."""

    @pytest.fixture
    def mock_alert_repo(self):
        """Create mock alert repository."""
        return Mock()

    @pytest.fixture
    def mock_watcher_repo(self):
        """Create mock watcher repository."""
        return Mock()

    @pytest.fixture
    def alert_service(self, mock_alert_repo, mock_watcher_repo):
        """Create AlertService instance."""
        return AlertService(alert_repo=mock_alert_repo, watcher_repo=mock_watcher_repo)

    @pytest.fixture
    def sample_watcher(self):
        """Create sample watcher."""
        source = Source(title='Test', url='https://example.com')
        return Watcher(source=source, comparison_strategy=ComparisonStrategy.HTML)

    @pytest.fixture
    def sample_snapshots(self, sample_watcher):
        """Create sample snapshots."""
        old = Snapshot(
            source=sample_watcher.source,
            timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc),
            content_hash='old_hash',
            file_path='/old.html',
        )
        new = Snapshot(
            source=sample_watcher.source,
            timestamp=datetime(2025, 1, 2, tzinfo=timezone.utc),
            content_hash='new_hash',
            file_path='/new.html',
        )
        return old, new

    def test_create_alert(
        self, alert_service, mock_alert_repo, sample_watcher, sample_snapshots
    ):
        """Test creating an alert."""
        old_snap, new_snap = sample_snapshots
        mock_alert_repo.save.return_value = Alert(
            watcher=sample_watcher,
            old_snapshot=old_snap,
            new_snapshot=new_snap,
        )

        alert = alert_service.create_alert(sample_watcher, old_snap, new_snap)

        assert alert is not None
        assert alert.status == AlertStatus.NOT_STARTED
        mock_alert_repo.save.assert_called_once()

    def test_get_pending_alerts(self, alert_service, mock_alert_repo):
        """Test getting pending alerts."""
        mock_alert_repo.get_by_status.return_value = []

        alerts = alert_service.get_pending_alerts()

        mock_alert_repo.get_by_status.assert_called_once_with(AlertStatus.NOT_STARTED)
        assert alerts == []

    def test_get_in_progress_alerts(self, alert_service, mock_alert_repo):
        """Test getting in-progress alerts."""
        mock_alert_repo.get_by_status.return_value = []

        alerts = alert_service.get_in_progress_alerts()

        mock_alert_repo.get_by_status.assert_called_once_with(AlertStatus.IN_PROGRESS)

    def test_get_alert_by_uuid(self, alert_service, mock_alert_repo):
        """Test getting alert by UUID."""
        mock_alert_repo.get_by_uuid.return_value = None

        alert = alert_service.get_alert_by_uuid('test-uuid')

        mock_alert_repo.get_by_uuid.assert_called_once_with('test-uuid')
        assert alert is None

    def test_assign_alert(
        self, alert_service, mock_alert_repo, sample_watcher, sample_snapshots
    ):
        """Test assigning an alert."""
        old_snap, new_snap = sample_snapshots
        mock_alert = Alert(
            watcher=sample_watcher,
            old_snapshot=old_snap,
            new_snapshot=new_snap,
        )

        mock_alert_repo.get_by_uuid.return_value = mock_alert
        mock_alert_repo.save.return_value = mock_alert

        alert = alert_service.assign_alert('alert-uuid', 'analyst@example.com')

        assert alert is not None
        assert alert.status == AlertStatus.IN_PROGRESS
        assert alert.assigned_to == 'analyst@example.com'
        mock_alert_repo.save.assert_called_once()

    def test_assign_nonexistent_alert(self, alert_service, mock_alert_repo):
        """Test assigning nonexistent alert returns None."""
        mock_alert_repo.get_by_uuid.return_value = None

        alert = alert_service.assign_alert('nonexistent', 'analyst@example.com')

        assert alert is None
        mock_alert_repo.save.assert_not_called()

    def test_close_alert(
        self, alert_service, mock_alert_repo, sample_watcher, sample_snapshots
    ):
        """Test closing an alert."""
        old_snap, new_snap = sample_snapshots
        mock_alert = Alert(
            watcher=sample_watcher,
            old_snapshot=old_snap,
            new_snapshot=new_snap,
        )
        mock_alert.mark_in_progress()

        mock_alert_repo.get_by_uuid.return_value = mock_alert
        mock_alert_repo.save.return_value = mock_alert

        alert = alert_service.close_alert('alert-uuid', notes='Reviewed')

        assert alert is not None
        assert alert.status == AlertStatus.CLOSED
        assert alert.notes == 'Reviewed'
        mock_alert_repo.save.assert_called_once()


class TestWatcherService:
    """Tests for WatcherService."""

    @pytest.fixture
    def mock_repos_and_services(self):
        """Create all mocked dependencies."""
        return {
            'watcher_repo': Mock(),
            'snapshot_repo': Mock(),
            'source_repo': Mock(),
            'alert_service': Mock(),
            'snapshot_store': Mock(),
            'http_fetcher': Mock(),
            'comparator_factory': Mock(),
        }

    @pytest.fixture
    def watcher_service(self, mock_repos_and_services):
        """Create WatcherService instance with mocks."""
        return WatcherService(**mock_repos_and_services)

    @pytest.fixture
    def sample_watcher(self):
        """Create sample watcher."""
        source = Source(id=1, title='Test Source', url='https://example.com/test')
        return Watcher(
            id=1,
            uuid='watcher-123',
            source=source,
            comparison_strategy=ComparisonStrategy.HTML,
            enabled=True,
        )

    def test_execute_watcher_disabled_returns_none(
        self, watcher_service, mock_repos_and_services, sample_watcher
    ):
        """Test that disabled watcher returns None."""
        sample_watcher.enabled = False
        mock_repos_and_services[
            'watcher_repo'
        ].get_by_uuid.return_value = sample_watcher

        result = watcher_service.execute_watcher('watcher-123')

        assert result is None
        mock_repos_and_services['http_fetcher'].fetch.assert_not_called()

    def test_execute_watcher_first_snapshot_no_alert(
        self, watcher_service, mock_repos_and_services, sample_watcher
    ):
        """Test first snapshot doesn't create alert."""
        mock_repos_and_services[
            'watcher_repo'
        ].get_by_uuid.return_value = sample_watcher
        mock_repos_and_services[
            'http_fetcher'
        ].fetch.return_value = '<html>Content</html>'
        mock_repos_and_services['snapshot_store'].save_snapshot.return_value = (
            '/path/snapshot.html',
            'hash123',
        )

        new_snapshot = Snapshot(
            id=1,
            source=sample_watcher.source,
            timestamp=datetime.now(timezone.utc),
            content_hash='hash123',
            file_path='/path/snapshot.html',
        )
        mock_repos_and_services['snapshot_repo'].save.return_value = new_snapshot
        mock_repos_and_services[
            'snapshot_repo'
        ].get_latest_for_source.return_value = None

        result = watcher_service.execute_watcher('watcher-123')

        assert result is None  # No previous snapshot, no alert

    def test_execute_watcher_identical_hash_no_alert(
        self, watcher_service, mock_repos_and_services, sample_watcher
    ):
        """Test identical hash doesn't create alert."""
        mock_repos_and_services[
            'watcher_repo'
        ].get_by_uuid.return_value = sample_watcher
        mock_repos_and_services[
            'http_fetcher'
        ].fetch.return_value = '<html>Content</html>'
        mock_repos_and_services['snapshot_store'].save_snapshot.return_value = (
            '/path/snapshot.html',
            'same_hash',
        )

        old_snapshot = Snapshot(
            id=1,
            source=sample_watcher.source,
            timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc),
            content_hash='same_hash',
            file_path='/path/old.html',
        )
        new_snapshot = Snapshot(
            id=2,
            source=sample_watcher.source,
            timestamp=datetime.now(timezone.utc),
            content_hash='same_hash',
            file_path='/path/snapshot.html',
        )

        mock_repos_and_services['snapshot_repo'].save.return_value = new_snapshot
        mock_repos_and_services[
            'snapshot_repo'
        ].get_latest_for_source.return_value = old_snapshot

        result = watcher_service.execute_watcher('watcher-123')

        assert result is None  # Same hash, no alert

    def test_execute_watcher_different_hash_creates_alert(
        self, watcher_service, mock_repos_and_services, sample_watcher
    ):
        """Test different hash with semantic diff creates alert."""
        mock_repos_and_services[
            'watcher_repo'
        ].get_by_uuid.return_value = sample_watcher
        mock_repos_and_services[
            'http_fetcher'
        ].fetch.return_value = '<html>New Content</html>'
        mock_repos_and_services['snapshot_store'].save_snapshot.return_value = (
            '/path/new.html',
            'new_hash',
        )

        old_snapshot = Snapshot(
            id=1,
            source=sample_watcher.source,
            timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc),
            content_hash='old_hash',
            file_path='/path/old.html',
        )
        new_snapshot = Snapshot(
            id=2,
            source=sample_watcher.source,
            timestamp=datetime.now(timezone.utc),
            content_hash='new_hash',
            file_path='/path/new.html',
        )

        mock_repos_and_services['snapshot_repo'].save.return_value = new_snapshot
        mock_repos_and_services[
            'snapshot_repo'
        ].get_latest_for_source.return_value = old_snapshot

        # Mock comparator to return different
        mock_comparator = Mock()
        mock_comparator.is_different.return_value = True
        mock_repos_and_services['comparator_factory'].get.return_value = mock_comparator

        mock_repos_and_services['snapshot_store'].load_snapshot.side_effect = [
            '<html>Old</html>',
            '<html>New Content</html>',
        ]

        mock_alert = Alert(
            watcher=sample_watcher,
            old_snapshot=old_snapshot,
            new_snapshot=new_snapshot,
        )
        mock_repos_and_services['alert_service'].create_alert.return_value = mock_alert

        result = watcher_service.execute_watcher('watcher-123')

        assert result is not None
        assert result == mock_alert
        mock_repos_and_services['alert_service'].create_alert.assert_called_once()

    def test_execute_all_enabled(
        self, watcher_service, mock_repos_and_services, sample_watcher
    ):
        """Test executing all enabled watchers."""
        mock_repos_and_services['watcher_repo'].get_all_enabled.return_value = [
            sample_watcher
        ]
        mock_repos_and_services[
            'watcher_repo'
        ].get_by_uuid.return_value = sample_watcher
        mock_repos_and_services[
            'http_fetcher'
        ].fetch.return_value = '<html>Content</html>'
        mock_repos_and_services['snapshot_store'].save_snapshot.return_value = (
            '/path/snapshot.html',
            'hash123',
        )
        mock_repos_and_services['snapshot_repo'].save.return_value = Snapshot(
            source=sample_watcher.source,
            timestamp=datetime.now(timezone.utc),
            content_hash='hash123',
            file_path='/path/snapshot.html',
        )
        mock_repos_and_services[
            'snapshot_repo'
        ].get_latest_for_source.return_value = None

        alerts = watcher_service.execute_all_enabled()

        assert isinstance(alerts, list)
        mock_repos_and_services['watcher_repo'].get_all_enabled.assert_called_once()
