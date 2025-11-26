# RegSight Watcher - Deployment Guide

This guide covers deploying RegSight Watcher to DigitalOcean App Platform using Docker and GitHub.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [DigitalOcean App Platform Deployment](#digitalocean-app-platform-deployment)
- [Local Docker Testing](#local-docker-testing)
- [Environment Variables](#environment-variables)
- [Database Setup](#database-setup)
- [Post-Deployment Configuration](#post-deployment-configuration)
- [Monitoring and Maintenance](#monitoring-and-maintenance)
- [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Accounts
- GitHub account with repository access
- DigitalOcean account
- (Optional) DigitalOcean CLI (`doctl`) installed

### Local Development Requirements
- Docker Desktop installed
- Docker Compose installed
- Git configured with GitHub access

## Quick Start

### 1. Prepare Your Repository

Ensure your repository contains these deployment files:
- `Dockerfile` - Multi-stage production build
- `.dockerignore` - Excludes unnecessary files from Docker build
- `docker-compose.yml` - Local testing environment
- `.do/app.yaml` - DigitalOcean App Platform specification

### 2. Update App Platform Spec

Edit `.do/app.yaml` and update the GitHub repository reference:

```yaml
services:
  - name: web
    github:
      repo: YOUR_GITHUB_USERNAME/YOUR_REPO_NAME  # Update this line
      branch: main
```

### 3. Push to GitHub

```bash
git add .
git commit -m "Add deployment configuration for DigitalOcean"
git push origin main
```

## DigitalOcean App Platform Deployment

### Method 1: Web Console (Recommended for First Deployment)

1. **Log in to DigitalOcean**
   - Navigate to [https://cloud.digitalocean.com/apps](https://cloud.digitalocean.com/apps)

2. **Create New App**
   - Click "Create App"
   - Choose "GitHub" as the source
   - Authorize DigitalOcean to access your GitHub account

3. **Select Repository**
   - Choose your repository: `YOUR_GITHUB_USERNAME/YOUR_REPO_NAME`
   - Select branch: `main`
   - Check "Autodeploy" to enable automatic deployments on push

4. **Configure App**
   - DigitalOcean will automatically detect `.do/app.yaml`
   - Review the configuration
   - The spec defines:
     - PostgreSQL database (db-s-1vcpu-1gb)
     - Web service (basic-xs instance)
     - Environment variables
     - Health checks

5. **Set Secret Environment Variable**
   - Before final deployment, add the `SECRET_KEY`:
     ```bash
     # Generate a secure secret key
     openssl rand -hex 32
     ```
   - In the DigitalOcean console, go to "Environment Variables"
   - Add `SECRET_KEY` as a secret (encrypted) variable
   - Paste your generated key

6. **Review Resources**
   - Database: PostgreSQL 16 (1 vCPU, 1 GB RAM, 10 GB storage)
   - Web Service: Basic XS (512 MB RAM, 1 vCPU)
   - Estimated cost: ~$17-20/month

7. **Deploy**
   - Click "Create Resources"
   - DigitalOcean will:
     - Provision the PostgreSQL database
     - Build your Docker image from GitHub
     - Run database migrations (Alembic works with both MySQL and PostgreSQL)
     - Deploy the application
     - Set up health monitoring

8. **Monitor Deployment**
   - Watch the build logs in the console
   - First deployment takes 5-10 minutes
   - Health check must pass before app is live

### Method 2: CLI Deployment (Advanced)

```bash
# Install doctl if not already installed
# macOS: brew install doctl
# Linux: snap install doctl

# Authenticate
doctl auth init

# Update .do/app.yaml with your GitHub repo details

# Create the app
doctl apps create --spec .do/app.yaml

# Get app ID
doctl apps list

# Set the SECRET_KEY (replace APP_ID)
doctl apps update APP_ID --env SECRET_KEY=your-generated-secret-key

# Monitor deployment
doctl apps logs APP_ID --follow
```

## Local Docker Testing

Before deploying to production, test your Docker setup locally:

### 1. Build and Run with Docker Compose

```bash
# Build and start all services
docker-compose up --build

# Or run in detached mode
docker-compose up -d --build

# Check logs
docker-compose logs -f web

# Stop services
docker-compose down

# Stop and remove volumes (clean slate)
docker-compose down -v
```

### 2. Access the Application

- Web UI: http://localhost:8000
- Health check: http://localhost:8000/health
- API docs: http://localhost:8000/docs

### 3. Create Admin User

After the application starts, create your first admin user:

```bash
# Create admin user
docker compose exec web regsight-user create admin admin@example.com --password YourSecurePassword

# Verify user was created
docker compose exec web regsight-user list

# Get user details
docker compose exec web regsight-user info admin
```

### 4. Test Database Connection

```bash
# Connect to MySQL container (local development uses MySQL)
docker-compose exec db mysql -u regsight -pregsight_dev_password regsight_watcher

# Run queries
SHOW TABLES;
SELECT * FROM sources LIMIT 5;
SELECT * FROM users;
exit
```

**Note**: Local development uses MySQL via Docker Compose, while DigitalOcean production uses PostgreSQL. Both are supported by SQLAlchemy and Alembic migrations.

### 5. Test Migrations

```bash
# Access web container
docker-compose exec web bash

# Check current migration
alembic current

# Run migrations (already done on startup)
alembic upgrade head

# Rollback last migration
alembic downgrade -1
```

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | MySQL connection string | `mysql+pymysql://user:pass@host:3306/db` |
| `SECRET_KEY` | JWT signing key (32+ hex chars) | `abc123...` (use `openssl rand -hex 32`) |

### Optional Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `STORAGE_PATH` | `/app/storage/snapshots` | Snapshot storage directory |
| `SCHEDULER_ENABLED` | `true` | Enable daily watcher scheduler |
| `SCHEDULER_HOUR` | `2` | Hour (UTC) to run daily watchers |
| `SCHEDULER_TIMEZONE` | `UTC` | Timezone for scheduler |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `LOG_FORMAT` | `json` | Log format (json or text) |
| `REQUEST_TIMEOUT` | `30` | HTTP request timeout (seconds) |
| `USER_AGENT` | `RegSight-Watcher/3.0` | User-Agent for web scraping |

### Setting Variables in DigitalOcean

**Via Web Console:**
1. Go to your app in the DigitalOcean dashboard
2. Navigate to "Settings" → "App-Level Environment Variables"
3. Click "Edit" or "Add Variable"
4. For sensitive values like `SECRET_KEY`, choose "Encrypt" option

**Via CLI:**
```bash
# List current variables
doctl apps list-env-vars APP_ID

# Update variable
doctl apps update APP_ID --env KEY=VALUE

# Update encrypted variable
doctl apps update APP_ID --env KEY=VALUE --encrypt
```

## Database Setup

### Automatic Setup (DigitalOcean)

DigitalOcean automatically:
- Provisions a PostgreSQL 16 database
- Injects `DATABASE_URL` environment variable (automatically converted from `postgres://` to `postgresql+psycopg2://`)
- Connects the web service to the database
- Manages backups and monitoring

The Dockerfile's CMD runs migrations on startup:
```bash
alembic upgrade head && uvicorn src.regsight.web.app:app --host 0.0.0.0 --port 8000
```

### Manual Database Operations

**Access Database via CLI:**
```bash
# Get database connection details
doctl apps list-databases APP_ID

# Connect using provided credentials (PostgreSQL)
psql -h hostname -U username -d database_name
```

**Run Migrations Manually:**
```bash
# Access app console
doctl apps logs APP_ID --type run

# Or use DigitalOcean console's "Console" tab to access container
# Then run:
alembic upgrade head
```

### Database Backups

DigitalOcean automatically backs up managed databases:
- Daily backups retained for 7 days (Basic plan)
- Point-in-time recovery available (Pro plan)

**Manual Backup:**
```bash
# From your local machine
mysqldump -h DATABASE_HOST -u USERNAME -p DATABASE_NAME > backup.sql

# Restore
mysql -h DATABASE_HOST -u USERNAME -p DATABASE_NAME < backup.sql
```

## Post-Deployment Configuration

### 1. Create Admin User

After first deployment, create an admin user using the CLI:

```bash
# Access the app console
doctl apps logs APP_ID --type run

# Or use web console's "Console" tab

# Inside container, create admin user
regsight-user create admin admin@example.com --password YourSecurePassword

# Verify user was created
regsight-user list

# Get detailed user info
regsight-user info admin
```

**Available CLI Commands:**
```bash
# User management commands
regsight-user create <username> <email> --password <pwd>  # Create new user
regsight-user reset-password <username>                   # Reset password
regsight-user list [--active-only]                        # List all users
regsight-user activate <username>                         # Activate user
regsight-user deactivate <username>                       # Deactivate user
regsight-user delete <username> [--force]                 # Delete user
regsight-user info <username>                             # Show user details
```

### 2. Migrate POC Data (Optional)

If migrating from POC code:

```bash
# Copy migration script to container or run via mounted volume
poetry run python scripts/migrate_from_poc.py migrate
```

### 3. Configure Domain (Optional)

**Add Custom Domain:**
1. Go to "Settings" → "Domains"
2. Click "Add Domain"
3. Enter your domain (e.g., `regsight.example.com`)
4. Update DNS records as instructed:
   - Add CNAME: `regsight` → `your-app.ondigitalocean.app`
5. DigitalOcean automatically provisions SSL certificate

### 4. Enable CORS (if needed)

If accessing API from different domain:

```bash
# Add to environment variables
CORS_ORIGINS=https://yourdomain.com,https://app.yourdomain.com
```

Then update `src/regsight/web/app.py`:
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(','),
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)
```

## Monitoring and Maintenance

### Health Checks

The application exposes health check endpoints:

- **Application Health:** `GET /health`
  - Returns uptime, version, status

- **Worker Health:** `GET /health/worker`
  - Returns scheduler status (if enabled)

DigitalOcean automatically monitors these endpoints:
- Interval: 30 seconds
- Timeout: 10 seconds
- Failures before restart: 3

### Viewing Logs

**Web Console:**
1. Go to your app
2. Click "Runtime Logs"
3. Select component (web, database)
4. Filter by time period

**CLI:**
```bash
# Stream live logs
doctl apps logs APP_ID --follow

# Get recent logs
doctl apps logs APP_ID --tail 100

# Component-specific logs
doctl apps logs APP_ID --type build    # Build logs
doctl apps logs APP_ID --type deploy   # Deployment logs
doctl apps logs APP_ID --type run      # Application logs
```

### Performance Monitoring

**Application Metrics:**
- DigitalOcean provides built-in metrics:
  - CPU usage
  - Memory usage
  - Bandwidth
  - Request rate

**Database Metrics:**
- Connection count
- Query performance
- Storage usage
- Cache hit rate

### Scaling

**Vertical Scaling (Increase Resources):**
```bash
# Via CLI
doctl apps update APP_ID --size basic-s  # Upgrade to larger instance

# Via web console
# Settings → Edit Plan → Choose larger size
```

**Horizontal Scaling (More Instances):**
```bash
# Via CLI
doctl apps update APP_ID --instance-count 2

# Via web console
# Settings → Edit Plan → Increase instance count
```

**Database Scaling:**
- Upgrade to larger database plan in settings
- DigitalOcean handles migration automatically

### Maintenance Windows

Schedule maintenance during low-traffic periods:
1. Disable scheduler: Set `SCHEDULER_ENABLED=false`
2. Perform updates
3. Re-enable: Set `SCHEDULER_ENABLED=true`

## Troubleshooting

### Build Failures

**Problem:** Docker build fails

**Solutions:**
1. Check build logs:
   ```bash
   doctl apps logs APP_ID --type build
   ```

2. Common issues:
   - **Poetry install fails:** Check `pyproject.toml` and `poetry.lock` are committed
   - **Dependency conflicts:** Run `poetry lock` locally and commit
   - **Out of memory:** Upgrade to larger build instance

3. Test locally:
   ```bash
   docker build -t regsight-test .
   docker run -p 8000:8000 regsight-test
   ```

### Deployment Failures

**Problem:** Health check fails

**Solutions:**
1. Check application logs:
   ```bash
   doctl apps logs APP_ID --type run --follow
   ```

2. Common issues:
   - **Database connection:** Verify `DATABASE_URL` is set correctly
   - **Port mismatch:** Ensure app listens on port 8000
   - **Missing migrations:** Check alembic ran successfully

3. Test health endpoint locally:
   ```bash
   curl http://localhost:8000/health
   ```

### Database Connection Issues

**Problem:** Can't connect to database

**Solutions:**
1. Verify environment variable:
   ```bash
   doctl apps list-env-vars APP_ID | grep DATABASE_URL
   ```

2. Check database status:
   ```bash
   doctl apps list-databases APP_ID
   ```

3. Test connection from app container:
   ```bash
   # Access container console
   # Then:
   python -c "from sqlalchemy import create_engine; engine = create_engine('${DATABASE_URL}'); print(engine.connect())"
   ```

### Storage Issues

**Problem:** Snapshots not persisting

**Note:** DigitalOcean App Platform uses ephemeral storage by default. Container restarts lose data.

**Solutions:**
1. **DigitalOcean Spaces (S3-compatible):**
   - Create a Space for persistent storage
   - Update storage implementation to use boto3
   - Set credentials as environment variables

2. **Managed Volume (when available):**
   - Check DigitalOcean documentation for volume support
   - Attach persistent volume to `/app/storage`

3. **External Storage:**
   - Use AWS S3, Google Cloud Storage, or Azure Blob
   - Update `StorageInterface` implementation

### Performance Issues

**Problem:** Slow response times

**Solutions:**
1. Check resource usage:
   - View metrics in DigitalOcean dashboard
   - Look for CPU/memory constraints

2. Optimize database queries:
   ```bash
   # Enable query logging
   LOG_LEVEL=DEBUG
   ```

3. Scale resources:
   - Upgrade instance size
   - Add more instances
   - Upgrade database plan

4. Add caching:
   - Implement Redis for session storage
   - Cache frequently accessed snapshots

### Scheduler Not Running

**Problem:** Watchers not running automatically

**Solutions:**
1. Check scheduler status:
   ```bash
   curl https://your-app.ondigitalocean.app/health/worker
   ```

2. Verify environment variables:
   ```bash
   doctl apps list-env-vars APP_ID | grep SCHEDULER
   ```

3. Check logs for scheduler errors:
   ```bash
   doctl apps logs APP_ID --type run | grep scheduler
   ```

4. Ensure timezone is correct:
   - UTC recommended for production
   - Adjust `SCHEDULER_HOUR` as needed

## Security Best Practices

### 1. Secret Management

- **Never commit secrets to Git**
- Use DigitalOcean's encrypted environment variables
- Rotate `SECRET_KEY` periodically
- Use strong database passwords (auto-generated by DigitalOcean)

### 2. Database Security

- Enable SSL for database connections (DigitalOcean default)
- Restrict database access to app only (DigitalOcean default)
- Regular backups (automated by DigitalOcean)

### 3. Application Security

- Keep dependencies updated: `poetry update`
- Monitor security advisories
- Enable rate limiting (future feature)
- Use HTTPS only (DigitalOcean provides free SSL)

### 4. Access Control

- Implement proper authentication
- Use strong passwords for admin accounts
- Enable 2FA for DigitalOcean account
- Limit GitHub access tokens scope

## Cost Optimization

### Current Estimated Costs

- **Basic XS Web Service:** ~$5/month
- **MySQL Database (1 GB):** ~$15/month
- **Bandwidth:** Typically covered in base price
- **Total:** ~$20/month

### Tips to Reduce Costs

1. **Downgrade during development:**
   - Use Basic XXS ($2.50/month) for testing
   - Upgrade before production launch

2. **Optimize instance usage:**
   - Monitor CPU/memory usage
   - Right-size instances based on actual needs

3. **Database optimization:**
   - Archive old snapshots
   - Implement retention policies
   - Consider separate storage for large files

4. **Use development databases:**
   - Spin up temporary databases for testing
   - Destroy after testing complete

## Additional Resources

- [DigitalOcean App Platform Documentation](https://docs.digitalocean.com/products/app-platform/)
- [DigitalOcean CLI (doctl) Reference](https://docs.digitalocean.com/reference/doctl/)
- [FastAPI Deployment Guide](https://fastapi.tiangolo.com/deployment/)
- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)

## Support

For issues:
1. Check application logs
2. Review this troubleshooting guide
3. Consult DigitalOcean support (if infrastructure-related)
4. Create GitHub issue (if application bug)

---

**Next Steps:**
1. Test local Docker setup: `docker-compose up --build`
2. Push to GitHub: `git push origin main`
3. Deploy to DigitalOcean following guide above
4. Create admin user and test functionality
5. Configure monitoring and alerts
