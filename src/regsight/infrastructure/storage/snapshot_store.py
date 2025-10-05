"""Snapshot storage management for HTML files."""

import hashlib
from datetime import datetime
from pathlib import Path
from typing import Optional


class SnapshotStore:
    """Manages file storage for HTML snapshots."""

    def __init__(self, base_path: str):
        """
        Initialize snapshot store.

        Args:
            base_path: Root directory for snapshot storage
        """
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def save_snapshot(
        self, watcher_uuid: str, content: str, timestamp: datetime
    ) -> tuple[str, str]:
        """
        Save HTML snapshot to filesystem.

        Uses content-addressable storage where hash determines filename.
        Organizes snapshots by watcher UUID for easy management.

        Args:
            watcher_uuid: UUID of the watcher
            content: HTML content to save
            timestamp: Timestamp of the snapshot

        Returns:
            Tuple of (file_path, content_hash)
        """
        # Content-addressable: hash determines filename
        content_hash = hashlib.sha256(content.encode('utf-8')).hexdigest()

        # Organize by watcher UUID
        watcher_dir = self.base_path / watcher_uuid
        watcher_dir.mkdir(exist_ok=True)

        # Filename: timestamp_hash.html
        filename = f'{int(timestamp.timestamp())}_{content_hash[:8]}.html'
        file_path = watcher_dir / filename

        # Write content
        file_path.write_text(content, encoding='utf-8')

        return str(file_path), content_hash

    def load_snapshot(self, file_path: str) -> str:
        """
        Load HTML snapshot from filesystem.

        Args:
            file_path: Path to the snapshot file

        Returns:
            HTML content as string

        Raises:
            FileNotFoundError: If snapshot file doesn't exist
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f'Snapshot not found: {file_path}')

        return path.read_text(encoding='utf-8')

    def delete_old_snapshots(
        self, watcher_uuid: str, keep_count: int = 100
    ) -> int:
        """
        Delete old snapshots, keeping only the most recent.

        Args:
            watcher_uuid: UUID of the watcher
            keep_count: Number of recent snapshots to keep

        Returns:
            Number of snapshots deleted
        """
        watcher_dir = self.base_path / watcher_uuid
        if not watcher_dir.exists():
            return 0

        # Get all snapshots sorted by modification time (newest first)
        snapshots = sorted(
            watcher_dir.glob('*.html'),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

        # Delete old snapshots beyond keep_count
        deleted = 0
        for snapshot in snapshots[keep_count:]:
            snapshot.unlink()
            deleted += 1

        return deleted

    def get_snapshot_count(self, watcher_uuid: str) -> int:
        """
        Get the number of snapshots for a watcher.

        Args:
            watcher_uuid: UUID of the watcher

        Returns:
            Number of snapshots
        """
        watcher_dir = self.base_path / watcher_uuid
        if not watcher_dir.exists():
            return 0

        return len(list(watcher_dir.glob('*.html')))

    def snapshot_exists(self, file_path: str) -> bool:
        """
        Check if a snapshot file exists.

        Args:
            file_path: Path to check

        Returns:
            True if file exists, False otherwise
        """
        return Path(file_path).exists()
