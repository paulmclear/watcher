"""Pydantic schemas for alerts."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from regsight.domain.entities import Alert
from regsight.domain.value_objects import AlertStatus, ComparisonStrategy


class SourceResponse(BaseModel):
    """Source response schema."""

    uuid: str
    title: str
    url: str
    description: Optional[str] = None

    class Config:
        from_attributes = True


class SnapshotResponse(BaseModel):
    """Snapshot response schema."""

    uuid: str
    timestamp: datetime
    content_hash: str

    class Config:
        from_attributes = True


class WatcherResponse(BaseModel):
    """Watcher response schema."""

    uuid: str
    source: SourceResponse
    comparison_strategy: ComparisonStrategy
    enabled: bool

    class Config:
        from_attributes = True


class AlertResponse(BaseModel):
    """Alert response schema."""

    uuid: str
    watcher: WatcherResponse
    old_snapshot: SnapshotResponse
    new_snapshot: SnapshotResponse
    status: AlertStatus
    assigned_to: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    modified_at: datetime

    @classmethod
    def from_domain(cls, alert: Alert) -> 'AlertResponse':
        """
        Create response from domain entity.

        Args:
            alert: Domain alert entity

        Returns:
            AlertResponse
        """
        return cls(
            uuid=alert.uuid,
            watcher=WatcherResponse(
                uuid=alert.watcher.uuid,
                source=SourceResponse(
                    uuid=alert.watcher.source.uuid,
                    title=alert.watcher.source.title,
                    url=alert.watcher.source.url,
                    description=alert.watcher.source.description,
                ),
                comparison_strategy=alert.watcher.comparison_strategy,
                enabled=alert.watcher.enabled,
            ),
            old_snapshot=SnapshotResponse(
                uuid=alert.old_snapshot.uuid,
                timestamp=alert.old_snapshot.timestamp,
                content_hash=alert.old_snapshot.content_hash,
            ),
            new_snapshot=SnapshotResponse(
                uuid=alert.new_snapshot.uuid,
                timestamp=alert.new_snapshot.timestamp,
                content_hash=alert.new_snapshot.content_hash,
            ),
            status=alert.status,
            assigned_to=alert.assigned_to,
            notes=alert.notes,
            created_at=alert.created_at,
            modified_at=alert.modified_at,
        )

    class Config:
        from_attributes = True


class AlertAssignRequest(BaseModel):
    """Request to assign alert."""

    assigned_to: str


class AlertCloseRequest(BaseModel):
    """Request to close alert."""

    notes: Optional[str] = None


class AlertStatusUpdateRequest(BaseModel):
    """Request to update alert status."""

    status: AlertStatus


class AlertListResponse(BaseModel):
    """Alert list response with pagination info."""

    alerts: list[AlertResponse]
    total: int
