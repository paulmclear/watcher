"""Alert service for managing alert lifecycle."""

from typing import Optional

from regsight.domain.entities import Alert, Snapshot, Watcher
from regsight.domain.value_objects import AlertStatus
from regsight.infrastructure.database.repositories import AlertRepository, WatcherRepository


class AlertService:
    """Manages alert lifecycle and operations."""

    def __init__(self, alert_repo: AlertRepository, watcher_repo: WatcherRepository):
        """
        Initialize alert service.

        Args:
            alert_repo: Repository for alert persistence
            watcher_repo: Repository for watcher access
        """
        self.alert_repo = alert_repo
        self.watcher_repo = watcher_repo

    def create_alert(
        self, watcher: Watcher, old_snapshot: Snapshot, new_snapshot: Snapshot
    ) -> Alert:
        """
        Create a new alert for detected changes.

        Args:
            watcher: Watcher that detected the change
            old_snapshot: Previous snapshot
            new_snapshot: New snapshot with changes

        Returns:
            Created alert
        """
        alert = Alert(
            watcher=watcher,
            old_snapshot=old_snapshot,
            new_snapshot=new_snapshot,
            status=AlertStatus.NOT_STARTED,
        )

        return self.alert_repo.save(alert)

    def get_pending_alerts(self) -> list[Alert]:
        """
        Get all pending (not started) alerts.

        Returns:
            List of pending alerts
        """
        return self.alert_repo.get_by_status(AlertStatus.NOT_STARTED)

    def get_in_progress_alerts(self) -> list[Alert]:
        """
        Get all in-progress alerts.

        Returns:
            List of in-progress alerts
        """
        return self.alert_repo.get_by_status(AlertStatus.IN_PROGRESS)

    def get_alert_by_uuid(self, uuid: str) -> Optional[Alert]:
        """
        Get alert by UUID.

        Args:
            uuid: Alert UUID

        Returns:
            Alert if found, None otherwise
        """
        return self.alert_repo.get_by_uuid(uuid)

    def assign_alert(self, alert_uuid: str, analyst_email: str) -> Optional[Alert]:
        """
        Assign alert to an analyst and mark as in progress.

        Args:
            alert_uuid: UUID of alert to assign
            analyst_email: Email of analyst to assign to

        Returns:
            Updated alert if found, None otherwise
        """
        alert = self.alert_repo.get_by_uuid(alert_uuid)
        if not alert:
            return None

        alert.mark_in_progress(assigned_to=analyst_email)
        return self.alert_repo.save(alert)

    def close_alert(
        self, alert_uuid: str, notes: Optional[str] = None
    ) -> Optional[Alert]:
        """
        Close an alert.

        Args:
            alert_uuid: UUID of alert to close
            notes: Optional notes about the resolution

        Returns:
            Updated alert if found, None otherwise
        """
        alert = self.alert_repo.get_by_uuid(alert_uuid)
        if not alert:
            return None

        alert.close(notes=notes)
        return self.alert_repo.save(alert)
