"""Integration tests for repository implementations."""

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from regsight.domain.entities import Alert, Snapshot, Source, User, Watcher
from regsight.domain.value_objects import AlertStatus, ComparisonStrategy
from regsight.infrastructure.database.models import Base
from regsight.infrastructure.database.repositories import (
    SQLAlertRepository,
    SQLSnapshotRepository,
    SQLSourceRepository,
    SQLUserRepository,
    SQLWatcherRepository,
)


@pytest.fixture
def db_session() -> Session:
    """Create a test database session."""
    # Use in-memory SQLite for tests
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)

    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    yield session

    session.close()


class TestSourceRepository:
    """Tests for SQLSourceRepository."""

    def test_create_source(self, db_session: Session):
        """Test creating a new source."""
        repo = SQLSourceRepository(db_session)

        source = Source(
            title='Test Source',
            url='https://example.com/regulation',
            description='Test description',
        )

        saved_source = repo.save(source)

        assert saved_source.id is not None
        assert saved_source.title == 'Test Source'
        assert saved_source.url == 'https://example.com/regulation'

    def test_get_source_by_id(self, db_session: Session):
        """Test retrieving a source by ID."""
        repo = SQLSourceRepository(db_session)

        source = Source(title='Test', url='https://example.com')
        saved = repo.save(source)
        db_session.commit()

        retrieved = repo.get_by_id(saved.id)

        assert retrieved is not None
        assert retrieved.id == saved.id
        assert retrieved.title == 'Test'

    def test_get_source_by_uuid(self, db_session: Session):
        """Test retrieving a source by UUID."""
        repo = SQLSourceRepository(db_session)

        source = Source(title='Test', url='https://example.com')
        saved = repo.save(source)
        db_session.commit()

        retrieved = repo.get_by_uuid(saved.uuid)

        assert retrieved is not None
        assert retrieved.uuid == saved.uuid

    def test_get_source_by_url(self, db_session: Session):
        """Test retrieving a source by URL."""
        repo = SQLSourceRepository(db_session)

        source = Source(title='Test', url='https://example.com/unique')
        saved = repo.save(source)
        db_session.commit()

        retrieved = repo.get_by_url('https://example.com/unique')

        assert retrieved is not None
        assert retrieved.url == 'https://example.com/unique'

    def test_get_all_sources(self, db_session: Session):
        """Test retrieving all sources."""
        repo = SQLSourceRepository(db_session)

        repo.save(Source(title='Source 1', url='https://example.com/1'))
        repo.save(Source(title='Source 2', url='https://example.com/2'))
        db_session.commit()

        all_sources = repo.get_all()

        assert len(all_sources) == 2

    def test_update_source(self, db_session: Session):
        """Test updating an existing source."""
        repo = SQLSourceRepository(db_session)

        source = Source(title='Original', url='https://example.com')
        saved = repo.save(source)
        db_session.commit()

        # Update title
        saved.title = 'Updated'
        updated = repo.save(saved)
        db_session.commit()

        retrieved = repo.get_by_id(saved.id)
        assert retrieved.title == 'Updated'

    def test_delete_source(self, db_session: Session):
        """Test deleting a source."""
        repo = SQLSourceRepository(db_session)

        source = Source(title='To Delete', url='https://example.com')
        saved = repo.save(source)
        db_session.commit()

        repo.delete(saved.id)
        db_session.commit()

        retrieved = repo.get_by_id(saved.id)
        assert retrieved is None


class TestWatcherRepository:
    """Tests for SQLWatcherRepository."""

    def test_create_watcher(self, db_session: Session):
        """Test creating a new watcher."""
        source_repo = SQLSourceRepository(db_session)
        watcher_repo = SQLWatcherRepository(db_session)

        source = source_repo.save(
            Source(title='Test Source', url='https://example.com')
        )
        db_session.commit()

        watcher = Watcher(
            source=source,
            comparison_strategy=ComparisonStrategy.MARKDOWN,
            enabled=True,
            ignore_patterns=['pattern1', 'pattern2'],
        )

        saved_watcher = watcher_repo.save(watcher)

        assert saved_watcher.id is not None
        assert saved_watcher.source.id == source.id
        assert saved_watcher.comparison_strategy == ComparisonStrategy.MARKDOWN
        assert saved_watcher.ignore_patterns == ['pattern1', 'pattern2']

    def test_get_watcher_by_uuid(self, db_session: Session):
        """Test retrieving a watcher by UUID."""
        source_repo = SQLSourceRepository(db_session)
        watcher_repo = SQLWatcherRepository(db_session)

        source = source_repo.save(Source(title='Test', url='https://example.com'))
        watcher = watcher_repo.save(
            Watcher(source=source, comparison_strategy=ComparisonStrategy.HTML)
        )
        db_session.commit()

        retrieved = watcher_repo.get_by_uuid(watcher.uuid)

        assert retrieved is not None
        assert retrieved.uuid == watcher.uuid

    def test_get_all_enabled_watchers(self, db_session: Session):
        """Test retrieving only enabled watchers."""
        source_repo = SQLSourceRepository(db_session)
        watcher_repo = SQLWatcherRepository(db_session)

        source1 = source_repo.save(Source(title='S1', url='https://example.com/1'))
        source2 = source_repo.save(Source(title='S2', url='https://example.com/2'))

        watcher_repo.save(
            Watcher(
                source=source1,
                comparison_strategy=ComparisonStrategy.HTML,
                enabled=True,
            )
        )
        watcher_repo.save(
            Watcher(
                source=source2,
                comparison_strategy=ComparisonStrategy.HTML,
                enabled=False,
            )
        )
        db_session.commit()

        enabled_watchers = watcher_repo.get_all_enabled()

        assert len(enabled_watchers) == 1
        assert enabled_watchers[0].enabled is True

    def test_update_watcher(self, db_session: Session):
        """Test updating a watcher."""
        source_repo = SQLSourceRepository(db_session)
        watcher_repo = SQLWatcherRepository(db_session)

        source = source_repo.save(Source(title='Test', url='https://example.com'))
        watcher = watcher_repo.save(
            Watcher(source=source, comparison_strategy=ComparisonStrategy.HTML)
        )
        db_session.commit()

        # Disable the watcher
        watcher.enabled = False
        updated = watcher_repo.save(watcher)
        db_session.commit()

        retrieved = watcher_repo.get_by_id(watcher.id)
        assert retrieved.enabled is False


class TestSnapshotRepository:
    """Tests for SQLSnapshotRepository."""

    def test_create_snapshot(self, db_session: Session):
        """Test creating a new snapshot."""
        source_repo = SQLSourceRepository(db_session)
        snapshot_repo = SQLSnapshotRepository(db_session)

        source = source_repo.save(Source(title='Test', url='https://example.com'))
        db_session.commit()

        snapshot = Snapshot(
            source=source,
            timestamp=datetime.now(timezone.utc),
            content_hash='abc123',
            file_path='/storage/snapshot.html',
        )

        saved_snapshot = snapshot_repo.save(snapshot)

        assert saved_snapshot.id is not None
        assert saved_snapshot.content_hash == 'abc123'

    def test_get_latest_snapshot_for_source(self, db_session: Session):
        """Test retrieving the latest snapshot for a source."""
        source_repo = SQLSourceRepository(db_session)
        snapshot_repo = SQLSnapshotRepository(db_session)

        source = source_repo.save(Source(title='Test', url='https://example.com'))
        db_session.commit()

        # Create multiple snapshots
        time1 = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        time2 = datetime(2025, 1, 2, 12, 0, 0, tzinfo=timezone.utc)
        time3 = datetime(2025, 1, 3, 12, 0, 0, tzinfo=timezone.utc)

        snapshot_repo.save(
            Snapshot(
                source=source,
                timestamp=time1,
                content_hash='hash1',
                file_path='/storage/1.html',
            )
        )
        snapshot_repo.save(
            Snapshot(
                source=source,
                timestamp=time2,
                content_hash='hash2',
                file_path='/storage/2.html',
            )
        )
        latest = snapshot_repo.save(
            Snapshot(
                source=source,
                timestamp=time3,
                content_hash='hash3',
                file_path='/storage/3.html',
            )
        )
        db_session.commit()

        retrieved = snapshot_repo.get_latest_for_source(source.id)

        assert retrieved is not None
        assert retrieved.content_hash == 'hash3'
        # SQLite doesn't preserve timezone, so compare without timezone
        assert retrieved.timestamp.replace(tzinfo=None) == time3.replace(
            tzinfo=None
        )

    def test_get_latest_snapshot_before_timestamp(self, db_session: Session):
        """Test retrieving latest snapshot before a specific timestamp."""
        source_repo = SQLSourceRepository(db_session)
        snapshot_repo = SQLSnapshotRepository(db_session)

        source = source_repo.save(Source(title='Test', url='https://example.com'))
        db_session.commit()

        time1 = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        time2 = datetime(2025, 1, 2, 12, 0, 0, tzinfo=timezone.utc)
        time3 = datetime(2025, 1, 3, 12, 0, 0, tzinfo=timezone.utc)

        snapshot_repo.save(
            Snapshot(
                source=source,
                timestamp=time1,
                content_hash='hash1',
                file_path='/1.html',
            )
        )
        snapshot_repo.save(
            Snapshot(
                source=source,
                timestamp=time2,
                content_hash='hash2',
                file_path='/2.html',
            )
        )
        snapshot_repo.save(
            Snapshot(
                source=source,
                timestamp=time3,
                content_hash='hash3',
                file_path='/3.html',
            )
        )
        db_session.commit()

        # Get latest before time3
        retrieved = snapshot_repo.get_latest_for_source(source.id, before=time3)

        assert retrieved is not None
        assert retrieved.content_hash == 'hash2'

    def test_delete_old_snapshots(self, db_session: Session):
        """Test deleting old snapshots while keeping recent ones."""
        source_repo = SQLSourceRepository(db_session)
        snapshot_repo = SQLSnapshotRepository(db_session)

        source = source_repo.save(Source(title='Test', url='https://example.com'))
        db_session.commit()

        # Create 5 snapshots
        for i in range(5):
            snapshot_repo.save(
                Snapshot(
                    source=source,
                    timestamp=datetime(2025, 1, i + 1, tzinfo=timezone.utc),
                    content_hash=f'hash{i}',
                    file_path=f'/{i}.html',
                )
            )
        db_session.commit()

        # Keep only 3 most recent
        deleted_count = snapshot_repo.delete_old_snapshots(source.id, keep_count=3)
        db_session.commit()

        assert deleted_count == 2

        remaining = snapshot_repo.get_all_for_source(source.id)
        assert len(remaining) == 3


class TestAlertRepository:
    """Tests for SQLAlertRepository."""

    def test_create_alert(self, db_session: Session):
        """Test creating a new alert."""
        source_repo = SQLSourceRepository(db_session)
        watcher_repo = SQLWatcherRepository(db_session)
        snapshot_repo = SQLSnapshotRepository(db_session)
        alert_repo = SQLAlertRepository(db_session)

        # Setup prerequisites
        source = source_repo.save(Source(title='Test', url='https://example.com'))
        watcher = watcher_repo.save(
            Watcher(source=source, comparison_strategy=ComparisonStrategy.HTML)
        )
        old_snap = snapshot_repo.save(
            Snapshot(
                source=source,
                timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc),
                content_hash='old',
                file_path='/old.html',
            )
        )
        new_snap = snapshot_repo.save(
            Snapshot(
                source=source,
                timestamp=datetime(2025, 1, 2, tzinfo=timezone.utc),
                content_hash='new',
                file_path='/new.html',
            )
        )
        db_session.commit()

        # Create alert
        alert = Alert(
            watcher=watcher, old_snapshot=old_snap, new_snapshot=new_snap
        )
        saved_alert = alert_repo.save(alert)

        assert saved_alert.id is not None
        assert saved_alert.status == AlertStatus.NOT_STARTED

    def test_get_alerts_by_status(self, db_session: Session):
        """Test retrieving alerts by status."""
        source_repo = SQLSourceRepository(db_session)
        watcher_repo = SQLWatcherRepository(db_session)
        snapshot_repo = SQLSnapshotRepository(db_session)
        alert_repo = SQLAlertRepository(db_session)

        # Setup
        source = source_repo.save(Source(title='Test', url='https://example.com'))
        watcher = watcher_repo.save(
            Watcher(source=source, comparison_strategy=ComparisonStrategy.HTML)
        )
        snap1 = snapshot_repo.save(
            Snapshot(
                source=source,
                timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc),
                content_hash='1',
                file_path='/1.html',
            )
        )
        snap2 = snapshot_repo.save(
            Snapshot(
                source=source,
                timestamp=datetime(2025, 1, 2, tzinfo=timezone.utc),
                content_hash='2',
                file_path='/2.html',
            )
        )
        db_session.commit()

        # Create alerts with different statuses
        alert1 = alert_repo.save(
            Alert(watcher=watcher, old_snapshot=snap1, new_snapshot=snap2)
        )
        alert2 = alert_repo.save(
            Alert(watcher=watcher, old_snapshot=snap1, new_snapshot=snap2)
        )
        db_session.commit()

        # Mark one as in progress
        alert1.mark_in_progress()
        alert_repo.save(alert1)
        db_session.commit()

        # Get pending alerts
        pending = alert_repo.get_by_status(AlertStatus.NOT_STARTED)
        in_progress = alert_repo.get_by_status(AlertStatus.IN_PROGRESS)

        assert len(pending) == 1
        assert len(in_progress) == 1

    def test_update_alert_status(self, db_session: Session):
        """Test updating alert status."""
        source_repo = SQLSourceRepository(db_session)
        watcher_repo = SQLWatcherRepository(db_session)
        snapshot_repo = SQLSnapshotRepository(db_session)
        alert_repo = SQLAlertRepository(db_session)

        # Setup
        source = source_repo.save(Source(title='Test', url='https://example.com'))
        watcher = watcher_repo.save(
            Watcher(source=source, comparison_strategy=ComparisonStrategy.HTML)
        )
        snap1 = snapshot_repo.save(
            Snapshot(
                source=source,
                timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc),
                content_hash='1',
                file_path='/1.html',
            )
        )
        snap2 = snapshot_repo.save(
            Snapshot(
                source=source,
                timestamp=datetime(2025, 1, 2, tzinfo=timezone.utc),
                content_hash='2',
                file_path='/2.html',
            )
        )
        db_session.commit()

        alert = alert_repo.save(
            Alert(watcher=watcher, old_snapshot=snap1, new_snapshot=snap2)
        )
        db_session.commit()

        # Update status
        alert.mark_in_progress(assigned_to='analyst@example.com')
        updated = alert_repo.save(alert)
        db_session.commit()

        retrieved = alert_repo.get_by_id(alert.id)
        assert retrieved.status == AlertStatus.IN_PROGRESS
        assert retrieved.assigned_to == 'analyst@example.com'


class TestUserRepository:
    """Tests for SQLUserRepository."""

    def test_create_user(self, db_session: Session):
        """Test creating a new user."""
        repo = SQLUserRepository(db_session)

        user = User(
            username='analyst1',
            email='analyst@example.com',
            password_hash='$2b$12$hashed',
        )

        saved_user = repo.save(user)

        assert saved_user.id is not None
        assert saved_user.username == 'analyst1'

    def test_get_user_by_username(self, db_session: Session):
        """Test retrieving a user by username."""
        repo = SQLUserRepository(db_session)

        user = repo.save(
            User(username='test', email='test@example.com', password_hash='hash')
        )
        db_session.commit()

        retrieved = repo.get_by_username('test')

        assert retrieved is not None
        assert retrieved.username == 'test'

    def test_get_user_by_email(self, db_session: Session):
        """Test retrieving a user by email."""
        repo = SQLUserRepository(db_session)

        user = repo.save(
            User(
                username='test',
                email='unique@example.com',
                password_hash='hash',
            )
        )
        db_session.commit()

        retrieved = repo.get_by_email('unique@example.com')

        assert retrieved is not None
        assert retrieved.email == 'unique@example.com'
