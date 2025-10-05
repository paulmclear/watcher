"""Pydantic schemas for watchers."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, HttpUrl

from regsight.domain.entities import Watcher
from regsight.domain.value_objects import ComparisonStrategy


class SourceRequest(BaseModel):
    """Request to create a source."""

    title: str
    url: HttpUrl
    description: Optional[str] = None


class WatcherRequest(BaseModel):
    """Request to create a watcher."""

    source: SourceRequest
    comparison_strategy: ComparisonStrategy = ComparisonStrategy.HTML
    enabled: bool = True


class SourceResponse(BaseModel):
    """Source response schema."""

    uuid: str
    title: str
    url: str
    description: Optional[str] = None

    class Config:
        from_attributes = True


class SnapshotSummary(BaseModel):
    """Snapshot summary for watcher response."""

    uuid: str
    timestamp: datetime
    content_hash: str

    class Config:
        from_attributes = True


class WatcherResponse(BaseModel):
    """Watcher response schema."""

    uuid: str
    source: SourceResponse
    comparison_strategy: ComparisonStrategy
    enabled: bool
    created_at: datetime
    modified_at: datetime
    last_check: Optional[datetime] = None

    @classmethod
    def from_domain(cls, watcher: Watcher) -> 'WatcherResponse':
        """
        Create response from domain entity.

        Args:
            watcher: Domain watcher entity

        Returns:
            WatcherResponse
        """
        return cls(
            uuid=watcher.uuid,
            source=SourceResponse(
                uuid=watcher.source.uuid,
                title=watcher.source.title,
                url=str(watcher.source.url),
                description=watcher.source.description,
            ),
            comparison_strategy=watcher.comparison_strategy,
            enabled=watcher.enabled,
            created_at=watcher.created_at,
            modified_at=watcher.modified_at,
            last_check=watcher.last_check,
        )

    class Config:
        from_attributes = True


class WatcherListResponse(BaseModel):
    """Watcher list response with pagination info."""

    watchers: list[WatcherResponse]
    total: int


class WatcherUpdateRequest(BaseModel):
    """Request to update a watcher."""

    comparison_strategy: Optional[ComparisonStrategy] = None
    enabled: Optional[bool] = None
