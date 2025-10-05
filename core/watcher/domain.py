import typing as t
import datetime as dt
import enum
from dataclasses import dataclass

from nanoid import generate as generate_nanoid


def get_timestamp() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class AlertStatus(enum.Enum):
    NOT_STARTED = 'NOT_STARTED'
    IN_PROGRESS = 'IN_PROGRESS'
    CLOSED = 'CLOSED'


class NanoIdMixin:
    ''' Mixin to provide nanoid '''
    nanoid: str = generate_nanoid()


class IntIdMixin:
    ''' Mixin to provide int id '''
    id: t.Optional[int] = None


class TimestampMixin:
    created_at: dt.datetime = get_timestamp()
    modified_at: dt.datetime = get_timestamp()


@dataclass
class Source(NanoIdMixin, IntIdMixin):
    ''' a source to be watched '''
    title: str
    url: str
    description: t.Optional[str] = None


@dataclass
class SourceIndex(NanoIdMixin, IntIdMixin):
    ''' a source at a point in time '''
    source: Source
    timestamp: int
    hashed: str


@dataclass
class Watcher(NanoIdMixin, IntIdMixin):
    ''' Configuration for a source to be watched '''
    key: str
    data_dir: str
    compare_strategy: str
    source: Source


@dataclass
class Alert(NanoIdMixin, IntIdMixin, TimestampMixin):
    ''' An alert associated with a watcher '''
    watcher: Watcher
    status: AlertStatus


@dataclass
class AlertHistory(NanoIdMixin, IntIdMixin, TimestampMixin):
    ''' A record of alert history '''
    from_status: AlertStatus
    to_status: AlertStatus
