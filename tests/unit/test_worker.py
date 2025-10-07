"""Unit tests for worker module."""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest

from regsight.worker import WorkerHealth, execute_all_watchers


class TestWorkerHealth:
    """Tests for WorkerHealth class."""

    def test_initial_state(self):
        """Test initial health state."""
        health = WorkerHealth()

        assert health.last_run is None
        assert health.last_success is None
        assert health.last_error is None
        assert health.total_runs == 0
        assert health.successful_runs == 0
        assert health.failed_runs == 0
        assert health.is_healthy() is True

    def test_record_success(self):
        """Test recording successful run."""
        health = WorkerHealth()

        health.record_success()

        assert health.last_run is not None
        assert health.last_success is not None
        assert health.last_error is None
        assert health.total_runs == 1
        assert health.successful_runs == 1
        assert health.failed_runs == 0
        assert health.is_healthy() is True

    def test_record_failure(self):
        """Test recording failed run."""
        health = WorkerHealth()

        health.record_failure('Test error')

        assert health.last_run is not None
        assert health.last_success is None
        assert health.last_error == 'Test error'
        assert health.total_runs == 1
        assert health.successful_runs == 0
        assert health.failed_runs == 1

    def test_is_healthy_after_multiple_successes(self):
        """Test health after multiple successful runs."""
        health = WorkerHealth()

        health.record_success()
        health.record_success()
        health.record_success()

        assert health.is_healthy() is True
        assert health.successful_runs == 3
        assert health.failed_runs == 0

    def test_is_unhealthy_with_low_success_rate(self):
        """Test unhealthy status with low success rate."""
        health = WorkerHealth()

        # 1 success, 9 failures = 10% success rate
        health.record_success()
        for _ in range(9):
            health.record_failure('Error')

        assert health.is_healthy() is False
        assert health.total_runs == 10
        assert health.successful_runs / health.total_runs == 0.1

    def test_is_unhealthy_with_old_last_run(self):
        """Test unhealthy status when last run is too old."""
        health = WorkerHealth()

        # Simulate old last run (26 hours ago)
        health.last_run = datetime.now(timezone.utc) - timedelta(hours=26)
        health.total_runs = 1

        assert health.is_healthy() is False

    def test_get_status(self):
        """Test getting health status as dict."""
        health = WorkerHealth()

        health.record_success()
        health.record_failure('Test error')

        status = health.get_status()

        assert 'started_at' in status
        assert 'last_run' in status
        assert 'last_success' in status
        assert status['last_error'] == 'Test error'
        assert status['total_runs'] == 2
        assert status['successful_runs'] == 1
        assert status['failed_runs'] == 1
        assert 'is_healthy' in status
        assert 'uptime_seconds' in status


class TestExecuteAllWatchers:
    """Tests for execute_all_watchers function."""

    @patch('regsight.worker.AlertService')
    @patch('regsight.worker.ComparatorFactory')
    @patch('regsight.worker.get_db_session')
    @patch('regsight.worker.WatcherService')
    def test_execute_all_watchers_success(
        self, mock_service_class, mock_db_session, mock_comparator, mock_alert_service
    ):
        """Test successful execution of all watchers."""
        # Setup mocks
        mock_db = MagicMock()
        mock_db_session.return_value.__enter__.return_value = mock_db

        mock_service = MagicMock()
        mock_service.execute_all_enabled.return_value = ['alert1', 'alert2']
        mock_service_class.return_value = mock_service

        # Execute
        alerts = execute_all_watchers()

        # Verify
        assert len(alerts) == 2
        assert alerts == ['alert1', 'alert2']
        mock_service.execute_all_enabled.assert_called_once()

    @patch('regsight.worker.AlertService')
    @patch('regsight.worker.ComparatorFactory')
    @patch('regsight.worker.get_db_session')
    @patch('regsight.worker.WatcherService')
    def test_execute_all_watchers_failure(
        self, mock_service_class, mock_db_session, mock_comparator, mock_alert_service
    ):
        """Test execution with service failure."""
        # Setup mocks
        mock_db = MagicMock()
        mock_db_session.return_value.__enter__.return_value = mock_db

        mock_service = MagicMock()
        mock_service.execute_all_enabled.side_effect = Exception('Test error')
        mock_service_class.return_value = mock_service

        # Execute and verify exception is raised
        with pytest.raises(Exception, match='Test error'):
            execute_all_watchers()

    @patch('regsight.worker.AlertService')
    @patch('regsight.worker.ComparatorFactory')
    @patch('regsight.worker.get_db_session')
    @patch('regsight.worker.WatcherService')
    def test_execute_all_watchers_no_alerts(
        self, mock_service_class, mock_db_session, mock_comparator, mock_alert_service
    ):
        """Test execution with no alerts created."""
        # Setup mocks
        mock_db = MagicMock()
        mock_db_session.return_value.__enter__.return_value = mock_db

        mock_service = MagicMock()
        mock_service.execute_all_enabled.return_value = []
        mock_service_class.return_value = mock_service

        # Execute
        alerts = execute_all_watchers()

        # Verify
        assert len(alerts) == 0
        assert alerts == []
        mock_service.execute_all_enabled.assert_called_once()
