"""Integration tests for web routes."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from regsight.domain.entities import Source, User, Watcher
from regsight.domain.value_objects import AlertStatus, ComparisonStrategy
from regsight.infrastructure.database.models import Base
from regsight.infrastructure.database.repositories import SQLUserRepository
from regsight.web.app import app
from regsight.web.auth import hash_password
from regsight.web.dependencies import get_db

# Test database - use StaticPool to maintain in-memory DB across connections
TEST_DATABASE_URL = 'sqlite:///:memory:'
engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={'check_same_thread': False},
    poolclass=StaticPool,  # Keep same in-memory DB across connections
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
    # Cookie is automatically set by TestClient
    return {}


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check(self, client):
        """Test health check returns healthy status."""
        response = client.get('/health')
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert data['service'] == 'RegSight Watcher Web'
        assert 'version' in data
        assert 'uptime_seconds' in data

    def test_root_endpoint(self, client):
        """Test root endpoint redirects to login or alerts."""
        response = client.get('/', follow_redirects=False)
        assert response.status_code == 302  # Redirect
        assert response.headers['location'] in ['/login', '/ui/alerts']


class TestAuthRoutes:
    """Tests for authentication routes."""

    def test_login_success(self, client, test_user):
        """Test successful login."""
        response = client.post(
            '/auth/login',
            json={'username': 'testuser', 'password': 'testpass123'},
        )
        assert response.status_code == 200
        data = response.json()
        assert 'access_token' in data
        assert data['token_type'] == 'bearer'

    def test_login_invalid_username(self, client, test_user):
        """Test login with invalid username."""
        response = client.post(
            '/auth/login',
            json={'username': 'wronguser', 'password': 'testpass123'},
        )
        assert response.status_code == 401
        assert 'Incorrect username or password' in response.json()['detail']

    def test_login_invalid_password(self, client, test_user):
        """Test login with invalid password."""
        response = client.post(
            '/auth/login',
            json={'username': 'testuser', 'password': 'wrongpass'},
        )
        assert response.status_code == 401
        assert 'Incorrect username or password' in response.json()['detail']

    def test_login_inactive_user(self, client, db_session, test_user):
        """Test login with inactive user."""
        user_repo = SQLUserRepository(db_session)
        test_user.is_active = False
        user_repo.save(test_user)
        db_session.commit()

        response = client.post(
            '/auth/login',
            json={'username': 'testuser', 'password': 'testpass123'},
        )
        assert response.status_code == 403
        assert 'User is inactive' in response.json()['detail']

    def test_logout(self, client, test_user, auth_headers):
        """Test logout."""
        response = client.post('/auth/logout')
        assert response.status_code == 200
        assert response.json()['message'] == 'Logged out successfully'

    def test_get_current_user(self, client, test_user, auth_headers):
        """Test getting current user info."""
        response = client.get('/auth/me')
        assert response.status_code == 200
        data = response.json()
        assert data['username'] == 'testuser'
        assert data['email'] == 'test@example.com'
        assert data['is_active'] is True

    def test_get_current_user_unauthenticated(self, client):
        """Test getting current user without authentication."""
        response = client.get('/auth/me')
        assert response.status_code == 401
        assert 'Not authenticated' in response.json()['detail']


class TestAlertRoutes:
    """Tests for alert routes."""

    def test_list_alerts_requires_auth(self, client):
        """Test listing alerts requires authentication."""
        response = client.get('/alerts')
        assert response.status_code == 401

    def test_list_alerts_empty(self, client, test_user, auth_headers):
        """Test listing alerts when none exist."""
        response = client.get('/alerts')
        assert response.status_code == 200
        data = response.json()
        assert data['alerts'] == []
        assert data['total'] == 0

    def test_get_pending_alerts(self, client, test_user, auth_headers):
        """Test getting pending alerts."""
        response = client.get('/alerts/pending')
        assert response.status_code == 200
        data = response.json()
        assert data['alerts'] == []
        assert data['total'] == 0

    def test_get_alert_not_found(self, client, test_user, auth_headers):
        """Test getting non-existent alert."""
        response = client.get('/alerts/nonexistent-uuid')
        assert response.status_code == 404
        assert 'Alert not found' in response.json()['detail']

    def test_update_alert_status(self, client, test_user, auth_headers, db_session):
        """Test updating alert status."""
        from regsight.domain.entities import Alert, Snapshot, Source, Watcher
        from regsight.domain.value_objects import AlertStatus, ComparisonStrategy
        from regsight.infrastructure.database.repositories import (
            SQLAlertRepository,
            SQLSnapshotRepository,
            SQLSourceRepository,
            SQLWatcherRepository,
        )
        from datetime import datetime, timezone

        # Create test data
        source_repo = SQLSourceRepository(db_session)
        source = Source(
            title='Test Source',
            url='https://example.com',
        )
        source = source_repo.save(source)

        watcher_repo = SQLWatcherRepository(db_session)
        watcher = Watcher(
            source=source,
            comparison_strategy=ComparisonStrategy.HTML,
        )
        watcher = watcher_repo.save(watcher)

        snapshot_repo = SQLSnapshotRepository(db_session)
        old_snapshot = Snapshot(
            source=source,
            timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc),
            content_hash='hash1',
            file_path='/old.html',
        )
        old_snapshot = snapshot_repo.save(old_snapshot)

        new_snapshot = Snapshot(
            source=source,
            timestamp=datetime(2025, 1, 2, tzinfo=timezone.utc),
            content_hash='hash2',
            file_path='/new.html',
        )
        new_snapshot = snapshot_repo.save(new_snapshot)

        alert_repo = SQLAlertRepository(db_session)
        alert = Alert(
            watcher=watcher,
            old_snapshot=old_snapshot,
            new_snapshot=new_snapshot,
            status=AlertStatus.NOT_STARTED,
        )
        alert = alert_repo.save(alert)
        db_session.commit()

        # Test updating status to in_progress
        response = client.post(
            f'/alerts/{alert.uuid}/status',
            json={'status': 'in_progress'}
        )
        assert response.status_code == 200, f"Response: {response.json()}"
        data = response.json()
        assert data['status'] == 'in_progress'

        # Test updating status to closed
        response = client.post(
            f'/alerts/{alert.uuid}/status',
            json={'status': 'closed'}
        )
        assert response.status_code == 200, f"Response: {response.json()}"
        data = response.json()
        assert data['status'] == 'closed'

        # Test that we cannot change status back from closed (business rule)
        response = client.post(
            f'/alerts/{alert.uuid}/status',
            json={'status': 'not_started'}
        )
        # Should return 400 because closed alerts cannot be reopened
        assert response.status_code == 400, f"Response: {response.json()}"
        assert 'Cannot reopen closed alert' in response.json()['detail']

        # Test with invalid status should return 422
        response = client.post(
            f'/alerts/{alert.uuid}/status',
            json={'status': 'INVALID'}
        )
        assert response.status_code == 422


class TestWatcherRoutes:
    """Tests for watcher routes."""

    def test_list_watchers_requires_auth(self, client):
        """Test listing watchers requires authentication."""
        response = client.get('/watchers')
        assert response.status_code == 401

    def test_list_watchers_empty(self, client, test_user, auth_headers):
        """Test listing watchers when none exist."""
        response = client.get('/watchers')
        assert response.status_code == 200
        data = response.json()
        assert data['watchers'] == []
        assert data['total'] == 0

    def test_create_watcher(self, client, test_user, auth_headers):
        """Test creating a new watcher."""
        watcher_data = {
            'source': {
                'title': 'Test Regulation',
                'url': 'https://example.com/regulation',
                'description': 'Test regulation description',
            },
            'comparison_strategy': 'html',
            'enabled': True,
        }

        response = client.post('/watchers', json=watcher_data)
        assert response.status_code == 201
        data = response.json()
        assert 'uuid' in data
        assert data['source']['title'] == 'Test Regulation'
        assert data['comparison_strategy'] == 'html'
        assert data['enabled'] is True

    def test_create_watcher_minimal(self, client, test_user, auth_headers):
        """Test creating watcher with minimal data."""
        watcher_data = {
            'source': {
                'title': 'Test Regulation',
                'url': 'https://example.com/regulation',
            }
        }

        response = client.post('/watchers', json=watcher_data)
        assert response.status_code == 201
        data = response.json()
        assert data['comparison_strategy'] == 'html'  # Default
        assert data['enabled'] is True  # Default

    def test_get_watcher(self, client, test_user, auth_headers):
        """Test getting a specific watcher."""
        # First create a watcher
        watcher_data = {
            'source': {
                'title': 'Test Regulation',
                'url': 'https://example.com/regulation',
            }
        }
        create_response = client.post('/watchers', json=watcher_data)
        watcher_uuid = create_response.json()['uuid']

        # Now get it
        response = client.get(f'/watchers/{watcher_uuid}')
        assert response.status_code == 200
        data = response.json()
        assert data['uuid'] == watcher_uuid
        assert data['source']['title'] == 'Test Regulation'

    def test_get_watcher_not_found(self, client, test_user, auth_headers):
        """Test getting non-existent watcher."""
        response = client.get('/watchers/nonexistent-uuid')
        assert response.status_code == 404
        assert 'Watcher not found' in response.json()['detail']

    def test_update_watcher(self, client, test_user, auth_headers):
        """Test updating a watcher."""
        # Create watcher
        watcher_data = {
            'source': {
                'title': 'Test Regulation',
                'url': 'https://example.com/regulation',
            }
        }
        create_response = client.post('/watchers', json=watcher_data)
        watcher_uuid = create_response.json()['uuid']

        # Update it
        update_data = {'enabled': False, 'comparison_strategy': 'markdown'}
        response = client.patch(f'/watchers/{watcher_uuid}', json=update_data)
        assert response.status_code == 200
        data = response.json()
        assert data['enabled'] is False
        assert data['comparison_strategy'] == 'markdown'

    def test_delete_watcher(self, client, test_user, auth_headers):
        """Test deleting a watcher."""
        # Create watcher
        watcher_data = {
            'source': {
                'title': 'Test Regulation',
                'url': 'https://example.com/regulation',
            }
        }
        create_response = client.post('/watchers', json=watcher_data)
        watcher_uuid = create_response.json()['uuid']

        # Delete it
        response = client.delete(f'/watchers/{watcher_uuid}')
        assert response.status_code == 204

        # Verify it's gone
        get_response = client.get(f'/watchers/{watcher_uuid}')
        assert get_response.status_code == 404

    def test_list_enabled_watchers_only(self, client, test_user, auth_headers):
        """Test filtering to only enabled watchers."""
        # Create enabled watcher
        client.post(
            '/watchers',
            json={
                'source': {
                    'title': 'Enabled Watcher',
                    'url': 'https://example.com/enabled',
                },
                'enabled': True,
            },
        )

        # Create disabled watcher
        client.post(
            '/watchers',
            json={
                'source': {
                    'title': 'Disabled Watcher',
                    'url': 'https://example.com/disabled',
                },
                'enabled': False,
            },
        )

        # List all
        response = client.get('/watchers')
        assert response.status_code == 200
        assert response.json()['total'] == 2

        # List enabled only
        response = client.get('/watchers?enabled_only=true')
        assert response.status_code == 200
        data = response.json()
        assert data['total'] == 1
        assert data['watchers'][0]['source']['title'] == 'Enabled Watcher'
