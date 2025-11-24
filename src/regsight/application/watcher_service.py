"""Watcher service for orchestrating watcher execution."""

import logging
from datetime import datetime, timezone
from typing import Optional

from regsight.domain.entities import Alert, Snapshot, Watcher
from regsight.infrastructure.comparison.factory import ComparatorFactory
from regsight.infrastructure.database.repositories import (
    SnapshotRepository,
    SourceRepository,
    WatcherRepository,
)
from regsight.infrastructure.http.fetcher import HttpFetcher
from regsight.infrastructure.storage.snapshot_store import SnapshotStore

from .alert_service import AlertService

logger = logging.getLogger(__name__)


class WatcherService:
    """Orchestrates watcher execution workflow."""

    def __init__(
        self,
        watcher_repo: WatcherRepository,
        snapshot_repo: SnapshotRepository,
        source_repo: SourceRepository,
        alert_service: AlertService,
        snapshot_store: SnapshotStore,
        http_fetcher: HttpFetcher,
        comparator_factory: ComparatorFactory,
    ):
        """
        Initialize watcher service.

        Args:
            watcher_repo: Repository for watcher persistence
            snapshot_repo: Repository for snapshot persistence
            source_repo: Repository for source persistence
            alert_service: Service for alert operations
            snapshot_store: Storage for snapshot files
            http_fetcher: HTTP fetcher for web pages
            comparator_factory: Factory for comparison strategies
        """
        self.watcher_repo = watcher_repo
        self.snapshot_repo = snapshot_repo
        self.source_repo = source_repo
        self.alert_service = alert_service
        self.snapshot_store = snapshot_store
        self.http_fetcher = http_fetcher
        self.comparator_factory = comparator_factory

    def create_watcher(self, watcher: Watcher) -> Watcher:
        """
        Create a new watcher.

        Args:
            watcher: Watcher entity to create (with unsaved source)

        Returns:
            Created watcher with UUID assigned
        """
        # Save source first if it doesn't have an ID
        if not watcher.source.id:
            watcher.source = self.source_repo.save(watcher.source)

        # Now save the watcher
        return self.watcher_repo.save(watcher)

    def execute_watcher(self, watcher_uuid: str) -> Optional[Alert]:
        """
        Execute a single watcher: fetch, compare, alert if changed.

        Workflow:
        1. Get watcher from repository
        2. Fetch current content from source URL
        3. Save snapshot to storage
        4. Get previous snapshot
        5. Compare content hashes
        6. If different, run deep semantic comparison
        7. If semantically different, create alert

        Args:
            watcher_uuid: UUID of watcher to execute

        Returns:
            Alert if change detected, None otherwise

        Raises:
            Various exceptions from HTTP fetch or storage operations
        """
        # 1. Get watcher
        watcher = self.watcher_repo.get_by_uuid(watcher_uuid)
        if not watcher or not watcher.enabled:
            logger.info(f'Watcher {watcher_uuid} not found or disabled, skipping')
            return None

        logger.info(f'Executing watcher {watcher_uuid} for {watcher.source.url}')

        # 2. Fetch current content
        try:
            content = self.http_fetcher.fetch(watcher.source.url)
        except Exception as e:
            logger.error(f'Failed to fetch content for watcher {watcher_uuid}: {e}')
            raise

        # 3. Save snapshot
        timestamp = datetime.now(timezone.utc)
        file_path, content_hash = self.snapshot_store.save_snapshot(
            watcher.uuid, content, timestamp
        )

        snapshot = Snapshot(
            source=watcher.source,
            timestamp=timestamp,
            content_hash=content_hash,
            file_path=file_path,
        )
        snapshot = self.snapshot_repo.save(snapshot)

        # Update watcher's last_check timestamp
        watcher.last_check = timestamp
        self.watcher_repo.save(watcher)

        logger.info(f'Saved snapshot {snapshot.uuid} with hash {content_hash[:8]}')

        # 4. Get previous snapshot
        previous = self.snapshot_repo.get_latest_for_source(
            watcher.source.id, before=timestamp
        )

        if not previous:
            logger.info('No previous snapshot, this is the first capture')
            return None

        # 5. Compare content hashes
        if not snapshot.is_different_from(previous):
            logger.info('Content hash identical, no changes detected')
            return None

        logger.info('Content hash changed, performing deep comparison')

        # 6. Deep comparison with strategy
        comparator = self.comparator_factory.get(
            watcher.comparison_strategy, ignore_patterns=watcher.ignore_patterns
        )

        old_content = self.snapshot_store.load_snapshot(previous.file_path)
        new_content = self.snapshot_store.load_snapshot(snapshot.file_path)

        if not comparator.is_different(old_content, new_content):
            logger.info(
                'Content semantically identical despite hash change (likely noise)'
            )
            return None

        logger.info('Semantic difference detected, creating alert')

        # 7. Create alert
        alert = self.alert_service.create_alert(
            watcher=watcher, old_snapshot=previous, new_snapshot=snapshot
        )

        logger.info(f'Created alert {alert.uuid}')
        return alert

    def execute_all_enabled(self) -> list[Alert]:
        """
        Execute all enabled watchers.

        Returns:
            List of alerts created (if any)
        """
        watchers = self.watcher_repo.get_all_enabled()
        logger.info(f'Executing {len(watchers)} enabled watchers')

        alerts = []

        for watcher in watchers:
            try:
                alert = self.execute_watcher(watcher.uuid)
                if alert:
                    alerts.append(alert)
            except Exception as e:
                logger.error(
                    f'Watcher {watcher.uuid} execution failed: {e}',
                    exc_info=True,
                )
                # Continue with next watcher

        logger.info(f'Execution complete: {len(alerts)} alerts created')
        return alerts
