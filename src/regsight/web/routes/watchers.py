"""Watcher management routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from regsight.application.watcher_service import WatcherService
from regsight.domain.entities import Source, User, Watcher
from regsight.domain.value_objects import ComparisonStrategy
from regsight.web.dependencies import get_current_user, get_db, get_watcher_service
from regsight.web.schemas.watcher import (
    WatcherListResponse,
    WatcherRequest,
    WatcherResponse,
    WatcherUpdateRequest,
)

router = APIRouter(prefix='/watchers', tags=['watchers'])


@router.get('', response_model=WatcherListResponse)
def list_watchers(
    enabled_only: bool = False,
    current_user: User = Depends(get_current_user),
    watcher_service: WatcherService = Depends(get_watcher_service),
):
    """
    List all watchers.

    Args:
        enabled_only: Only return enabled watchers
        current_user: Current authenticated user
        watcher_service: Watcher service

    Returns:
        List of watchers
    """
    if enabled_only:
        watchers = watcher_service.watcher_repo.get_all_enabled()
    else:
        watchers = watcher_service.watcher_repo.get_all()

    return WatcherListResponse(
        watchers=[WatcherResponse.from_domain(w) for w in watchers],
        total=len(watchers),
    )


@router.get('/{watcher_uuid}', response_model=WatcherResponse)
def get_watcher(
    watcher_uuid: str,
    current_user: User = Depends(get_current_user),
    watcher_service: WatcherService = Depends(get_watcher_service),
):
    """
    Get watcher by UUID.

    Args:
        watcher_uuid: Watcher UUID
        current_user: Current authenticated user
        watcher_service: Watcher service

    Returns:
        Watcher details

    Raises:
        HTTPException: If watcher not found
    """
    watcher = watcher_service.watcher_repo.get_by_uuid(watcher_uuid)

    if not watcher:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Watcher not found'
        )

    return WatcherResponse.from_domain(watcher)


@router.post('', response_model=WatcherResponse, status_code=status.HTTP_201_CREATED)
def create_watcher(
    request: WatcherRequest,
    current_user: User = Depends(get_current_user),
    watcher_service: WatcherService = Depends(get_watcher_service),
    db: Session = Depends(get_db),
):
    """
    Create a new watcher.

    Args:
        request: Watcher creation request
        current_user: Current authenticated user
        watcher_service: Watcher service
        db: Database session

    Returns:
        Created watcher
    """
    # Create source
    source = Source(
        title=request.source.title,
        url=str(request.source.url),
        description=request.source.description,
    )

    # Create watcher
    watcher = Watcher(
        source=source,
        comparison_strategy=request.comparison_strategy,
        enabled=request.enabled,
    )

    # Save to database
    created_watcher = watcher_service.create_watcher(watcher)
    db.commit()

    return WatcherResponse.from_domain(created_watcher)


@router.patch('/{watcher_uuid}', response_model=WatcherResponse)
def update_watcher(
    watcher_uuid: str,
    request: WatcherUpdateRequest,
    current_user: User = Depends(get_current_user),
    watcher_service: WatcherService = Depends(get_watcher_service),
    db: Session = Depends(get_db),
):
    """
    Update a watcher.

    Args:
        watcher_uuid: Watcher UUID
        request: Update request
        current_user: Current authenticated user
        watcher_service: Watcher service
        db: Database session

    Returns:
        Updated watcher

    Raises:
        HTTPException: If watcher not found
    """
    watcher = watcher_service.watcher_repo.get_by_uuid(watcher_uuid)

    if not watcher:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Watcher not found'
        )

    # Update fields if provided
    if request.comparison_strategy is not None:
        watcher.comparison_strategy = request.comparison_strategy

    if request.enabled is not None:
        watcher.enabled = request.enabled

    # Save changes
    updated_watcher = watcher_service.watcher_repo.save(watcher)
    db.commit()

    return WatcherResponse.from_domain(updated_watcher)


@router.delete('/{watcher_uuid}', status_code=status.HTTP_204_NO_CONTENT)
def delete_watcher(
    watcher_uuid: str,
    current_user: User = Depends(get_current_user),
    watcher_service: WatcherService = Depends(get_watcher_service),
    db: Session = Depends(get_db),
):
    """
    Delete a watcher.

    Args:
        watcher_uuid: Watcher UUID
        current_user: Current authenticated user
        watcher_service: Watcher service
        db: Database session

    Raises:
        HTTPException: If watcher not found
    """
    watcher = watcher_service.watcher_repo.get_by_uuid(watcher_uuid)

    if not watcher:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Watcher not found'
        )

    watcher_service.watcher_repo.delete(watcher.id)
    db.commit()


@router.post('/{watcher_uuid}/execute')
def execute_watcher(
    watcher_uuid: str,
    current_user: User = Depends(get_current_user),
    watcher_service: WatcherService = Depends(get_watcher_service),
    db: Session = Depends(get_db),
):
    """
    Execute a watcher manually.

    Args:
        watcher_uuid: Watcher UUID
        current_user: Current authenticated user
        watcher_service: Watcher service
        db: Database session

    Returns:
        Execution result with alert status

    Raises:
        HTTPException: If watcher not found or execution fails
    """
    try:
        alert = watcher_service.execute_watcher(watcher_uuid)

        # Commit snapshot and alert if created
        db.commit()

        # Get updated watcher (will have last_check set)
        watcher = watcher_service.watcher_repo.get_by_uuid(watcher_uuid)

        if not watcher:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail='Watcher not found'
            )

        # Return watcher data with alert status
        response = WatcherResponse.from_domain(watcher).dict()
        response['alert_created'] = alert is not None
        if alert:
            response['alert_uuid'] = alert.uuid

        return response

    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'Failed to execute watcher: {str(e)}',
        )


@router.get('/{watcher_uuid}/snapshots')
def get_watcher_snapshots(
    watcher_uuid: str,
    limit: int = 10,
    watcher_service: WatcherService = Depends(get_watcher_service),
    current_user: User = Depends(get_current_user),
):
    """
    Get recent snapshots for a watcher.

    Args:
        watcher_uuid: UUID of watcher
        limit: Maximum number of snapshots to return (default 10)
        watcher_service: Injected watcher service
        current_user: Authenticated user

    Returns:
        List of recent snapshots
    """
    watcher = watcher_service.watcher_repo.get_by_uuid(watcher_uuid)
    if not watcher:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Watcher not found')

    # Get recent snapshots for this watcher's source
    snapshots = watcher_service.snapshot_repo.get_all_for_source(watcher.source.id)

    # Sort by timestamp descending and limit
    snapshots.sort(key=lambda s: s.timestamp, reverse=True)
    snapshots = snapshots[:limit]

    return {
        'snapshots': [
            {
                'uuid': s.uuid,
                'timestamp': s.timestamp.isoformat(),
                'content_hash': s.content_hash,
                'file_path': s.file_path,
            }
            for s in snapshots
        ]
    }
