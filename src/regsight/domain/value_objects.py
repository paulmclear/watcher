"""Domain value objects for RegSight Watcher."""

from enum import Enum


class ComparisonStrategy(str, Enum):
    """Strategy for comparing HTML content."""

    HTML = 'html'
    MARKDOWN = 'markdown'
    TEXT = 'text'


class AlertStatus(str, Enum):
    """Alert lifecycle states."""

    NOT_STARTED = 'not_started'
    IN_PROGRESS = 'in_progress'
    CLOSED = 'closed'
