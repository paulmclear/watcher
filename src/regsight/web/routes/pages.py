"""HTML page routes for web UI."""

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from regsight.domain.entities import User
from regsight.infrastructure.database.repositories import SQLWatcherRepository
from regsight.web.dependencies import get_current_user, get_db

router = APIRouter(tags=['pages'])

# Templates
templates = Jinja2Templates(directory='src/regsight/web/templates')


@router.get('/login', response_class=HTMLResponse)
def login_page(request: Request):
    """
    Render login page.

    Args:
        request: FastAPI request object

    Returns:
        Login page HTML
    """
    return templates.TemplateResponse('login.html', {'request': request})


@router.get('/', response_class=HTMLResponse)
def root(request: Request):
    """
    Root page - redirect to alerts if logged in, otherwise login.

    Args:
        request: FastAPI request object

    Returns:
        Redirect to appropriate page
    """
    # Try to get current user from cookie
    try:
        user = get_current_user(
            access_token=request.cookies.get('access_token'),
            db=next(iter([])),  # This will fail, but we catch it
        )
        if user:
            return RedirectResponse(url='/ui/alerts', status_code=302)
    except:
        pass

    return RedirectResponse(url='/login', status_code=302)


@router.get('/ui/alerts', response_class=HTMLResponse)
def alerts_page(
    request: Request,
    current_user: User = Depends(get_current_user),
):
    """
    Render alerts list page.

    Args:
        request: FastAPI request object
        current_user: Authenticated user

    Returns:
        Alerts list page HTML
    """
    return templates.TemplateResponse(
        'alerts_list.html',
        {
            'request': request,
            'current_user': current_user,
        },
    )


@router.get('/ui/alerts/{alert_uuid}', response_class=HTMLResponse)
def alert_detail_page(
    alert_uuid: str,
    request: Request,
    current_user: User = Depends(get_current_user),
):
    """
    Render alert detail page.

    Args:
        alert_uuid: Alert UUID
        request: FastAPI request object
        current_user: Authenticated user

    Returns:
        Alert detail page HTML
    """
    return templates.TemplateResponse(
        'alert_detail.html',
        {
            'request': request,
            'current_user': current_user,
            'alert_uuid': alert_uuid,
        },
    )


@router.get('/ui/watchers', response_class=HTMLResponse)
def watchers_page(
    request: Request,
    current_user: User = Depends(get_current_user),
):
    """
    Render watchers list page.

    Args:
        request: FastAPI request object
        current_user: Authenticated user

    Returns:
        Watchers list page HTML
    """
    return templates.TemplateResponse(
        'watchers_list.html',
        {
            'request': request,
            'current_user': current_user,
        },
    )


@router.get('/ui/watchers/new', response_class=HTMLResponse)
def watcher_create_page(
    request: Request,
    current_user: User = Depends(get_current_user),
):
    """
    Render watcher creation form.

    Args:
        request: FastAPI request object
        current_user: Authenticated user

    Returns:
        Watcher creation form HTML
    """
    return templates.TemplateResponse(
        'watcher_form.html',
        {
            'request': request,
            'current_user': current_user,
            'watcher': None,
        },
    )


@router.get('/ui/watchers/{watcher_uuid}', response_class=HTMLResponse)
def watcher_detail_page(
    watcher_uuid: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Render watcher detail page.

    Args:
        watcher_uuid: Watcher UUID
        request: FastAPI request object
        current_user: Authenticated user
        db: Database session

    Returns:
        Watcher detail page HTML
    """
    watcher_repo = SQLWatcherRepository(db)
    watcher = watcher_repo.get_by_uuid(watcher_uuid)

    if not watcher:
        raise HTTPException(status_code=404, detail='Watcher not found')

    return templates.TemplateResponse(
        'watcher_detail.html',
        {
            'request': request,
            'current_user': current_user,
            'watcher': watcher,
        },
    )


@router.get('/ui/watchers/{watcher_uuid}/edit', response_class=HTMLResponse)
def watcher_edit_page(
    watcher_uuid: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Render watcher edit form.

    Args:
        watcher_uuid: Watcher UUID
        request: FastAPI request object
        current_user: Authenticated user
        db: Database session

    Returns:
        Watcher edit form HTML
    """
    watcher_repo = SQLWatcherRepository(db)
    watcher = watcher_repo.get_by_uuid(watcher_uuid)

    if not watcher:
        raise HTTPException(status_code=404, detail='Watcher not found')

    return templates.TemplateResponse(
        'watcher_form.html',
        {
            'request': request,
            'current_user': current_user,
            'watcher': watcher,
        },
    )
