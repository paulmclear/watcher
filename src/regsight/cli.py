"""CLI for user management and administrative tasks."""

import typer
from sqlalchemy.orm import Session

from regsight.application.alert_service import AlertService
from regsight.application.watcher_service import WatcherService
from regsight.domain.entities import User
from regsight.infrastructure.database.repositories import (
    SQLAlertRepository,
    SQLSnapshotRepository,
    SQLUserRepository,
    SQLWatcherRepository,
)
from regsight.infrastructure.database.session import SessionLocal
from regsight.infrastructure.comparison.factory import ComparatorFactory
from regsight.infrastructure.http.fetcher import HttpFetcher
from regsight.infrastructure.storage.snapshot_store import SnapshotStore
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

        created_user = user_repo.save(user)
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
        user_repo.save(user)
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
        user_repo.save(user)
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
        user_repo.save(user)
        db.commit()

        typer.echo(f'✓ Password reset successfully for user "{username}"')

    except Exception as e:
        db.rollback()
        typer.echo(f'Error resetting password: {str(e)}', err=True)
        raise typer.Exit(code=1)
    finally:
        db.close()


@app.command()
def list_watchers(
    enabled_only: bool = typer.Option(False, '--enabled-only', help='Show only enabled watchers')
):
    """List all watchers in the system."""
    db: Session = SessionLocal()
    try:
        watcher_repo = SQLWatcherRepository(db)

        if enabled_only:
            watchers = watcher_repo.get_all_enabled()
        else:
            watchers = watcher_repo.get_all()

        if not watchers:
            typer.echo('No watchers found')
            return

        typer.echo(f'\nFound {len(watchers)} watcher(s):\n')
        for watcher in watchers:
            status = '✓ Enabled' if watcher.enabled else '✗ Disabled'
            typer.echo(
                f'  {watcher.source.title:50} {watcher.comparison_strategy.value:10} {status}'
            )
            typer.echo(f'    UUID: {watcher.uuid}')
            typer.echo(f'    URL: {watcher.source.url[:80]}')
            typer.echo('')

    except Exception as e:
        typer.echo(f'Error listing watchers: {str(e)}', err=True)
        raise typer.Exit(code=1)
    finally:
        db.close()


@app.command()
def execute_watcher(
    watcher_uuid: str = typer.Argument(..., help='UUID of watcher to execute'),
    force: bool = typer.Option(False, '--force', '-f', help='Execute even if disabled'),
):
    """
    Execute a watcher manually.

    This will:
    1. Fetch the latest content from the source URL
    2. Save a new snapshot
    3. Compare with previous snapshot
    4. Create an alert if changes detected
    """
    db: Session = SessionLocal()
    try:
        # Set up repositories
        watcher_repo = SQLWatcherRepository(db)
        snapshot_repo = SQLSnapshotRepository(db)
        alert_repo = SQLAlertRepository(db)

        # Get watcher
        watcher = watcher_repo.get_by_uuid(watcher_uuid)
        if not watcher:
            typer.echo(f'Error: Watcher {watcher_uuid} not found', err=True)
            raise typer.Exit(code=1)

        typer.echo(f'🔧 Executing watcher: {watcher.source.title}')
        typer.echo(f'   URL: {watcher.source.url}')
        typer.echo(f'   Strategy: {watcher.comparison_strategy.value}')
        typer.echo('')

        # Check if enabled
        if not watcher.enabled and not force:
            typer.echo('⚠️  Watcher is disabled. Use --force to execute anyway.', err=True)
            raise typer.Exit(code=1)

        # Set up services
        snapshot_store = SnapshotStore(base_path='./storage/snapshots')
        fetcher = HttpFetcher(timeout=30)
        comparator_factory = ComparatorFactory()

        alert_service = AlertService(alert_repo=alert_repo)

        watcher_service = WatcherService(
            watcher_repo=watcher_repo,
            snapshot_repo=snapshot_repo,
            alert_service=alert_service,
            snapshot_store=snapshot_store,
            http_fetcher=fetcher,
            comparator_factory=comparator_factory,
        )

        # Execute
        typer.echo('⏳ Fetching content...')
        alert = watcher_service.execute_watcher(watcher.uuid)
        db.commit()

        typer.echo('')
        if alert:
            typer.echo('🚨 Alert created! Changes detected.')
            typer.echo(f'   Alert UUID: {alert.uuid}')
            typer.echo(f'   Status: {alert.status.value}')
            typer.echo(f'   Old Snapshot: {alert.old_snapshot.uuid}')
            typer.echo(f'   New Snapshot: {alert.new_snapshot.uuid}')
        else:
            typer.echo('✅ No changes detected (or first snapshot created)')

    except Exception as e:
        db.rollback()
        typer.echo(f'\n❌ Error executing watcher: {str(e)}', err=True)
        raise typer.Exit(code=1)
    finally:
        db.close()


if __name__ == '__main__':
    app()
