# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**RegSight Watcher** is an automated regulatory horizon scanning service that monitors publicly available regulatory documents and webpages for changes, alerting human analysts for review. The system is designed for continuous daily operation, replacing manual monitoring with automated change detection.

**Current Status**: Proof-of-concept (POC) phase completed. Currently transitioning to production-ready clean architecture.

**Important**: The existing POC code (`web_watcher.py`, `cli_app.py`, `hash_index.py`, etc.) was exploratory and should be replaced, not refactored.

⚠️ **MASTER DEVELOPMENT PLAN**: [docs/ROADMAP_PLAN_v3.md](docs/ROADMAP_PLAN_v3.md) is the **authoritative roadmap** for all development work. This is the approved clean-slate approach that builds production-ready architecture from day one. Always consult this document before starting new work.

## Development Roadmap Documents

**CRITICAL**: This project has multiple roadmap versions. Here's the current status:

- ❌ **ROADMAP_PLAN.md** (v1.0) - SUPERSEDED - Database-first approach, too slow for value delivery
- ❌ **ROADMAP_PLAN_v2.md** - SUPERSEDED - UI-first on POC code, would create technical debt
- ✅ **ROADMAP_PLAN_v3.md** - **CURRENT MASTER** - Clean-slate greenfield build
- 📝 **ROADMAP_FEEDBACK.md** - Review feedback that led to v3.0

**When working on this codebase**:
1. Always reference v3.0 for the development plan
2. Follow the phased approach: Foundation → Services → Web UI → Automation → Testing
3. Build new code in `src/regsight/` structure (not in root directory)
4. Do not extend POC code - build clean implementations

## Architecture Philosophy

This project follows **Domain-Driven Design (DDD)** principles with strict separation of concerns. The target architecture (see `docs/ROADMAP_PLAN_v3.md`) consists of four layers:

```
Web Interface (FastAPI + AlpineJS + TailwindCSS/DaisyUI)
    ↓
Application Layer (Services: WatcherService, AlertService)
    ↓
Domain Layer (Pydantic Models: Source, Watcher, Alert, Snapshot)
    ↓
Infrastructure Layer (Repositories, Storage, HTTP fetching, MySQL)
```

**Key Architectural Rules**:
1. **Domain layer** uses Pydantic models for validation and has zero infrastructure dependencies (no database, no HTTP, no file I/O)
2. **Services** orchestrate workflows but contain no SQL or HTTP code
3. **Repositories** abstract all data access
4. **Dependency injection** throughout for testability (FastAPI dependencies)
5. **DTOs** use Pydantic schemas for API request/response validation

See [docs/CODING_PRACTICE.md](docs/CODING_PRACTICE.md) for comprehensive architectural guidance.

## Development Setup

### Prerequisites
- Python 3.11+
- Poetry (dependency management)
- MySQL 8.0+ (local development) or PostgreSQL 16+ (production)

### Installation
```bash
# Install dependencies
poetry install

# Activate virtual environment
poetry shell

# Install pre-commit hooks (if configured)
pre-commit install
```

### Environment Configuration
```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your settings
# Required: DATABASE_URL, SECRET_KEY
```

## Common Commands

### Code Quality
```bash
# Format code (single quotes style)
poetry run ruff format .

# Lint code
poetry run ruff check .

# Type checking
poetry run mypy src/

# Run all quality checks
poetry run ruff check . && poetry run mypy src/
```

### Testing
```bash
# Run all tests
poetry run pytest

# Run tests with coverage
poetry run pytest --cov=src --cov-report=html

# Run specific test file
poetry run pytest tests/unit/test_domain.py

# Run specific test function
poetry run pytest tests/unit/test_domain.py::test_source_requires_valid_url

# Run with verbose output
poetry run pytest -v

# Run integration tests only
poetry run pytest tests/integration/
```

### Database Migrations
```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Show migration history
alembic history

# Show current revision
alembic current
```

### Running the Application

**Web Interface**:
```bash
# Development server
poetry run uvicorn src.regsight.web.app:app --reload --host 0.0.0.0 --port 8000

# Production server (after build)
poetry run uvicorn src.regsight.web.app:app --host 0.0.0.0 --port 8000 --workers 4
```

**CLI Commands** (POC - will be replaced):
```bash
# Create baseline snapshots
poetry run python cli_app.py baseline-all

# Run all watchers
poetry run python cli_app.py run-all --force

# Run specific watcher
poetry run python cli_app.py run <watcher_key> --force

# View watcher info
poetry run python cli_app.py info <watcher_key>

# Compare snapshots
poetry run python cli_app.py compare <watcher_key>
```

**Worker Process** (future - see roadmap):
```bash
poetry run python worker.py
```

## Core Domain Concepts

### Entities
- **Source**: A regulatory document or webpage URL to monitor (e.g., "UK MLR Reg.1")
- **Watcher**: Configuration for how to monitor a Source (comparison strategy, enabled/disabled)
- **Snapshot**: Point-in-time capture of a Source's content (stored as HTML file + metadata)
- **Alert**: Notification when Watcher detects a change between two Snapshots
- **User**: Analyst who reviews alerts

### Value Objects
- **ComparisonStrategy**: How to compare snapshots (`HTML`, `MARKDOWN`, `TEXT`)
- **AlertStatus**: Alert lifecycle states (`NOT_STARTED`, `IN_PROGRESS`, `CLOSED`)

### Key Workflows

**Watcher Execution Flow**:
```
1. Fetch HTML from Source URL
2. Save Snapshot (file storage + database record)
3. Get previous Snapshot
4. Compare content hashes
5. If different → Run deep comparison (strategy-based)
6. If semantically different → Create Alert
```

**Alert Review Flow**:
```
1. Analyst views pending Alerts in web UI
2. Views side-by-side diff of old vs new Snapshot
3. Marks Alert IN_PROGRESS (optional assignment)
4. Reviews changes, adds notes
5. Marks Alert CLOSED
```

## Storage Architecture

**Hybrid Storage Strategy**:
- **Database (MySQL)**: Metadata, relationships, audit trail
  - Sources, Watchers, Alerts, Users
  - Snapshot metadata (timestamp, hash, file_path)
- **Filesystem**: Large immutable content
  - HTML snapshots: `storage/snapshots/watcher_{uuid}/{timestamp}_{hash}.html`
  - Generated diffs: `storage/diffs/alert_{uuid}.html`

**Rationale**: HTML files are too large for database BLOBs, but need database indexing for queries.

## Testing Strategy

**Test Structure**:
```
tests/
├── unit/           # Pure logic, mocked dependencies
│   ├── test_domain.py        # Domain entity validation
│   ├── test_services.py      # Service orchestration
│   └── test_comparators.py   # Comparison strategies
├── integration/    # Real database, mocked HTTP
│   ├── test_repositories.py  # CRUD operations
│   └── test_storage.py       # File operations
└── e2e/            # Full stack, test database
    └── test_watcher_flow.py  # Complete workflows
```

**Key Testing Principles**:
- Domain layer: Pure unit tests, no mocks needed
- Services: Mocked repositories and external dependencies
- Repositories: Integration tests with test database
- HTTP fetching: Always mocked (use `responses` library)

**Test Fixtures**: Use `factory-boy` for generating test entities consistently.

## POC Code Notes

**What Exists (POC)**:
- `web_watcher.py`: Procedural watcher implementation
- `cli_app.py`: Typer CLI commands
- `hash_index.py`: JSON-based snapshot tracking
- `comparitors.py`: HTML/Markdown comparison strategies
- `config.json`: 53 source configurations
- `data/`: Historical snapshots from POC runs

**POC Migration** ✅ **MIGRATION AVAILABLE**:
- **Automated migration script**: `scripts/migrate_from_poc.py`
- **Complete guide**: [docs/MIGRATION_GUIDE.md](docs/MIGRATION_GUIDE.md)
- **Quick start**:
  ```bash
  # Validate config
  poetry run python scripts/migrate_from_poc.py validate

  # Preview migration
  poetry run python scripts/migrate_from_poc.py migrate --dry-run

  # Run migration
  poetry run python scripts/migrate_from_poc.py migrate
  ```
- Configuration data (`config.json`) → Database Source and Watcher records
- 53 POC watchers migrated successfully
- POC code archived in `.archive/poc_code/` (replaced, not refactored)

## Project-Specific Conventions

### Code Style
- **Quote style**: Single quotes (enforced by ruff)
- **Line length**: 100 characters (default ruff)
- **Import order**: stdlib → third-party → local (ruff sorts automatically)
- **Type hints**: Required on all function signatures
- **Docstrings**: Required for public APIs, Google style preferred

### Domain Entity Design
```python
# Domain entities are Pydantic models with business logic
class Alert(BaseModel):
    watcher: Watcher
    old_snapshot: Snapshot
    new_snapshot: Snapshot
    status: AlertStatus = AlertStatus.NOT_STARTED

    def mark_in_progress(self, assigned_to: str):
        """Business rules enforced in domain"""
        if self.status == AlertStatus.CLOSED:
            raise InvalidStateTransitionError()
        self.status = AlertStatus.IN_PROGRESS
        self.assigned_to = assigned_to

    class Config:
        from_attributes = True  # Enable ORM mode
```

### Service Design
```python
# Services are dependency-injected, repository-agnostic
class WatcherService:
    def __init__(
        self,
        watcher_repo: WatcherRepository,  # Abstract interface
        snapshot_repo: SnapshotRepository,
        alert_service: AlertService,
        storage: SnapshotStore
    ):
        # Services coordinate, don't contain business logic

# FastAPI dependency injection example:
def get_watcher_service(
    db: Session = Depends(get_db)
) -> WatcherService:
    return WatcherService(
        watcher_repo=SQLWatcherRepository(db),
        # ...
    )
```

### Repository Pattern
```python
# Repositories abstract data access
class WatcherRepository(ABC):
    @abstractmethod
    def get_by_uuid(self, uuid: str) -> Optional[Watcher]:
        pass

# Implementation handles ORM mapping
class SQLWatcherRepository(WatcherRepository):
    def get_by_uuid(self, uuid: str) -> Optional[Watcher]:
        model = self.session.query(WatcherModel).filter_by(uuid=uuid).first()
        return self._to_domain(model) if model else None
```

## Important Files & Directories

**Documentation** (⚠️ Read these first):
- `docs/ROADMAP_PLAN_v3.md`: ⭐ **MASTER ROADMAP** - The authoritative development plan (clean slate approach)
- `docs/ROADMAP_FEEDBACK.md`: Review feedback that led to current roadmap
- `docs/CODING_PRACTICE.md`: Comprehensive architectural and coding standards
- `docs/ROADMAP_PLAN.md` & `docs/ROADMAP_PLAN_v2.md`: Superseded versions (for reference only)

**Configuration**:
- `pyproject.toml`: Poetry dependencies and tool configurations
- `.env.example`: Environment variable template
- `.gitignore`: Excludes `/data` (POC snapshots) and `config*.json`

**POC Code** (to be replaced):
- `web_watcher.py`: Legacy watcher implementation
- `cli_app.py`: Legacy CLI
- `comparitors.py`: Comparison strategies (concepts reusable)
- `hash_index.py`: File-based indexing (replaced by database)
- `utils.py`: Utility functions

**POC Data** (gitignored):
- `config.json`: 53 source configurations (migrate to database)
- `data/`: HTML snapshots organized by watcher key + hash

## Database Schema Notes

**Key Tables** (future implementation):
- `sources`: URLs and metadata
- `watchers`: Monitoring configuration per source
- `snapshots`: Metadata for HTML files (actual HTML in filesystem)
- `alerts`: Change notifications with status tracking
- `users`: Analyst accounts
- `alert_history`: Audit trail for compliance

**Important Indexes**:
- `snapshots(source_id, timestamp)`: Efficient latest snapshot queries
- `alerts(status, created_at)`: Fast pending alert queries
- UUID fields for external references (avoid exposing sequential IDs)

## Security Considerations

- **Authentication**: JWT tokens with python-jose, bcrypt password hashing via passlib
- **Session management**: HTTP-only secure cookies for web UI
- **API Security**: OAuth2PasswordBearer for API endpoints
- **SQL injection**: Prevented by SQLAlchemy ORM (no raw SQL)
- **XSS**: Jinja2 auto-escaping (explicitly mark safe only trusted HTML diffs)
- **CSRF**: CSRF tokens for state-changing operations
- **Secrets**: Never commit `.env` or any credentials

## Performance Considerations

**Snapshot Storage**:
- Use content-addressable storage (hash in filename) to deduplicate
- Implement retention policy (keep last 100 snapshots per watcher)
- Consider S3/cloud storage for long-term archival

**Database Queries**:
- Index on `snapshots.timestamp` for latest snapshot queries
- Index on `alerts.status` and `alerts.created_at` for dashboard
- Use eager loading for relationships (avoid N+1 queries)

**Web Scraping**:
- Implement rate limiting between requests
- Use exponential backoff on failures
- Timeout after 30 seconds (configurable)
- Rotate User-Agent headers if needed

## Development Workflow Notes

### When Starting New Work
1. ⭐ **Check `docs/ROADMAP_PLAN_v3.md` for current phase** - This is the MASTER plan
2. Verify which phase of v3.0 roadmap you're in (Foundation → Services → Web UI → etc.)
3. Ensure you're building in `src/regsight/` structure, not extending POC code
4. Create database migration if touching models
5. Write tests first (TDD approach)
6. Run type checker before committing

### When Implementing Features
- Start with domain entities (pure business logic)
- Add repository interface (abstract)
- Implement repository (SQLAlchemy)
- Create service (orchestration)
- Add web routes (presentation)
- Test at each layer

### When in Doubt
- Consult `docs/CODING_PRACTICE.md` for architectural patterns
- Follow DDD principles: domain logic → services → infrastructure
- Keep layers strictly separated (no infrastructure in domain)
- Prefer dependency injection over global state

## Migration from POC

**One-Time Migration**:
```bash
# After new architecture is built
poetry run python scripts/migrate_from_poc.py
```

This script will:
1. Read `config.json` → Create Source and Watcher records in database
2. Scan `data/*` directories → Copy snapshots to new storage structure
3. Create Snapshot metadata records in database
4. Validate migration completeness

**Post-Migration**:
- POC code can be archived or deleted
- `data/` directory preserved as backup
- All new development uses clean architecture

## Comparison Strategy Details

**Strategy Pattern Implementation**:
- `HTMLComparitor`: Strips scripts/styles, compares DOM structure
- `MarkdownComparitor`: Converts to markdown, normalizes formatting
- `TextComparitor`: Plain text extraction, whitespace normalization

**Noise Reduction**:
- Ignore patterns: timestamps, session IDs, copyright years
- Configurable per-watcher ignore rules
- Whitespace normalization
- Case-insensitive comparison options

**False Positive Reduction**:
- Two-stage detection: hash comparison → deep semantic comparison
- Tune ignore patterns based on analyst feedback
- Target <10% false positive rate

## Future Considerations

**Planned Enhancements** (post-MVP):
- Email digest notifications (daily summary of pending alerts)
- REST API for external integrations
- Alert assignment to specific analysts
- Per-watcher custom scan schedules (hourly, weekly, etc.)
- Advanced diff visualization (inline, side-by-side, unified)
- Source priority levels (critical/high/normal/low)
- Analytics dashboard (most active sources, alert trends)

**Scalability**:
- Current design supports 50-100 sources comfortably
- For 1000+ sources: consider message queue (Celery, RabbitMQ)
- For multi-region: consider S3 for snapshot storage
- For high availability: separate worker pools per region

---

## Quick Reference Summary

**Starting point for all work**:
1. Read [docs/ROADMAP_PLAN_v3.md](docs/ROADMAP_PLAN_v3.md) - The MASTER roadmap
2. Consult [docs/CODING_PRACTICE.md](docs/CODING_PRACTICE.md) - Architectural patterns
3. Build in `src/regsight/` - Clean architecture, not POC extensions

**Key principle**: The POC validated the concept. Now we build it right with production-ready architecture.

## Technology Stack

### Backend
- **FastAPI**: Modern, fast web framework with automatic API documentation
- **Pydantic**: Data validation and settings management using Python type annotations
- **SQLAlchemy**: SQL toolkit and ORM
- **MySQL**: Relational database (8.0+)
- **Alembic**: Database migration tool
- **python-jose**: JWT token handling
- **passlib**: Password hashing (bcrypt)

### Frontend
- **AlpineJS**: Lightweight JavaScript framework for interactivity
- **TailwindCSS**: Utility-first CSS framework
- **DaisyUI**: Component library for TailwindCSS (Corporate theme)
- **Jinja2**: Template engine for server-side rendering

### Key Benefits
- **FastAPI**: Auto-generated OpenAPI docs, async support, excellent performance
- **Pydantic**: Type safety, automatic validation, clear error messages
- **AlpineJS**: Minimal JavaScript, declarative reactivity in HTML
- **TailwindCSS + DaisyUI**: Rapid UI development, consistent design system

---

**For questions or clarifications**: Refer to roadmap documents in `docs/` or ask the project maintainer.
