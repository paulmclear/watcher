"""Repository implementations for database access."""

import hashlib
import json
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from regsight.domain.entities import Alert, Snapshot, Source, User, Watcher
from regsight.domain.exceptions import (
    SourceNotFoundError,
    WatcherNotFoundError,
)
from regsight.domain.value_objects import AlertStatus

from .models import (
    AlertModel,
    SnapshotModel,
    SourceModel,
    UserModel,
    WatcherModel,
)


def _compute_url_hash(url: str) -> str:
    """Compute SHA256 hash of URL for unique constraint."""
    return hashlib.sha256(url.encode('utf-8')).hexdigest()


class SourceRepository(ABC):
    """Abstract repository for Source entities."""

    @abstractmethod
    def get_by_id(self, source_id: int) -> Optional[Source]:
        """Get source by database ID."""
        pass

    @abstractmethod
    def get_by_uuid(self, uuid: str) -> Optional[Source]:
        """Get source by UUID."""
        pass

    @abstractmethod
    def get_by_url(self, url: str) -> Optional[Source]:
        """Get source by URL."""
        pass

    @abstractmethod
    def get_all(self) -> list[Source]:
        """Get all sources."""
        pass

    @abstractmethod
    def save(self, source: Source) -> Source:
        """Save source (create or update)."""
        pass

    @abstractmethod
    def delete(self, source_id: int) -> None:
        """Delete source by ID."""
        pass


class WatcherRepository(ABC):
    """Abstract repository for Watcher entities."""

    @abstractmethod
    def get_by_id(self, watcher_id: int) -> Optional[Watcher]:
        """Get watcher by database ID."""
        pass

    @abstractmethod
    def get_by_uuid(self, uuid: str) -> Optional[Watcher]:
        """Get watcher by UUID."""
        pass

    @abstractmethod
    def get_all_enabled(self) -> list[Watcher]:
        """Get all enabled watchers."""
        pass

    @abstractmethod
    def get_all(self) -> list[Watcher]:
        """Get all watchers."""
        pass

    @abstractmethod
    def save(self, watcher: Watcher) -> Watcher:
        """Save watcher (create or update)."""
        pass

    @abstractmethod
    def delete(self, watcher_id: int) -> None:
        """Delete watcher by ID."""
        pass


class SnapshotRepository(ABC):
    """Abstract repository for Snapshot entities."""

    @abstractmethod
    def get_by_id(self, snapshot_id: int) -> Optional[Snapshot]:
        """Get snapshot by database ID."""
        pass

    @abstractmethod
    def get_by_uuid(self, uuid: str) -> Optional[Snapshot]:
        """Get snapshot by UUID."""
        pass

    @abstractmethod
    def get_latest_for_source(
        self, source_id: int, before: Optional[datetime] = None
    ) -> Optional[Snapshot]:
        """Get the most recent snapshot for a source."""
        pass

    @abstractmethod
    def get_all_for_source(self, source_id: int) -> list[Snapshot]:
        """Get all snapshots for a source."""
        pass

    @abstractmethod
    def save(self, snapshot: Snapshot) -> Snapshot:
        """Save snapshot."""
        pass

    @abstractmethod
    def delete_old_snapshots(self, source_id: int, keep_count: int = 100) -> int:
        """Delete old snapshots, keeping only the most recent."""
        pass


class AlertRepository(ABC):
    """Abstract repository for Alert entities."""

    @abstractmethod
    def get_by_id(self, alert_id: int) -> Optional[Alert]:
        """Get alert by database ID."""
        pass

    @abstractmethod
    def get_by_uuid(self, uuid: str) -> Optional[Alert]:
        """Get alert by UUID."""
        pass

    @abstractmethod
    def get_by_status(self, status: AlertStatus) -> list[Alert]:
        """Get all alerts with a specific status."""
        pass

    @abstractmethod
    def get_by_watcher(self, watcher_id: int) -> list[Alert]:
        """Get all alerts for a specific watcher."""
        pass

    @abstractmethod
    def get_all(self) -> list[Alert]:
        """Get all alerts."""
        pass

    @abstractmethod
    def save(self, alert: Alert) -> Alert:
        """Save alert (create or update)."""
        pass


class UserRepository(ABC):
    """Abstract repository for User entities."""

    @abstractmethod
    def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by database ID."""
        pass

    @abstractmethod
    def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        pass

    @abstractmethod
    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        pass

    @abstractmethod
    def get_all(self) -> list[User]:
        """Get all users."""
        pass

    @abstractmethod
    def save(self, user: User) -> User:
        """Save user (create or update)."""
        pass


# SQL Implementations


class SQLSourceRepository(SourceRepository):
    """SQLAlchemy implementation of SourceRepository."""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, source_id: int) -> Optional[Source]:
        """Get source by database ID."""
        model = self.session.query(SourceModel).filter_by(id=source_id).first()
        return self._to_domain(model) if model else None

    def get_by_uuid(self, uuid: str) -> Optional[Source]:
        """Get source by UUID."""
        model = self.session.query(SourceModel).filter_by(uuid=uuid).first()
        return self._to_domain(model) if model else None

    def get_by_url(self, url: str) -> Optional[Source]:
        """Get source by URL hash."""
        url_hash = _compute_url_hash(url)
        model = self.session.query(SourceModel).filter_by(url_hash=url_hash).first()
        return self._to_domain(model) if model else None

    def get_all(self) -> list[Source]:
        """Get all sources."""
        models = self.session.query(SourceModel).all()
        return [self._to_domain(m) for m in models]

    def save(self, source: Source) -> Source:
        """Save source (create or update)."""
        if source.id:
            # Update existing
            model = self.session.query(SourceModel).filter_by(id=source.id).first()
            if not model:
                raise SourceNotFoundError(f'Source {source.id} not found')
            model.title = source.title
            model.url = source.url
            model.url_hash = _compute_url_hash(source.url)
            model.description = source.description
        else:
            # Create new
            model = self._to_model(source)
            self.session.add(model)

        self.session.flush()
        return self._to_domain(model)

    def delete(self, source_id: int) -> None:
        """Delete source by ID."""
        model = self.session.query(SourceModel).filter_by(id=source_id).first()
        if model:
            self.session.delete(model)

    def _to_domain(self, model: SourceModel) -> Source:
        """Convert ORM model to domain entity."""
        return Source(
            id=model.id,
            uuid=model.uuid,
            title=model.title,
            url=model.url,
            description=model.description,
            created_at=model.created_at,
        )

    def _to_model(self, source: Source) -> SourceModel:
        """Convert domain entity to ORM model."""
        return SourceModel(
            uuid=source.uuid,
            title=source.title,
            url=source.url,
            url_hash=_compute_url_hash(source.url),
            description=source.description,
            created_at=source.created_at,
        )


class SQLWatcherRepository(WatcherRepository):
    """SQLAlchemy implementation of WatcherRepository."""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, watcher_id: int) -> Optional[Watcher]:
        """Get watcher by database ID."""
        model = (
            self.session.query(WatcherModel)
            .options(joinedload(WatcherModel.source))
            .filter_by(id=watcher_id)
            .first()
        )
        return self._to_domain(model) if model else None

    def get_by_uuid(self, uuid: str) -> Optional[Watcher]:
        """Get watcher by UUID."""
        model = (
            self.session.query(WatcherModel)
            .options(joinedload(WatcherModel.source))
            .filter_by(uuid=uuid)
            .first()
        )
        return self._to_domain(model) if model else None

    def get_all_enabled(self) -> list[Watcher]:
        """Get all enabled watchers."""
        models = (
            self.session.query(WatcherModel)
            .options(joinedload(WatcherModel.source))
            .filter_by(enabled=True)
            .all()
        )
        return [self._to_domain(m) for m in models]

    def get_all(self) -> list[Watcher]:
        """Get all watchers."""
        models = (
            self.session.query(WatcherModel)
            .options(joinedload(WatcherModel.source))
            .all()
        )
        return [self._to_domain(m) for m in models]

    def save(self, watcher: Watcher) -> Watcher:
        """Save watcher (create or update)."""
        if watcher.id:
            # Update existing
            model = self.session.query(WatcherModel).filter_by(id=watcher.id).first()
            if not model:
                raise WatcherNotFoundError(f'Watcher {watcher.id} not found')
            model.source_id = watcher.source.id
            model.comparison_strategy = watcher.comparison_strategy
            model.enabled = watcher.enabled
            model.ignore_patterns = json.dumps(watcher.ignore_patterns)
            model.modified_at = datetime.now(timezone.utc)
            model.last_check = watcher.last_check
        else:
            # Create new
            model = self._to_model(watcher)
            self.session.add(model)

        self.session.flush()
        # Reload with source relationship eagerly loaded
        model = (
            self.session.query(WatcherModel)
            .options(joinedload(WatcherModel.source))
            .filter_by(id=model.id)
            .first()
        )
        return self._to_domain(model)

    def delete(self, watcher_id: int) -> None:
        """Delete watcher by ID."""
        model = self.session.query(WatcherModel).filter_by(id=watcher_id).first()
        if model:
            self.session.delete(model)

    def _to_domain(self, model: WatcherModel) -> Watcher:
        """Convert ORM model to domain entity."""
        source = Source(
            id=model.source.id,
            uuid=model.source.uuid,
            title=model.source.title,
            url=model.source.url,
            description=model.source.description,
            created_at=model.source.created_at,
        )

        ignore_patterns = (
            json.loads(model.ignore_patterns) if model.ignore_patterns else []
        )

        return Watcher(
            id=model.id,
            uuid=model.uuid,
            source=source,
            comparison_strategy=model.comparison_strategy,
            enabled=model.enabled,
            ignore_patterns=ignore_patterns,
            created_at=model.created_at,
            modified_at=model.modified_at or model.created_at,  # Fallback to created_at
            last_check=model.last_check,
        )

    def _to_model(self, watcher: Watcher) -> WatcherModel:
        """Convert domain entity to ORM model."""
        if not watcher.source.id:
            raise ValueError('Source must be saved before creating watcher')

        return WatcherModel(
            uuid=watcher.uuid,
            source_id=watcher.source.id,
            comparison_strategy=watcher.comparison_strategy,
            enabled=watcher.enabled,
            ignore_patterns=json.dumps(watcher.ignore_patterns),
            created_at=watcher.created_at,
            modified_at=watcher.modified_at,
            last_check=watcher.last_check,
        )


class SQLSnapshotRepository(SnapshotRepository):
    """SQLAlchemy implementation of SnapshotRepository."""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, snapshot_id: int) -> Optional[Snapshot]:
        """Get snapshot by database ID."""
        model = (
            self.session.query(SnapshotModel)
            .options(joinedload(SnapshotModel.source))
            .filter_by(id=snapshot_id)
            .first()
        )
        return self._to_domain(model) if model else None

    def get_by_uuid(self, uuid: str) -> Optional[Snapshot]:
        """Get snapshot by UUID."""
        model = (
            self.session.query(SnapshotModel)
            .options(joinedload(SnapshotModel.source))
            .filter_by(uuid=uuid)
            .first()
        )
        return self._to_domain(model) if model else None

    def get_latest_for_source(
        self, source_id: int, before: Optional[datetime] = None
    ) -> Optional[Snapshot]:
        """Get the most recent snapshot for a source."""
        query = (
            self.session.query(SnapshotModel)
            .options(joinedload(SnapshotModel.source))
            .filter_by(source_id=source_id)
        )

        if before:
            query = query.filter(SnapshotModel.timestamp < before)

        model = query.order_by(SnapshotModel.timestamp.desc()).first()
        return self._to_domain(model) if model else None

    def get_all_for_source(self, source_id: int) -> list[Snapshot]:
        """Get all snapshots for a source."""
        models = (
            self.session.query(SnapshotModel)
            .options(joinedload(SnapshotModel.source))
            .filter_by(source_id=source_id)
            .order_by(SnapshotModel.timestamp.desc())
            .all()
        )
        return [self._to_domain(m) for m in models]

    def save(self, snapshot: Snapshot) -> Snapshot:
        """Save snapshot."""
        if snapshot.id:
            # Snapshots are immutable, so update shouldn't happen
            raise ValueError('Snapshots are immutable and cannot be updated')
        else:
            # Create new
            model = self._to_model(snapshot)
            self.session.add(model)

        self.session.flush()
        # Reload with source relationship eagerly loaded
        model = (
            self.session.query(SnapshotModel)
            .options(joinedload(SnapshotModel.source))
            .filter_by(id=model.id)
            .first()
        )
        return self._to_domain(model)

    def delete_old_snapshots(self, source_id: int, keep_count: int = 100) -> int:
        """Delete old snapshots, keeping only the most recent."""
        # Get all snapshots for source, ordered by timestamp descending
        snapshots = (
            self.session.query(SnapshotModel)
            .filter_by(source_id=source_id)
            .order_by(SnapshotModel.timestamp.desc())
            .all()
        )

        # If we have more than keep_count, delete the extras
        if len(snapshots) > keep_count:
            to_delete = snapshots[keep_count:]
            for snapshot in to_delete:
                self.session.delete(snapshot)
            return len(to_delete)

        return 0

    def _to_domain(self, model: SnapshotModel) -> Snapshot:
        """Convert ORM model to domain entity."""
        source = Source(
            id=model.source.id,
            uuid=model.source.uuid,
            title=model.source.title,
            url=model.source.url,
            description=model.source.description,
            created_at=model.source.created_at,
        )

        return Snapshot(
            id=model.id,
            uuid=model.uuid,
            source=source,
            timestamp=model.timestamp,
            content_hash=model.content_hash,
            file_path=model.file_path,
        )

    def _to_model(self, snapshot: Snapshot) -> SnapshotModel:
        """Convert domain entity to ORM model."""
        if not snapshot.source.id:
            raise ValueError('Source must be saved before creating snapshot')

        return SnapshotModel(
            uuid=snapshot.uuid,
            source_id=snapshot.source.id,
            timestamp=snapshot.timestamp,
            content_hash=snapshot.content_hash,
            file_path=snapshot.file_path,
        )


class SQLAlertRepository(AlertRepository):
    """SQLAlchemy implementation of AlertRepository."""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, alert_id: int) -> Optional[Alert]:
        """Get alert by database ID."""
        model = (
            self.session.query(AlertModel)
            .options(
                joinedload(AlertModel.watcher).joinedload(WatcherModel.source),
                joinedload(AlertModel.old_snapshot).joinedload(SnapshotModel.source),
                joinedload(AlertModel.new_snapshot).joinedload(SnapshotModel.source),
            )
            .filter_by(id=alert_id)
            .first()
        )
        return self._to_domain(model) if model else None

    def get_by_uuid(self, uuid: str) -> Optional[Alert]:
        """Get alert by UUID."""
        model = (
            self.session.query(AlertModel)
            .options(
                joinedload(AlertModel.watcher).joinedload(WatcherModel.source),
                joinedload(AlertModel.old_snapshot).joinedload(SnapshotModel.source),
                joinedload(AlertModel.new_snapshot).joinedload(SnapshotModel.source),
            )
            .filter_by(uuid=uuid)
            .first()
        )
        return self._to_domain(model) if model else None

    def get_by_status(self, status: AlertStatus) -> list[Alert]:
        """Get all alerts with a specific status."""
        models = (
            self.session.query(AlertModel)
            .options(
                joinedload(AlertModel.watcher).joinedload(WatcherModel.source),
                joinedload(AlertModel.old_snapshot).joinedload(SnapshotModel.source),
                joinedload(AlertModel.new_snapshot).joinedload(SnapshotModel.source),
            )
            .filter_by(status=status)
            .order_by(AlertModel.created_at.desc())
            .all()
        )
        return [self._to_domain(m) for m in models]

    def get_by_watcher(self, watcher_id: int) -> list[Alert]:
        """Get all alerts for a specific watcher."""
        models = (
            self.session.query(AlertModel)
            .options(
                joinedload(AlertModel.watcher).joinedload(WatcherModel.source),
                joinedload(AlertModel.old_snapshot).joinedload(SnapshotModel.source),
                joinedload(AlertModel.new_snapshot).joinedload(SnapshotModel.source),
            )
            .filter_by(watcher_id=watcher_id)
            .order_by(AlertModel.created_at.desc())
            .all()
        )
        return [self._to_domain(m) for m in models]

    def get_all(self) -> list[Alert]:
        """Get all alerts."""
        models = (
            self.session.query(AlertModel)
            .options(
                joinedload(AlertModel.watcher).joinedload(WatcherModel.source),
                joinedload(AlertModel.old_snapshot).joinedload(SnapshotModel.source),
                joinedload(AlertModel.new_snapshot).joinedload(SnapshotModel.source),
            )
            .order_by(AlertModel.created_at.desc())
            .all()
        )
        return [self._to_domain(m) for m in models]

    def save(self, alert: Alert) -> Alert:
        """Save alert (create or update)."""
        if alert.id:
            # Update existing
            model = self.session.query(AlertModel).filter_by(id=alert.id).first()
            if not model:
                raise ValueError(f'Alert {alert.id} not found')
            model.status = alert.status
            model.assigned_to = alert.assigned_to
            model.notes = alert.notes
            model.modified_at = alert.modified_at
        else:
            # Create new
            model = self._to_model(alert)
            self.session.add(model)

        self.session.flush()
        # Reload with relationships
        self.session.refresh(model)
        return self._to_domain(model)

    def _to_domain(self, model: AlertModel) -> Alert:
        """Convert ORM model to domain entity."""
        # Convert watcher
        watcher_source = Source(
            id=model.watcher.source.id,
            uuid=model.watcher.source.uuid,
            title=model.watcher.source.title,
            url=model.watcher.source.url,
            description=model.watcher.source.description,
            created_at=model.watcher.source.created_at,
        )

        ignore_patterns = (
            json.loads(model.watcher.ignore_patterns)
            if model.watcher.ignore_patterns
            else []
        )

        watcher = Watcher(
            id=model.watcher.id,
            uuid=model.watcher.uuid,
            source=watcher_source,
            comparison_strategy=model.watcher.comparison_strategy,
            enabled=model.watcher.enabled,
            ignore_patterns=ignore_patterns,
            created_at=model.watcher.created_at,
        )

        # Convert old snapshot
        old_source = Source(
            id=model.old_snapshot.source.id,
            uuid=model.old_snapshot.source.uuid,
            title=model.old_snapshot.source.title,
            url=model.old_snapshot.source.url,
            description=model.old_snapshot.source.description,
            created_at=model.old_snapshot.source.created_at,
        )

        old_snapshot = Snapshot(
            id=model.old_snapshot.id,
            uuid=model.old_snapshot.uuid,
            source=old_source,
            timestamp=model.old_snapshot.timestamp,
            content_hash=model.old_snapshot.content_hash,
            file_path=model.old_snapshot.file_path,
        )

        # Convert new snapshot
        new_source = Source(
            id=model.new_snapshot.source.id,
            uuid=model.new_snapshot.source.uuid,
            title=model.new_snapshot.source.title,
            url=model.new_snapshot.source.url,
            description=model.new_snapshot.source.description,
            created_at=model.new_snapshot.source.created_at,
        )

        new_snapshot = Snapshot(
            id=model.new_snapshot.id,
            uuid=model.new_snapshot.uuid,
            source=new_source,
            timestamp=model.new_snapshot.timestamp,
            content_hash=model.new_snapshot.content_hash,
            file_path=model.new_snapshot.file_path,
        )

        return Alert(
            id=model.id,
            uuid=model.uuid,
            watcher=watcher,
            old_snapshot=old_snapshot,
            new_snapshot=new_snapshot,
            status=model.status,
            assigned_to=model.assigned_to,
            notes=model.notes,
            created_at=model.created_at,
            modified_at=model.modified_at,
        )

    def _to_model(self, alert: Alert) -> AlertModel:
        """Convert domain entity to ORM model."""
        if not alert.watcher.id:
            raise ValueError('Watcher must be saved before creating alert')
        if not alert.old_snapshot.id:
            raise ValueError('Old snapshot must be saved before creating alert')
        if not alert.new_snapshot.id:
            raise ValueError('New snapshot must be saved before creating alert')

        return AlertModel(
            uuid=alert.uuid,
            watcher_id=alert.watcher.id,
            old_snapshot_id=alert.old_snapshot.id,
            new_snapshot_id=alert.new_snapshot.id,
            status=alert.status,
            assigned_to=alert.assigned_to,
            notes=alert.notes,
            created_at=alert.created_at,
            modified_at=alert.modified_at,
        )


class SQLUserRepository(UserRepository):
    """SQLAlchemy implementation of UserRepository."""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by database ID."""
        model = self.session.query(UserModel).filter_by(id=user_id).first()
        return self._to_domain(model) if model else None

    def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        model = self.session.query(UserModel).filter_by(username=username).first()
        return self._to_domain(model) if model else None

    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        model = self.session.query(UserModel).filter_by(email=email).first()
        return self._to_domain(model) if model else None

    def get_all(self) -> list[User]:
        """Get all users."""
        models = self.session.query(UserModel).order_by(UserModel.username).all()
        return [self._to_domain(m) for m in models]

    def save(self, user: User) -> User:
        """Save user (create or update)."""
        if user.id:
            # Update existing
            model = self.session.query(UserModel).filter_by(id=user.id).first()
            if not model:
                raise ValueError(f'User {user.id} not found')
            model.username = user.username
            model.email = user.email
            model.password_hash = user.password_hash
            model.is_active = user.is_active
        else:
            # Create new
            model = self._to_model(user)
            self.session.add(model)

        self.session.flush()
        return self._to_domain(model)

    def _to_domain(self, model: UserModel) -> User:
        """Convert ORM model to domain entity."""
        return User(
            id=model.id,
            uuid=model.uuid,
            username=model.username,
            email=model.email,
            password_hash=model.password_hash,
            is_active=model.is_active,
            created_at=model.created_at,
        )

    def _to_model(self, user: User) -> UserModel:
        """Convert domain entity to ORM model."""
        return UserModel(
            uuid=user.uuid,
            username=user.username,
            email=user.email,
            password_hash=user.password_hash,
            is_active=user.is_active,
            created_at=user.created_at,
        )
