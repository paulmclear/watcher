#!/usr/bin/env python3
"""
Migration script to import POC watcher configurations into the new database.

This script reads the legacy config.json file and creates Source and Watcher
records in the database using the new clean architecture.

Usage:
    poetry run python scripts/migrate_from_poc.py [--config-path PATH] [--dry-run]

Arguments:
    --config-path: Path to config.json (default: .archive/poc_code/config.json)
    --dry-run: Preview changes without committing to database
"""

import json
import sys
from pathlib import Path
from typing import Optional

import typer
from sqlalchemy.orm import Session

from regsight.domain.entities import Source, Watcher
from regsight.domain.value_objects import ComparisonStrategy
from regsight.infrastructure.database.repositories import (
    SQLSourceRepository,
    SQLWatcherRepository,
)
from regsight.infrastructure.database.session import SessionLocal

app = typer.Typer(help='Migrate POC configurations to new database')


def parse_comparison_strategy(strategy: str) -> ComparisonStrategy:
    """Convert POC strategy string to ComparisonStrategy enum."""
    strategy_map = {
        'HTML': ComparisonStrategy.HTML,
        'MARKDOWN': ComparisonStrategy.MARKDOWN,
        'TEXT': ComparisonStrategy.TEXT,
    }
    return strategy_map.get(strategy.upper(), ComparisonStrategy.MARKDOWN)


def load_poc_config(config_path: Path) -> dict:
    """Load and validate POC config.json file."""
    if not config_path.exists():
        typer.echo(f'❌ Config file not found: {config_path}', err=True)
        raise typer.Exit(code=1)

    try:
        with open(config_path) as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        typer.echo(f'❌ Invalid JSON in config file: {e}', err=True)
        raise typer.Exit(code=1)

    if 'web' not in data:
        typer.echo('❌ Config file missing "web" key', err=True)
        raise typer.Exit(code=1)

    return data


def migrate_watcher(
    watcher_key: str,
    watcher_config: dict,
    source_repo: SQLSourceRepository,
    watcher_repo: SQLWatcherRepository,
    dry_run: bool = False,
) -> tuple[Optional[Source], Optional[Watcher]]:
    """
    Migrate a single watcher configuration.

    Returns:
        Tuple of (Source, Watcher) if successful, (None, None) if skipped
    """
    # Extract configuration
    title = watcher_config.get('title', watcher_key)
    url = watcher_config.get('url')
    strategy_str = watcher_config.get('compare_strategy', 'MARKDOWN')
    enabled = watcher_config.get('enabled', True)

    if not url:
        typer.echo(f'  ⚠️  Skipping {watcher_key}: No URL specified', err=True)
        return None, None

    # Parse strategy
    try:
        strategy = parse_comparison_strategy(strategy_str)
    except ValueError:
        typer.echo(
            f'  ⚠️  Invalid strategy "{strategy_str}" for {watcher_key}, '
            f'using MARKDOWN',
            err=True,
        )
        strategy = ComparisonStrategy.MARKDOWN

    if dry_run:
        typer.echo(f'  [DRY RUN] Would create:')
        typer.echo(f'    Source: {title}')
        typer.echo(f'    URL: {url}')
        typer.echo(f'    Watcher: {strategy.value}, enabled={enabled}')
        return None, None

    # Check if source already exists by URL
    existing_source = source_repo.get_by_url(url)
    if existing_source:
        typer.echo(f'  ℹ️  Source already exists: {title} (using existing)')
        source = existing_source
    else:
        # Create new source
        source = Source(title=title, url=url, description=f'Migrated from POC: {watcher_key}')
        source = source_repo.save(source)
        typer.echo(f'  ✅ Created source: {title}')

    # Create watcher for this source
    watcher = Watcher(
        source=source, comparison_strategy=strategy, enabled=enabled, ignore_patterns=[]
    )
    watcher = watcher_repo.save(watcher)
    typer.echo(f'  ✅ Created watcher: {strategy.value} (enabled={enabled})')

    return source, watcher


@app.command()
def migrate(
    config_path: Path = typer.Option(
        Path('.archive/poc_code/config.json'),
        '--config-path',
        '-c',
        help='Path to POC config.json file',
    ),
    dry_run: bool = typer.Option(
        False, '--dry-run', '-n', help='Preview changes without committing'
    ),
):
    """
    Migrate POC watcher configurations to the new database.

    This script will:
    1. Read the legacy config.json file
    2. Create Source records for each unique URL
    3. Create Watcher records with comparison strategies
    4. Preserve enabled/disabled status

    Examples:
        # Preview migration
        poetry run python scripts/migrate_from_poc.py --dry-run

        # Run migration
        poetry run python scripts/migrate_from_poc.py

        # Use custom config path
        poetry run python scripts/migrate_from_poc.py --config-path /path/to/config.json
    """
    typer.echo('🔄 RegSight POC Migration Tool\n')

    # Load POC configuration
    typer.echo(f'📂 Loading config from: {config_path}')
    config_data = load_poc_config(config_path)
    watchers_config = config_data['web']
    typer.echo(f'✅ Found {len(watchers_config)} watcher configurations\n')

    if dry_run:
        typer.echo('🔍 DRY RUN MODE - No changes will be made\n')

    # Initialize database session and repositories
    db: Session = SessionLocal()
    try:
        source_repo = SQLSourceRepository(db)
        watcher_repo = SQLWatcherRepository(db)

        # Track statistics
        stats = {
            'sources_created': 0,
            'sources_reused': 0,
            'watchers_created': 0,
            'skipped': 0,
        }

        # Migrate each watcher
        for watcher_key, watcher_config in watchers_config.items():
            typer.echo(f'🔧 Migrating: {watcher_key}')
            source, watcher = migrate_watcher(
                watcher_key, watcher_config, source_repo, watcher_repo, dry_run
            )

            if source is None:
                stats['skipped'] += 1
            else:
                # Track if source was new or reused
                if source.id:  # Has ID means it was retrieved, not created
                    stats['sources_reused'] += 1
                else:
                    stats['sources_created'] += 1
                stats['watchers_created'] += 1

            typer.echo('')  # Blank line between watchers

        # Commit changes
        if not dry_run:
            db.commit()
            typer.echo('💾 Changes committed to database\n')
        else:
            db.rollback()
            typer.echo('🔍 DRY RUN - No changes committed\n')

        # Print summary
        typer.echo('📊 Migration Summary:')
        typer.echo(f'  Sources created: {stats["sources_created"]}')
        typer.echo(f'  Sources reused: {stats["sources_reused"]}')
        typer.echo(f'  Watchers created: {stats["watchers_created"]}')
        typer.echo(f'  Skipped: {stats["skipped"]}')
        typer.echo('')

        if dry_run:
            typer.echo('ℹ️  Run without --dry-run to apply changes')
        else:
            typer.echo('✅ Migration complete!')

    except Exception as e:
        db.rollback()
        typer.echo(f'\n❌ Migration failed: {str(e)}', err=True)
        raise typer.Exit(code=1)
    finally:
        db.close()


@app.command()
def validate(
    config_path: Path = typer.Option(
        Path('.archive/poc_code/config.json'),
        '--config-path',
        '-c',
        help='Path to POC config.json file',
    ),
):
    """
    Validate POC config file without migrating.

    Checks for:
    - Valid JSON format
    - Required fields (title, url, compare_strategy, enabled)
    - Valid comparison strategies
    - Duplicate URLs
    """
    typer.echo('🔍 Validating POC configuration file\n')

    # Load config
    typer.echo(f'📂 Loading config from: {config_path}')
    config_data = load_poc_config(config_path)
    watchers_config = config_data['web']
    typer.echo(f'✅ Found {len(watchers_config)} watcher configurations\n')

    # Validate each watcher
    errors = []
    warnings = []
    urls_seen = {}

    for watcher_key, watcher_config in watchers_config.items():
        # Check required fields
        if 'url' not in watcher_config:
            errors.append(f'{watcher_key}: Missing required field "url"')
            continue

        if 'title' not in watcher_config:
            warnings.append(f'{watcher_key}: Missing "title", will use key as title')

        if 'compare_strategy' not in watcher_config:
            warnings.append(
                f'{watcher_key}: Missing "compare_strategy", will default to MARKDOWN'
            )

        # Validate strategy
        strategy = watcher_config.get('compare_strategy', 'MARKDOWN')
        if strategy not in ['HTML', 'MARKDOWN', 'TEXT']:
            errors.append(f'{watcher_key}: Invalid strategy "{strategy}"')

        # Check for duplicate URLs
        url = watcher_config['url']
        if url in urls_seen:
            warnings.append(
                f'{watcher_key}: Duplicate URL with {urls_seen[url]} - '
                f'will reuse same source'
            )
        else:
            urls_seen[url] = watcher_key

    # Print results
    typer.echo('📊 Validation Results:\n')

    if errors:
        typer.echo(f'❌ Errors ({len(errors)}):')
        for error in errors:
            typer.echo(f'  • {error}')
        typer.echo('')

    if warnings:
        typer.echo(f'⚠️  Warnings ({len(warnings)}):')
        for warning in warnings:
            typer.echo(f'  • {warning}')
        typer.echo('')

    if not errors and not warnings:
        typer.echo('✅ No issues found!')
    elif not errors:
        typer.echo('✅ No critical errors - safe to migrate')
    else:
        typer.echo('❌ Fix errors before migrating')
        raise typer.Exit(code=1)


if __name__ == '__main__':
    app()
