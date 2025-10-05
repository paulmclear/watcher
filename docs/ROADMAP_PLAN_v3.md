# RegSight Watcher - Development Roadmap v3.0 (Clean Slate)

**Document Version**: 3.0 - **GREENFIELD BUILD**
**Date**: 2025-10-05
**Status**: Planning Phase (Clean Slate Approach)
**Estimated Timeline**: 5-6 weeks to production

---

## Executive Summary

This roadmap **builds the optimal architecture from scratch**, incorporating lessons from the POC but not constrained by its implementation. We'll build database-first, service-oriented, with the web UI as the primary interface from day one.

### Why Clean Slate?

**POC served its purpose:** Validated that web scraping + diff detection works for regulatory monitoring.

**POC limitations:**
- File-based architecture doesn't scale
- No proper separation of concerns
- Missing critical features (auth, scheduling, audit)
- Dual architecture attempt was half-finished

**New approach:**
- Build **production-ready architecture immediately**
- DDD from day one (not refactoring to DDD)
- Database as source of truth from the start
- Web UI primary, CLI secondary (for automation)
- Test-driven development throughout

### What We Learned from POC

| POC Insight | How v3.0 Incorporates It |
|-------------|-------------------------|
| **HTML storage works** | Keep snapshots in files, metadata in DB |
| **Comparison strategies needed** | Implement as strategy pattern from start |
| **Config complexity** | Use database with proper models, not JSON |
| **Hash-based detection works** | Implement properly with database indexing |
| **Diffs are large** | Store in files, not database BLOBs |
| **53 sources manageable** | Migrate as seed data during initial setup |

---

## Architecture Philosophy

### Clean Architecture Principles

```
┌─────────────────────────────────────────────────────────┐
│                   WEB INTERFACE (Primary)                │
│    FastAPI routes → Jinja2 Templates → REST API         │
│    Frontend: AlpineJS + TailwindCSS + DaisyUI           │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│              APPLICATION LAYER (Services)                │
│   WatcherService, AlertService, SourceService           │
│   • Business logic orchestration                         │
│   • Transaction boundaries                               │
│   • Use case implementations                             │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│                 DOMAIN LAYER (Entities)                  │
│   Source, Watcher, Alert, Snapshot, User                │
│   • Pydantic models for validation                       │
│   • Pure business logic                                  │
│   • Domain rules and validation                          │
│   • No infrastructure dependencies                       │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│          INFRASTRUCTURE LAYER (Persistence)              │
│   Repositories (SQLAlchemy) + Storage (Filesystem)       │
│   • MySQL database operations                            │
│   • File I/O for snapshots                               │
│   • External service integrations                        │
└─────────────────────────────────────────────────────────┘
```

### Key Architectural Decisions

**1. Database as Source of Truth**
- MySQL from day one (development and production)
- All configuration in database (no config.json in production)
- Proper migrations with Alembic
- Full audit trail for compliance

**2. File Storage for Immutable Data**
- HTML snapshots stay in files (too large for DB)
- Generated diffs stay in files (ephemeral, regenerable)
- Content-addressable storage (hash-based paths)
- S3-compatible interface (easy to move to cloud later)

**3. Web-First Design**
- Web UI is the primary interface
- CLI exists for automation and admin tasks
- REST API for future integrations
- All features accessible via web

**4. Proper Domain Models**
```python
# Not this (POC approach):
watcher = WebWatcher(key, url, strategy)

# This (proper DDD with Pydantic):
source = Source(title="UK MLR Reg.1", url="https://...")
watcher = Watcher(source=source, strategy=ComparisonStrategy.MARKDOWN)
alert = Alert(watcher=watcher, old_snapshot=snap1, new_snapshot=snap2)

# DTOs for API (Pydantic schemas):
class AlertResponse(BaseModel):
    uuid: str
    status: AlertStatus
    created_at: datetime
```

**5. Testability from Start**
- All services dependency-injected
- Repository pattern for data access
- Mock external HTTP calls
- Integration tests with test database

---

## Development Phases

### 🏗️ Phase 1: Foundation (Week 1)

**Goal**: Database, domain models, core infrastructure

This builds the **foundation right** so everything else is easier.

#### 1A: Project Structure & Dependencies (Day 1)

**Tasks:**
- [ ] Create clean project structure:
  ```
  regsight-watcher/
  ├── src/
  │   ├── regsight/
  │   │   ├── __init__.py
  │   │   ├── domain/              # Pure domain logic
  │   │   │   ├── __init__.py
  │   │   │   ├── entities.py      # Source, Watcher, Alert, etc.
  │   │   │   ├── value_objects.py # ComparisonStrategy, AlertStatus
  │   │   │   └── exceptions.py    # Domain exceptions
  │   │   ├── application/         # Use cases / services
  │   │   │   ├── __init__.py
  │   │   │   ├── watcher_service.py
  │   │   │   ├── alert_service.py
  │   │   │   └── source_service.py
  │   │   ├── infrastructure/      # External concerns
  │   │   │   ├── __init__.py
  │   │   │   ├── database/
  │   │   │   │   ├── __init__.py
  │   │   │   │   ├── models.py    # SQLAlchemy ORM
  │   │   │   │   ├── repositories.py
  │   │   │   │   └── session.py
  │   │   │   ├── storage/
  │   │   │   │   ├── __init__.py
  │   │   │   │   ├── snapshot_store.py
  │   │   │   │   └── diff_generator.py
  │   │   │   ├── http/
  │   │   │   │   ├── __init__.py
  │   │   │   │   └── fetcher.py   # Web page fetching
  │   │   │   └── comparison/
  │   │   │       ├── __init__.py
  │   │   │       ├── base.py
  │   │   │       ├── html_strategy.py
  │   │   │       └── markdown_strategy.py
  │   │   └── web/                 # Web interface
  │   │       ├── __init__.py
  │   │       ├── app.py
  │   │       ├── auth.py
  │   │       ├── dependencies.py  # FastAPI dependencies
  │   │       ├── routes/
  │   │       │   ├── alerts.py
  │   │       │   ├── watchers.py
  │   │       │   └── dashboard.py
  │   │       ├── schemas/         # Pydantic DTOs
  │   │       │   ├── alert.py
  │   │       │   ├── watcher.py
  │   │       │   └── source.py
  │   │       ├── templates/       # Jinja2 templates
  │   │       └── static/
  │   │           ├── css/         # TailwindCSS
  │   │           └── js/          # AlpineJS components
  │   └── cli.py                   # CLI entry point
  ├── tests/
  │   ├── unit/
  │   ├── integration/
  │   └── conftest.py
  ├── alembic/                     # Database migrations
  ├── storage/                     # File storage (gitignored)
  │   └── snapshots/
  ├── docker/
  │   ├── Dockerfile
  │   └── docker-compose.yml
  ├── pyproject.toml
  ├── .env.example
  └── README.md
  ```

- [ ] Update `pyproject.toml` with all dependencies:
  ```toml
  [tool.poetry.dependencies]
  python = "^3.11"

  # Web framework
  fastapi = "^0.115"
  uvicorn = {extras = ["standard"], version = "^0.32"}
  jinja2 = "^3.1"
  python-multipart = "^0.0.9"

  # Database
  sqlalchemy = "^2.0"
  alembic = "^1.13"
  pymysql = "^1.1"
  cryptography = "^43.0"  # For MySQL connection

  # Authentication & security
  python-jose = {extras = ["cryptography"], version = "^3.3"}
  passlib = {extras = ["bcrypt"], version = "^1.7"}
  python-dotenv = "^1.0"

  # Web scraping
  requests = "^2.32.3"
  beautifulsoup4 = "^4.12"
  markdownify = "^1.1.0"

  # Task scheduling
  apscheduler = "^3.10"

  # Validation & DTOs
  pydantic = "^2.0"
  pydantic-settings = "^2.0"

  [tool.poetry.group.dev.dependencies]
  # Testing
  pytest = "^8.0"
  pytest-cov = "^5.0"
  pytest-mock = "^3.12"
  factory-boy = "^3.3"
  freezegun = "^1.5"
  responses = "^0.25"

  # Code quality
  ruff = "^0.9.7"
  mypy = "^1.15.0"
  pre-commit = "^3.6"

  # Type stubs
  types-requests = "^2.31"
  types-beautifulsoup4 = "^4.12"
  ```

- [ ] Create environment configuration:
  ```python
  # src/regsight/infrastructure/config.py
  from pydantic_settings import BaseSettings, SettingsConfigDict

  class Settings(BaseSettings):
      # Database
      database_url: str = "mysql+pymysql://regsight:password@localhost/regsight_watcher"

      # Storage
      storage_path: str = "./storage/snapshots"

      # Scheduler
      scheduler_enabled: bool = True
      scheduler_hour: int = 2  # 2 AM UTC
      scheduler_timezone: str = "UTC"

      # Security
      secret_key: str
      bcrypt_rounds: int = 12

      # Logging
      log_level: str = "INFO"
      log_format: str = "json"

      # External services
      request_timeout: int = 30
      user_agent: str = "RegSight-Watcher/1.0"

      model_config = SettingsConfigDict(
          env_file=".env",
          env_file_encoding="utf-8"
      )

  settings = Settings()
  ```

- [ ] Create `.env.example`:
  ```bash
  # Database
  DATABASE_URL=mysql+pymysql://regsight:password@localhost/regsight_watcher

  # Security
  SECRET_KEY=generate-a-secret-key-here

  # Storage
  STORAGE_PATH=./storage/snapshots

  # Scheduler
  SCHEDULER_ENABLED=true
  SCHEDULER_HOUR=2
  SCHEDULER_TIMEZONE=UTC

  # Logging
  LOG_LEVEL=INFO
  LOG_FORMAT=json
  ```

**Acceptance Criteria:**
- Project structure created and documented
- All dependencies installable via `poetry install`
- Environment configuration loads from `.env`
- No POC code copied over (clean slate)

---

#### 1B: Domain Layer (Days 2-3)

**Tasks:**
- [ ] Create domain entities in `src/regsight/domain/entities.py`:
  ```python
  from datetime import datetime, timezone
  from typing import Optional
  from uuid import uuid4
  from pydantic import BaseModel, Field, field_validator

  from .value_objects import ComparisonStrategy, AlertStatus


  class Source(BaseModel):
      """A regulatory document or webpage to monitor"""
      title: str
      url: str
      description: Optional[str] = None
      id: Optional[int] = None
      uuid: str = Field(default_factory=lambda: str(uuid4()))
      created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

      @field_validator('url')
      @classmethod
      def validate_url(cls, v: str) -> str:
          if not v.startswith(('http://', 'https://')):
              raise ValueError(f"Invalid URL: {v}")
          return v

      class Config:
          from_attributes = True


  class Watcher(BaseModel):
      """Configuration for monitoring a source"""
      source: Source
      comparison_strategy: ComparisonStrategy
      enabled: bool = True
      ignore_patterns: list[str] = Field(default_factory=list)
      id: Optional[int] = None
      uuid: str = Field(default_factory=lambda: str(uuid4()))
      created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

      @property
      def storage_key(self) -> str:
          """Generate consistent storage key for this watcher"""
          return f"watcher_{self.uuid}"

      class Config:
          from_attributes = True


  class Snapshot(BaseModel):
      """A point-in-time capture of a source"""
      source: Source
      timestamp: datetime
      content_hash: str
      file_path: str
      id: Optional[int] = None
      uuid: str = Field(default_factory=lambda: str(uuid4()))

      def is_different_from(self, other: 'Snapshot') -> bool:
          """Compare content hashes"""
          return self.content_hash != other.content_hash

      class Config:
          from_attributes = True


  class Alert(BaseModel):
      """An alert for detected changes"""
      watcher: Watcher
      old_snapshot: Snapshot
      new_snapshot: Snapshot
      status: AlertStatus = AlertStatus.NOT_STARTED
      assigned_to: Optional[str] = None
      notes: Optional[str] = None
      id: Optional[int] = None
      uuid: str = Field(default_factory=lambda: str(uuid4()))
      created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
      modified_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

      def mark_in_progress(self, assigned_to: Optional[str] = None):
          """Transition to in-progress state"""
          if self.status == AlertStatus.CLOSED:
              raise ValueError("Cannot reopen closed alert")
          self.status = AlertStatus.IN_PROGRESS
          self.assigned_to = assigned_to
          self.modified_at = datetime.now(timezone.utc)

      def close(self, notes: Optional[str] = None):
          """Transition to closed state"""
          self.status = AlertStatus.CLOSED
          if notes:
              self.notes = notes
          self.modified_at = datetime.now(timezone.utc)

      class Config:
          from_attributes = True


  class User(BaseModel):
      """System user (analyst)"""
      username: str
      email: str
      password_hash: str
      is_active: bool = True
      id: Optional[int] = None
      uuid: str = Field(default_factory=lambda: str(uuid4()))
      created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

      class Config:
          from_attributes = True
  ```

- [ ] Create value objects in `src/regsight/domain/value_objects.py`:
  ```python
  from enum import Enum

  class ComparisonStrategy(str, Enum):
      """Strategy for comparing HTML content"""
      HTML = "html"
      MARKDOWN = "markdown"
      TEXT = "text"

  class AlertStatus(str, Enum):
      """Alert lifecycle states"""
      NOT_STARTED = "not_started"
      IN_PROGRESS = "in_progress"
      CLOSED = "closed"
  ```

- [ ] Create domain exceptions in `src/regsight/domain/exceptions.py`:
  ```python
  class DomainException(Exception):
      """Base exception for domain errors"""
      pass

  class SourceNotFoundError(DomainException):
      """Source does not exist"""
      pass

  class WatcherNotFoundError(DomainException):
      """Watcher does not exist"""
      pass

  class InvalidStateTransitionError(DomainException):
      """Invalid alert status transition"""
      pass
  ```

- [ ] Write domain model tests in `tests/unit/test_domain.py`:
  ```python
  from regsight.domain.entities import Source, Watcher, Alert, Snapshot
  from regsight.domain.value_objects import ComparisonStrategy, AlertStatus
  import pytest

  def test_source_requires_valid_url():
      with pytest.raises(ValueError):
          Source(title="Test", url="invalid-url")

  def test_watcher_generates_storage_key():
      source = Source(title="Test", url="https://example.com")
      watcher = Watcher(source=source, comparison_strategy=ComparisonStrategy.HTML)

      assert watcher.storage_key.startswith("watcher_")
      assert len(watcher.storage_key) > 10  # UUID appended

  def test_alert_lifecycle():
      # Setup
      source = Source(title="Test", url="https://example.com")
      watcher = Watcher(source=source, comparison_strategy=ComparisonStrategy.HTML)
      snap1 = Snapshot(source=source, timestamp=datetime.now(), content_hash="abc", file_path="/tmp/1")
      snap2 = Snapshot(source=source, timestamp=datetime.now(), content_hash="def", file_path="/tmp/2")

      alert = Alert(watcher=watcher, old_snapshot=snap1, new_snapshot=snap2)

      # Test transitions
      assert alert.status == AlertStatus.NOT_STARTED

      alert.mark_in_progress(assigned_to="analyst@example.com")
      assert alert.status == AlertStatus.IN_PROGRESS
      assert alert.assigned_to == "analyst@example.com"

      alert.close(notes="Reviewed - no action needed")
      assert alert.status == AlertStatus.CLOSED
      assert alert.notes == "Reviewed - no action needed"

      # Cannot reopen
      with pytest.raises(ValueError):
          alert.mark_in_progress()
  ```

**Acceptance Criteria:**
- Domain entities defined with proper validation
- Business rules enforced in domain layer
- No infrastructure dependencies in domain code
- All domain tests passing
- Type hints complete, mypy passes

---

#### 1C: Database Infrastructure (Days 3-4)

**Tasks:**
- [ ] Create SQLAlchemy models in `src/regsight/infrastructure/database/models.py`:
  ```python
  from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Enum
  from sqlalchemy.orm import declarative_base, relationship
  from datetime import datetime, timezone

  from regsight.domain.value_objects import ComparisonStrategy, AlertStatus

  Base = declarative_base()

  class SourceModel(Base):
      __tablename__ = 'sources'

      id = Column(Integer, primary_key=True)
      uuid = Column(String(36), unique=True, nullable=False, index=True)
      title = Column(String(200), nullable=False)
      url = Column(String(1000), nullable=False, unique=True)
      description = Column(Text)
      created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

      # Relationships
      watchers = relationship('WatcherModel', back_populates='source')
      snapshots = relationship('SnapshotModel', back_populates='source')


  class WatcherModel(Base):
      __tablename__ = 'watchers'

      id = Column(Integer, primary_key=True)
      uuid = Column(String(36), unique=True, nullable=False, index=True)
      source_id = Column(Integer, ForeignKey('sources.id'), nullable=False)
      comparison_strategy = Column(Enum(ComparisonStrategy), nullable=False)
      enabled = Column(Boolean, default=True, nullable=False, index=True)
      ignore_patterns = Column(Text)  # JSON array stored as text
      created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

      # Relationships
      source = relationship('SourceModel', back_populates='watchers')
      alerts = relationship('AlertModel', back_populates='watcher')


  class SnapshotModel(Base):
      __tablename__ = 'snapshots'

      id = Column(Integer, primary_key=True)
      uuid = Column(String(36), unique=True, nullable=False, index=True)
      source_id = Column(Integer, ForeignKey('sources.id'), nullable=False)
      timestamp = Column(DateTime, nullable=False, index=True)
      content_hash = Column(String(64), nullable=False)  # SHA256
      file_path = Column(String(500), nullable=False)

      # Relationships
      source = relationship('SourceModel', back_populates='snapshots')

      # Composite index for efficient queries
      __table_args__ = (
          Index('ix_snapshots_source_timestamp', 'source_id', 'timestamp'),
      )


  class AlertModel(Base):
      __tablename__ = 'alerts'

      id = Column(Integer, primary_key=True)
      uuid = Column(String(36), unique=True, nullable=False, index=True)
      watcher_id = Column(Integer, ForeignKey('watchers.id'), nullable=False)
      old_snapshot_id = Column(Integer, ForeignKey('snapshots.id'), nullable=False)
      new_snapshot_id = Column(Integer, ForeignKey('snapshots.id'), nullable=False)
      status = Column(Enum(AlertStatus), nullable=False, default=AlertStatus.NOT_STARTED, index=True)
      assigned_to = Column(String(100))
      notes = Column(Text)
      created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), index=True)
      modified_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

      # Relationships
      watcher = relationship('WatcherModel', back_populates='alerts')
      old_snapshot = relationship('SnapshotModel', foreign_keys=[old_snapshot_id])
      new_snapshot = relationship('SnapshotModel', foreign_keys=[new_snapshot_id])


  class UserModel(Base):
      __tablename__ = 'users'

      id = Column(Integer, primary_key=True)
      uuid = Column(String(36), unique=True, nullable=False, index=True)
      username = Column(String(50), unique=True, nullable=False)
      email = Column(String(100), unique=True, nullable=False)
      password_hash = Column(String(128), nullable=False)
      is_active = Column(Boolean, default=True, nullable=False)
      created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
  ```

- [ ] Create database session management in `src/regsight/infrastructure/database/session.py`:
  ```python
  from sqlalchemy import create_engine
  from sqlalchemy.orm import sessionmaker, scoped_session
  from contextlib import contextmanager

  from regsight.infrastructure.config import settings

  # Create engine
  engine = create_engine(
      settings.database_url,
      pool_pre_ping=True,  # Verify connections before using
      echo=settings.log_level == "DEBUG"
  )

  # Create session factory
  SessionLocal = scoped_session(sessionmaker(
      autocommit=False,
      autoflush=False,
      bind=engine
  ))

  @contextmanager
  def get_db_session():
      """Provide a transactional scope for database operations"""
      session = SessionLocal()
      try:
          yield session
          session.commit()
      except Exception:
          session.rollback()
          raise
      finally:
          session.close()
  ```

- [ ] Initialize Alembic:
  ```bash
  alembic init alembic
  ```

- [ ] Configure Alembic in `alembic/env.py`:
  ```python
  from regsight.infrastructure.database.models import Base
  from regsight.infrastructure.config import settings

  config.set_main_option("sqlalchemy.url", settings.database_url)
  target_metadata = Base.metadata
  ```

- [ ] Create initial migration:
  ```bash
  alembic revision --autogenerate -m "Initial schema"
  alembic upgrade head
  ```

**Acceptance Criteria:**
- Database models map correctly to domain entities
- Migrations run successfully
- Foreign keys and indexes created
- Session management works with transactions

---

#### 1D: Repository Pattern (Day 5)

**Tasks:**
- [ ] Create repository interfaces (abstract base classes)
- [ ] Implement SQL repositories with proper entity mapping
- [ ] Add repository tests (integration tests with test database)

**Example:**
```python
# src/regsight/infrastructure/database/repositories.py

from abc import ABC, abstractmethod
from typing import List, Optional
from datetime import datetime

from regsight.domain.entities import Watcher, Alert, Source, Snapshot
from regsight.domain.value_objects import AlertStatus


class WatcherRepository(ABC):
    @abstractmethod
    def get_all_enabled(self) -> List[Watcher]:
        """Get all enabled watchers"""
        pass

    @abstractmethod
    def get_by_uuid(self, uuid: str) -> Optional[Watcher]:
        """Get watcher by UUID"""
        pass

    @abstractmethod
    def save(self, watcher: Watcher) -> Watcher:
        """Save watcher (create or update)"""
        pass


class SQLWatcherRepository(WatcherRepository):
    def __init__(self, session):
        self.session = session

    def get_all_enabled(self) -> List[Watcher]:
        models = self.session.query(WatcherModel).filter_by(enabled=True).all()
        return [self._to_domain(m) for m in models]

    def _to_domain(self, model: WatcherModel) -> Watcher:
        """Map ORM model to domain entity"""
        source = Source(
            id=model.source.id,
            uuid=model.source.uuid,
            title=model.source.title,
            url=model.source.url,
            description=model.source.description,
            created_at=model.source.created_at
        )

        ignore_patterns = json.loads(model.ignore_patterns) if model.ignore_patterns else []

        return Watcher(
            id=model.id,
            uuid=model.uuid,
            source=source,
            comparison_strategy=model.comparison_strategy,
            enabled=model.enabled,
            ignore_patterns=ignore_patterns,
            created_at=model.created_at
        )

    def _to_model(self, watcher: Watcher) -> WatcherModel:
        """Map domain entity to ORM model"""
        # ... inverse mapping ...
```

**Acceptance Criteria:**
- Repository pattern properly abstracts data access
- Clean mapping between domain entities and ORM models
- Integration tests verify CRUD operations
- Transactions work correctly

---

**Phase 1 End State (End of Week 1):**
- ✅ Clean project structure
- ✅ Domain models with business logic
- ✅ Database schema and migrations
- ✅ Repository pattern implemented
- ✅ All infrastructure testable
- ✅ **Foundation ready for building features**

---

### 🧱 Phase 2: Core Services (Week 2)

**Goal**: Implement business logic in service layer

#### 2A: Storage Service (Days 1-2)

**Tasks:**
- [ ] Implement snapshot storage in `src/regsight/infrastructure/storage/snapshot_store.py`:
  ```python
  from pathlib import Path
  import hashlib
  from datetime import datetime

  class SnapshotStore:
      """Manages file storage for HTML snapshots"""

      def __init__(self, base_path: str):
          self.base_path = Path(base_path)
          self.base_path.mkdir(parents=True, exist_ok=True)

      def save_snapshot(self, watcher_uuid: str, content: str, timestamp: datetime) -> tuple[str, str]:
          """
          Save HTML snapshot to filesystem.

          Returns:
              (file_path, content_hash)
          """
          # Content-addressable: hash determines filename
          content_hash = hashlib.sha256(content.encode()).hexdigest()

          # Organize by watcher UUID
          watcher_dir = self.base_path / watcher_uuid
          watcher_dir.mkdir(exist_ok=True)

          # Filename: timestamp_hash.html
          filename = f"{int(timestamp.timestamp())}_{content_hash[:8]}.html"
          file_path = watcher_dir / filename

          # Write content
          file_path.write_text(content, encoding='utf-8')

          return str(file_path), content_hash

      def load_snapshot(self, file_path: str) -> str:
          """Load HTML snapshot from filesystem"""
          return Path(file_path).read_text(encoding='utf-8')

      def delete_old_snapshots(self, watcher_uuid: str, keep_count: int = 100):
          """Delete old snapshots, keeping only the most recent"""
          watcher_dir = self.base_path / watcher_uuid
          if not watcher_dir.exists():
              return

          snapshots = sorted(watcher_dir.glob("*.html"), key=lambda p: p.stat().st_mtime, reverse=True)

          for snapshot in snapshots[keep_count:]:
              snapshot.unlink()
  ```

- [ ] Implement diff generation in `src/regsight/infrastructure/storage/diff_generator.py`
- [ ] Add comparison strategies in `src/regsight/infrastructure/comparison/`

**Key Improvement from POC:**
- Content-addressable storage (hash in filename prevents collisions)
- Organized by watcher UUID (no complex directory naming)
- Proper cleanup policy
- Testable without side effects

---

#### 2B: Watcher Service (Days 3-4)

**Tasks:**
- [ ] Implement `WatcherService` in `src/regsight/application/watcher_service.py`:
  ```python
  class WatcherService:
      """Orchestrates watcher execution"""

      def __init__(
          self,
          watcher_repo: WatcherRepository,
          snapshot_repo: SnapshotRepository,
          alert_service: AlertService,
          snapshot_store: SnapshotStore,
          http_fetcher: HttpFetcher,
          comparator_factory: ComparatorFactory
      ):
          self.watcher_repo = watcher_repo
          self.snapshot_repo = snapshot_repo
          self.alert_service = alert_service
          self.snapshot_store = snapshot_store
          self.http_fetcher = http_fetcher
          self.comparator_factory = comparator_factory

      def execute_watcher(self, watcher_uuid: str) -> Optional[Alert]:
          """
          Execute a single watcher: fetch, compare, alert if changed.

          Returns:
              Alert if change detected, None otherwise
          """
          # 1. Get watcher
          watcher = self.watcher_repo.get_by_uuid(watcher_uuid)
          if not watcher or not watcher.enabled:
              return None

          # 2. Fetch current content
          content = self.http_fetcher.fetch(watcher.source.url)

          # 3. Save snapshot
          timestamp = datetime.now(timezone.utc)
          file_path, content_hash = self.snapshot_store.save_snapshot(
              watcher.uuid,
              content,
              timestamp
          )

          snapshot = Snapshot(
              source=watcher.source,
              timestamp=timestamp,
              content_hash=content_hash,
              file_path=file_path
          )
          snapshot = self.snapshot_repo.save(snapshot)

          # 4. Get previous snapshot
          previous = self.snapshot_repo.get_latest_for_source(
              watcher.source.id,
              before=timestamp
          )

          if not previous:
              # First snapshot - no comparison
              return None

          # 5. Compare
          if not snapshot.is_different_from(previous):
              # Hash identical - no change
              return None

          # 6. Deep comparison with strategy
          comparator = self.comparator_factory.get(watcher.comparison_strategy)

          old_content = self.snapshot_store.load_snapshot(previous.file_path)
          new_content = self.snapshot_store.load_snapshot(snapshot.file_path)

          if not comparator.is_different(old_content, new_content):
              # Content semantically identical despite hash change
              return None

          # 7. Create alert
          alert = self.alert_service.create_alert(
              watcher=watcher,
              old_snapshot=previous,
              new_snapshot=snapshot
          )

          return alert

      def execute_all_enabled(self) -> List[Alert]:
          """Execute all enabled watchers"""
          watchers = self.watcher_repo.get_all_enabled()
          alerts = []

          for watcher in watchers:
              try:
                  alert = self.execute_watcher(watcher.uuid)
                  if alert:
                      alerts.append(alert)
              except Exception as e:
                  logger.error(f"Watcher execution failed", watcher_uuid=watcher.uuid, error=str(e))

          return alerts
  ```

- [ ] Write comprehensive service tests (mocked repositories)

**Acceptance Criteria:**
- Service orchestrates full workflow
- Handles errors gracefully
- Properly transactional
- Fully tested with mocks

---

#### 2C: Alert Service (Day 5)

**Tasks:**
- [ ] Implement `AlertService`
- [ ] Add alert lifecycle management
- [ ] Add audit trail (alert history)

---

**Phase 2 End State:**
- ✅ All core services implemented
- ✅ Business logic fully tested
- ✅ Can execute watchers programmatically
- ✅ **Backend complete, ready for UI**

---

### 🎨 Phase 3: Web Interface (Week 3)

**Goal**: Build analyst-facing web UI

#### 3A: Authentication (Days 1-2)

**Tasks:**
- [ ] Implement JWT-based authentication with FastAPI
- [ ] Create login/logout routes
- [ ] User management (create/edit via CLI or seed script)
- [ ] Protect routes with OAuth2PasswordBearer dependency
- [ ] Session management for web UI (cookies)

---

#### 3B: Alert Management UI (Days 3-5)

**Tasks:**
- [ ] Alert list view with filtering (status, date, watcher) using AlpineJS
- [ ] Alert detail view with embedded diff
- [ ] Status update actions (mark in progress, close) with Alpine.js interactivity
- [ ] Notes/comments on alerts
- [ ] Style with TailwindCSS + DaisyUI (Corporate theme)
- [ ] Responsive design for desktop/tablet

**This is the v1.0 Phase 4.1 content, but built on clean architecture**

---

**Phase 3 End State:**
- ✅ Analysts can log in
- ✅ Analysts can review alerts
- ✅ Full CRUD on alerts
- ✅ **PRIMARY USE CASE COMPLETE**

---

### ⚙️ Phase 4: Automation & Config (Week 4)

**Goal**: Daily automation + watcher configuration UI

#### 4A: Dedicated Worker Process (Days 1-2)

**Tasks:**
- [ ] Create `worker.py` with APScheduler
- [ ] Separate from web process
- [ ] Health monitoring
- [ ] Docker setup with separate containers

---

#### 4B: Watcher Configuration UI (Days 3-5)

**Tasks:**
- [ ] List watchers
- [ ] Create/edit watchers
- [ ] Enable/disable watchers
- [ ] Test watcher (manual trigger)

---

**Phase 4 End State:**
- ✅ Daily scans automated
- ✅ Analysts can configure watchers
- ✅ **FULL FEATURE SET COMPLETE**

---

### 🧪 Phase 5: Testing & Deployment (Week 5-6)

**Goal**: Production readiness

#### 5A: Comprehensive Testing (Week 5)
- Unit tests (services, domain)
- Integration tests (repositories, database)
- E2E tests (web UI flows)
- 80%+ coverage

#### 5B: Production Setup (Week 6)
- Docker deployment
- Logging and monitoring
- Backup strategy
- Documentation

---

## Data Migration from POC

**One-time migration script:**

```python
# scripts/migrate_from_poc.py

def migrate_poc_data():
    """
    Migrate data from POC to new database.

    Steps:
    1. Read config.json → Create Source and Watcher records
    2. Scan data/* → Create Snapshot records (copy files to new storage)
    3. No need to migrate diff.html (regenerate on demand)
    """

    # Read POC config
    with open('config.json') as f:
        poc_config = json.load(f)['web']

    for key, cfg in poc_config.items():
        # Create source
        source = Source(
            title=cfg['title'],
            url=cfg['url'],
            description=cfg.get('description')
        )
        source = source_repo.save(source)

        # Create watcher
        watcher = Watcher(
            source=source,
            comparison_strategy=ComparisonStrategy(cfg['compare_strategy'].lower()),
            enabled=cfg['enabled']
        )
        watcher = watcher_repo.save(watcher)

        # Migrate snapshots
        poc_data_dir = find_poc_data_dir(key)
        if poc_data_dir:
            migrate_snapshots(watcher, poc_data_dir)

    print("✅ Migration complete")

def migrate_snapshots(watcher, poc_dir):
    """Copy POC snapshots to new storage"""
    index_file = poc_dir / 'index.json'
    if not index_file.exists():
        return

    snapshots = json.loads(index_file.read_text())

    for snap in snapshots:
        # Load HTML from POC location
        html_file = poc_dir / f"{snap['ts']}.html"
        if not html_file.exists():
            continue

        content = html_file.read_text()

        # Save to new storage
        timestamp = datetime.fromtimestamp(snap['ts'], timezone.utc)
        file_path, content_hash = snapshot_store.save_snapshot(
            watcher.uuid,
            content,
            timestamp
        )

        # Create snapshot record
        snapshot = Snapshot(
            source=watcher.source,
            timestamp=timestamp,
            content_hash=content_hash,
            file_path=file_path
        )
        snapshot_repo.save(snapshot)
```

**Run once:** `python scripts/migrate_from_poc.py`

---

## Timeline Summary

| Phase | Duration | Deliverable |
|-------|----------|-------------|
| 1. Foundation | Week 1 | Database, domain, repositories |
| 2. Services | Week 2 | Business logic, watcher execution |
| 3. Web UI | Week 3 | Alert review interface |
| 4. Automation | Week 4 | Scheduler, watcher config |
| 5. Testing | Week 5 | 80% coverage, quality |
| 6. Deploy | Week 6 | Production ready |

**Total: 5-6 weeks**

**Why faster than v2.0?**
- No dual compatibility overhead
- No incremental migration complexity
- Clean architecture easier to build
- No POC code to work around

---

## Success Criteria

**Week 1:** Foundation tests passing, database schema created
**Week 2:** Can execute watchers via Python API
**Week 3:** Analysts can review alerts via web
**Week 4:** Daily scans run automatically
**Week 5:** 80%+ test coverage
**Week 6:** Production deployment successful

---

## Key Improvements Over POC

| POC Issue | v3.0 Solution |
|-----------|---------------|
| File-based config | Database with proper schema |
| Procedural code | Service-oriented architecture |
| No auth | Flask-Login from start |
| No scheduling | Dedicated worker process |
| No tests | TDD throughout |
| Mixed concerns | Clean DDD layers |
| Brittle storage | Content-addressable files |
| No audit trail | Full alert history |
| Hard to extend | Dependency injection |

---

## Next Steps

1. **Approve this clean-slate approach**
2. **Start Phase 1A: Create project structure**
3. **Week 1 Goal: Foundation solid**
4. **Week 3 Goal: Analysts using system**

The POC validated the concept. Now we build it right.

---

## Document Revision History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2025-10-05 | Initial roadmap (database-first) |
| 2.0 | 2025-10-05 | Revised (UI-first on POC code) |
| 3.0 | 2025-10-05 | **Clean slate** (build optimal from scratch) |

---

**This is the recommended approach: Build production-ready architecture from day one, incorporating POC learnings but not constrained by POC implementation.**
