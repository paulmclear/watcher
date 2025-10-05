"""Alert management routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from regsight.application.alert_service import AlertService
from regsight.domain.entities import User
from regsight.domain.value_objects import AlertStatus
from regsight.infrastructure.storage.diff_generator import DiffGenerator
from regsight.infrastructure.storage.snapshot_store import SnapshotStore
from regsight.web.dependencies import get_alert_service, get_current_user
from regsight.web.schemas.alert import (
    AlertAssignRequest,
    AlertCloseRequest,
    AlertListResponse,
    AlertResponse,
)

router = APIRouter(prefix='/alerts', tags=['alerts'])


@router.get('', response_model=AlertListResponse)
def list_alerts(
    status_filter: Optional[AlertStatus] = Query(None, alias='status'),
    current_user: User = Depends(get_current_user),
    alert_service: AlertService = Depends(get_alert_service),
):
    """
    List alerts with optional status filtering.

    Args:
        status_filter: Optional status filter
        current_user: Current authenticated user
        alert_service: Alert service

    Returns:
        List of alerts
    """
    if status_filter:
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

        return {'diff_html': diff_html}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'Failed to generate diff: {str(e)}',
        )


@router.post('/{alert_uuid}/assign', response_model=AlertResponse)
def assign_alert(
    alert_uuid: str,
    request: AlertAssignRequest,
    current_user: User = Depends(get_current_user),
    alert_service: AlertService = Depends(get_alert_service),
):
    """
    Assign alert to an analyst.

    Args:
        alert_uuid: Alert UUID
        request: Assignment request
        current_user: Current authenticated user
        alert_service: Alert service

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

    return AlertResponse.from_domain(alert)


@router.post('/{alert_uuid}/close', response_model=AlertResponse)
def close_alert(
    alert_uuid: str,
    request: AlertCloseRequest,
    current_user: User = Depends(get_current_user),
    alert_service: AlertService = Depends(get_alert_service),
):
    """
    Close an alert.

    Args:
        alert_uuid: Alert UUID
        request: Close request with optional notes
        current_user: Current authenticated user
        alert_service: Alert service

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

    return AlertResponse.from_domain(alert)
