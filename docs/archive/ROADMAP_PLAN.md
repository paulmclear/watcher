# RegSight Watcher - Development Roadmap

**Document Version**: 1.0
**Date**: 2025-10-05
**Status**: Planning Phase
**Estimated Timeline**: 7-8 weeks to MVP

---

## Executive Summary

This roadmap outlines the path to complete the RegSight Watcher application - an automated horizon scanning service that monitors regulatory documents and webpages for changes, alerting human analysts for review.

### Current State
- ✅ **Working**: File-based change detection, CLI interface, 53 configured sources
- ⚠️ **Incomplete**: Database integration, alert system, web UI, automation, tests
- 🔄 **In Transition**: Moving from procedural file-based system to DDD architecture

### Target State
- 🎯 Fully automated daily scanning of 50+ regulatory sources
- 🎯 Web-based alert review interface for analysts
- 🎯 Database-backed persistence with full audit trail
- 🎯 Production-ready with monitoring, logging, and error handling
- 🎯 80%+ test coverage

---

## Architecture Analysis

### Current Architecture Issues

**Dual Architecture Problem:**
The codebase contains two parallel architectures that are not integrated:

1. **Legacy System** (Working but not maintainable)
   - Files: `web_watcher.py`, `hash_index.py`, `utils.py`, `cli_app.py`
   - Approach: Direct file manipulation, JSON-based indexing
   - State: Functional proof-of-concept
   - Issues: No scalability, poor separation of concerns, no audit trail

2. **DDD System** (Designed but not implemented)
   - Files: `core/watcher/domain.py`, `core/interface/sql.py`
   - Approach: Domain-driven design, service layer, repository pattern
   - State: Models defined, infrastructure missing
   - Issues: Empty files (`repo.py`), broken imports, no integration

**Critical Gaps:**
- ❌ `core/watcher/repo.py` - Empty file (0 lines)
- ❌ `core/interface/abstract.py` - Missing (breaks sql.py import)
- ❌ No database schema or migrations
- ❌ No service layer implementation
- ❌ No alert creation workflow
- ❌ No web UI beyond stub pages
- ❌ No scheduler for automation
- ❌ No tests

### Target Architecture (DDD-Aligned)

Following the principles in [CODING_PRACTICE.md](CODING_PRACTICE.md):

```
┌─────────────────────────────────────────────────────────────┐
│                     PRESENTATION LAYER                       │
│  web/routes/        Flask blueprints (alerts, watchers, api) │
│  web/templates/     Jinja2 templates for UI                  │
│  cli_app.py         Typer CLI (refactored to use services)   │
└─────────────────────────────────────────────────────────────┘
                            ↓ depends on
┌─────────────────────────────────────────────────────────────┐
│                      DOMAIN LAYER                            │
│  core/watcher/services.py                                    │
│    - WatcherService   (orchestrate fetch→compare→alert)      │
│    - AlertService     (manage alert lifecycle)               │
│    - SourceService    (CRUD for sources)                     │
│  core/watcher/domain.py                                      │
│    - Source, Watcher, Alert, AlertStatus (already defined)   │
│  core/watcher/repositories.py                                │
│    - Abstract interfaces for data access                     │
└─────────────────────────────────────────────────────────────┘
                            ↓ depends on
┌─────────────────────────────────────────────────────────────┐
│                   INFRASTRUCTURE LAYER                        │
│  core/infrastructure/models.py      SQLAlchemy ORM           │
│  core/infrastructure/database.py    Session management       │
│  core/infrastructure/storage.py     File storage (snapshots) │
│  core/infrastructure/scheduler.py   APScheduler integration  │
│  core/interface/sql.py              Query implementation     │
└─────────────────────────────────────────────────────────────┘
```

**Data Flow:**
```
[Scheduler] → [WatcherService] → [fetch_page]
                    ↓
              [compare via Comparator]
                    ↓
              [detect change?] → [AlertService.create_alert]
                    ↓
              [persist to DB via Repository]
                    ↓
              [Alert appears in Web UI]
```

---

## Development Phases

### 🏗️ Phase 1: Foundation (Weeks 1-2)

**Goal**: Fix broken architecture, establish database foundation

#### 1.1 Fix Core Infrastructure
**Priority**: Critical
**Estimated Time**: 2-3 days

**Tasks:**
- [ ] Create `core/interface/abstract.py`
  ```python
  class AbstractQuery(abc.ABC):
      @abc.abstractmethod
      def get(self, entity_name: str, filter: dict = None) -> Any: ...
      @abc.abstractmethod
      def insert(self, entity_name: str, values: dict) -> int: ...
      @abc.abstractmethod
      def update(self, entity_name: str, values: dict, filter: dict): ...
      @abc.abstractmethod
      def delete(self, entity_name: str, filter: dict = None): ...
  ```
- [ ] Create `core/watcher/repositories.py` with abstract interfaces:
  ```python
  class WatcherRepository(ABC):
      @abstractmethod
      def get_all_enabled(self) -> List[Watcher]: ...
      @abstractmethod
      def get_by_id(self, watcher_id: int) -> Optional[Watcher]: ...
      @abstractmethod
      def save(self, watcher: Watcher) -> Watcher: ...

  class AlertRepository(ABC):
      @abstractmethod
      def get_unreviewed(self) -> List[Alert]: ...
      @abstractmethod
      def update_status(self, alert_id: int, status: AlertStatus): ...
  ```
- [ ] Remove or repurpose empty `core/watcher/repo.py`

**Acceptance Criteria:**
- No import errors in any core modules
- All abstract interfaces defined and documented

#### 1.2 Database Setup
**Priority**: Critical
**Estimated Time**: 4-5 days

**Tasks:**
- [ ] Add dependencies to `pyproject.toml`:
  ```toml
  [tool.poetry.dependencies]
  sqlalchemy = "^2.0"
  alembic = "^1.13"
  psycopg2-binary = "^2.9"  # or sqlite3 for development
  ```
- [ ] Create `core/infrastructure/database.py`:
  ```python
  from sqlalchemy import create_engine
  from sqlalchemy.orm import sessionmaker, scoped_session

  engine = create_engine(settings.DATABASE_URL)
  SessionLocal = scoped_session(sessionmaker(bind=engine))

  def get_db():
      db = SessionLocal()
      try:
          yield db
      finally:
          db.close()
  ```
- [ ] Create `core/infrastructure/models.py` with ORM models:
  - `SourceModel` (id, nanoid, title, url, description, created_at)
  - `WatcherModel` (id, nanoid, key, data_dir, compare_strategy, source_id)
  - `SourceSnapshotModel` (id, source_id, timestamp, hash, file_path)
  - `AlertModel` (id, nanoid, watcher_id, status, created_at, modified_at)
  - `AlertHistoryModel` (id, alert_id, from_status, to_status, changed_by, changed_at)
- [ ] Initialize Alembic:
  ```bash
  alembic init alembic
  alembic revision --autogenerate -m "Initial schema"
  ```
- [ ] Create migration script for initial schema
- [ ] Create data migration script to import from `config.json`

**Acceptance Criteria:**
- Database schema created successfully
- All 53 sources from config.json migrated to database
- Foreign key relationships enforced
- Indexes on frequently queried columns (status, created_at)

#### 1.3 Repository Implementations
**Priority**: Critical
**Estimated Time**: 3-4 days

**Tasks:**
- [ ] Create `core/infrastructure/repositories_impl.py`:
  ```python
  class SQLWatcherRepository(WatcherRepository):
      def __init__(self, db_session):
          self.db = db_session

      def get_all_enabled(self) -> List[Watcher]:
          models = self.db.query(WatcherModel).filter_by(enabled=True).all()
          return [self._to_domain(m) for m in models]

      def _to_domain(self, model: WatcherModel) -> Watcher:
          # Map ORM model to domain entity
          ...
  ```
- [ ] Implement all repository methods
- [ ] Add transaction management to repository methods
- [ ] Create repository factory for dependency injection

**Acceptance Criteria:**
- All repository interfaces implemented
- Domain entities properly mapped to/from ORM models
- Transactions commit/rollback correctly
- Unit tests for repository methods (see Phase 5)

---

### 🎯 Phase 2: Business Logic (Weeks 2-3)

**Goal**: Implement service layer with core business logic

#### 2.1 Watcher Service
**Priority**: Critical
**Estimated Time**: 4-5 days

**Tasks:**
- [ ] Create `core/watcher/services.py`
- [ ] Implement `WatcherService`:
  ```python
  class WatcherService:
      def __init__(
          self,
          watcher_repo: WatcherRepository,
          snapshot_repo: SnapshotRepository,
          alert_service: AlertService,
          storage: StorageService
      ):
          self.watcher_repo = watcher_repo
          self.snapshot_repo = snapshot_repo
          self.alert_service = alert_service
          self.storage = storage

      def execute_watcher(self, watcher_id: int) -> Optional[Alert]:
          '''Fetch page, compare, create alert if changed'''
          watcher = self.watcher_repo.get_by_id(watcher_id)

          # Fetch current page
          page_content = fetch_page(watcher.source.url)
          current_hash = get_page_hash(page_content)

          # Save snapshot
          snapshot = self.snapshot_repo.create(
              source_id=watcher.source.id,
              content=page_content,
              hash=current_hash
          )

          # Compare with previous
          previous = self.snapshot_repo.get_latest_before(
              source_id=watcher.source.id,
              before_ts=snapshot.timestamp
          )

          if previous and previous.hash != current_hash:
              # Change detected - create alert
              comparator = STRATEGY_MAP[watcher.compare_strategy]()
              if comparator.is_different(previous.content, page_content):
                  return self.alert_service.create_alert(
                      watcher=watcher,
                      old_snapshot=previous,
                      new_snapshot=snapshot
                  )

          return None

      def execute_all_enabled(self) -> List[Alert]:
          '''Run all enabled watchers'''
          watchers = self.watcher_repo.get_all_enabled()
          alerts = []
          for watcher in watchers:
              try:
                  alert = self.execute_watcher(watcher.id)
                  if alert:
                      alerts.append(alert)
              except Exception as e:
                  logger.error(f'Failed to execute watcher {watcher.key}', exc_info=e)
          return alerts
  ```
- [ ] Integrate with existing `comparators.py` (refactor if needed)
- [ ] Add error handling and retry logic for network failures
- [ ] Add logging for each step of the workflow

**Acceptance Criteria:**
- Service successfully fetches, compares, and detects changes
- Alerts created only when meaningful changes detected
- Failed watchers don't block others
- All operations logged with structured logging

#### 2.2 Alert Service
**Priority**: Critical
**Estimated Time**: 3-4 days

**Tasks:**
- [ ] Implement `AlertService`:
  ```python
  class AlertService:
      def __init__(self, alert_repo: AlertRepository, history_repo: AlertHistoryRepository):
          self.alert_repo = alert_repo
          self.history_repo = history_repo

      def create_alert(
          self,
          watcher: Watcher,
          old_snapshot: Snapshot,
          new_snapshot: Snapshot
      ) -> Alert:
          '''Create new alert for detected change'''
          alert = Alert(
              watcher=watcher,
              status=AlertStatus.NOT_STARTED,
              old_snapshot_id=old_snapshot.id,
              new_snapshot_id=new_snapshot.id
          )
          saved_alert = self.alert_repo.save(alert)

          # Record history
          self.history_repo.record_transition(
              alert_id=saved_alert.id,
              from_status=None,
              to_status=AlertStatus.NOT_STARTED
          )

          return saved_alert

      def update_status(
          self,
          alert_id: int,
          new_status: AlertStatus,
          user: str = None,
          notes: str = None
      ):
          '''Update alert status with audit trail'''
          alert = self.alert_repo.get_by_id(alert_id)
          old_status = alert.status

          alert.status = new_status
          alert.modified_at = datetime.now(timezone.utc)
          self.alert_repo.save(alert)

          # Record history
          self.history_repo.record_transition(
              alert_id=alert_id,
              from_status=old_status,
              to_status=new_status,
              changed_by=user,
              notes=notes
          )

      def get_pending_alerts(self) -> List[Alert]:
          '''Get alerts that need review'''
          return self.alert_repo.get_by_status(
              [AlertStatus.NOT_STARTED, AlertStatus.IN_PROGRESS]
          )
  ```
- [ ] Add validation for status transitions (state machine)
- [ ] Implement alert querying (by watcher, date range, status)
- [ ] Add bulk operations (mark multiple as reviewed)

**Acceptance Criteria:**
- Alerts created with proper status and timestamps
- Status transitions validated and audited
- Alert history tracked for compliance
- Queries optimized for common filters

#### 2.3 Storage Service
**Priority**: High
**Estimated Time**: 2-3 days

**Tasks:**
- [ ] Create `core/infrastructure/storage.py`:
  ```python
  class StorageService:
      '''Abstraction for HTML snapshot storage'''

      def __init__(self, base_path: str = 'data'):
          self.base_path = Path(base_path)

      def save_snapshot(
          self,
          watcher_key: str,
          timestamp: int,
          content: str
      ) -> Path:
          '''Save HTML snapshot to filesystem'''
          dir_path = self.base_path / watcher_key
          dir_path.mkdir(parents=True, exist_ok=True)

          file_path = dir_path / f'{timestamp}.html'
          file_path.write_text(content, encoding='utf-8')

          return file_path

      def load_snapshot(self, file_path: Path) -> str:
          '''Load HTML snapshot from filesystem'''
          return file_path.read_text(encoding='utf-8')

      def generate_diff(
          self,
          watcher_key: str,
          old_content: str,
          new_content: str,
          strategy: str = 'MARKDOWN'
      ) -> Path:
          '''Generate and save HTML diff file'''
          comparator = STRATEGY_MAP[strategy]()

          left_lines = comparator.format_for_diff(old_content)
          right_lines = comparator.format_for_diff(new_content)

          differ = HtmlDiff(wrapcolumn=120)
          diff_html = differ.make_file(
              fromlines=left_lines,
              tolines=right_lines,
              fromdesc='Previous Version',
              todesc='Current Version'
          )

          diff_path = self.base_path / watcher_key / 'latest_diff.html'
          diff_path.write_text(diff_html, encoding='utf-8')

          return diff_path
  ```
- [ ] Migrate existing file operations to use StorageService
- [ ] Add cleanup policy for old snapshots (e.g., keep last 100)
- [ ] Add storage metrics (disk usage per watcher)

**Acceptance Criteria:**
- All file operations abstracted through service
- Existing snapshots remain accessible
- Diff generation works correctly
- Storage limits enforced

---

### ⏰ Phase 3: Automation (Weeks 3-4)

**Goal**: Enable daily automated scanning

#### 3.1 Scheduler Implementation
**Priority**: High
**Estimated Time**: 3-4 days

**Tasks:**
- [ ] Add dependency to `pyproject.toml`:
  ```toml
  apscheduler = "^3.10"
  ```
- [ ] Create `core/infrastructure/scheduler.py`:
  ```python
  from apscheduler.schedulers.background import BackgroundScheduler
  from apscheduler.triggers.cron import CronTrigger

  class WatcherScheduler:
      def __init__(self, watcher_service: WatcherService):
          self.scheduler = BackgroundScheduler()
          self.watcher_service = watcher_service

      def start(self):
          '''Start the scheduler with daily job'''
          # Run all watchers daily at 2 AM UTC
          self.scheduler.add_job(
              func=self._run_all_watchers,
              trigger=CronTrigger(hour=2, minute=0),
              id='daily_scan',
              name='Daily Regulatory Scan',
              replace_existing=True
          )

          self.scheduler.start()
          logger.info('Scheduler started - daily scans at 02:00 UTC')

      def _run_all_watchers(self):
          '''Job function to run all enabled watchers'''
          logger.info('Starting daily scan')
          try:
              alerts = self.watcher_service.execute_all_enabled()
              logger.info(f'Daily scan complete - {len(alerts)} alerts created')
          except Exception as e:
              logger.error('Daily scan failed', exc_info=e)

      def run_now(self):
          '''Manually trigger scan (for testing/admin)'''
          self.scheduler.add_job(
              func=self._run_all_watchers,
              id='manual_scan',
              replace_existing=True
          )

      def stop(self):
          self.scheduler.shutdown()
  ```
- [ ] Add scheduler lifecycle to Flask app startup/shutdown
- [ ] Create admin endpoint to trigger manual scan
- [ ] Add job monitoring (last run time, success/failure)

**Acceptance Criteria:**
- Scheduler runs daily at configured time
- Job executions logged with timestamps
- Failed jobs don't stop future executions
- Manual trigger works via admin endpoint

#### 3.2 Configuration Management
**Priority**: Medium
**Estimated Time**: 2 days

**Tasks:**
- [ ] Create `.env.example`:
  ```
  DATABASE_URL=postgresql://user:pass@localhost/regsight
  SCHEDULER_ENABLED=true
  SCHEDULER_HOUR=2
  SCHEDULER_TIMEZONE=UTC
  LOG_LEVEL=INFO
  STORAGE_PATH=./data
  ```
- [ ] Add `python-dotenv` dependency
- [ ] Create `core/config.py` with pydantic settings:
  ```python
  from pydantic_settings import BaseSettings

  class Settings(BaseSettings):
      database_url: str
      scheduler_enabled: bool = True
      scheduler_hour: int = 2
      scheduler_timezone: str = 'UTC'
      log_level: str = 'INFO'
      storage_path: str = './data'

      class Config:
          env_file = '.env'

  settings = Settings()
  ```
- [ ] Update all hardcoded config to use settings

**Acceptance Criteria:**
- All configuration externalized
- Different configs for dev/staging/prod
- Secrets not committed to git

---

### 🎨 Phase 4: Web UI (Weeks 4-6)

**Goal**: Build analyst-facing alert review interface

#### 4.1 Alert Review Interface (Priority 1)
**Priority**: Critical
**Estimated Time**: 6-7 days

**Tasks:**
- [ ] Create `web/routes/alerts.py`:
  ```python
  from flask import Blueprint, render_template, request, redirect

  alerts_bp = Blueprint('alerts', __name__, url_prefix='/alerts')

  @alerts_bp.route('/')
  def list_alerts():
      status_filter = request.args.get('status', 'pending')

      if status_filter == 'pending':
          alerts = alert_service.get_pending_alerts()
      elif status_filter == 'all':
          alerts = alert_service.get_all_alerts()
      else:
          alerts = alert_service.get_by_status(AlertStatus(status_filter))

      return render_template('alerts/list.html', alerts=alerts, status_filter=status_filter)

  @alerts_bp.route('/<int:alert_id>')
  def view_alert(alert_id):
      alert = alert_service.get_by_id(alert_id)

      # Load snapshots
      old_content = storage_service.load_snapshot(alert.old_snapshot.file_path)
      new_content = storage_service.load_snapshot(alert.new_snapshot.file_path)

      # Generate diff
      diff_path = storage_service.generate_diff(
          watcher_key=alert.watcher.key,
          old_content=old_content,
          new_content=new_content,
          strategy=alert.watcher.compare_strategy
      )

      return render_template('alerts/detail.html', alert=alert, diff_path=diff_path)

  @alerts_bp.route('/<int:alert_id>/update_status', methods=['POST'])
  def update_status(alert_id):
      new_status = AlertStatus(request.form['status'])
      notes = request.form.get('notes', '')

      alert_service.update_status(
          alert_id=alert_id,
          new_status=new_status,
          user=request.user,  # TODO: Add authentication
          notes=notes
      )

      flash(f'Alert marked as {new_status.value}')
      return redirect(url_for('alerts.view_alert', alert_id=alert_id))
  ```
- [ ] Create templates:
  - `templates/alerts/list.html` - Alert list with filters (status, date, watcher)
  - `templates/alerts/detail.html` - Alert detail with embedded diff viewer
  - `templates/alerts/_status_badge.html` - Reusable status indicator
- [ ] Add client-side features:
  - Keyboard shortcuts (j/k navigation, r for review, c for close)
  - Quick status update buttons
  - Inline diff viewer with syntax highlighting
  - Filter persistence in URL params
- [ ] Add pagination for alert list (50 per page)
- [ ] Add sorting (by date, watcher, status)

**UI Mockup:**
```
┌────────────────────────────────────────────────────────────┐
│  RegSight Watcher - Alerts                    [User Menu]  │
├────────────────────────────────────────────────────────────┤
│  Filters: [Pending ▼] [All Watchers ▼] [Last 30 Days ▼]   │
│           [Search: UK MLR...                          ]     │
├────────────────────────────────────────────────────────────┤
│  📋 12 pending alerts                                       │
│                                                             │
│  ⚠️  UK_MLR_Reg.27 - Changed 2 hours ago                   │
│      Status: NOT_STARTED      [Review] [Mark as Read]      │
│                                                             │
│  ⚠️  FCA_Handbook_PRIN2A.1 - Changed 5 hours ago           │
│      Status: IN_PROGRESS      [Review] [Close]             │
│                                                             │
│  ✅  EU_HRTCs - Reviewed 1 day ago                         │
│      Status: CLOSED                                        │
│                                                             │
│  [Load More...]                                            │
└────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────┐
│  Alert Detail - UK_MLR_Reg.27                              │
├────────────────────────────────────────────────────────────┤
│  Source: UK Money Laundering Regulations - Regulation 27   │
│  Detected: 2025-10-05 14:23 UTC                            │
│  Status: NOT_STARTED                                       │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Actions:                                            │  │
│  │  [Mark In Progress] [Mark Reviewed] [Close]         │  │
│  │                                                      │  │
│  │  Notes: ___________________________________          │  │
│  │         ___________________________________          │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Side-by-Side Diff:                                  │  │
│  │  ┌─────────────────┬─────────────────────────────┐   │  │
│  │  │ Previous (v42)  │ Current (v43)              │   │  │
│  │  ├─────────────────┼─────────────────────────────┤   │  │
│  │  │ 27. Customer    │ 27. Customer due diligence │   │  │
│  │  │ due diligence   │                             │   │  │
│  │  │                 │                             │   │  │
│  │  │ (1) A relevant  │ (1) A relevant person must │   │  │
│  │  │ person must     │ apply customer due         │   │  │
│  │  │ apply...        │ diligence measures when... │   │  │
│  │  │                 │ + including digital assets │   │  │
│  │  └─────────────────┴─────────────────────────────┘   │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  History:                                                   │
│  - 2025-10-05 14:23 - Created (System)                     │
└────────────────────────────────────────────────────────────┘
```

**Acceptance Criteria:**
- Analysts can view all pending alerts
- Alerts filterable by status, watcher, date range
- Diff viewer clearly shows changes
- Status updates saved with audit trail
- Keyboard shortcuts work
- Mobile-responsive design

#### 4.2 Watcher Management Interface (Priority 2)
**Priority**: Medium
**Estimated Time**: 4-5 days

**Tasks:**
- [ ] Create `web/routes/watchers.py`:
  ```python
  watchers_bp = Blueprint('watchers', __name__, url_prefix='/watchers')

  @watchers_bp.route('/')
  def list_watchers():
      watchers = watcher_service.get_all_watchers()
      return render_template('watchers/list.html', watchers=watchers)

  @watchers_bp.route('/<int:watcher_id>')
  def view_watcher(watcher_id):
      watcher = watcher_service.get_by_id(watcher_id)
      snapshots = snapshot_repo.get_by_source(watcher.source.id)
      alerts = alert_repo.get_by_watcher(watcher_id)

      return render_template(
          'watchers/detail.html',
          watcher=watcher,
          snapshots=snapshots[-10:],  # Last 10 snapshots
          alerts=alerts[:20]  # Recent alerts
      )

  @watchers_bp.route('/new', methods=['GET', 'POST'])
  def create_watcher():
      if request.method == 'POST':
          source = Source(
              title=request.form['title'],
              url=request.form['url'],
              description=request.form.get('description')
          )

          watcher = watcher_service.create_watcher(
              source=source,
              compare_strategy=request.form['compare_strategy']
          )

          flash('Watcher created successfully')
          return redirect(url_for('watchers.view_watcher', watcher_id=watcher.id))

      return render_template('watchers/form.html')

  @watchers_bp.route('/<int:watcher_id>/run', methods=['POST'])
  def run_watcher(watcher_id):
      '''Manually trigger single watcher'''
      alert = watcher_service.execute_watcher(watcher_id)

      if alert:
          flash(f'Change detected - Alert #{alert.id} created')
          return redirect(url_for('alerts.view_alert', alert_id=alert.id))
      else:
          flash('No changes detected')
          return redirect(url_for('watchers.view_watcher', watcher_id=watcher_id))
  ```
- [ ] Create templates:
  - `templates/watchers/list.html` - Watcher list with enable/disable toggles
  - `templates/watchers/detail.html` - Watcher detail with history
  - `templates/watchers/form.html` - Create/edit watcher form
- [ ] Add form validation (URL format, duplicate detection)
- [ ] Add bulk actions (enable/disable multiple watchers)

**Acceptance Criteria:**
- Analysts can view all configured watchers
- New watchers can be created via form
- Watchers can be enabled/disabled
- Manual trigger works from UI
- Form validation prevents invalid configurations

#### 4.3 Dashboard & Analytics
**Priority**: Low
**Estimated Time**: 2-3 days

**Tasks:**
- [ ] Create `web/routes/dashboard.py`:
  ```python
  @dashboard_bp.route('/')
  def index():
      stats = {
          'total_watchers': watcher_repo.count_all(),
          'enabled_watchers': watcher_repo.count_enabled(),
          'pending_alerts': alert_repo.count_by_status(AlertStatus.NOT_STARTED),
          'alerts_today': alert_repo.count_created_after(
              datetime.now(timezone.utc) - timedelta(days=1)
          ),
          'last_scan': scheduler.get_last_run_time()
      }

      recent_alerts = alert_repo.get_recent(limit=10)
      active_watchers = watcher_repo.get_most_active(limit=5)

      return render_template(
          'dashboard/index.html',
          stats=stats,
          recent_alerts=recent_alerts,
          active_watchers=active_watchers
      )
  ```
- [ ] Create `templates/dashboard/index.html` with:
  - KPI cards (total watchers, pending alerts, alerts today)
  - Recent alerts list
  - Most active sources chart
  - Last scan timestamp
- [ ] Add simple charts (Chart.js or similar)

**Acceptance Criteria:**
- Dashboard shows key metrics at a glance
- Recent activity visible
- Links to detailed views work

---

### 🧪 Phase 5: Testing & Quality (Weeks 6-7)

**Goal**: Achieve 80%+ test coverage, ensure production readiness

#### 5.1 Test Infrastructure
**Priority**: High
**Estimated Time**: 2 days

**Tasks:**
- [ ] Add test dependencies to `pyproject.toml`:
  ```toml
  [tool.poetry.group.dev.dependencies]
  pytest = "^8.0"
  pytest-cov = "^5.0"
  pytest-asyncio = "^0.23"
  factory-boy = "^3.3"
  freezegun = "^1.5"
  responses = "^0.25"
  faker = "^24.0"
  ```
- [ ] Create `tests/conftest.py`:
  ```python
  import pytest
  from sqlalchemy import create_engine
  from sqlalchemy.orm import sessionmaker

  @pytest.fixture(scope='session')
  def db_engine():
      engine = create_engine('sqlite:///:memory:')
      Base.metadata.create_all(engine)
      yield engine
      engine.dispose()

  @pytest.fixture
  def db_session(db_engine):
      Session = sessionmaker(bind=db_engine)
      session = Session()
      yield session
      session.rollback()
      session.close()

  @pytest.fixture
  def watcher_service(db_session):
      watcher_repo = SQLWatcherRepository(db_session)
      snapshot_repo = SQLSnapshotRepository(db_session)
      alert_service = AlertService(...)
      storage = StorageService(base_path='/tmp/test_storage')

      return WatcherService(watcher_repo, snapshot_repo, alert_service, storage)
  ```
- [ ] Create factory fixtures with `factory-boy`:
  ```python
  class SourceFactory(factory.Factory):
      class Meta:
          model = Source

      nanoid = factory.LazyFunction(generate_nanoid)
      title = factory.Faker('sentence')
      url = factory.Faker('url')

  class WatcherFactory(factory.Factory):
      class Meta:
          model = Watcher

      nanoid = factory.LazyFunction(generate_nanoid)
      key = factory.Sequence(lambda n: f'watcher_{n}')
      source = factory.SubFactory(SourceFactory)
      compare_strategy = 'MARKDOWN'
  ```

**Acceptance Criteria:**
- Test database isolated from development database
- Fixtures create realistic test data
- Tests can run in parallel
- Test cleanup automatic

#### 5.2 Unit Tests
**Priority**: High
**Estimated Time**: 5-6 days

**Tasks:**
- [ ] Create `tests/unit/test_services.py`:
  ```python
  def test_watcher_service_detects_change(watcher_service, mocker):
      # Mock fetch_page to return different content
      mocker.patch('utils.fetch_page', side_effect=[
          '<html>Version 1</html>',
          '<html>Version 2</html>'
      ])

      watcher = WatcherFactory()

      # First run - baseline
      alert = watcher_service.execute_watcher(watcher.id)
      assert alert is None

      # Second run - change detected
      alert = watcher_service.execute_watcher(watcher.id)
      assert alert is not None
      assert alert.status == AlertStatus.NOT_STARTED

  def test_alert_service_transitions_status(alert_service):
      alert = AlertFactory(status=AlertStatus.NOT_STARTED)

      alert_service.update_status(
          alert.id,
          AlertStatus.IN_PROGRESS,
          user='analyst@example.com'
      )

      updated = alert_service.get_by_id(alert.id)
      assert updated.status == AlertStatus.IN_PROGRESS

      # Check history
      history = alert_service.get_history(alert.id)
      assert len(history) == 1
      assert history[0].from_status == AlertStatus.NOT_STARTED
      assert history[0].to_status == AlertStatus.IN_PROGRESS
  ```
- [ ] Test all service methods (happy path + error cases)
- [ ] Test domain model validation
- [ ] Test comparators with various HTML structures
- [ ] Test status transition validation

**Target Coverage:**
- Services: 90%+
- Domain models: 85%+
- Comparators: 80%+

#### 5.3 Integration Tests
**Priority**: Medium
**Estimated Time**: 4-5 days

**Tasks:**
- [ ] Create `tests/integration/test_repositories.py`:
  ```python
  def test_watcher_repository_crud(db_session):
      repo = SQLWatcherRepository(db_session)

      # Create
      watcher = WatcherFactory()
      saved = repo.save(watcher)
      assert saved.id is not None

      # Read
      retrieved = repo.get_by_id(saved.id)
      assert retrieved.key == watcher.key

      # Update
      retrieved.enabled = False
      repo.save(retrieved)
      updated = repo.get_by_id(saved.id)
      assert updated.enabled is False

      # Delete
      repo.delete(saved.id)
      assert repo.get_by_id(saved.id) is None
  ```
- [ ] Test all repository implementations
- [ ] Test database transactions (rollback on error)
- [ ] Test storage service file operations
- [ ] Test scheduler job execution (with `freezegun`)

**Target Coverage:**
- Repositories: 85%+
- Storage: 80%+
- Scheduler: 75%+

#### 5.4 End-to-End Tests
**Priority**: Low
**Estimated Time**: 3 days

**Tasks:**
- [ ] Create `tests/e2e/test_watcher_flow.py`:
  ```python
  @responses.activate
  def test_full_watcher_execution_flow(client, db_session):
      # Mock external URL
      responses.add(
          responses.GET,
          'https://example.com/regulation',
          body='<html><body>Initial version</body></html>',
          status=200
      )

      # Create watcher
      response = client.post('/watchers/new', data={
          'title': 'Test Regulation',
          'url': 'https://example.com/regulation',
          'compare_strategy': 'HTML'
      })
      assert response.status_code == 302

      # Run watcher (first time - no alert)
      watcher_id = 1
      response = client.post(f'/watchers/{watcher_id}/run')
      assert 'No changes detected' in response.data.decode()

      # Change the content
      responses.replace(
          responses.GET,
          'https://example.com/regulation',
          body='<html><body>Updated version</body></html>',
          status=200
      )

      # Run watcher (second time - alert created)
      response = client.post(f'/watchers/{watcher_id}/run')
      assert 'Alert' in response.data.decode()

      # View alert
      alert_id = 1
      response = client.get(f'/alerts/{alert_id}')
      assert response.status_code == 200
      assert 'Updated version' in response.data.decode()

      # Update alert status
      response = client.post(f'/alerts/{alert_id}/update_status', data={
          'status': 'IN_PROGRESS',
          'notes': 'Reviewing changes'
      })
      assert response.status_code == 302
  ```
- [ ] Test complete user workflows:
  - Create watcher → Run → Detect change → Review alert → Close
  - View dashboard → Filter alerts → Update status
- [ ] Test error scenarios (network failures, invalid URLs)

**Target Coverage:**
- E2E flows: 70%+

#### 5.5 Code Quality & Linting
**Priority**: Medium
**Estimated Time**: 1-2 days

**Tasks:**
- [ ] Configure `ruff` for linting (already in pyproject.toml)
- [ ] Configure `mypy` for type checking (already in pyproject.toml)
- [ ] Run full type checking:
  ```bash
  mypy core/ web/ cli_app.py
  ```
- [ ] Fix all type errors
- [ ] Add type hints to all function signatures
- [ ] Configure pre-commit hooks:
  ```yaml
  # .pre-commit-config.yaml
  repos:
    - repo: https://github.com/astral-sh/ruff-pre-commit
      rev: v0.9.7
      hooks:
        - id: ruff
          args: [--fix]
        - id: ruff-format
    - repo: https://github.com/pre-commit/mirrors-mypy
      rev: v1.15.0
      hooks:
        - id: mypy
  ```

**Acceptance Criteria:**
- No linting errors
- No type checking errors
- Code formatted consistently
- Pre-commit hooks prevent bad commits

---

### 🚀 Phase 6: Deployment & Operations (Week 7-8)

**Goal**: Production-ready deployment with monitoring

#### 6.1 Logging & Monitoring
**Priority**: High
**Estimated Time**: 2-3 days

**Tasks:**
- [ ] Add logging dependencies:
  ```toml
  structlog = "^24.1"
  python-json-logger = "^2.0"
  ```
- [ ] Configure structured logging:
  ```python
  # core/infrastructure/logging.py
  import structlog

  structlog.configure(
      processors=[
          structlog.stdlib.filter_by_level,
          structlog.stdlib.add_logger_name,
          structlog.stdlib.add_log_level,
          structlog.processors.TimeStamper(fmt='iso'),
          structlog.processors.StackInfoRenderer(),
          structlog.processors.format_exc_info,
          structlog.processors.JSONRenderer()
      ],
      wrapper_class=structlog.stdlib.BoundLogger,
      logger_factory=structlog.stdlib.LoggerFactory(),
      cache_logger_on_first_use=True
  )
  ```
- [ ] Add logging to all critical operations:
  ```python
  logger.info('watcher_execution_started', watcher_id=watcher.id, key=watcher.key)
  logger.info('change_detected', watcher_id=watcher.id, alert_id=alert.id)
  logger.error('fetch_failed', watcher_id=watcher.id, url=url, error=str(e))
  ```
- [ ] Add application metrics:
  ```python
  # Track in database or metrics service
  - Total watchers executed
  - Alerts created per day
  - Execution duration per watcher
  - Error rate
  ```
- [ ] Optional: Add Sentry for error tracking:
  ```python
  import sentry_sdk
  from sentry_sdk.integrations.flask import FlaskIntegration

  sentry_sdk.init(
      dsn=settings.sentry_dsn,
      integrations=[FlaskIntegration()],
      traces_sample_rate=0.1
  )
  ```

**Acceptance Criteria:**
- All operations logged with structured format
- Errors captured with full context
- Metrics tracked for monitoring
- Log aggregation ready (JSON format)

#### 6.2 Docker & Deployment
**Priority**: High
**Estimated Time**: 3-4 days

**Tasks:**
- [ ] Create `Dockerfile`:
  ```dockerfile
  FROM python:3.11-slim

  WORKDIR /app

  # Install poetry
  RUN pip install poetry==1.8.0

  # Copy dependency files
  COPY pyproject.toml poetry.lock ./

  # Install dependencies (no dev dependencies in prod)
  RUN poetry config virtualenvs.create false \
      && poetry install --no-interaction --no-ansi --only main

  # Copy application code
  COPY . .

  # Create data directory
  RUN mkdir -p /app/data

  # Run migrations
  CMD ["sh", "-c", "alembic upgrade head && gunicorn -w 4 -b 0.0.0.0:5000 web.app:app"]
  ```
- [ ] Create `docker-compose.yml`:
  ```yaml
  version: '3.8'

  services:
    db:
      image: postgres:16
      environment:
        POSTGRES_USER: regsight
        POSTGRES_PASSWORD: ${DB_PASSWORD}
        POSTGRES_DB: regsight_watcher
      volumes:
        - postgres_data:/var/lib/postgresql/data
      ports:
        - "5432:5432"

    web:
      build: .
      ports:
        - "5000:5000"
      environment:
        DATABASE_URL: postgresql://regsight:${DB_PASSWORD}@db:5432/regsight_watcher
        SCHEDULER_ENABLED: "true"
        LOG_LEVEL: INFO
      depends_on:
        - db
      volumes:
        - ./data:/app/data
      restart: unless-stopped

  volumes:
    postgres_data:
  ```
- [ ] Add production server (Gunicorn):
  ```toml
  gunicorn = "^22.0"
  ```
- [ ] Create deployment documentation:
  ```markdown
  # DEPLOYMENT.md

  ## Production Deployment

  1. Clone repository
  2. Copy `.env.example` to `.env` and configure
  3. Run: `docker-compose up -d`
  4. Check logs: `docker-compose logs -f web`
  ```
- [ ] Add health check endpoint:
  ```python
  @app.route('/health')
  def health_check():
      # Check database connection
      try:
          db.session.execute('SELECT 1')
          db_status = 'ok'
      except Exception:
          db_status = 'error'

      # Check scheduler
      scheduler_status = 'ok' if scheduler.running else 'stopped'

      return jsonify({
          'status': 'ok' if db_status == 'ok' else 'degraded',
          'database': db_status,
          'scheduler': scheduler_status,
          'version': '0.1.0'
      })
  ```

**Acceptance Criteria:**
- Application runs in Docker container
- Database persisted in volume
- Logs accessible via docker-compose logs
- Health check endpoint responds
- Graceful shutdown implemented

#### 6.3 Documentation
**Priority**: Medium
**Estimated Time**: 2 days

**Tasks:**
- [ ] Create `README.md`:
  ```markdown
  # RegSight Watcher

  Automated regulatory horizon scanning service.

  ## Features
  - Daily monitoring of 50+ regulatory sources
  - Change detection and alerting
  - Web-based alert review interface
  - Full audit trail

  ## Quick Start
  ```bash
  docker-compose up -d
  ```

  Navigate to http://localhost:5000

  ## Development Setup
  ```bash
  poetry install
  poetry run alembic upgrade head
  poetry run python cli_app.py baseline-all
  poetry run flask run
  ```
  ```
- [ ] Create `ARCHITECTURE.md` with diagrams
- [ ] Create `API.md` documenting REST endpoints
- [ ] Add docstrings to all public functions
- [ ] Create user guide for analysts:
  - How to review alerts
  - How to configure new watchers
  - How to interpret diffs

**Acceptance Criteria:**
- All documentation complete and accurate
- New developers can set up locally from README
- Analysts can use system from user guide

---

## Success Metrics

### Technical Metrics
- [ ] 80%+ test coverage across all modules
- [ ] Zero critical security vulnerabilities (via `safety check`)
- [ ] All type hints validated by mypy with no errors
- [ ] Page load time <2s for alert list
- [ ] Watcher execution time <5s per source
- [ ] Zero data loss (all changes captured and persisted)

### Functional Metrics
- [ ] All 53 existing sources migrated successfully
- [ ] Daily scan runs without manual intervention
- [ ] Alerts created within 1 hour of source change
- [ ] 100% of changes detected (no false negatives)
- [ ] <5% false positives (changes that aren't meaningful)

### User Experience Metrics
- [ ] Analysts can review alert in <60 seconds
- [ ] Configuration of new watcher takes <2 minutes
- [ ] Mobile-responsive UI (works on tablet)
- [ ] Keyboard shortcuts documented and working

---

## Risk Mitigation

### Technical Risks

**Risk**: Web scraping blocked by rate limits or bot detection
**Likelihood**: Medium
**Impact**: High
**Mitigation**:
- Add configurable delays between requests
- Implement exponential backoff on failures
- Add User-Agent rotation
- Monitor for 429/403 errors and alert
- Consider using Playwright for JavaScript-heavy sites

**Risk**: Database corruption or data loss
**Likelihood**: Low
**Impact**: Critical
**Mitigation**:
- Implement automated daily backups
- Add database constraints and validation
- Use transactions for all multi-step operations
- Keep file-based snapshots as backup (immutable)

**Risk**: Scheduler failures causing missed scans
**Likelihood**: Medium
**Impact**: High
**Mitigation**:
- Add scheduler health check endpoint
- Log all job executions with timestamps
- Implement job monitoring and alerting
- Add manual trigger capability
- Consider external cron as fallback

**Risk**: Diff generation failures on unusual HTML
**Likelihood**: Medium
**Impact**: Medium
**Mitigation**:
- Add extensive test cases for HTML edge cases
- Implement fallback to raw text comparison
- Log diff generation errors separately
- Allow manual diff regeneration

### Operational Risks

**Risk**: Alert fatigue (too many false positives)
**Likelihood**: High
**Impact**: High
**Mitigation**:
- Tune comparison strategies to reduce noise
- Add configurable exclusion rules (ignore timestamps, session IDs)
- Implement smart diffing (ignore whitespace changes)
- Add feedback mechanism to improve detection
- Allow users to snooze sources temporarily

**Risk**: Insufficient analyst capacity to review alerts
**Likelihood**: Medium
**Impact**: Medium
**Mitigation**:
- Prioritize alerts by source importance
- Add bulk "mark as reviewed" functionality
- Implement auto-close after X days for low-priority sources
- Add weekly digest email instead of per-alert notifications

**Risk**: Storage growth (HTML snapshots accumulate)
**Likelihood**: High
**Impact**: Medium
**Mitigation**:
- Implement retention policy (keep last 100 snapshots)
- Add storage metrics and alerts
- Compress old snapshots
- Archive to S3/cold storage after 6 months

**Risk**: Dependency vulnerabilities
**Likelihood**: Medium
**Impact**: Medium
**Mitigation**:
- Run `safety check` in CI/CD pipeline
- Enable Dependabot for automated updates
- Review and update dependencies monthly
- Pin critical dependency versions

---

## Open Questions & Decisions Needed

### Architecture Decisions
1. **Database choice**: PostgreSQL (recommended) vs SQLite?
   - **Recommendation**: PostgreSQL for production (better concurrency, JSON support)
   - SQLite acceptable for development/testing

2. **Authentication**: Implement user accounts or use SSO?
   - **Recommendation**: Phase 1 - No auth (internal tool)
   - Phase 2 - Add basic auth or SSO integration if needed

3. **API**: Build REST API for programmatic access?
   - **Recommendation**: Phase 1 - Internal only (for web UI)
   - Phase 2 - Public API with authentication if external tools need access

4. **Notification system**: Email alerts or just web UI?
   - **Recommendation**: Phase 1 - Web UI only
   - Phase 2 - Optional email digest (daily summary)

### Functional Decisions
1. **Change detection sensitivity**: How to define "meaningful" change?
   - Current approach: Hash-based (any change triggers alert)
   - Alternative: Semantic diff (only structural changes)
   - **Recommendation**: Start with hash-based, add exclusion rules iteratively

2. **Snapshot retention**: How long to keep historical snapshots?
   - **Recommendation**: Last 100 snapshots per source, or 1 year (whichever is more)

3. **Scan frequency**: Daily sufficient or need hourly/custom schedules?
   - **Recommendation**: Phase 1 - Daily at 2 AM UTC
   - Phase 2 - Per-watcher custom schedules

4. **Source priority**: Should some sources be checked more frequently?
   - **Recommendation**: Phase 1 - All sources equal priority
   - Phase 2 - Add priority levels (critical/high/normal/low)

### User Experience Decisions
1. **Diff format**: Side-by-side or unified diff?
   - **Recommendation**: Side-by-side (easier for non-technical users)
   - Add option to toggle to unified diff

2. **Alert assignment**: Assign alerts to specific analysts?
   - **Recommendation**: Phase 1 - Shared queue
   - Phase 2 - Add assignment if team grows

3. **Mobile support**: Full mobile UI or just tablet?
   - **Recommendation**: Tablet-friendly (responsive), not phone-optimized

---

## Phase Timeline Summary

| Phase | Duration | Priority | Dependencies |
|-------|----------|----------|--------------|
| 1. Foundation | 2 weeks | Critical | None |
| 2. Business Logic | 1 week | Critical | Phase 1 |
| 3. Automation | 1 week | High | Phase 2 |
| 4. Web UI | 2 weeks | Critical | Phase 2 |
| 5. Testing | 1 week | High | Phases 1-4 |
| 6. Deployment | 1 week | High | Phase 5 |

**Total Estimated Time**: 7-8 weeks

**MVP Delivery**: End of Week 6 (before full testing)
**Production Ready**: End of Week 8

---

## Next Steps (Immediate Actions)

1. **Week 1, Day 1-2**:
   - [ ] Review and approve this roadmap
   - [ ] Set up development environment (PostgreSQL, dependencies)
   - [ ] Create `core/interface/abstract.py` (fix broken import)
   - [ ] Create `core/watcher/repositories.py` (define interfaces)

2. **Week 1, Day 3-5**:
   - [ ] Create database models in `core/infrastructure/models.py`
   - [ ] Set up Alembic migrations
   - [ ] Run initial migration
   - [ ] Create data migration script from config.json

3. **Week 2, Day 1-3**:
   - [ ] Implement repository classes
   - [ ] Write unit tests for repositories
   - [ ] Verify all CRUD operations work

4. **Week 2, Day 4-5**:
   - [ ] Start implementing `WatcherService`
   - [ ] Write unit tests for service layer
   - [ ] Prepare for Phase 2

---

## Appendix: Technology Stack

### Backend
- **Framework**: Flask 3.1
- **ORM**: SQLAlchemy 2.0
- **Database**: PostgreSQL 16 (prod), SQLite (dev)
- **Migrations**: Alembic 1.13
- **Scheduler**: APScheduler 3.10
- **CLI**: Typer 0.15

### Frontend
- **Templating**: Jinja2
- **CSS**: Bulma 1.0
- **JavaScript**: Vanilla JS (minimal, progressive enhancement)
- **Charts**: Chart.js (optional)

### Testing
- **Framework**: pytest 8.0
- **Coverage**: pytest-cov 5.0
- **Fixtures**: factory-boy 3.3
- **Mocking**: pytest-mock, responses, freezegun

### Operations
- **Server**: Gunicorn 22.0
- **Container**: Docker, docker-compose
- **Logging**: structlog 24.1
- **Monitoring**: Sentry (optional)

### Development
- **Linting**: ruff 0.9
- **Type Checking**: mypy 1.15
- **Formatting**: ruff format
- **Pre-commit**: pre-commit hooks

---

## Appendix: File Structure (Target)

```
regsight-watcher/
├── core/
│   ├── watcher/
│   │   ├── __init__.py
│   │   ├── domain.py              ✅ Domain models
│   │   ├── services.py            ❌ Service layer
│   │   └── repositories.py        ❌ Repository interfaces
│   ├── infrastructure/
│   │   ├── __init__.py
│   │   ├── models.py              ❌ SQLAlchemy models
│   │   ├── database.py            ❌ DB session
│   │   ├── storage.py             ❌ File storage
│   │   ├── scheduler.py           ❌ APScheduler
│   │   ├── logging.py             ❌ Structured logging
│   │   └── repositories_impl.py   ❌ Repository implementations
│   ├── interface/
│   │   ├── __init__.py
│   │   ├── abstract.py            ❌ Abstract query interface
│   │   └── sql.py                 ✅ SQL query implementation
│   └── config.py                  ❌ Pydantic settings
├── web/
│   ├── __init__.py
│   ├── app.py                     ✅ Flask app (minimal)
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── alerts.py              ❌ Alert routes
│   │   ├── watchers.py            ❌ Watcher routes
│   │   └── dashboard.py           ❌ Dashboard
│   ├── templates/
│   │   ├── base.html              ✅ Base template
│   │   ├── index.html             ✅ Index (stub)
│   │   ├── alerts/
│   │   │   ├── list.html          ❌ Alert list
│   │   │   └── detail.html        ❌ Alert detail
│   │   ├── watchers/
│   │   │   ├── list.html          ❌ Watcher list
│   │   │   ├── detail.html        ❌ Watcher detail
│   │   │   └── form.html          ❌ Watcher form
│   │   └── dashboard/
│   │       └── index.html         ❌ Dashboard
│   └── static/
│       ├── css/
│       └── js/
├── tests/
│   ├── conftest.py                ❌ Pytest config
│   ├── unit/
│   │   ├── test_services.py       ❌ Service tests
│   │   ├── test_domain.py         ❌ Domain tests
│   │   └── test_comparators.py    ❌ Comparator tests
│   ├── integration/
│   │   ├── test_repositories.py   ❌ Repository tests
│   │   ├── test_storage.py        ❌ Storage tests
│   │   └── test_scheduler.py      ❌ Scheduler tests
│   └── e2e/
│       ├── test_watcher_flow.py   ❌ E2E flow tests
│       └── test_alert_ui.py       ❌ UI tests
├── alembic/
│   ├── versions/                  ❌ Migration scripts
│   └── env.py                     ❌ Alembic config
├── data/                          ✅ Snapshot storage
├── cli_app.py                     ✅ CLI interface
├── web_watcher.py                 ✅ Legacy watcher (refactor)
├── comparators.py                 ✅ Comparison strategies
├── utils.py                       ✅ Utility functions
├── hash_index.py                  ✅ Hash indexing
├── config.json                    ✅ Source configuration
├── pyproject.toml                 ✅ Dependencies
├── Dockerfile                     ❌ Container definition
├── docker-compose.yml             ❌ Deployment config
├── .env.example                   ❌ Environment template
├── .gitignore                     ✅ Git ignore
├── README.md                      ❌ Documentation
├── ARCHITECTURE.md                ❌ Architecture docs
├── DEPLOYMENT.md                  ❌ Deployment guide
├── ROADMAP_PLAN.md                ✅ This document
└── CODING_PRACTICE.md             ✅ Coding standards
```

**Legend**:
- ✅ Exists and working
- ⚠️ Exists but needs work
- ❌ Missing, needs to be created

---

## Document Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-10-05 | AI (Claude) | Initial roadmap created via /ultrathink analysis |

---

## Sign-off

**Prepared by**: AI Agent (Ultrathink Analysis)
**Review Status**: Pending
**Approved by**: _____________________
**Date**: _____________________

---

*This roadmap is a living document and should be updated as the project progresses.*
