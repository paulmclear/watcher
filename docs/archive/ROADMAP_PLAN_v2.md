# RegSight Watcher - Development Roadmap v2.0

**Document Version**: 2.0
**Date**: 2025-10-05
**Status**: Planning Phase (Revised)
**Estimated Timeline**: 6-7 weeks to MVP (revised from 7-8 weeks)

---

## Executive Summary

This revised roadmap **prioritizes delivering value to analysts immediately** by building a web UI on top of the existing working file-based system, then incrementally refactoring to the target DDD architecture. This "build on what works" approach gets alerts in front of users in **Week 1** rather than Week 6.

### Key Changes from v1.0

**v1.0 Approach (Rejected):**
- ❌ Rebuild database layer first (Weeks 1-2)
- ❌ Implement services second (Weeks 2-3)
- ❌ Build UI last (Weeks 4-6)
- ❌ Result: Analysts wait 4+ weeks to see value

**v2.0 Approach (This Plan):**
- ✅ Build minimal UI on existing file system **immediately** (Week 1)
- ✅ Add scheduler using existing CLI commands (Week 1)
- ✅ Deliver working alert review by **end of Week 1**
- ✅ Refactor to database incrementally in parallel (Weeks 2-4)
- ✅ Result: Analysts get value Day 5, improvements continuous

### Response to Feedback

| Feedback Item | How v2.0 Addresses It |
|---------------|----------------------|
| **Value delivery delayed** | Phase 0 delivers UI in Week 1 using existing storage |
| **Snapshot migration missing** | Phase 1B dedicated to migration with validation tooling |
| **CLI continuity unplanned** | Phase 2A explicitly refactors CLI to use services |
| **Scheduler placement risky** | Phase 0B uses cron + CLI, Phase 3 adds worker process |
| **Authentication omitted** | Phase 1A adds basic auth before UI launch |
| **Alert semantics unchanged** | Phase 0C tunes comparators before going live |
| **Watcher config depends on DB** | Phase 0D adds config.json editor first |
| **Timeline optimism** | Staged milestones with explicit scope gates |

---

## Current State Analysis

### What's Already Working ✅

The **existing system is functional**:
- `WebWatcher.refresh_source_data()` - Fetches pages, hashes content, saves snapshots
- `WebWatcher.compare_pages()` - Detects changes, generates HTML diffs
- `HashIndex` - Tracks snapshot history in JSON
- `cli_app.py` - Commands for baseline, run, compare, info
- `comparators.py` - HTML and Markdown comparison strategies
- `data/` - 53 sources with historical snapshots

**This works. We should use it, not replace it.**

### What's Missing ❌

- Web UI to view alerts
- Automated daily execution
- Alert persistence and status tracking
- Authentication
- Monitoring and logging

### The New Strategy

```
Phase 0 (Week 1):    Build UI on file system → DEPLOY
                     ↓
Phase 1 (Week 2):    Add database in parallel → MIGRATE DATA
                     ↓
Phase 2 (Week 3-4):  Refactor to services → MAINTAIN COMPATIBILITY
                     ↓
Phase 3 (Week 5):    Enhanced features → ANALYTICS
                     ↓
Phase 4 (Week 6-7):  Polish & production → SHIP
```

**Key Principle:** Every phase delivers working software. No big-bang migrations.

---

## Development Phases (Revised)

### 🚀 Phase 0: Minimal Viable UI (Week 1) - **PRIORITY 1**

**Goal**: Get analysts reviewing alerts within 5 days using existing file infrastructure

**Why This First:**
- Existing `data/` directories contain everything needed
- No database required yet
- Proves value immediately
- Provides feedback for subsequent phases

#### 0A: Flask UI on File System (Days 1-3)
**Estimated Time**: 3 days

**Tasks:**
- [ ] Create `web/routes/file_alerts.py` (temporary file-based routes):
  ```python
  from flask import Blueprint, render_template
  import json
  from pathlib import Path

  file_alerts_bp = Blueprint('file_alerts', __name__)

  @file_alerts_bp.route('/')
  def list_alerts():
      '''Show all watchers with recent changes'''
      watchers = []

      # Read config.json
      with open('config.json') as f:
          config = json.load(f)['web']

      # Scan data directories for recent diffs
      data_dir = Path('data')
      for watcher_dir in data_dir.iterdir():
          if not watcher_dir.is_dir():
              continue

          # Check for diff.html (indicates recent change)
          diff_file = watcher_dir / 'diff.html'
          if diff_file.exists():
              # Extract watcher key from directory name
              # Format: "UK_MLR_Reg.1_<hash>"
              key = watcher_dir.name.split('_')[:-1]
              key = '_'.join(key) if key else watcher_dir.name

              # Get watcher config
              watcher_config = config.get(key, {})

              watchers.append({
                  'key': key,
                  'title': watcher_config.get('title', key),
                  'diff_file': str(diff_file),
                  'modified': diff_file.stat().st_mtime,
                  'data_dir': str(watcher_dir)
              })

      # Sort by most recent
      watchers.sort(key=lambda w: w['modified'], reverse=True)

      return render_template('file_alerts/list.html', watchers=watchers)

  @file_alerts_bp.route('/view/<path:watcher_key>')
  def view_alert(watcher_key):
      '''View diff for a specific watcher'''
      # Find data directory for this watcher
      data_dir = Path('data')
      watcher_dir = None

      for d in data_dir.iterdir():
          if d.name.startswith(watcher_key):
              watcher_dir = d
              break

      if not watcher_dir:
          return "Watcher not found", 404

      diff_file = watcher_dir / 'diff.html'
      if not diff_file.exists():
          return "No changes detected", 404

      # Read diff HTML
      diff_html = diff_file.read_text()

      # Read index to get snapshot timestamps
      index_file = watcher_dir / 'index.json'
      snapshots = []
      if index_file.exists():
          snapshots = json.loads(index_file.read_text())

      return render_template(
          'file_alerts/detail.html',
          watcher_key=watcher_key,
          diff_html=diff_html,
          snapshots=snapshots
      )

  @file_alerts_bp.route('/mark_reviewed/<path:watcher_key>', methods=['POST'])
  def mark_reviewed(watcher_key):
      '''Mark alert as reviewed (delete diff.html)'''
      data_dir = Path('data')

      for d in data_dir.iterdir():
          if d.name.startswith(watcher_key):
              diff_file = d / 'diff.html'
              if diff_file.exists():
                  # Rename instead of delete to keep history
                  reviewed_file = d / f'diff_reviewed_{int(time.time())}.html'
                  diff_file.rename(reviewed_file)
              break

      flash('Alert marked as reviewed')
      return redirect(url_for('file_alerts.list_alerts'))
  ```

- [ ] Create templates:
  - `templates/file_alerts/list.html`:
    ```html
    {% extends 'base.html' %}

    {% block content %}
    <div class="container">
      <h1 class="title">Regulatory Change Alerts</h1>
      <p class="subtitle">{{ watchers|length }} source(s) with detected changes</p>

      {% if watchers %}
        <div class="table-container">
          <table class="table is-fullwidth is-striped">
            <thead>
              <tr>
                <th>Source</th>
                <th>Last Changed</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {% for watcher in watchers %}
              <tr>
                <td>
                  <strong>{{ watcher.title }}</strong><br>
                  <small class="has-text-grey">{{ watcher.key }}</small>
                </td>
                <td>{{ watcher.modified|timestamp_to_date }}</td>
                <td>
                  <div class="buttons">
                    <a href="{{ url_for('file_alerts.view_alert', watcher_key=watcher.key) }}"
                       class="button is-small is-info">
                      View Changes
                    </a>
                    <form method="POST"
                          action="{{ url_for('file_alerts.mark_reviewed', watcher_key=watcher.key) }}"
                          style="display: inline;">
                      <button type="submit" class="button is-small is-success">
                        Mark Reviewed
                      </button>
                    </form>
                  </div>
                </td>
              </tr>
              {% endfor %}
            </tbody>
          </table>
        </div>
      {% else %}
        <div class="notification is-info">
          <p>No pending alerts. All sources are up to date!</p>
        </div>
      {% endif %}
    </div>
    {% endblock %}
    ```

  - `templates/file_alerts/detail.html`:
    ```html
    {% extends 'base.html' %}

    {% block content %}
    <div class="container">
      <nav class="breadcrumb" aria-label="breadcrumbs">
        <ul>
          <li><a href="{{ url_for('file_alerts.list_alerts') }}">Alerts</a></li>
          <li class="is-active"><a>{{ watcher_key }}</a></li>
        </ul>
      </nav>

      <h1 class="title">{{ watcher_key }}</h1>

      <div class="box">
        <h2 class="subtitle">Snapshot History</h2>
        <p>{{ snapshots|length }} snapshots recorded</p>
        {% if snapshots|length >= 2 %}
          <p><small>Comparing snapshots {{ snapshots[-2].ts|timestamp_to_date }}
             → {{ snapshots[-1].ts|timestamp_to_date }}</small></p>
        {% endif %}
      </div>

      <div class="box">
        <h2 class="subtitle">Changes Detected</h2>
        <div class="content">
          {{ diff_html|safe }}
        </div>
      </div>

      <div class="buttons">
        <form method="POST"
              action="{{ url_for('file_alerts.mark_reviewed', watcher_key=watcher_key) }}">
          <button type="submit" class="button is-success is-medium">
            ✓ Mark as Reviewed
          </button>
        </form>
        <a href="{{ url_for('file_alerts.list_alerts') }}" class="button is-light is-medium">
          ← Back to Alerts
        </a>
      </div>
    </div>
    {% endblock %}
    ```

- [ ] Add Jinja filter for timestamp formatting:
  ```python
  from datetime import datetime

  @app.template_filter('timestamp_to_date')
  def timestamp_to_date(ts):
      return datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M UTC')
  ```

- [ ] Update `web/app.py` to register blueprint:
  ```python
  from web.routes.file_alerts import file_alerts_bp

  app.register_blueprint(file_alerts_bp, url_prefix='/alerts')
  ```

**Acceptance Criteria:**
- Analysts can view list of all sources with detected changes
- Clicking "View Changes" shows the diff.html inline
- "Mark Reviewed" removes alert from list (archives diff)
- No database required
- Works with existing `data/` directories

**Deliverable:** Working alert review UI using existing file storage

---

#### 0B: Automated Daily Execution (Days 3-4)
**Estimated Time**: 1.5 days

**Tasks:**
- [ ] Create cron-compatible wrapper script `run_daily_scan.sh`:
  ```bash
  #!/bin/bash
  set -e

  cd /path/to/watcher
  source .venv/bin/activate

  # Log start
  echo "[$(date)] Starting daily scan" >> logs/daily_scan.log

  # Run all enabled watchers
  poetry run python cli_app.py run-all --force 2>&1 | tee -a logs/daily_scan.log

  # Log completion
  echo "[$(date)] Daily scan complete" >> logs/daily_scan.log
  ```

- [ ] Make executable: `chmod +x run_daily_scan.sh`

- [ ] Add to crontab (run daily at 2 AM UTC):
  ```cron
  0 2 * * * /path/to/watcher/run_daily_scan.sh
  ```

- [ ] Create `logs/` directory and `.gitignore` entry:
  ```bash
  mkdir -p logs
  echo "logs/*.log" >> .gitignore
  ```

- [ ] Add basic monitoring endpoint to Flask app:
  ```python
  @app.route('/health')
  def health():
      '''Health check endpoint'''
      # Check if last scan was recent
      log_file = Path('logs/daily_scan.log')

      if log_file.exists():
          last_line = log_file.read_text().strip().split('\n')[-1]
          # Parse timestamp from last line
          # Expected format: "[2025-10-05 02:00:15] Daily scan complete"
          # ... implementation ...

      return jsonify({
          'status': 'ok',
          'last_scan': last_scan_time,
          'alerts_pending': count_pending_alerts()
      })
  ```

**Acceptance Criteria:**
- Script runs daily via cron
- Execution logged to `logs/daily_scan.log`
- Health endpoint shows last scan time
- Manual execution works: `./run_daily_scan.sh`

**Deliverable:** Automated daily scanning without manual intervention

---

#### 0C: Comparison Tuning (Day 4)
**Estimated Time**: 0.5 days

**Tasks:**
- [ ] Analyze existing diffs for false positives:
  ```bash
  # Review all current diffs
  find data -name "diff.html" -exec echo "=== {} ===" \; -exec head -100 {} \;
  ```

- [ ] Update `comparators.py` to ignore common noise:
  ```python
  class MarkdownComparitor(BaseComparitor, AbstractComparitor):
      def format_for_compare(self, content: str) -> str:
          content = str(BeautifulSoup(content, 'html.parser').prettify())
          md = markdownify(content)

          # Remove common noise patterns
          md = self._remove_timestamps(md)
          md = self._remove_session_ids(md)
          md = self._normalize_whitespace(md)

          return md

      def _remove_timestamps(self, text: str) -> str:
          '''Remove timestamp patterns that change on every load'''
          import re
          # Remove ISO timestamps
          text = re.sub(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}', '[TIMESTAMP]', text)
          # Remove relative times ("2 hours ago", etc.)
          text = re.sub(r'\d+ (second|minute|hour|day)s? ago', '[RELATIVE_TIME]', text)
          return text

      def _remove_session_ids(self, text: str) -> str:
          '''Remove session IDs and tracking parameters'''
          import re
          # Remove common session ID patterns
          text = re.sub(r'sessionid=[a-zA-Z0-9]+', 'sessionid=[REMOVED]', text)
          text = re.sub(r'_ga=[a-zA-Z0-9.]+', '_ga=[REMOVED]', text)
          return text

      def _normalize_whitespace(self, text: str) -> str:
          '''Normalize whitespace to reduce diff noise'''
          import re
          # Collapse multiple spaces
          text = re.sub(r' +', ' ', text)
          # Collapse multiple newlines
          text = re.sub(r'\n\n+', '\n\n', text)
          return text.strip()
  ```

- [ ] Add configuration for per-watcher ignore rules in `config.json`:
  ```json
  {
    "web": {
      "UK_MLR_Reg.1": {
        "title": "UK MLR Reg.1",
        "url": "https://...",
        "compare_strategy": "MARKDOWN",
        "enabled": true,
        "ignore_patterns": [
          "Last updated:",
          "Session ID:",
          "© 2025"
        ]
      }
    }
  }
  ```

- [ ] Update `WebWatcher` to apply ignore patterns:
  ```python
  def compare_pages(self, left: int = -2, right: int = -1) -> bool:
      # ... existing code ...

      # Apply ignore patterns if configured
      if hasattr(self, 'ignore_patterns') and self.ignore_patterns:
          for pattern in self.ignore_patterns:
              left_comp = [line for line in left_comp if pattern not in line]
              right_comp = [line for line in right_comp if pattern not in line]

      # ... rest of comparison ...
  ```

**Acceptance Criteria:**
- Common false positives (timestamps, session IDs) ignored
- Re-run comparison on existing snapshots shows fewer noise alerts
- Ignore patterns configurable per watcher

**Deliverable:** Reduced false positive rate before analysts use system

---

#### 0D: Simple Config Editor (Day 5)
**Estimated Time**: 1 day

**Tasks:**
- [ ] Create `web/routes/file_config.py`:
  ```python
  from flask import Blueprint, render_template, request, redirect, url_for, flash
  import json
  from pathlib import Path

  file_config_bp = Blueprint('file_config', __name__, url_prefix='/config')

  @file_config_bp.route('/')
  def list_watchers():
      '''Show all configured watchers'''
      with open('config.json') as f:
          config = json.load(f)

      watchers = [
          {'key': k, **v}
          for k, v in config['web'].items()
      ]

      return render_template('file_config/list.html', watchers=watchers)

  @file_config_bp.route('/edit/<watcher_key>', methods=['GET', 'POST'])
  def edit_watcher(watcher_key):
      '''Edit watcher configuration'''
      with open('config.json') as f:
          config = json.load(f)

      if request.method == 'POST':
          # Update config
          config['web'][watcher_key] = {
              'title': request.form['title'],
              'url': request.form['url'],
              'compare_strategy': request.form['compare_strategy'],
              'enabled': request.form.get('enabled') == 'on'
          }

          # Write back to file
          with open('config.json', 'w') as f:
              json.dump(config, f, indent=2)

          flash(f'Updated {watcher_key}')
          return redirect(url_for('file_config.list_watchers'))

      watcher = config['web'].get(watcher_key, {})
      return render_template('file_config/edit.html', key=watcher_key, watcher=watcher)

  @file_config_bp.route('/new', methods=['GET', 'POST'])
  def new_watcher():
      '''Create new watcher'''
      if request.method == 'POST':
          key = request.form['key']

          # Validate key doesn't exist
          with open('config.json') as f:
              config = json.load(f)

          if key in config['web']:
              flash(f'Watcher {key} already exists', 'error')
              return redirect(url_for('file_config.new_watcher'))

          # Add new watcher
          config['web'][key] = {
              'title': request.form['title'],
              'url': request.form['url'],
              'compare_strategy': request.form.get('compare_strategy', 'MARKDOWN'),
              'enabled': request.form.get('enabled') == 'on'
          }

          # Write back
          with open('config.json', 'w') as f:
              json.dump(config, f, indent=2)

          flash(f'Created watcher {key}')
          return redirect(url_for('file_config.list_watchers'))

      return render_template('file_config/new.html')
  ```

- [ ] Create templates for config management
- [ ] Add "Manage Sources" link to navigation

**Acceptance Criteria:**
- Analysts can view all configured watchers
- Can enable/disable watchers via UI
- Can edit URL and title
- Can create new watchers
- Changes persist to `config.json`

**Deliverable:** Basic watcher configuration without database

---

#### 0E: Basic Authentication (Day 5)
**Estimated Time**: 0.5 days

**Tasks:**
- [ ] Add Flask-Login and Flask-Bcrypt:
  ```toml
  flask-login = "^0.6"
  flask-bcrypt = "^1.0"
  ```

- [ ] Create simple user model (file-based for now):
  ```python
  # web/auth.py
  from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required
  from flask_bcrypt import Bcrypt
  import json
  from pathlib import Path

  login_manager = LoginManager()
  bcrypt = Bcrypt()

  class User(UserMixin):
      def __init__(self, username):
          self.id = username
          self.username = username

  @login_manager.user_loader
  def load_user(username):
      users_file = Path('users.json')
      if not users_file.exists():
          return None

      users = json.loads(users_file.read_text())
      if username in users:
          return User(username)
      return None

  def verify_password(username, password):
      users_file = Path('users.json')
      if not users_file.exists():
          return False

      users = json.loads(users_file.read_text())
      if username not in users:
          return False

      return bcrypt.check_password_hash(users[username]['password_hash'], password)
  ```

- [ ] Add login route:
  ```python
  @app.route('/login', methods=['GET', 'POST'])
  def login():
      if request.method == 'POST':
          username = request.form['username']
          password = request.form['password']

          if verify_password(username, password):
              user = User(username)
              login_user(user)
              return redirect(url_for('file_alerts.list_alerts'))
          else:
              flash('Invalid credentials')

      return render_template('login.html')

  @app.route('/logout')
  @login_required
  def logout():
      logout_user()
      return redirect(url_for('login'))
  ```

- [ ] Protect all routes with `@login_required`

- [ ] Create utility script to add users:
  ```python
  # create_user.py
  import json
  from pathlib import Path
  from flask_bcrypt import Bcrypt

  bcrypt = Bcrypt()

  username = input("Username: ")
  password = input("Password: ")

  users_file = Path('users.json')
  users = {}
  if users_file.exists():
      users = json.loads(users_file.read_text())

  users[username] = {
      'password_hash': bcrypt.generate_password_hash(password).decode('utf-8')
  }

  users_file.write_text(json.dumps(users, indent=2))
  print(f"User {username} created")
  ```

- [ ] Add `users.json` to `.gitignore`

**Acceptance Criteria:**
- All alert/config routes require login
- Login page functional
- Passwords hashed with bcrypt
- User creation script works

**Deliverable:** Basic authentication protecting analyst UI

---

**Phase 0 End State (End of Week 1):**
- ✅ Analysts can log in
- ✅ Analysts can review alerts (diffs from existing data)
- ✅ Analysts can mark alerts as reviewed
- ✅ Analysts can manage watcher configuration
- ✅ Daily scans run automatically via cron
- ✅ False positives reduced
- ✅ **DEPLOYED AND USABLE**

**Gates to Phase 1:**
- [ ] At least 2 analysts can log in and review alerts
- [ ] Daily scan has run successfully for 3 consecutive days
- [ ] False positive rate acceptable to users

---

### 🗄️ Phase 1: Database Foundation (Week 2)

**Goal**: Add database in parallel while maintaining file-based system

**Why Now:**
- Phase 0 proving value with real users
- Can migrate data incrementally
- Feedback informs database design

#### 1A: Database Setup (Days 1-2)
**Estimated Time**: 2 days

**Tasks:**
- [ ] Add dependencies (as per v1.0 roadmap Phase 1.2)
- [ ] Create `core/infrastructure/database.py`
- [ ] Create `core/infrastructure/models.py` with:
  - `UserModel` (migrate from users.json)
  - `SourceModel`
  - `WatcherModel`
  - `SourceSnapshotModel` (metadata only, HTML stays in files)
  - `AlertModel`
  - `AlertHistoryModel`

**Key Change from v1.0:**
```python
class SourceSnapshotModel(Base):
    __tablename__ = 'source_snapshots'

    id = Column(Integer, primary_key=True)
    source_id = Column(Integer, ForeignKey('sources.id'))
    timestamp = Column(Integer, index=True)
    hash = Column(String(32))

    # FILE PATH instead of storing HTML in DB
    file_path = Column(String(500))  # e.g., "data/UK_MLR_Reg.1_<hash>/1234567890.html"

    # Keep files where they are, DB just tracks metadata
```

**Rationale:** Keeping HTML snapshots in files avoids massive database size, simplifies backup, and maintains compatibility with existing storage.

- [ ] Initialize Alembic
- [ ] Create initial migration

**Acceptance Criteria:**
- Database schema created
- Tables have proper indexes and constraints
- Migration runs successfully
- **File-based system still works unchanged**

---

#### 1B: Data Migration (Days 3-5)
**Estimated Time**: 3 days

**Critical:** This was completely missing from v1.0

**Tasks:**
- [ ] Create migration script `scripts/migrate_file_to_db.py`:
  ```python
  '''
  Migrate existing file-based data to database while preserving files.

  Steps:
  1. Read config.json → Create Source and Watcher records
  2. Scan data/* directories → Create SourceSnapshot records pointing to existing files
  3. Scan for diff.html files → Create Alert records
  4. Validate: ensure every file has DB record
  '''

  from pathlib import Path
  import json
  from core.infrastructure.database import SessionLocal
  from core.infrastructure.models import SourceModel, WatcherModel, SourceSnapshotModel, AlertModel
  from core.watcher.domain import AlertStatus
  import hashlib

  def migrate():
      db = SessionLocal()

      # Step 1: Migrate config.json
      print("Migrating watchers from config.json...")
      with open('config.json') as f:
          config = json.load(f)['web']

      watcher_map = {}  # key -> db_id mapping

      for key, cfg in config.items():
          # Create source
          source = SourceModel(
              title=cfg['title'],
              url=cfg['url'],
              description=cfg.get('description')
          )
          db.add(source)
          db.flush()

          # Create watcher
          url_hash = hashlib.md5(cfg['url'].encode()).hexdigest()
          data_dir = f"{key}_{url_hash}"

          watcher = WatcherModel(
              key=key,
              data_dir=data_dir,
              compare_strategy=cfg['compare_strategy'],
              enabled=cfg['enabled'],
              source_id=source.id
          )
          db.add(watcher)
          db.flush()

          watcher_map[key] = watcher.id
          print(f"  ✓ Migrated {key}")

      db.commit()

      # Step 2: Scan data directories for snapshots
      print("\nScanning data directories for snapshots...")
      data_dir = Path('data')

      for watcher_dir in data_dir.iterdir():
          if not watcher_dir.is_dir():
              continue

          # Find matching watcher
          key = None
          for k in watcher_map.keys():
              if watcher_dir.name.startswith(k):
                  key = k
                  break

          if not key:
              print(f"  ⚠️  No watcher found for {watcher_dir.name}, skipping")
              continue

          watcher = db.query(WatcherModel).filter_by(id=watcher_map[key]).first()

          # Read index.json
          index_file = watcher_dir / 'index.json'
          if not index_file.exists():
              print(f"  ⚠️  No index.json in {watcher_dir.name}, skipping")
              continue

          snapshots = json.loads(index_file.read_text())

          for snap in snapshots:
              snapshot_file = watcher_dir / f"{snap['ts']}.html"

              if not snapshot_file.exists():
                  print(f"  ⚠️  Missing file {snapshot_file}, skipping")
                  continue

              # Create snapshot record
              db_snap = SourceSnapshotModel(
                  source_id=watcher.source_id,
                  timestamp=snap['ts'],
                  hash=snap['h'],
                  file_path=str(snapshot_file)
              )
              db.add(db_snap)

          print(f"  ✓ Migrated {len(snapshots)} snapshots for {key}")

      db.commit()

      # Step 3: Create alerts for existing diffs
      print("\nCreating alerts for existing diffs...")

      for watcher_dir in data_dir.iterdir():
          if not watcher_dir.is_dir():
              continue

          diff_file = watcher_dir / 'diff.html'
          if not diff_file.exists():
              continue

          # Find watcher
          key = None
          for k in watcher_map.keys():
              if watcher_dir.name.startswith(k):
                  key = k
                  break

          if not key:
              continue

          watcher = db.query(WatcherModel).filter_by(id=watcher_map[key]).first()

          # Get last two snapshots
          snapshots = db.query(SourceSnapshotModel).filter_by(
              source_id=watcher.source_id
          ).order_by(SourceSnapshotModel.timestamp.desc()).limit(2).all()

          if len(snapshots) < 2:
              continue

          # Create alert
          alert = AlertModel(
              watcher_id=watcher.id,
              status=AlertStatus.NOT_STARTED.value,
              old_snapshot_id=snapshots[1].id,
              new_snapshot_id=snapshots[0].id,
              created_at=datetime.fromtimestamp(snapshots[0].timestamp, timezone.utc)
          )
          db.add(alert)
          print(f"  ✓ Created alert for {key}")

      db.commit()

      # Step 4: Validation
      print("\nValidating migration...")

      total_watchers = db.query(WatcherModel).count()
      total_snapshots = db.query(SourceSnapshotModel).count()
      total_alerts = db.query(AlertModel).count()

      print(f"  Watchers: {total_watchers}")
      print(f"  Snapshots: {total_snapshots}")
      print(f"  Alerts: {total_alerts}")

      # Check all snapshot files exist
      orphaned = 0
      for snap in db.query(SourceSnapshotModel).all():
          if not Path(snap.file_path).exists():
              print(f"  ⚠️  Orphaned snapshot: {snap.file_path}")
              orphaned += 1

      if orphaned > 0:
          print(f"\n❌ Migration incomplete: {orphaned} orphaned snapshots")
          return False

      print("\n✅ Migration successful!")
      return True

  if __name__ == '__main__':
      success = migrate()
      exit(0 if success else 1)
  ```

- [ ] Create rollback script `scripts/rollback_migration.py`:
  ```python
  '''Rollback database migration, restore file-only operation'''

  def rollback():
      # Drop all tables
      from core.infrastructure.database import engine
      from core.infrastructure.models import Base

      print("Dropping all database tables...")
      Base.metadata.drop_all(engine)
      print("✓ Rollback complete")
      print("\nFile-based system restored:")
      print("  - config.json unchanged")
      print("  - data/ directories unchanged")
      print("  - CLI commands work as before")

  if __name__ == '__main__':
      confirm = input("Really rollback migration? This will delete all DB data. (yes/no): ")
      if confirm.lower() == 'yes':
          rollback()
  ```

- [ ] Create validation script `scripts/validate_migration.py`:
  ```python
  '''Validate migration completeness and correctness'''

  def validate():
      errors = []

      # Check 1: Every watcher in config.json has DB record
      # Check 2: Every index.json entry has SourceSnapshot record
      # Check 3: Every SourceSnapshot file_path exists
      # Check 4: Every diff.html has Alert record
      # Check 5: No duplicate snapshots

      # ... implementation ...

      if errors:
          print(f"❌ Validation failed: {len(errors)} errors")
          for err in errors:
              print(f"  - {err}")
          return False

      print("✅ Validation passed")
      return True
  ```

- [ ] Test migration on copy of production data:
  ```bash
  # Create test copy
  cp -r data data_test
  cp config.json config_test.json

  # Run migration on test data
  python scripts/migrate_file_to_db.py --config config_test.json --data data_test

  # Validate
  python scripts/validate_migration.py

  # If successful, run on real data
  python scripts/migrate_file_to_db.py
  ```

**Acceptance Criteria:**
- All 53 watchers migrated to database
- All historical snapshots tracked in database
- All existing diffs converted to alerts
- Validation script reports 0 errors
- Rollback script tested and working
- **Files remain in place, unchanged**

---

### 🔧 Phase 2: Service Layer (Weeks 3-4)

**Goal**: Refactor to DDD architecture while maintaining dual compatibility

#### 2A: Abstract Interfaces (Day 1)

**Tasks:**
- [ ] Create `core/interface/abstract.py` (fixes broken import)
- [ ] Create `core/watcher/repositories.py` with abstract repository interfaces
- [ ] **Critical**: Keep file-based operations working during migration

---

#### 2B: Repository Implementations (Days 2-4)

**Tasks:**
- [ ] Create `core/infrastructure/repositories_impl.py`
- [ ] Implement all repository methods
- [ ] Add comprehensive tests

**Key Change from v1.0:** Add file-based repository alongside SQL:

```python
# core/infrastructure/repositories_impl.py

class FileWatcherRepository(WatcherRepository):
    '''File-based repository - uses config.json'''

    def __init__(self):
        self.config_file = 'config.json'

    def get_all_enabled(self) -> List[Watcher]:
        with open(self.config_file) as f:
            config = json.load(f)['web']

        return [
            self._config_to_domain(key, cfg)
            for key, cfg in config.items()
            if cfg.get('enabled', True)
        ]

    def _config_to_domain(self, key, cfg) -> Watcher:
        # Map config.json to domain entity
        ...

class SQLWatcherRepository(WatcherRepository):
    '''SQL-based repository - uses database'''

    def __init__(self, db_session):
        self.db = db_session

    def get_all_enabled(self) -> List[Watcher]:
        models = self.db.query(WatcherModel).filter_by(enabled=True).all()
        return [self._to_domain(m) for m in models]

    def _to_domain(self, model: WatcherModel) -> Watcher:
        # Map ORM model to domain entity
        ...


# Repository factory for dependency injection
class RepositoryFactory:
    @staticmethod
    def create_watcher_repo(use_db: bool = True) -> WatcherRepository:
        if use_db:
            from core.infrastructure.database import SessionLocal
            return SQLWatcherRepository(SessionLocal())
        else:
            return FileWatcherRepository()
```

**Rationale:** Allows gradual migration - CLI can continue using file-based repos while web UI uses database repos.

---

#### 2C: Service Implementations (Days 5-8)

**Tasks:**
- [ ] Implement `WatcherService` (as per v1.0 but repository-agnostic)
- [ ] Implement `AlertService`
- [ ] Implement `StorageService` (wraps existing file operations)

**Key Change:** Services accept repository interface, don't care about implementation:

```python
class WatcherService:
    def __init__(
        self,
        watcher_repo: WatcherRepository,  # Could be File or SQL
        snapshot_repo: SnapshotRepository,
        alert_service: AlertService,
        storage: StorageService
    ):
        self.watcher_repo = watcher_repo
        # ... rest as in v1.0 ...
```

---

#### 2D: CLI Refactoring (Days 9-10)

**Critical:** This was missing from v1.0

**Tasks:**
- [ ] Update `cli_app.py` to use services:
  ```python
  # cli_app.py (refactored)

  import typer
  from core.watcher.services import WatcherService
  from core.infrastructure.repositories_impl import RepositoryFactory

  app = typer.Typer()

  # Support both file and DB modes
  USE_DATABASE = os.getenv('WATCHER_USE_DB', 'false').lower() == 'true'

  def get_watcher_service():
      watcher_repo = RepositoryFactory.create_watcher_repo(use_db=USE_DATABASE)
      snapshot_repo = RepositoryFactory.create_snapshot_repo(use_db=USE_DATABASE)
      alert_service = AlertService(...)
      storage = StorageService()

      return WatcherService(watcher_repo, snapshot_repo, alert_service, storage)

  @app.command()
  def run_all(force: bool = True):
      '''Run all enabled watchers'''
      service = get_watcher_service()
      alerts = service.execute_all_enabled()

      print(f"Scan complete: {len(alerts)} alerts created")

  # ... other commands refactored similarly ...
  ```

- [ ] Test CLI with both modes:
  ```bash
  # File-based mode (backwards compatible)
  python cli_app.py run-all

  # Database mode (new)
  WATCHER_USE_DB=true python cli_app.py run-all
  ```

- [ ] Update `run_daily_scan.sh` to use database mode:
  ```bash
  export WATCHER_USE_DB=true
  poetry run python cli_app.py run-all --force
  ```

**Acceptance Criteria:**
- CLI works in both file and database modes
- Existing cron job continues working
- Migration to DB mode is environment variable flip
- All original CLI commands preserved

---

**Phase 2 End State:**
- ✅ Services and repositories implemented
- ✅ CLI refactored to use services
- ✅ Database mode active for daily scans
- ✅ File mode still available as fallback
- ✅ **Dual compatibility maintained**

---

### 🎨 Phase 3: Enhanced Web UI (Week 5)

**Goal**: Replace file-based web routes with database-backed routes

#### 3A: Database-Backed Alert Routes (Days 1-3)

**Tasks:**
- [ ] Create `web/routes/alerts.py` (database version, similar to v1.0 Phase 4.1)
- [ ] Implement all alert routes using `AlertService`
- [ ] Add proper pagination, filtering, sorting
- [ ] Migrate users from file-based UI to new routes

**Migration Strategy:**
```python
# web/app.py

# Phase 0 routes (file-based) - keep for rollback
app.register_blueprint(file_alerts_bp, url_prefix='/alerts_legacy')

# Phase 3 routes (database-based) - make primary
app.register_blueprint(alerts_bp, url_prefix='/alerts')

# Redirect root to new alerts
@app.route('/')
def index():
    return redirect(url_for('alerts.list_alerts'))
```

**Acceptance Criteria:**
- New alert routes functionally equivalent to file-based routes
- Performance improved (database queries faster than file scans)
- Legacy routes still work for rollback
- Users migrated smoothly

---

#### 3B: Database-Backed Config Routes (Days 4-5)

**Tasks:**
- [ ] Create `web/routes/watchers.py` (database version)
- [ ] Implement watcher CRUD using `WatcherService`
- [ ] Add manual watcher execution trigger
- [ ] Retire file-based config routes

---

#### 3C: Dashboard (Days 6-7)

**Tasks:**
- [ ] Implement dashboard as per v1.0 Phase 4.3
- [ ] Add analytics queries
- [ ] Show scheduler status

---

**Phase 3 End State:**
- ✅ Full database-backed web UI
- ✅ Legacy file-based routes removed (or admin-only)
- ✅ Dashboard with analytics
- ✅ **Feature parity with v1.0 goals**

---

### 🚀 Phase 4: Scheduler & Workers (Week 5)

**Goal**: Replace cron with proper scheduler

**Why Deferred:** Feedback correctly noted APScheduler-in-Flask issues. Delay until core features stable.

#### 4A: Dedicated Worker Process (Days 1-3)

**Tasks:**
- [ ] Create `worker.py`:
  ```python
  '''
  Dedicated worker process for scheduled scans.
  Runs separately from web server.
  '''

  from apscheduler.schedulers.blocking import BlockingScheduler
  from core.watcher.services import WatcherService
  from core.infrastructure.repositories_impl import RepositoryFactory

  def run_scan():
      print(f"[{datetime.now()}] Starting scheduled scan")

      service = get_watcher_service(use_db=True)
      alerts = service.execute_all_enabled()

      print(f"[{datetime.now()}] Scan complete: {len(alerts)} alerts")

  if __name__ == '__main__':
      scheduler = BlockingScheduler()

      # Daily at 2 AM UTC
      scheduler.add_job(
          run_scan,
          'cron',
          hour=2,
          minute=0,
          timezone='UTC'
      )

      print("Worker started - press Ctrl+C to exit")
      scheduler.start()
  ```

- [ ] Update Docker setup to run worker separately:
  ```yaml
  # docker-compose.yml

  services:
    web:
      build: .
      command: gunicorn -w 4 -b 0.0.0.0:5000 web.app:app
      # ... no scheduler in web process ...

    worker:
      build: .
      command: python worker.py
      # Dedicated worker process
  ```

**Acceptance Criteria:**
- Worker process runs independently
- Web server has no scheduler
- Scans execute on schedule
- Worker restartable without affecting web

---

**Phase 4 End State:**
- ✅ Production-safe scheduler architecture
- ✅ Web and worker processes separated
- ✅ **Ready for scale-out deployment**

---

### 🧪 Phase 5: Testing & Polish (Week 6)

**Goal**: Achieve 80% coverage, production hardening

**Tasks:** As per v1.0 Phase 5, but prioritized:
- [ ] Integration tests first (most critical)
- [ ] Unit tests for services
- [ ] E2E smoke tests
- [ ] Type checking and linting

**Acceptance Criteria:**
- 80% coverage on services and repositories
- CI/CD pipeline running tests
- No critical bugs from analyst feedback

---

### 📦 Phase 6: Deployment & Operations (Week 7)

**Goal**: Production deployment with monitoring

**Tasks:** As per v1.0 Phase 6:
- [ ] Structured logging
- [ ] Docker deployment
- [ ] Health checks
- [ ] Documentation

**Added Tasks from Feedback:**
- [ ] Backup strategy for database
- [ ] Snapshot retention policy
- [ ] Monitoring alerts for failed scans
- [ ] User guide for analysts

---

## Revised Timeline

| Phase | Duration | Priority | Key Deliverable |
|-------|----------|----------|-----------------|
| **0. MVP UI** | Week 1 | **Critical** | Analysts reviewing alerts |
| **1. Database** | Week 2 | Critical | Data migrated, validated |
| **2. Services** | Weeks 3-4 | High | CLI refactored, dual-compat |
| **3. Enhanced UI** | Week 5 | High | DB-backed UI, dashboard |
| **4. Workers** | Week 5 | Medium | Production scheduler |
| **5. Testing** | Week 6 | High | 80% coverage |
| **6. Deploy** | Week 7 | High | Production ready |

**Total: 6-7 weeks** (vs 7-8 in v1.0, but with **Week 1 delivery**)

**Critical Path:**
```
Week 1: Phase 0 → DEPLOY to analysts
Week 2: Phase 1 → DATA MIGRATION
Weeks 3-4: Phase 2 → REFACTOR (analysts keep using system)
Week 5: Phase 3 → ENHANCED UI
Week 6: Phase 5 → TESTING
Week 7: Phase 6 → PRODUCTION
```

---

## Risk Mitigation (Updated)

### Risks from v1.0 Feedback

| Risk | v1.0 Status | v2.0 Mitigation |
|------|-------------|-----------------|
| **Value delivery delayed** | ❌ Not addressed | ✅ Phase 0 delivers Week 1 |
| **Snapshot migration missing** | ❌ Not planned | ✅ Phase 1B dedicated work |
| **CLI continuity unplanned** | ❌ Mentioned only | ✅ Phase 2D explicit refactor |
| **Scheduler placement risky** | ❌ Flask-embedded | ✅ Phase 4A separate worker |
| **Authentication omitted** | ❌ Deferred | ✅ Phase 0E in Week 1 |
| **Alert semantics unchanged** | ❌ Aspirational | ✅ Phase 0C explicit tuning |
| **Watcher config depends on DB** | ❌ Blocked | ✅ Phase 0D file-based first |
| **Timeline optimism** | ❌ No mitigation | ✅ Staged gates, scope flexibility |

### New Risks in v2.0

**Risk**: Maintaining dual file/DB compatibility adds complexity
**Mitigation**:
- Repository pattern abstracts storage
- Clear migration path with rollback
- Phase 2D explicitly tests both modes

**Risk**: Users may resist UI changes in Phase 3
**Mitigation**:
- Phase 3A keeps legacy routes as fallback
- Gradual migration with user feedback
- Training/documentation for analysts

**Risk**: Week 1 MVP may not meet quality bar
**Mitigation**:
- Phase 0E adds authentication (security)
- Phase 0C reduces false positives (usability)
- Phase 0 acceptance criteria explicit

---

## Success Metrics (Updated)

### Week 1 Success Criteria (Phase 0)
- [ ] 2+ analysts actively using UI
- [ ] 3+ consecutive days of automated scans
- [ ] <10% false positive rate (measured by analyst feedback)
- [ ] Zero security incidents (auth working)
- [ ] Analyst satisfaction score >7/10

### Week 2 Success Criteria (Phase 1)
- [ ] 100% of config.json watchers migrated to DB
- [ ] 100% of historical snapshots tracked in DB
- [ ] Migration validation script passes
- [ ] Rollback tested and documented
- [ ] Zero data loss

### Weeks 3-4 Success Criteria (Phase 2)
- [ ] CLI commands work in both file and DB modes
- [ ] Daily cron job using DB mode
- [ ] File mode still available as fallback
- [ ] All services covered by unit tests
- [ ] Type checking passes

### Week 5 Success Criteria (Phase 3)
- [ ] DB-backed UI feature-complete
- [ ] Performance improved vs file-based UI
- [ ] Analysts migrated to new routes
- [ ] Dashboard shows actionable metrics
- [ ] Legacy routes retired or admin-only

### Week 6 Success Criteria (Phase 5)
- [ ] 80%+ test coverage
- [ ] All critical paths tested
- [ ] CI/CD pipeline green
- [ ] No P1/P2 bugs outstanding

### Week 7 Success Criteria (Phase 6)
- [ ] Docker deployment functional
- [ ] Monitoring and alerts configured
- [ ] Backup/restore tested
- [ ] Documentation complete
- [ ] Production launch approved

---

## Open Decisions (Prioritized)

### Must Decide Before Phase 0 Ends (Week 1)
1. **User management**: File-based users.json sufficient or need DB table?
   - **Recommendation**: File-based for Phase 0, migrate to DB in Phase 1

2. **False positive threshold**: What % is acceptable for go-live?
   - **Recommendation**: <10% based on analyst review of first 20 alerts

### Must Decide Before Phase 1 Ends (Week 2)
3. **Database choice**: PostgreSQL or SQLite?
   - **Recommendation**: PostgreSQL for production (as in v1.0)
   - SQLite acceptable for dev/testing

4. **Snapshot retention**: Keep how many historical snapshots?
   - **Recommendation**: Last 100 per source (as in v1.0)

### Must Decide Before Phase 3 Ends (Week 5)
5. **Notification system**: Email digests or web-only?
   - **Recommendation**: Web-only for Phase 3, email in future iteration

6. **Alert assignment**: Shared queue or assign to analysts?
   - **Recommendation**: Shared queue initially, assignment if team grows

### Can Defer to Post-Launch
7. **API**: REST API for external integrations?
8. **Advanced diffing**: Semantic vs syntactic comparison?
9. **Custom schedules**: Per-watcher scan frequency?

---

## Phase 0 Detailed Checklist

Use this to track Week 1 progress:

### Day 1
- [ ] Set up development environment
- [ ] Create `web/routes/file_alerts.py` with list and view routes
- [ ] Create `templates/file_alerts/list.html`
- [ ] Test: Can view alerts from existing data/

### Day 2
- [ ] Add mark_reviewed functionality
- [ ] Create `templates/file_alerts/detail.html`
- [ ] Add timestamp formatting filter
- [ ] Test: Can mark alerts as reviewed

### Day 3
- [ ] Create `run_daily_scan.sh` wrapper script
- [ ] Configure cron job
- [ ] Create logs/ directory
- [ ] Test: Script runs successfully, logs output

### Day 4
- [ ] Add health endpoint to Flask
- [ ] Tune comparators (remove timestamps, session IDs)
- [ ] Test: Re-compare existing snapshots, count false positives
- [ ] Target: <10% false positive rate

### Day 5 Morning
- [ ] Create `web/routes/file_config.py`
- [ ] Create watcher list and edit templates
- [ ] Test: Can edit watcher via UI, changes persist to config.json

### Day 5 Afternoon
- [ ] Add Flask-Login and Flask-Bcrypt
- [ ] Create login route and template
- [ ] Create `create_user.py` script
- [ ] Protect all routes with @login_required
- [ ] Test: Login required, credentials work

### End of Day 5
- [ ] Create 2 test user accounts
- [ ] Have analysts test end-to-end flow
- [ ] Gather feedback
- [ ] Fix critical issues
- [ ] **DEPLOY to staging/production**

### Week 1 Retrospective
- [ ] What worked well?
- [ ] What was harder than expected?
- [ ] Should Phase 1 timeline adjust?
- [ ] Are analysts satisfied with MVP?

---

## Appendix: Migration from v1.0 to v2.0

### What's Preserved
- ✅ All architecture decisions (DDD, services, repositories)
- ✅ Technology stack (Flask, SQLAlchemy, PostgreSQL)
- ✅ Testing strategy (pytest, 80% coverage)
- ✅ Deployment approach (Docker, docker-compose)

### What's Changed
- ⚠️ **Phasing order**: UI first, database second (reversed from v1.0)
- ⚠️ **Scheduler approach**: Worker process instead of Flask-embedded
- ⚠️ **Storage strategy**: Keep HTML in files, only metadata in DB
- ⚠️ **Migration strategy**: Explicit data migration phase with rollback

### What's Added
- ➕ Phase 0: Minimal viable UI (new)
- ➕ Phase 1B: Data migration with validation (missing in v1.0)
- ➕ Phase 2D: CLI refactoring (implicit in v1.0, explicit in v2.0)
- ➕ Dual file/DB compatibility during migration
- ➕ Authentication in Week 1 (deferred in v1.0)
- ➕ Comparison tuning before launch (aspirational in v1.0)

### What's Deferred
- 🔜 Dashboard analytics: Week 5 instead of Week 4
- 🔜 Advanced features: Post-launch backlog
- 🔜 Email notifications: Future iteration
- 🔜 REST API: Future iteration

---

## Document Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-10-05 | AI (Claude) | Initial roadmap via /ultrathink |
| 2.0 | 2025-10-05 | AI (Claude) | Complete revision based on feedback:<br>- Reordered phases (UI first)<br>- Added Phase 0 (MVP in Week 1)<br>- Added data migration phase<br>- Separated worker process<br>- Added dual compatibility<br>- Addressed all 8 feedback items |

---

## Sign-off

**Prepared by**: AI Agent (Ultrathink Analysis - Revised)
**Review Status**: Ready for approval
**Approved by**: _____________________
**Date**: _____________________

---

**Next Action**: Review this v2.0 plan, approve Phase 0, begin Week 1 implementation.
