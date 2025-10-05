"""CLI for user management and administrative tasks."""

import typer
from sqlalchemy.orm import Session

from regsight.domain.entities import User
from regsight.infrastructure.database.repositories import SQLUserRepository
from regsight.infrastructure.database.session import SessionLocal
from regsight.web.auth import hash_password

app = typer.Typer(help='RegSight user management CLI')


@app.command()
def create_user(
    username: str = typer.Option(..., prompt=True, help='Username for login'),
    email: str = typer.Option(..., prompt=True, help='Email address'),
    password: str = typer.Option(
        ..., prompt=True, hide_input=True, confirmation_prompt=True, help='Password'
    ),
    is_active: bool = typer.Option(True, help='Whether user is active'),
):
    """
    Create a new user account.

    Args:
        username: Username for login
        email: Email address
        password: Password (will be hashed)
        is_active: Whether user is active
    """
    db: Session = SessionLocal()
    try:
        user_repo = SQLUserRepository(db)

        # Check if username already exists
        existing_user = user_repo.get_by_username(username)
        if existing_user:
            typer.echo(f'Error: Username "{username}" already exists', err=True)
            raise typer.Exit(code=1)

        # Create user
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
            is_active=is_active,
        )

        created_user = user_repo.create(user)
        db.commit()

        typer.echo(f'✓ User created successfully')
        typer.echo(f'  UUID: {created_user.uuid}')
        typer.echo(f'  Username: {created_user.username}')
        typer.echo(f'  Email: {created_user.email}')
        typer.echo(f'  Active: {created_user.is_active}')

    except Exception as e:
        db.rollback()
        typer.echo(f'Error creating user: {str(e)}', err=True)
        raise typer.Exit(code=1)
    finally:
        db.close()


@app.command()
def list_users():
    """List all users in the system."""
    db: Session = SessionLocal()
    try:
        user_repo = SQLUserRepository(db)
        users = user_repo.get_all()

        if not users:
            typer.echo('No users found')
            return

        typer.echo(f'\nFound {len(users)} user(s):\n')
        for user in users:
            status = '✓ Active' if user.is_active else '✗ Inactive'
            typer.echo(f'  {user.username:20} {user.email:30} {status}')

    except Exception as e:
        typer.echo(f'Error listing users: {str(e)}', err=True)
        raise typer.Exit(code=1)
    finally:
        db.close()


@app.command()
def deactivate_user(username: str):
    """
    Deactivate a user account.

    Args:
        username: Username to deactivate
    """
    db: Session = SessionLocal()
    try:
        user_repo = SQLUserRepository(db)

        user = user_repo.get_by_username(username)
        if not user:
            typer.echo(f'Error: User "{username}" not found', err=True)
            raise typer.Exit(code=1)

        if not user.is_active:
            typer.echo(f'User "{username}" is already inactive')
            return

        user.is_active = False
        user_repo.update(user)
        db.commit()

        typer.echo(f'✓ User "{username}" deactivated successfully')

    except Exception as e:
        db.rollback()
        typer.echo(f'Error deactivating user: {str(e)}', err=True)
        raise typer.Exit(code=1)
    finally:
        db.close()


@app.command()
def activate_user(username: str):
    """
    Activate a user account.

    Args:
        username: Username to activate
    """
    db: Session = SessionLocal()
    try:
        user_repo = SQLUserRepository(db)

        user = user_repo.get_by_username(username)
        if not user:
            typer.echo(f'Error: User "{username}" not found', err=True)
            raise typer.Exit(code=1)

        if user.is_active:
            typer.echo(f'User "{username}" is already active')
            return

        user.is_active = True
        user_repo.update(user)
        db.commit()

        typer.echo(f'✓ User "{username}" activated successfully')

    except Exception as e:
        db.rollback()
        typer.echo(f'Error activating user: {str(e)}', err=True)
        raise typer.Exit(code=1)
    finally:
        db.close()


@app.command()
def reset_password(username: str):
    """
    Reset a user's password.

    Args:
        username: Username whose password to reset
    """
    db: Session = SessionLocal()
    try:
        user_repo = SQLUserRepository(db)

        user = user_repo.get_by_username(username)
        if not user:
            typer.echo(f'Error: User "{username}" not found', err=True)
            raise typer.Exit(code=1)

        password = typer.prompt(
            'New password', hide_input=True, confirmation_prompt=True
        )

        user.password_hash = hash_password(password)
        user_repo.update(user)
        db.commit()

        typer.echo(f'✓ Password reset successfully for user "{username}"')

    except Exception as e:
        db.rollback()
        typer.echo(f'Error resetting password: {str(e)}', err=True)
        raise typer.Exit(code=1)
    finally:
        db.close()


if __name__ == '__main__':
    app()
