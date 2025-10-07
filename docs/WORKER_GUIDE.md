# RegSight Watcher - Worker Process Guide

This guide covers the background worker process that automates watcher execution on a schedule.

## Overview

The RegSight Watcher worker is a **separate process** from the web application that:

1. Runs on a configurable schedule (default: daily at 2 AM UTC)
2. Executes all enabled watchers
3. Creates alerts when changes are detected
4. Tracks health metrics for monitoring
5. Handles errors gracefully with retry logic

## Architecture

```
┌─────────────────────────────────────────────┐
│         APScheduler (Blocking)              │
│                                             │
│  ┌─────────────────────────────────────┐   │
│  │   Cron Trigger (Daily 2 AM UTC)     │   │
│  └──────────────┬──────────────────────┘   │
│                 │                           │
│                 ▼                           │
│  ┌─────────────────────────────────────┐   │
│  │   execute_all_watchers()            │   │
│  │                                     │   │
│  │   • Get all enabled watchers       │   │
│  │   • For each watcher:              │   │
│  │     - Fetch current content        │   │
│  │     - Save snapshot                │   │
│  │     - Compare with previous        │   │
│  │     - Create alert if changed      │   │
│  │                                     │   │
│  │   • Record health metrics          │   │
│  └─────────────────────────────────────┘   │
│                                             │
│  ┌─────────────────────────────────────┐   │
│  │   WorkerHealth                      │   │
│  │   • last_run                        │   │
│  │   • successful_runs                 │   │
│  │   • failed_runs                     │   │
│  │   • is_healthy()                    │   │
│  └─────────────────────────────────────┘   │
└─────────────────────────────────────────────┘
```

## Configuration

### Environment Variables

Configure the worker via `.env`:

```bash
# Enable/disable scheduler
SCHEDULER_ENABLED=true

# Hour to run (0-23, UTC)
SCHEDULER_HOUR=2

# Timezone
SCHEDULER_TIMEZONE=UTC

# Database connection
DATABASE_URL=mysql+pymysql://user:pass@host/db

# Storage path
STORAGE_PATH=./storage/snapshots

# HTTP settings
REQUEST_TIMEOUT=30
USER_AGENT=RegSight-Watcher/3.0

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
```

### Configuration Options

**SCHEDULER_ENABLED**:
- `true`: Worker runs scheduled tasks
- `false`: Worker does nothing (useful for disabling in specific environments)

**SCHEDULER_HOUR**:
- Hour of day to run (0-23)
- Default: `2` (2 AM)
- Examples:
  - `0` = Midnight
  - `9` = 9 AM
  - `14` = 2 PM
  - `23` = 11 PM

**SCHEDULER_TIMEZONE**:
- Timezone for schedule
- Default: `UTC`
- Examples:
  - `America/New_York` (EST/EDT)
  - `Europe/London` (GMT/BST)
  - `Asia/Tokyo` (JST)
  - See: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones

**LOG_FORMAT**:
- `json`: Structured JSON logs (recommended for production)
- `text`: Human-readable text logs (better for development)

## Running the Worker

### Development (Local)

```bash
# Set environment variables
export DATABASE_URL="mysql+pymysql://user:pass@localhost/regsight_watcher"
export SECRET_KEY="your-secret-key"
export STORAGE_PATH="./storage/snapshots"
export SCHEDULER_ENABLED=true
export SCHEDULER_HOUR=2
export LOG_LEVEL=INFO

# Run worker
poetry run python -m regsight.worker
```

Output:
```
2025-10-07 13:00:00 - regsight.worker - INFO - Starting RegSight Watcher worker process
2025-10-07 13:00:00 - regsight.worker - INFO - Schedule: Daily at 02:00 UTC
2025-10-07 13:00:00 - regsight.worker - INFO - Storage path: ./storage/snapshots
2025-10-07 13:00:00 - regsight.worker - INFO - Database: localhost/regsight_watcher
2025-10-07 13:00:00 - regsight.worker - INFO - Database connection successful
2025-10-07 13:00:00 - regsight.worker - INFO - Worker process started successfully
2025-10-07 13:00:00 - regsight.worker - INFO - Press Ctrl+C to stop
```

### Production (Docker)

See [docker/README.md](../docker/README.md) for Docker deployment.

Quick start:
```bash
cd docker
docker-compose up -d worker
docker-compose logs -f worker
```

### Production (Systemd)

Create `/etc/systemd/system/regsight-worker.service`:

```ini
[Unit]
Description=RegSight Watcher Background Worker
After=network.target mysql.service

[Service]
Type=simple
User=regsight
Group=regsight
WorkingDirectory=/opt/regsight-watcher
Environment="PATH=/opt/regsight-watcher/.venv/bin"
EnvironmentFile=/opt/regsight-watcher/.env
ExecStart=/opt/regsight-watcher/.venv/bin/python -m regsight.worker
Restart=always
RestartSec=10

# Logging
StandardOutput=journal
StandardError=journal
SyslogIdentifier=regsight-worker

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable regsight-worker
sudo systemctl start regsight-worker

# View logs
sudo journalctl -u regsight-worker -f
```

## Health Monitoring

### Health Metrics

The worker tracks:

- **started_at**: When worker process started
- **last_run**: Timestamp of last execution
- **last_success**: Timestamp of last successful execution
- **last_error**: Last error message (if any)
- **total_runs**: Total number of executions
- **successful_runs**: Number of successful executions
- **failed_runs**: Number of failed executions
- **is_healthy**: Boolean health status
- **uptime_seconds**: Worker process uptime

### Health Check Endpoint

Query worker health via web API:

```bash
curl http://localhost:8000/health/worker
```

Response:
```json
{
  "status": "healthy",
  "started_at": "2025-10-07T13:00:00Z",
  "last_run": "2025-10-07T14:00:00Z",
  "last_success": "2025-10-07T14:00:00Z",
  "last_error": null,
  "total_runs": 5,
  "successful_runs": 5,
  "failed_runs": 0,
  "is_healthy": true,
  "uptime_seconds": 3600
}
```

### Health Status Logic

Worker is considered **unhealthy** if:

1. Last run was more than 25 hours ago (missed schedule)
2. Success rate is below 50% (frequent failures)

### Monitoring Alerts

Set up alerts for:

**Critical**:
- Worker process stopped (uptime_seconds not increasing)
- Worker unhealthy for >1 hour
- Success rate < 30%

**Warning**:
- Last run > 24 hours ago
- Success rate < 70%
- Failed runs > 3 in last 10 runs

**Example (Prometheus AlertManager)**:
```yaml
groups:
  - name: regsight_worker
    rules:
      - alert: WorkerProcessDown
        expr: up{job="regsight-worker"} == 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "RegSight worker process is down"

      - alert: WorkerUnhealthy
        expr: regsight_worker_is_healthy == 0
        for: 1h
        labels:
          severity: critical
        annotations:
          summary: "RegSight worker is unhealthy"

      - alert: WorkerMissedSchedule
        expr: time() - regsight_worker_last_run_timestamp > 90000  # 25 hours
        for: 1h
        labels:
          severity: warning
        annotations:
          summary: "RegSight worker missed scheduled run"
```

## Execution Workflow

When the scheduled job runs:

1. **Initialize** repositories and services
2. **Get watchers**: `watcher_repo.get_all_enabled()`
3. **For each watcher**:
   - Fetch HTML from source URL
   - Calculate content hash
   - Save snapshot to filesystem + database
   - Get previous snapshot
   - Compare hashes
   - If different, run deep comparison (strategy-based)
   - If semantically different, create alert
4. **Log results**: Number of alerts created, execution time
5. **Record health**: Update success/failure metrics

### Error Handling

**Per-watcher errors** are logged but don't stop execution:
```python
for watcher in watchers:
    try:
        alert = execute_watcher(watcher.uuid)
        if alert:
            alerts.append(alert)
    except Exception as e:
        logger.error(f"Watcher execution failed", watcher_uuid=watcher.uuid, error=str(e))
        # Continue to next watcher
```

**Global errors** (database connection, initialization) cause the job to fail:
- Logged with full stack trace
- Health metrics record failure
- APScheduler may retry (if configured)

## Schedule Configuration

### Change Schedule Time

Edit `.env`:
```bash
SCHEDULER_HOUR=14  # Run at 2 PM UTC
```

Restart worker:
```bash
# Docker
docker-compose restart worker

# Systemd
sudo systemctl restart regsight-worker

# Development
# Stop (Ctrl+C) and restart
```

### Change Timezone

Edit `.env`:
```bash
SCHEDULER_TIMEZONE=America/New_York
SCHEDULER_HOUR=2  # Now 2 AM EST/EDT
```

Restart worker.

### Multiple Daily Runs

Currently not supported. To run multiple times per day:

**Option 1**: Run worker process multiple times with different schedules (via Docker or systemd)

**Option 2**: Modify `src/regsight/worker.py` to add multiple jobs:
```python
# Run at 2 AM
scheduler.add_job(
    execute_all_watchers,
    CronTrigger(hour=2, minute=0),
    id='execute_watchers_2am',
)

# Run at 2 PM
scheduler.add_job(
    execute_all_watchers,
    CronTrigger(hour=14, minute=0),
    id='execute_watchers_2pm',
)
```

### Custom Schedules (Advanced)

Edit `src/regsight/worker.py` to use different triggers:

**Every 6 hours**:
```python
from apscheduler.triggers.interval import IntervalTrigger

scheduler.add_job(
    execute_all_watchers,
    IntervalTrigger(hours=6),
    id='execute_watchers',
)
```

**Monday-Friday only**:
```python
scheduler.add_job(
    execute_all_watchers,
    CronTrigger(hour=2, minute=0, day_of_week='mon-fri'),
    id='execute_watchers',
)
```

**First day of month**:
```python
scheduler.add_job(
    execute_all_watchers,
    CronTrigger(hour=2, minute=0, day=1),
    id='execute_watchers',
)
```

See [APScheduler documentation](https://apscheduler.readthedocs.io/en/stable/modules/triggers/cron.html) for more options.

## Troubleshooting

### Worker Not Running

**Symptom**: No logs, no activity

**Check**:
```bash
# Docker
docker-compose ps worker
docker-compose logs worker

# Systemd
sudo systemctl status regsight-worker
sudo journalctl -u regsight-worker --since "1 hour ago"
```

**Common causes**:
1. `SCHEDULER_ENABLED=false` in environment
2. Database connection failed (check DATABASE_URL)
3. Process crashed (check logs for stack trace)
4. Port conflict (unlikely, worker doesn't listen on ports)

**Fix**:
1. Verify environment variables
2. Check database connectivity
3. Review error logs
4. Restart worker process

### Watchers Not Executing

**Symptom**: Worker running but no alerts created

**Check**:
```bash
# Are watchers enabled?
curl http://localhost:8000/watchers?enabled_only=true

# Check worker logs for execution attempts
docker-compose logs worker | grep "Starting scheduled"

# Check last run time
curl http://localhost:8000/health/worker | jq .last_run
```

**Common causes**:
1. No enabled watchers in database
2. Wrong timezone (schedule hasn't arrived yet)
3. Worker waiting for scheduled time
4. All watchers executed successfully with no changes

**Fix**:
1. Create/enable watchers via UI
2. Verify timezone settings
3. Wait for scheduled time or trigger manual execution
4. Check individual watcher logs

### Execution Failures

**Symptom**: Worker running but failing to execute watchers

**Check logs**:
```bash
docker-compose logs worker | grep ERROR
```

**Common causes**:

**Network errors**:
```
ERROR - Watcher execution failed: watcher_uuid=abc123, error=Connection timeout
```
Fix: Check REQUEST_TIMEOUT, verify source URLs are accessible

**Database errors**:
```
ERROR - Watcher execution failed: error=Lost connection to MySQL server
```
Fix: Check DATABASE_URL, verify database is running

**Storage errors**:
```
ERROR - Watcher execution failed: error=[Errno 28] No space left on device
```
Fix: Free up disk space, implement snapshot retention policy

**Comparison errors**:
```
ERROR - Watcher execution failed: error=Unable to parse HTML
```
Fix: Review source URL, check if website changed format

### High Memory Usage

**Symptom**: Worker consuming excessive memory

**Check**:
```bash
# Docker
docker stats regsight-worker

# Systemd
ps aux | grep regsight-worker
```

**Common causes**:
1. Large HTML snapshots (multi-megabyte pages)
2. Many watchers executing concurrently
3. Memory leak (rare)

**Fix**:
1. Add resource limits (Docker: `deploy.resources.limits.memory`)
2. Process watchers in batches (modify `execute_all_enabled()`)
3. Monitor for memory leaks, report issues

### Schedule Drift

**Symptom**: Worker executing at wrong times

**Check**:
```bash
# Check system timezone
date

# Check worker timezone config
docker-compose exec worker env | grep SCHEDULER_TIMEZONE

# Check actual execution times
docker-compose logs worker | grep "Starting scheduled"
```

**Common causes**:
1. Wrong timezone in SCHEDULER_TIMEZONE
2. Daylight saving time changes
3. System clock drift

**Fix**:
1. Verify timezone settings match expectations
2. Use UTC to avoid DST issues
3. Sync system clock (NTP)

## Performance Optimization

### Parallel Execution

Currently watchers execute **sequentially**. To parallelize:

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def execute_all_enabled(self) -> List[Alert]:
    watchers = self.watcher_repo.get_all_enabled()
    alerts = []

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {
            executor.submit(self.execute_watcher, w.uuid): w
            for w in watchers
        }

        for future in as_completed(futures):
            try:
                alert = future.result()
                if alert:
                    alerts.append(alert)
            except Exception as e:
                watcher = futures[future]
                logger.error(f"Watcher execution failed", watcher_uuid=watcher.uuid)

    return alerts
```

**Caution**: Requires thread-safe database sessions (use scoped_session).

### Snapshot Retention

Limit storage growth by deleting old snapshots:

```bash
# Add to scheduled tasks
scheduler.add_job(
    cleanup_old_snapshots,
    CronTrigger(hour=3, minute=0),  # 1 hour after main run
    id='cleanup_snapshots',
)

def cleanup_old_snapshots():
    """Delete snapshots older than 90 days, keeping at least 10 per watcher."""
    for watcher in watcher_repo.get_all():
        snapshot_store.delete_old_snapshots(
            watcher.uuid,
            keep_count=10,
            older_than_days=90
        )
```

### Database Connection Pooling

Configure SQLAlchemy pool in `src/regsight/infrastructure/database/session.py`:

```python
engine = create_engine(
    settings.database_url,
    pool_size=5,          # Max persistent connections
    max_overflow=10,      # Max temporary connections
    pool_pre_ping=True,   # Verify connections before use
    pool_recycle=3600,    # Recycle connections after 1 hour
)
```

## Security Considerations

### Credentials

**Never** hardcode credentials:
- ❌ `DATABASE_URL=mysql://user:pass@host/db` in code
- ✅ `DATABASE_URL=${DATABASE_URL}` in environment

**Use secrets management**:
- Docker Secrets
- Kubernetes Secrets
- AWS Secrets Manager
- HashiCorp Vault

### Network Access

Worker needs:
- ✅ Outbound HTTPS to monitored sources
- ✅ Database connection (MySQL 3306)
- ✅ Shared volume access (snapshot storage)
- ❌ No inbound ports (worker doesn't listen)

**Firewall rules**:
```bash
# Allow outbound HTTPS
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# Allow database connection
iptables -A OUTPUT -p tcp --dport 3306 -d <db-host> -j ACCEPT

# Block everything else
iptables -P OUTPUT DROP
```

### User Agent

Set descriptive USER_AGENT:
```bash
USER_AGENT=RegSight-Watcher/3.0 (contact@example.com)
```

Benefits:
- Website operators can identify your bot
- Helps with rate limiting and politeness
- Required by some sites' terms of service

## Maintenance

### Updating Worker

**Docker**:
```bash
docker-compose pull
docker-compose up -d worker
```

**Systemd**:
```bash
cd /opt/regsight-watcher
git pull
poetry install
sudo systemctl restart regsight-worker
```

### Viewing Logs

**Docker**:
```bash
# Real-time
docker-compose logs -f worker

# Last 100 lines
docker-compose logs --tail=100 worker

# Search logs
docker-compose logs worker | grep ERROR
```

**Systemd**:
```bash
# Real-time
sudo journalctl -u regsight-worker -f

# Last hour
sudo journalctl -u regsight-worker --since "1 hour ago"

# JSON output
sudo journalctl -u regsight-worker -o json
```

### Backup Strategy

**What to backup**:
1. Database (includes watcher configs, alerts, snapshots metadata)
2. Snapshot files (HTML content)

**Database backup**:
```bash
# Daily backup
mysqldump -u regsight -p regsight_watcher | gzip > backup-$(date +%Y%m%d).sql.gz

# Restore
gunzip < backup-20251007.sql.gz | mysql -u regsight -p regsight_watcher
```

**Snapshot backup**:
```bash
# Sync to S3
aws s3 sync ./storage/snapshots s3://regsight-backups/snapshots/

# Restore
aws s3 sync s3://regsight-backups/snapshots/ ./storage/snapshots
```

**Retention**: Keep 90 days of daily backups, 12 months of monthly backups.

## Support

For issues:
1. Check worker logs for error messages
2. Verify health endpoint: `curl http://localhost:8000/health/worker`
3. Review [Troubleshooting](#troubleshooting) section
4. Check [GitHub Issues](https://github.com/yourusername/regsight-watcher/issues)
