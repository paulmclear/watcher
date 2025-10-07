# Docker Deployment Guide

This directory contains Docker configuration for deploying RegSight Watcher with separate web and worker containers.

## Architecture

The Docker setup includes three services:

1. **db**: MySQL 8.0 database
2. **web**: FastAPI web application (4 workers)
3. **worker**: Background scheduler process (APScheduler)

All services share a common storage volume for snapshots and diffs.

## Quick Start

### 1. Setup Environment

```bash
cd docker
cp .env.example .env
# Edit .env with your configuration
```

**Important**: Change all `change_me_*` values in `.env` before deploying to production!

### 2. Build and Start Services

```bash
# Build images
docker-compose build

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

### 3. Run Database Migrations

```bash
# Run migrations in web container
docker-compose exec web alembic upgrade head
```

### 4. Create Initial User

```bash
# Create admin user
docker-compose exec web python -m regsight.cli create-user \
  --username admin \
  --email admin@example.com \
  --password your_secure_password
```

### 5. Access Application

- Web UI: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health
- Worker Health: http://localhost:8000/health/worker

## Service Management

### Start/Stop Services

```bash
# Start all services
docker-compose up -d

# Stop all services
docker-compose down

# Stop and remove volumes (WARNING: deletes data)
docker-compose down -v
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f web
docker-compose logs -f worker
docker-compose logs -f db

# Last 100 lines
docker-compose logs --tail=100 worker
```

### Restart Services

```bash
# Restart all
docker-compose restart

# Restart specific service
docker-compose restart worker
docker-compose restart web
```

## Health Monitoring

### Check Service Status

```bash
# Container status
docker-compose ps

# Web application health
curl http://localhost:8000/health

# Worker health
curl http://localhost:8000/health/worker
```

### Database Access

```bash
# MySQL shell
docker-compose exec db mysql -u regsight -p regsight_watcher

# Or use root
docker-compose exec db mysql -u root -p
```

## Configuration

### Environment Variables

All configuration is via environment variables in `.env`:

**Database**:
- `MYSQL_ROOT_PASSWORD`: MySQL root password
- `MYSQL_DATABASE`: Database name (default: regsight_watcher)
- `MYSQL_USER`: Application database user
- `MYSQL_PASSWORD`: Application database password

**Application**:
- `SECRET_KEY`: JWT signing key (32+ characters)
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)
- `LOG_FORMAT`: Log format (json or text)

**Worker**:
- `SCHEDULER_ENABLED`: Enable scheduler (true/false)
- `SCHEDULER_HOUR`: Hour to run daily scan (0-23, default: 2)
- `SCHEDULER_TIMEZONE`: Timezone for scheduler (default: UTC)

**HTTP**:
- `REQUEST_TIMEOUT`: HTTP request timeout in seconds (default: 30)
- `USER_AGENT`: User agent for web scraping

### Changing Schedule

Edit `SCHEDULER_HOUR` in `.env` and restart worker:

```bash
# Edit .env
nano .env

# Restart worker
docker-compose restart worker
```

### Scaling Web Workers

Edit `docker-compose.yml` and change `--workers` parameter:

```yaml
command: uvicorn src.regsight.web.app:app --host 0.0.0.0 --port 8000 --workers 8
```

Then restart:

```bash
docker-compose up -d web
```

## Data Persistence

### Volumes

Two named volumes persist data:

1. **mysql_data**: Database files
2. **snapshot_data**: HTML snapshots and diffs

### Backup Database

```bash
# Backup
docker-compose exec db mysqldump -u regsight -p regsight_watcher > backup.sql

# Restore
docker-compose exec -T db mysql -u regsight -p regsight_watcher < backup.sql
```

### Backup Snapshots

```bash
# Backup snapshots to host
docker cp regsight-web:/app/storage ./storage_backup

# Restore snapshots
docker cp ./storage_backup/. regsight-web:/app/storage
```

## Troubleshooting

### Web Service Won't Start

```bash
# Check logs
docker-compose logs web

# Common issues:
# 1. Database not ready - wait for db health check
# 2. Missing migrations - run alembic upgrade head
# 3. Invalid SECRET_KEY - check .env file
```

### Worker Not Running

```bash
# Check logs
docker-compose logs worker

# Verify scheduler is enabled
docker-compose exec worker env | grep SCHEDULER

# Check worker health
curl http://localhost:8000/health/worker
```

### Database Connection Errors

```bash
# Check database is running
docker-compose ps db

# Check database health
docker-compose exec db mysqladmin ping -h localhost

# Test connection from web container
docker-compose exec web env | grep DATABASE_URL
```

### Permission Errors on Volumes

```bash
# Fix ownership (Linux only)
docker-compose exec web chown -R nobody:nogroup /app/storage
```

## Production Deployment

### Security Checklist

- [ ] Change all default passwords in `.env`
- [ ] Generate strong SECRET_KEY (32+ random characters)
- [ ] Use strong MySQL passwords
- [ ] Enable HTTPS via reverse proxy (nginx/traefik)
- [ ] Restrict MySQL port (remove `ports:` section in docker-compose.yml)
- [ ] Set up firewall rules
- [ ] Enable Docker logging driver
- [ ] Set up monitoring (Prometheus/Grafana)

### Reverse Proxy Setup (nginx)

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Resource Limits

Add resource limits to `docker-compose.yml`:

```yaml
services:
  web:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G

  worker:
    deploy:
      resources:
        limits:
          cpus: '1'
          memory: 1G
```

## Development

### Local Development with Docker

```bash
# Use docker-compose with live reload
docker-compose -f docker-compose.dev.yml up
```

### Run Tests in Container

```bash
docker-compose exec web pytest
```

### Access Python Shell

```bash
docker-compose exec web python
```

## Monitoring

### Logs

```bash
# Ship logs to external system (e.g., ELK stack)
# Configure logging driver in docker-compose.yml
```

### Metrics

```bash
# Worker metrics available at /health/worker endpoint
curl http://localhost:8000/health/worker | jq
```

### Alerts

Set up monitoring alerts for:
- Worker last_run > 25 hours ago
- Worker success rate < 50%
- Database connection failures
- Disk space (snapshot storage)

## Support

For issues:
1. Check logs: `docker-compose logs -f`
2. Check health endpoints
3. Verify environment variables
4. Review application logs in LOG_FORMAT=json mode
