"""User management CLI commands."""

import sys
from datetime import datetime, timezone
from typing import Optional

import bcrypt
import typer
from rich.console import Console
from rich.table import Table

from regsight.infrastructure.database.models import UserModel
from regsight.infrastructure.database.session import SessionLocal

app = typer.Typer(help='User management commands')
console = Console()


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a bcrypt hash."""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


@app.command('create')
def create_user(
    username: str = typer.Argument(..., help='Username for the new user'),
    email: str = typer.Argument(..., help='Email address for the new user'),
    password: str = typer.Option(
        ..., '--password', '-p', prompt=True, hide_input=True, help='Password for the new user'
    ),
    active: bool = typer.Option(True, '--active/--inactive', help='Set user as active or inactive'),
):
    """Create a new user account."""
    import uuid

    db = SessionLocal()

    try:
        # Check if username already exists
        existing = db.query(UserModel).filter(UserModel.username == username).first()
        if existing:
            console.print(f'[red]✗[/red] User with username "{username}" already exists', style='bold')
            sys.exit(1)

        # Check if email already exists
        existing = db.query(UserModel).filter(UserModel.email == email).first()
        if existing:
            console.print(f'[red]✗[/red] User with email "{email}" already exists', style='bold')
            sys.exit(1)

        # Create user
        user = UserModel(
            uuid=str(uuid.uuid4()),
            username=username,
            email=email,
            password_hash=hash_password(password),
            is_active=active,
            created_at=datetime.now(timezone.utc),
        )

        db.add(user)
        db.commit()

        console.print(f'\n[green]✓[/green] User created successfully!', style='bold')
        console.print(f'  Username: {username}')
        console.print(f'  Email: {email}')
        console.print(f'  Active: {active}')

    except Exception as e:
        db.rollback()
        console.print(f'[red]✗[/red] Error creating user: {e}', style='bold')
        sys.exit(1)

    finally:
        db.close()


@app.command('reset-password')
def reset_password(
    username: str = typer.Argument(..., help='Username of the user to reset password for'),
    password: str = typer.Option(
        ..., '--password', '-p', prompt=True, hide_input=True, help='New password'
    ),
):
    """Reset a user's password."""
    db = SessionLocal()

    try:
        # Find user
        user = db.query(UserModel).filter(UserModel.username == username).first()

        if not user:
            console.print(f'[red]✗[/red] User "{username}" not found', style='bold')
            sys.exit(1)

        # Update password
        user.password_hash = hash_password(password)
        db.commit()

        console.print(
            f'\n[green]✓[/green] Password reset successfully for user "{username}"', style='bold'
        )

    except Exception as e:
        db.rollback()
        console.print(f'[red]✗[/red] Error resetting password: {e}', style='bold')
        sys.exit(1)

    finally:
        db.close()


@app.command('list')
def list_users(
    active_only: bool = typer.Option(False, '--active-only', help='Show only active users'),
):
    """List all user accounts."""
    db = SessionLocal()

    try:
        query = db.query(UserModel)

        if active_only:
            query = query.filter(UserModel.is_active == True)  # noqa: E712

        users = query.order_by(UserModel.created_at.desc()).all()

        if not users:
            console.print('[yellow]No users found[/yellow]')
            return

        # Create table
        table = Table(title=f'User Accounts ({len(users)} total)', show_header=True, header_style='bold cyan')
        table.add_column('Username', style='cyan')
        table.add_column('Email', style='white')
        table.add_column('Active', justify='center')
        table.add_column('Created', style='dim')

        for user in users:
            active_status = '[green]✓[/green]' if user.is_active else '[red]✗[/red]'
            created = user.created_at.strftime('%Y-%m-%d %H:%M')

            table.add_row(user.username, user.email, active_status, created)

        console.print(table)

    except Exception as e:
        console.print(f'[red]✗[/red] Error listing users: {e}', style='bold')
        sys.exit(1)

    finally:
        db.close()


@app.command('activate')
def activate_user(username: str = typer.Argument(..., help='Username to activate')):
    """Activate a user account."""
    _toggle_user_status(username, active=True)


@app.command('deactivate')
def deactivate_user(username: str = typer.Argument(..., help='Username to deactivate')):
    """Deactivate a user account."""
    _toggle_user_status(username, active=False)


@app.command('delete')
def delete_user(
    username: str = typer.Argument(..., help='Username to delete'),
    force: bool = typer.Option(
        False, '--force', '-f', help='Skip confirmation prompt'
    ),
):
    """Delete a user account (cannot be undone)."""
    db = SessionLocal()

    try:
        # Find user
        user = db.query(UserModel).filter(UserModel.username == username).first()

        if not user:
            console.print(f'[red]✗[/red] User "{username}" not found', style='bold')
            sys.exit(1)

        # Confirm deletion
        if not force:
            confirm = typer.confirm(
                f'Are you sure you want to delete user "{username}" ({user.email})? This cannot be undone.'
            )
            if not confirm:
                console.print('Deletion cancelled.')
                return

        # Delete user
        db.delete(user)
        db.commit()

        console.print(f'\n[green]✓[/green] User "{username}" deleted successfully', style='bold')

    except Exception as e:
        db.rollback()
        console.print(f'[red]✗[/red] Error deleting user: {e}', style='bold')
        sys.exit(1)

    finally:
        db.close()


@app.command('info')
def user_info(username: str = typer.Argument(..., help='Username to display info for')):
    """Display detailed information about a user."""
    db = SessionLocal()

    try:
        user = db.query(UserModel).filter(UserModel.username == username).first()

        if not user:
            console.print(f'[red]✗[/red] User "{username}" not found', style='bold')
            sys.exit(1)

        # Display user info
        console.print(f'\n[bold cyan]User Information[/bold cyan]')
        console.print(f'  UUID:       {user.uuid}')
        console.print(f'  Username:   {user.username}')
        console.print(f'  Email:      {user.email}')
        console.print(f'  Active:     {"✓ Yes" if user.is_active else "✗ No"}')
        console.print(f'  Created:    {user.created_at.strftime("%Y-%m-%d %H:%M:%S UTC")}')

    except Exception as e:
        console.print(f'[red]✗[/red] Error retrieving user info: {e}', style='bold')
        sys.exit(1)

    finally:
        db.close()


def _toggle_user_status(username: str, active: bool):
    """Helper function to activate/deactivate users."""
    db = SessionLocal()

    try:
        user = db.query(UserModel).filter(UserModel.username == username).first()

        if not user:
            console.print(f'[red]✗[/red] User "{username}" not found', style='bold')
            sys.exit(1)

        if user.is_active == active:
            status = 'active' if active else 'inactive'
            console.print(f'[yellow]![/yellow] User "{username}" is already {status}')
            return

        user.is_active = active
        db.commit()

        action = 'activated' if active else 'deactivated'
        console.print(f'\n[green]✓[/green] User "{username}" {action} successfully', style='bold')

    except Exception as e:
        db.rollback()
        console.print(f'[red]✗[/red] Error updating user: {e}', style='bold')
        sys.exit(1)

    finally:
        db.close()


def main():
    """Entry point for user management CLI."""
    app()


if __name__ == '__main__':
    main()
