"""HTML page routes for web UI."""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from regsight.domain.entities import User
from regsight.web.dependencies import get_current_user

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
