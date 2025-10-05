"""Domain exceptions for RegSight Watcher."""


class DomainException(Exception):
    """Base exception for domain errors."""

    pass


class SourceNotFoundError(DomainException):
    """Source does not exist."""

    pass


class WatcherNotFoundError(DomainException):
    """Watcher does not exist."""

    pass


class InvalidStateTransitionError(DomainException):
    """Invalid alert status transition."""

    pass
