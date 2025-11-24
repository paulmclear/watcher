"""Authentication routes."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from regsight.infrastructure.database.repositories import SQLUserRepository
from regsight.web.auth import create_access_token, verify_password
from regsight.web.dependencies import get_current_user, get_db
from regsight.web.schemas.auth import LoginRequest, TokenResponse, UserResponse

router = APIRouter(prefix='/auth', tags=['auth'])


@router.post('/login', response_model=TokenResponse)
def login(credentials: LoginRequest, response: Response, db: Session = Depends(get_db)):
    """
    Login endpoint - authenticates user and sets cookie.

    Args:
        credentials: Login credentials
        response: FastAPI response for setting cookie
        db: Database session

    Returns:
        Token response

    Raises:
        HTTPException: If credentials are invalid
    """
    user_repo = SQLUserRepository(db)

    # Get user by username
    user = user_repo.get_by_username(credentials.username)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Incorrect username or password',
        )

    # Verify password
    if not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Incorrect username or password',
        )

    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail='User is inactive'
        )

    # Create access token
    access_token = create_access_token(data={'sub': user.username})

    # Set HTTP-only cookie
    response.set_cookie(
        key='access_token',
        value=access_token,
        httponly=True,
        max_age=60 * 60 * 24,  # 24 hours
        samesite='lax',
    )

    return TokenResponse(access_token=access_token)


@router.post('/logout')
def logout(response: Response):
    """
    Logout endpoint - clears authentication cookie.

    Args:
        response: FastAPI response

    Returns:
        Success message
    """
    response.delete_cookie(key='access_token')
    return {'message': 'Logged out successfully'}


@router.get('/me', response_model=UserResponse)
def get_current_user_info(current_user=Depends(get_current_user)):
    """
    Get current user information.

    Args:
        current_user: Current authenticated user

    Returns:
        User information
    """
    return UserResponse.from_orm(current_user)


@router.get('/users', response_model=list[UserResponse])
def list_users(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get list of all active users for assignment.

    Args:
        current_user: Current authenticated user
        db: Database session

    Returns:
        List of active users
    """
    user_repo = SQLUserRepository(db)
    users = user_repo.get_all()

    # Only return active users
    active_users = [user for user in users if user.is_active]

    return [UserResponse.from_orm(user) for user in active_users]
