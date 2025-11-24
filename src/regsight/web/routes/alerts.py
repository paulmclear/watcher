"""Alert management routes."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from regsight.application.alert_service import AlertService
from regsight.domain.entities import User
from regsight.domain.value_objects import AlertStatus
from regsight.infrastructure.storage.diff_generator import DiffGenerator
from regsight.infrastructure.storage.snapshot_store import SnapshotStore
from regsight.web.dependencies import get_alert_service, get_current_user, get_db
from regsight.web.schemas.alert import (
    AlertAssignRequest,
    AlertCloseRequest,
    AlertListResponse,
    AlertResponse,
    AlertStatusUpdateRequest,
)

router = APIRouter(prefix='/alerts', tags=['alerts'])


@router.get('', response_model=AlertListResponse)
def list_alerts(
    status_filter: Optional[AlertStatus] = Query(None, alias='status'),
    watcher_uuid: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    alert_service: AlertService = Depends(get_alert_service),
):
    """
    List alerts with optional status and watcher filtering.

    Args:
        status_filter: Optional status filter
        watcher_uuid: Optional watcher UUID filter
        current_user: Current authenticated user
        alert_service: Alert service

    Returns:
        List of alerts
    """
    # If filtering by watcher, get the watcher first
    if watcher_uuid:
        watcher = alert_service.watcher_repo.get_by_uuid(watcher_uuid)
        if not watcher:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail='Watcher not found'
            )
        alerts = alert_service.alert_repo.get_by_watcher(watcher.id)
    elif status_filter:
        alerts = alert_service.alert_repo.get_by_status(status_filter)
    else:
        alerts = alert_service.alert_repo.get_all()

    return AlertListResponse(
        alerts=[AlertResponse.from_domain(alert) for alert in alerts],
        total=len(alerts),
    )


@router.get('/pending', response_model=AlertListResponse)
def get_pending_alerts(
    current_user: User = Depends(get_current_user),
    alert_service: AlertService = Depends(get_alert_service),
):
    """
    Get all pending (not started) alerts.

    Args:
        current_user: Current authenticated user
        alert_service: Alert service

    Returns:
        List of pending alerts
    """
    alerts = alert_service.get_pending_alerts()

    return AlertListResponse(
        alerts=[AlertResponse.from_domain(alert) for alert in alerts],
        total=len(alerts),
    )


@router.get('/{alert_uuid}', response_model=AlertResponse)
def get_alert(
    alert_uuid: str,
    current_user: User = Depends(get_current_user),
    alert_service: AlertService = Depends(get_alert_service),
):
    """
    Get alert by UUID.

    Args:
        alert_uuid: Alert UUID
        current_user: Current authenticated user
        alert_service: Alert service

    Returns:
        Alert details

    Raises:
        HTTPException: If alert not found
    """
    alert = alert_service.get_alert_by_uuid(alert_uuid)

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Alert not found'
        )

    return AlertResponse.from_domain(alert)


@router.get('/{alert_uuid}/diff')
def get_alert_diff(
    alert_uuid: str,
    current_user: User = Depends(get_current_user),
    alert_service: AlertService = Depends(get_alert_service),
):
    """
    Get HTML diff for an alert.

    Args:
        alert_uuid: Alert UUID
        current_user: Current authenticated user
        alert_service: Alert service

    Returns:
        HTML diff content

    Raises:
        HTTPException: If alert not found or diff generation fails
    """
    alert = alert_service.get_alert_by_uuid(alert_uuid)

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Alert not found'
        )

    # Load snapshots
    snapshot_store = SnapshotStore('./storage/snapshots')
    diff_generator = DiffGenerator('./storage/diffs')

    try:
        # Check if diff already exists
        if diff_generator.diff_exists(alert_uuid):
            diff_html = diff_generator.load_diff(
                f'./storage/diffs/alert_{alert_uuid}.html'
            )
        else:
            # Generate diff
            old_content = snapshot_store.load_snapshot(alert.old_snapshot.file_path)
            new_content = snapshot_store.load_snapshot(alert.new_snapshot.file_path)

            diff_path = diff_generator.generate_html_diff(
                old_content, new_content, alert_uuid
            )
            diff_html = diff_generator.load_diff(diff_path)

        return Response(content=diff_html, media_type='text/html')

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'Failed to generate diff: {str(e)}',
        )


@router.get('/{alert_uuid}/snapshots/{snapshot_type}')
def get_alert_snapshot(
    alert_uuid: str,
    snapshot_type: str,
    current_user: User = Depends(get_current_user),
    alert_service: AlertService = Depends(get_alert_service),
):
    """
    Get snapshot content for an alert.

    Args:
        alert_uuid: Alert UUID
        snapshot_type: Either 'old' or 'new'
        current_user: Current authenticated user
        alert_service: Alert service

    Returns:
        Snapshot HTML content

    Raises:
        HTTPException: If alert not found or invalid snapshot type
    """
    if snapshot_type not in ('old', 'new'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='snapshot_type must be either "old" or "new"',
        )

    alert = alert_service.get_alert_by_uuid(alert_uuid)

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Alert not found'
        )

    # Load snapshot
    snapshot_store = SnapshotStore('./storage/snapshots')

    try:
        snapshot = alert.old_snapshot if snapshot_type == 'old' else alert.new_snapshot
        content = snapshot_store.load_snapshot(snapshot.file_path)

        return Response(content=content, media_type='text/html')

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'Failed to load snapshot: {str(e)}',
        )


@router.post('/{alert_uuid}/assign', response_model=AlertResponse)
def assign_alert(
    alert_uuid: str,
    request: AlertAssignRequest,
    current_user: User = Depends(get_current_user),
    alert_service: AlertService = Depends(get_alert_service),
    db: Session = Depends(get_db),
):
    """
    Assign alert to an analyst.

    Args:
        alert_uuid: Alert UUID
        request: Assignment request
        current_user: Current authenticated user
        alert_service: Alert service
        db: Database session

    Returns:
        Updated alert

    Raises:
        HTTPException: If alert not found
    """
    alert = alert_service.assign_alert(alert_uuid, request.assigned_to)

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Alert not found'
        )

    db.commit()
    return AlertResponse.from_domain(alert)


@router.post('/{alert_uuid}/close', response_model=AlertResponse)
def close_alert(
    alert_uuid: str,
    request: AlertCloseRequest,
    current_user: User = Depends(get_current_user),
    alert_service: AlertService = Depends(get_alert_service),
    db: Session = Depends(get_db),
):
    """
    Close an alert.

    Args:
        alert_uuid: Alert UUID
        request: Close request with optional notes
        current_user: Current authenticated user
        alert_service: Alert service
        db: Database session

    Returns:
        Updated alert

    Raises:
        HTTPException: If alert not found
    """
    alert = alert_service.close_alert(alert_uuid, notes=request.notes)

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Alert not found'
        )

    db.commit()
    return AlertResponse.from_domain(alert)


@router.post('/{alert_uuid}/status', response_model=AlertResponse)
def update_alert_status(
    alert_uuid: str,
    request: AlertStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    alert_service: AlertService = Depends(get_alert_service),
    db: Session = Depends(get_db),
):
    """
    Update alert status.

    Args:
        alert_uuid: Alert UUID
        request: Status update request
        current_user: Current authenticated user
        alert_service: Alert service
        db: Database session

    Returns:
        Updated alert

    Raises:
        HTTPException: If alert not found
    """
    alert = alert_service.alert_repo.get_by_uuid(alert_uuid)

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Alert not found'
        )

    # Update the status using domain methods
    try:
        if request.status == AlertStatus.IN_PROGRESS:
            # Check if already in_progress to avoid ValueError
            if alert.status != AlertStatus.IN_PROGRESS:
                alert.mark_in_progress()
        elif request.status == AlertStatus.CLOSED:
            # Check if already closed to avoid ValueError
            if alert.status != AlertStatus.CLOSED:
                alert.close()
        elif request.status == AlertStatus.NOT_STARTED:
            # Allow reopening alerts
            alert.status = request.status
            alert.modified_at = datetime.now(timezone.utc)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # Save the alert
    updated_alert = alert_service.alert_repo.save(alert)
    db.commit()

    return AlertResponse.from_domain(updated_alert)
