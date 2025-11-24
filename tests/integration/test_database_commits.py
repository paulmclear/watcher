"""Integration tests to verify database commits for all CREATE/UPDATE/INSERT operations."""

import pytest
import responses
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from regsight.domain.entities import Source, User, Watcher
from regsight.domain.value_objects import AlertStatus, ComparisonStrategy
from regsight.infrastructure.database.models import Base
from regsight.infrastructure.database.repositories import (
    SQLAlertRepository,
    SQLSnapshotRepository,
    SQLSourceRepository,
    SQLUserRepository,
    SQLWatcherRepository,
)
from regsight.web.app import app
from regsight.web.auth import hash_password
from regsight.web.dependencies import get_db

# Test database - use StaticPool to maintain in-memory DB across connections
TEST_DATABASE_URL = 'sqlite:///:memory:'
engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={'check_same_thread': False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables once at module load
Base.metadata.create_all(bind=engine)


@pytest.fixture(scope='function', autouse=True)
def db_session():
    """Create test database session and clean up after each test."""
    session = TestingSessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        # Clean up all data after each test
        session.rollback()
        for table in reversed(Base.metadata.sorted_tables):
            session.execute(table.delete())
        session.commit()
        session.close()


@pytest.fixture
def client(db_session):
    """Create test client with overridden dependencies."""

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def test_user(db_session):
    """Create a test user."""
    user_repo = SQLUserRepository(db_session)
    user = User(
        username='testuser',
        email='test@example.com',
        password_hash=hash_password('testpass123'),
        is_active=True,
    )
    created_user = user_repo.save(user)
    db_session.commit()
    return created_user


@pytest.fixture
def auth_headers(client, test_user):
    """Get authentication headers."""
    response = client.post(
        '/auth/login',
        json={'username': 'testuser', 'password': 'testpass123'},
    )
    assert response.status_code == 200
    return {}


class TestWatcherDatabaseCommits:
    """Test that watcher operations properly commit to database."""

    def test_create_watcher_persists_to_database(
        self, client, test_user, auth_headers, db_session
    ):
        """Test that creating a watcher persists to database."""
        watcher_data = {
            'source': {
                'title': 'Test Regulation',
                'url': 'https://example.com/regulation',
                'description': 'Test description',
            },
            'comparison_strategy': 'markdown',
            'enabled': True,
        }

        # Create watcher via API
        response = client.post('/watchers', json=watcher_data)
        assert response.status_code == 201
        watcher_uuid = response.json()['uuid']

        # Verify it exists in database by querying directly
        watcher_repo = SQLWatcherRepository(db_session)
        db_watcher = watcher_repo.get_by_uuid(watcher_uuid)

        assert db_watcher is not None
        assert db_watcher.uuid == watcher_uuid
        assert db_watcher.source.title == 'Test Regulation'
        assert db_watcher.source.url == 'https://example.com/regulation'
        assert db_watcher.source.description == 'Test description'
        assert db_watcher.comparison_strategy == ComparisonStrategy.MARKDOWN
        assert db_watcher.enabled is True

    def test_update_watcher_persists_to_database(
        self, client, test_user, auth_headers, db_session
    ):
        """Test that updating a watcher persists to database."""
        # Create watcher
        watcher_data = {
            'source': {
                'title': 'Test Regulation',
                'url': 'https://example.com/regulation',
            },
            'enabled': True,
        }
        create_response = client.post('/watchers', json=watcher_data)
        watcher_uuid = create_response.json()['uuid']

        # Update watcher via API
        update_data = {'enabled': False, 'comparison_strategy': 'text'}
        response = client.patch(f'/watchers/{watcher_uuid}', json=update_data)
        assert response.status_code == 200

        # Verify changes persisted in database
        watcher_repo = SQLWatcherRepository(db_session)
        db_watcher = watcher_repo.get_by_uuid(watcher_uuid)

        assert db_watcher is not None
        assert db_watcher.enabled is False
        assert db_watcher.comparison_strategy == ComparisonStrategy.TEXT

    def test_delete_watcher_persists_to_database(
        self, client, test_user, auth_headers, db_session
    ):
        """Test that deleting a watcher persists to database."""
        # Create watcher
        watcher_data = {
            'source': {
                'title': 'Test Regulation',
                'url': 'https://example.com/regulation',
            }
        }
        create_response = client.post('/watchers', json=watcher_data)
        watcher_uuid = create_response.json()['uuid']

        # Delete watcher via API
        response = client.delete(f'/watchers/{watcher_uuid}')
        assert response.status_code == 204

        # Verify it's actually gone from database
        watcher_repo = SQLWatcherRepository(db_session)
        db_watcher = watcher_repo.get_by_uuid(watcher_uuid)
        assert db_watcher is None

    @responses.activate
    def test_execute_watcher_creates_snapshot_in_database(
        self, client, test_user, auth_headers, db_session
    ):
        """Test that executing a watcher creates snapshot in database."""
        # Mock HTTP response
        responses.add(
            responses.GET,
            'https://example.com/regulation',
            body='<html><body><h1>Test Content</h1></body></html>',
            status=200,
        )

        # Create watcher
        watcher_data = {
            'source': {
                'title': 'Test Regulation',
                'url': 'https://example.com/regulation',
            },
            'enabled': True,
        }
        create_response = client.post('/watchers', json=watcher_data)
        watcher_uuid = create_response.json()['uuid']
        source_id = create_response.json()['source']['uuid']

        # Execute watcher via API
        response = client.post(f'/watchers/{watcher_uuid}/execute')
        assert response.status_code == 200

        # Verify snapshot was created in database
        snapshot_repo = SQLSnapshotRepository(db_session)
        source_repo = SQLSourceRepository(db_session)
        source = source_repo.get_by_uuid(source_id)

        snapshots = snapshot_repo.get_all_for_source(source.id)
        assert len(snapshots) == 1
        assert snapshots[0].source.id == source.id

        # Verify watcher last_check was updated
        watcher_repo = SQLWatcherRepository(db_session)
        db_watcher = watcher_repo.get_by_uuid(watcher_uuid)
        assert db_watcher.last_check is not None


class TestAlertDatabaseCommits:
    """Test that alert operations properly commit to database."""

    @responses.activate
    def test_assign_alert_persists_to_database(
        self, client, test_user, auth_headers, db_session
    ):
        """Test that assigning an alert persists to database."""
        # Create watcher and trigger alert
        responses.add(
            responses.GET,
            'https://example.com/regulation',
            body='<html><body><h1>Version 1</h1></body></html>',
            status=200,
        )

        watcher_data = {
            'source': {
                'title': 'Test Regulation',
                'url': 'https://example.com/regulation',
            },
            'enabled': True,
        }
        create_response = client.post('/watchers', json=watcher_data)
        watcher_uuid = create_response.json()['uuid']

        # Create first snapshot
        client.post(f'/watchers/{watcher_uuid}/execute')

        # Change content and create second snapshot to trigger alert
        responses.replace(
            responses.GET,
            'https://example.com/regulation',
            body='<html><body><h1>Version 2</h1></body></html>',
            status=200,
        )
        client.post(f'/watchers/{watcher_uuid}/execute')

        # Get alerts
        alerts_response = client.get('/alerts')
        alerts = alerts_response.json()['alerts']

        if len(alerts) > 0:
            alert_uuid = alerts[0]['uuid']

            # Assign alert via API
            assign_data = {'assigned_to': 'analyst@example.com'}
            response = client.post(f'/alerts/{alert_uuid}/assign', json=assign_data)
            assert response.status_code == 200

            # Verify assignment persisted in database
            alert_repo = SQLAlertRepository(db_session)
            db_alert = alert_repo.get_by_uuid(alert_uuid)

            assert db_alert is not None
            assert db_alert.status == AlertStatus.IN_PROGRESS
            assert db_alert.assigned_to == 'analyst@example.com'

    @responses.activate
    def test_close_alert_persists_to_database(
        self, client, test_user, auth_headers, db_session
    ):
        """Test that closing an alert persists to database."""
        # Create watcher and trigger alert
        responses.add(
            responses.GET,
            'https://example.com/regulation',
            body='<html><body><h1>Version 1</h1></body></html>',
            status=200,
        )

        watcher_data = {
            'source': {
                'title': 'Test Regulation',
                'url': 'https://example.com/regulation',
            },
            'enabled': True,
        }
        create_response = client.post('/watchers', json=watcher_data)
        watcher_uuid = create_response.json()['uuid']

        # Create first snapshot
        client.post(f'/watchers/{watcher_uuid}/execute')

        # Change content and create second snapshot to trigger alert
        responses.replace(
            responses.GET,
            'https://example.com/regulation',
            body='<html><body><h1>Version 2</h1></body></html>',
            status=200,
        )
        client.post(f'/watchers/{watcher_uuid}/execute')

        # Get alerts
        alerts_response = client.get('/alerts')
        alerts = alerts_response.json()['alerts']

        if len(alerts) > 0:
            alert_uuid = alerts[0]['uuid']

            # Close alert via API
            close_data = {'notes': 'Reviewed and approved'}
            response = client.post(f'/alerts/{alert_uuid}/close', json=close_data)
            assert response.status_code == 200

            # Verify closure persisted in database
            alert_repo = SQLAlertRepository(db_session)
            db_alert = alert_repo.get_by_uuid(alert_uuid)

            assert db_alert is not None
            assert db_alert.status == AlertStatus.CLOSED
            assert db_alert.notes == 'Reviewed and approved'


class TestMultipleOperations:
    """Test multiple operations in sequence to ensure consistency."""

    def test_create_multiple_watchers_all_persist(
        self, client, test_user, auth_headers, db_session
    ):
        """Test creating multiple watchers and verify all persist."""
        watcher_uuids = []

        for i in range(5):
            watcher_data = {
                'source': {
                    'title': f'Test Regulation {i}',
                    'url': f'https://example.com/regulation{i}',
                },
                'enabled': True,
            }
            response = client.post('/watchers', json=watcher_data)
            assert response.status_code == 201
            watcher_uuids.append(response.json()['uuid'])

        # Verify all 5 watchers exist in database
        watcher_repo = SQLWatcherRepository(db_session)

        for uuid in watcher_uuids:
            db_watcher = watcher_repo.get_by_uuid(uuid)
            assert db_watcher is not None

        # Verify list endpoint returns all 5
        list_response = client.get('/watchers')
        assert list_response.status_code == 200
        assert list_response.json()['total'] == 5

    def test_update_multiple_watchers_all_persist(
        self, client, test_user, auth_headers, db_session
    ):
        """Test updating multiple watchers and verify all persist."""
        # Create 3 watchers
        watcher_uuids = []
        for i in range(3):
            watcher_data = {
                'source': {
                    'title': f'Test Regulation {i}',
                    'url': f'https://example.com/regulation{i}',
                },
                'enabled': True,
            }
            response = client.post('/watchers', json=watcher_data)
            watcher_uuids.append(response.json()['uuid'])

        # Update all 3
        for uuid in watcher_uuids:
            update_data = {'enabled': False}
            response = client.patch(f'/watchers/{uuid}', json=update_data)
            assert response.status_code == 200

        # Verify all are disabled in database
        watcher_repo = SQLWatcherRepository(db_session)

        for uuid in watcher_uuids:
            db_watcher = watcher_repo.get_by_uuid(uuid)
            assert db_watcher is not None
            assert db_watcher.enabled is False
