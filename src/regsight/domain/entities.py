"""Domain entities for RegSight Watcher."""

from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from .value_objects import AlertStatus, ComparisonStrategy


class Source(BaseModel):
    """A regulatory document or webpage to monitor."""

    title: str
    url: str
    description: Optional[str] = None
    id: Optional[int] = None
    uuid: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator('url')
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate that URL is properly formed."""
        if not v.startswith(('http://', 'https://')):
            raise ValueError(f'Invalid URL: {v}')
        return v

    class Config:
        from_attributes = True


class Watcher(BaseModel):
    """Configuration for monitoring a source."""

    source: Source
    comparison_strategy: ComparisonStrategy
    enabled: bool = True
    ignore_patterns: list[str] = Field(default_factory=list)
    id: Optional[int] = None
    uuid: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    modified_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_check: Optional[datetime] = None

    @property
    def storage_key(self) -> str:
        """Generate consistent storage key for this watcher."""
        return f'watcher_{self.uuid}'

    class Config:
        from_attributes = True


class Snapshot(BaseModel):
    """A point-in-time capture of a source."""

    source: Source
    timestamp: datetime
    content_hash: str
    file_path: str
    id: Optional[int] = None
    uuid: str = Field(default_factory=lambda: str(uuid4()))

    def is_different_from(self, other: 'Snapshot') -> bool:
        """Compare content hashes."""
        return self.content_hash != other.content_hash

    class Config:
        from_attributes = True


class Alert(BaseModel):
    """An alert for detected changes."""

    watcher: Watcher
    old_snapshot: Snapshot
    new_snapshot: Snapshot
    status: AlertStatus = AlertStatus.NOT_STARTED
    assigned_to: Optional[str] = None
    notes: Optional[str] = None
    id: Optional[int] = None
    uuid: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    modified_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def mark_in_progress(self, assigned_to: Optional[str] = None) -> None:
        """Transition to in-progress state."""
        if self.status == AlertStatus.CLOSED:
            raise ValueError('Cannot reopen closed alert')
        self.status = AlertStatus.IN_PROGRESS
        if assigned_to:
            self.assigned_to = assigned_to
        self.modified_at = datetime.now(timezone.utc)

    def close(self, notes: Optional[str] = None) -> None:
        """Transition to closed state."""
        self.status = AlertStatus.CLOSED
        if notes:
            self.notes = notes
        self.modified_at = datetime.now(timezone.utc)

    class Config:
        from_attributes = True


class User(BaseModel):
    """System user (analyst)."""

    username: str
    email: str
    password_hash: str
    is_active: bool = True
    id: Optional[int] = None
    uuid: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        from_attributes = True
