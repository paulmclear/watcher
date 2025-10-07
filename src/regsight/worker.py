"""
RegSight Watcher - Background Worker Process

This module provides the dedicated worker process for automated watcher execution.
It uses APScheduler to run all enabled watchers on a configurable schedule.

Separate from the web application to allow independent scaling and monitoring.
"""

import logging
import sys
import time
from datetime import datetime, timezone
from typing import Optional

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from regsight.application.alert_service import AlertService
from regsight.application.watcher_service import WatcherService
from regsight.infrastructure.comparison.factory import ComparatorFactory
from regsight.infrastructure.config import settings
from regsight.infrastructure.database.repositories import (
    SQLAlertRepository,
    SQLSnapshotRepository,
    SQLSourceRepository,
    SQLWatcherRepository,
)
from regsight.infrastructure.database.session import engine, get_db_session
from regsight.infrastructure.http.fetcher import HttpFetcher
from regsight.infrastructure.storage.diff_generator import DiffGenerator
from regsight.infrastructure.storage.snapshot_store import SnapshotStore

# Configure logging
logging.basicConfig(
    level=settings.log_level,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


class WorkerHealth:
    """Track worker health metrics"""

    def __init__(self):
        self.last_run: Optional[datetime] = None
        self.last_success: Optional[datetime] = None
        self.last_error: Optional[str] = None
        self.total_runs = 0
        self.successful_runs = 0
        self.failed_runs = 0
        self.started_at = datetime.now(timezone.utc)

    def record_success(self):
        """Record successful run"""
        now = datetime.now(timezone.utc)
        self.last_run = now
        self.last_success = now
        self.last_error = None
        self.total_runs += 1
        self.successful_runs += 1

    def record_failure(self, error: str):
        """Record failed run"""
        self.last_run = datetime.now(timezone.utc)
        self.last_error = error
        self.total_runs += 1
        self.failed_runs += 1

    def is_healthy(self) -> bool:
        """Check if worker is healthy"""
        if self.last_run is None:
            return True  # Not run yet, considered healthy

        # If last run was more than 25 hours ago, something is wrong
        time_since_last_run = datetime.now(timezone.utc) - self.last_run
        if time_since_last_run.total_seconds() > 25 * 3600:
            return False

        # If success rate is below 50%, something is wrong
        if self.total_runs > 0 and self.successful_runs / self.total_runs < 0.5:
            return False

        return True

    def get_status(self) -> dict:
        """Get health status as dict"""
        return {
            'started_at': self.started_at.isoformat(),
            'last_run': self.last_run.isoformat() if self.last_run else None,
            'last_success': self.last_success.isoformat() if self.last_success else None,
            'last_error': self.last_error,
            'total_runs': self.total_runs,
            'successful_runs': self.successful_runs,
            'failed_runs': self.failed_runs,
            'is_healthy': self.is_healthy(),
            'uptime_seconds': (datetime.now(timezone.utc) - self.started_at).total_seconds(),
        }


# Global health tracker
health = WorkerHealth()


def execute_all_watchers():
    """
    Execute all enabled watchers.

    This is the main scheduled task that runs periodically.
    """
    logger.info('Starting scheduled watcher execution')
    start_time = time.time()

    try:
        with get_db_session() as db:
            # Initialize repositories
            watcher_repo = SQLWatcherRepository(db)
            snapshot_repo = SQLSnapshotRepository(db)
            source_repo = SQLSourceRepository(db)
            alert_repo = SQLAlertRepository(db)

            # Initialize infrastructure
            snapshot_store = SnapshotStore(settings.storage_path)
            http_fetcher = HttpFetcher(
                timeout=settings.request_timeout,
                user_agent=settings.user_agent,
            )
            diff_generator = DiffGenerator(settings.storage_path)
            comparator_factory = ComparatorFactory()

            # Initialize services
            alert_service = AlertService(alert_repo=alert_repo, diff_generator=diff_generator)

            watcher_service = WatcherService(
                watcher_repo=watcher_repo,
                snapshot_repo=snapshot_repo,
                source_repo=source_repo,
                alert_service=alert_service,
                snapshot_store=snapshot_store,
                http_fetcher=http_fetcher,
                comparator_factory=comparator_factory,
            )

            # Execute all enabled watchers
            alerts = watcher_service.execute_all_enabled()

            elapsed = time.time() - start_time
            logger.info(
                f'Watcher execution completed: {len(alerts)} alerts created in {elapsed:.2f}s'
            )

            # Record success
            health.record_success()

            return alerts

    except Exception as e:
        elapsed = time.time() - start_time
        error_msg = f'Watcher execution failed after {elapsed:.2f}s: {str(e)}'
        logger.error(error_msg, exc_info=True)

        # Record failure
        health.record_failure(str(e))

        # Re-raise to allow scheduler to handle retries
        raise


def run_worker():
    """
    Run the background worker process.

    This starts the scheduler and blocks until interrupted.
    """
    if not settings.scheduler_enabled:
        logger.warning('Scheduler is disabled in configuration')
        return

    logger.info('Starting RegSight Watcher worker process')
    logger.info(f'Schedule: Daily at {settings.scheduler_hour:02d}:00 {settings.scheduler_timezone}')
    logger.info(f'Storage path: {settings.storage_path}')
    logger.info(f'Database: {settings.database_url.split("@")[-1]}')  # Hide credentials

    # Verify database connection
    try:
        with engine.connect():
            logger.info('Database connection successful')
    except Exception as e:
        logger.error(f'Database connection failed: {e}')
        sys.exit(1)

    # Create scheduler
    scheduler = BlockingScheduler(timezone=settings.scheduler_timezone)

    # Add scheduled job
    trigger = CronTrigger(
        hour=settings.scheduler_hour,
        minute=0,
        timezone=settings.scheduler_timezone,
    )

    scheduler.add_job(
        execute_all_watchers,
        trigger=trigger,
        id='execute_watchers',
        name='Execute all enabled watchers',
        replace_existing=True,
        max_instances=1,  # Prevent concurrent executions
    )

    logger.info('Worker process started successfully')
    logger.info('Press Ctrl+C to stop')

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info('Worker process shutting down...')
        scheduler.shutdown()
        logger.info('Worker process stopped')


def get_health_status() -> dict:
    """
    Get current health status.

    This can be called from a health check endpoint.
    """
    return health.get_status()


if __name__ == '__main__':
    run_worker()
