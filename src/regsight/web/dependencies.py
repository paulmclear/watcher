"""FastAPI dependencies for dependency injection."""

from typing import Annotated, Optional

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from regsight.application.alert_service import AlertService
from regsight.application.watcher_service import WatcherService
from regsight.domain.entities import User
from regsight.infrastructure.comparison.factory import ComparatorFactory
from regsight.infrastructure.database.repositories import (
    SQLAlertRepository,
    SQLSnapshotRepository,
    SQLSourceRepository,
    SQLUserRepository,
    SQLWatcherRepository,
)
from regsight.infrastructure.database.session import SessionLocal
from regsight.infrastructure.http.fetcher import HttpFetcher
from regsight.infrastructure.storage.snapshot_store import SnapshotStore

from .auth import decode_access_token


def get_db() -> Session:
    """
    Get database session.

    Yields:
        Database session
    """
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


async def get_current_user(
    access_token: Annotated[Optional[str], Cookie()] = None,
    db: Session = Depends(get_db),
) -> User:
    """
    Get current authenticated user from JWT cookie.

    Args:
        access_token: JWT token from cookie
        db: Database session

    Returns:
        Current user

    Raises:
        HTTPException: If not authenticated or user not found
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='Not authenticated',
        headers={'WWW-Authenticate': 'Bearer'},
    )

    if not access_token:
        raise credentials_exception

    # Decode token
    payload = decode_access_token(access_token)
    if not payload:
        raise credentials_exception

    username: str = payload.get('sub')
    if not username:
        raise credentials_exception

    # Get user from database
    user_repo = SQLUserRepository(db)
    user = user_repo.get_by_username(username)

    if not user:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail='User is inactive'
        )

    return user


def get_alert_service(db: Session = Depends(get_db)) -> AlertService:
    """
    Get AlertService instance.

    Args:
        db: Database session

    Returns:
        AlertService instance
    """
    alert_repo = SQLAlertRepository(db)
    watcher_repo = SQLWatcherRepository(db)
    return AlertService(alert_repo=alert_repo, watcher_repo=watcher_repo)


def get_watcher_service(db: Session = Depends(get_db)) -> WatcherService:
    """
    Get WatcherService instance.

    Args:
        db: Database session

    Returns:
        WatcherService instance
    """
    watcher_repo = SQLWatcherRepository(db)
    snapshot_repo = SQLSnapshotRepository(db)
    source_repo = SQLSourceRepository(db)
    alert_service = get_alert_service(db)

    # Infrastructure dependencies
    snapshot_store = SnapshotStore('./storage/snapshots')
    http_fetcher = HttpFetcher()
    comparator_factory = ComparatorFactory()

    return WatcherService(
        watcher_repo=watcher_repo,
        snapshot_repo=snapshot_repo,
        source_repo=source_repo,
        alert_service=alert_service,
        snapshot_store=snapshot_store,
        http_fetcher=http_fetcher,
        comparator_factory=comparator_factory,
    )
