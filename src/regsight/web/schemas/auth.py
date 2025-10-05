"""Pydantic schemas for authentication."""

from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    """Login request schema."""

    username: str
    password: str


class TokenResponse(BaseModel):
    """Token response schema."""

    access_token: str
    token_type: str = 'bearer'


class UserResponse(BaseModel):
    """User response schema."""

    uuid: str
    username: str
    email: EmailStr
    is_active: bool

    class Config:
        from_attributes = True
