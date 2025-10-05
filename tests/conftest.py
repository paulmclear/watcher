"""Pytest configuration and shared fixtures."""

import pytest
from datetime import datetime, timezone

from regsight.domain.entities import Alert, Snapshot, Source, Watcher
from regsight.domain.value_objects import AlertStatus, ComparisonStrategy


@pytest.fixture
def sample_source() -> Source:
    """Create a sample source for testing."""
    return Source(
        title='UK Money Laundering Regulations 2017',
        url='https://www.legislation.gov.uk/uksi/2017/692/contents',
        description='UK anti-money laundering regulations',
    )


@pytest.fixture
def sample_watcher(sample_source: Source) -> Watcher:
    """Create a sample watcher for testing."""
    return Watcher(
        source=sample_source,
        comparison_strategy=ComparisonStrategy.MARKDOWN,
        enabled=True,
        ignore_patterns=['last-updated', 'copyright-year'],
    )


@pytest.fixture
def sample_snapshot(sample_source: Source) -> Snapshot:
    """Create a sample snapshot for testing."""
    return Snapshot(
        source=sample_source,
        timestamp=datetime.now(timezone.utc),
        content_hash='abc123def456',
        file_path='/storage/snapshots/watcher_123/snapshot.html',
    )


@pytest.fixture
def sample_alert(
    sample_watcher: Watcher, sample_snapshot: Snapshot
) -> Alert:
    """Create a sample alert for testing."""
    old_snapshot = Snapshot(
        source=sample_watcher.source,
        timestamp=datetime.now(timezone.utc),
        content_hash='old_hash',
        file_path='/storage/snapshots/old.html',
    )

    new_snapshot = Snapshot(
        source=sample_watcher.source,
        timestamp=datetime.now(timezone.utc),
        content_hash='new_hash',
        file_path='/storage/snapshots/new.html',
    )

    return Alert(
        watcher=sample_watcher,
        old_snapshot=old_snapshot,
        new_snapshot=new_snapshot,
    )
