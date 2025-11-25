"""SQLAlchemy ORM models for database persistence."""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import declarative_base, relationship

from regsight.domain.value_objects import AlertStatus, ComparisonStrategy

Base = declarative_base()


class SourceModel(Base):
    """Database model for Source entity."""

    __tablename__ = 'sources'

    id = Column(Integer, primary_key=True)
    uuid = Column(String(36), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    url = Column(String(2000), nullable=False)
    url_hash = Column(String(64), nullable=False, unique=True)
    description = Column(Text)
    created_at = Column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    watchers = relationship('WatcherModel', back_populates='source')
    snapshots = relationship('SnapshotModel', back_populates='source')


class WatcherModel(Base):
    """Database model for Watcher entity."""

    __tablename__ = 'watchers'

    id = Column(Integer, primary_key=True)
    uuid = Column(String(36), unique=True, nullable=False, index=True)
    source_id = Column(Integer, ForeignKey('sources.id'), nullable=False)
    comparison_strategy = Column(Enum(ComparisonStrategy), nullable=False)
    enabled = Column(Boolean, default=True, nullable=False, index=True)
    ignore_patterns = Column(Text)  # JSON array stored as text
    created_at = Column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    modified_at = Column(
        DateTime, nullable=True, default=lambda: datetime.now(timezone.utc)
    )
    last_check = Column(DateTime, nullable=True)

    # Relationships
    source = relationship('SourceModel', back_populates='watchers')
    alerts = relationship('AlertModel', back_populates='watcher')


class SnapshotModel(Base):
    """Database model for Snapshot entity."""

    __tablename__ = 'snapshots'

    id = Column(Integer, primary_key=True)
    uuid = Column(String(36), unique=True, nullable=False, index=True)
    source_id = Column(Integer, ForeignKey('sources.id'), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    content_hash = Column(String(64), nullable=False)  # SHA256
    file_path = Column(String(500), nullable=False)

    # Relationships
    source = relationship('SourceModel', back_populates='snapshots')

    # Composite index for efficient queries
    __table_args__ = (Index('ix_snapshots_source_timestamp', 'source_id', 'timestamp'),)


class AlertModel(Base):
    """Database model for Alert entity."""

    __tablename__ = 'alerts'

    id = Column(Integer, primary_key=True)
    uuid = Column(String(36), unique=True, nullable=False, index=True)
    watcher_id = Column(Integer, ForeignKey('watchers.id'), nullable=False)
    old_snapshot_id = Column(Integer, ForeignKey('snapshots.id'), nullable=False)
    new_snapshot_id = Column(Integer, ForeignKey('snapshots.id'), nullable=False)
    status = Column(
        Enum(AlertStatus),
        nullable=False,
        default=AlertStatus.NOT_STARTED,
        index=True,
    )
    assigned_to = Column(String(100))
    notes = Column(Text)
    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    modified_at = Column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    watcher = relationship('WatcherModel', back_populates='alerts')
    old_snapshot = relationship('SnapshotModel', foreign_keys=[old_snapshot_id])
    new_snapshot = relationship('SnapshotModel', foreign_keys=[new_snapshot_id])


class UserModel(Base):
    """Database model for User entity."""

    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    uuid = Column(String(36), unique=True, nullable=False, index=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
