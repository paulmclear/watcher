# RegSight Watcher - Deployment Checklist

Use this checklist to ensure a smooth deployment to DigitalOcean App Platform.

## Pre-Deployment Checklist

### 1. Code Preparation
- [ ] All changes committed to Git
- [ ] Tests passing: `poetry run pytest`
- [ ] Code quality checks passing:
  - [ ] `poetry run ruff check .`
  - [ ] `poetry run ruff format .`
- [ ] Database migrations created: `alembic revision --autogenerate -m "description"`
- [ ] Migration tested locally: `alembic upgrade head`

### 2. Configuration Files
- [ ] `Dockerfile` exists and builds successfully
- [ ] `.dockerignore` configured properly
- [ ] `docker-compose.yml` configured for local testing
- [ ] `.do/app.yaml` exists with correct GitHub repo reference
- [ ] `.env.example` updated with all required variables

### 3. Docker Testing (Local)
- [ ] Docker build succeeds: `docker build -t regsight-test .`
- [ ] Docker Compose runs: `docker-compose up --build`
- [ ] Health check passes: `curl http://localhost:8000/health`
- [ ] Database connection works
- [ ] Application accessible at http://localhost:8000
- [ ] Login functionality works
- [ ] Watchers can be viewed/created
- [ ] No critical errors in logs: `docker-compose logs web`

### 4. GitHub Repository
- [ ] Repository pushed to GitHub
- [ ] Branch name matches `.do/app.yaml` (usually `main`)
- [ ] All deployment files committed:
  - [ ] `Dockerfile`
  - [ ] `.dockerignore`
  - [ ] `.do/app.yaml`
  - [ ] `docker-compose.yml`
  - [ ] `init-db.sql`
  - [ ] `docs/DEPLOYMENT.md`
- [ ] Sensitive files excluded (`.env`, `config*.json`, etc.)

### 5. Security
- [ ] Generate production `SECRET_KEY`: `openssl rand -hex 32`
- [ ] Store `SECRET_KEY` securely (password manager)
- [ ] Review environment variables for exposed secrets
- [ ] Ensure `.env` is in `.gitignore`

## DigitalOcean Deployment Checklist

### 1. Initial Setup
- [ ] DigitalOcean account created
- [ ] Payment method configured
- [ ] GitHub account connected to DigitalOcean

### 2. App Creation
- [ ] Navigate to [DigitalOcean Apps](https://cloud.digitalocean.com/apps)
- [ ] Click "Create App"
- [ ] Select GitHub as source
- [ ] Choose repository: `YOUR_GITHUB_USERNAME/YOUR_REPO_NAME`
- [ ] Select branch: `main`
- [ ] Enable "Autodeploy"

### 3. Configuration Review
- [ ] App spec detected from `.do/app.yaml`
- [ ] Database configuration reviewed:
  - [ ] Engine: MySQL 8.0
  - [ ] Size: db-s-1vcpu-1gb (or appropriate size)
- [ ] Web service configuration reviewed:
  - [ ] Dockerfile path correct
  - [ ] Port: 8000
  - [ ] Instance size: basic-xs (or appropriate size)
  - [ ] Instance count: 1 (or more for production)
- [ ] Environment variables present (except SECRET_KEY)

### 4. Secrets Configuration
- [ ] Add `SECRET_KEY` environment variable:
  - [ ] Navigate to "Environment Variables"
  - [ ] Click "Add Variable"
  - [ ] Key: `SECRET_KEY`
  - [ ] Value: (paste generated key)
  - [ ] **IMPORTANT:** Select "Encrypt" option
  - [ ] Scope: RUN_TIME

### 5. Resource Review
- [ ] Review estimated costs
- [ ] Confirm resource allocation meets needs:
  - [ ] Database: Sufficient storage for snapshots metadata
  - [ ] Web: Sufficient memory for web requests
- [ ] Adjust if necessary

### 6. Deploy
- [ ] Click "Create Resources"
- [ ] Monitor build progress
- [ ] Wait for health check to pass (5-10 minutes first time)
- [ ] Note app URL: `https://your-app-name.ondigitalocean.app`

## Post-Deployment Checklist

### 1. Verify Deployment
- [ ] App shows as "Healthy" in DigitalOcean console
- [ ] Health endpoint accessible: `curl https://your-app.ondigitalocean.app/health`
- [ ] Web UI loads in browser
- [ ] No build errors in logs
- [ ] No runtime errors in logs

### 2. Database Verification
- [ ] Database shows as "Available"
- [ ] Migrations ran successfully (check logs for "alembic upgrade head")
- [ ] Tables created (check database metrics or connect via CLI)

### 3. Create Admin User
- [ ] Access app console via DigitalOcean or CLI
- [ ] Create admin user: `regsight-user create admin admin@example.com --password SecurePassword`
- [ ] Verify user created: `regsight-user list`
- [ ] Test login with admin credentials
- [ ] Verify admin can access all sections

### 4. Initial Data Setup
- [ ] Create at least one test Source
- [ ] Create at least one test Watcher
- [ ] Manually run watcher (if feature available)
- [ ] Verify snapshot created
- [ ] Check storage path accessible

### 5. Functionality Testing
- [ ] **Authentication:**
  - [ ] Login works
  - [ ] Logout works
  - [ ] Protected routes require authentication
- [ ] **Sources:**
  - [ ] List sources
  - [ ] Create new source
  - [ ] View source details
  - [ ] Edit source
- [ ] **Watchers:**
  - [ ] List watchers
  - [ ] Create new watcher
  - [ ] View watcher details
  - [ ] Edit watcher
  - [ ] Enable/disable watcher
- [ ] **Alerts:**
  - [ ] List alerts (once changes detected)
  - [ ] View alert details
  - [ ] View diffs
  - [ ] Update alert status
  - [ ] Add notes to alerts

### 6. Scheduler Testing (if enabled)
- [ ] `SCHEDULER_ENABLED=true` in environment variables
- [ ] Worker health check passes: `/health/worker`
- [ ] Wait for scheduled time or check logs
- [ ] Verify watchers execute automatically
- [ ] Check for scheduler errors in logs

### 7. Monitoring Setup
- [ ] Review DigitalOcean metrics:
  - [ ] CPU usage normal
  - [ ] Memory usage normal
  - [ ] No request errors
- [ ] Set up alerts (optional):
  - [ ] High CPU usage alert
  - [ ] High memory usage alert
  - [ ] Health check failure alert

### 8. Documentation
- [ ] Document production URL
- [ ] Document admin credentials (securely)
- [ ] Document any custom configuration
- [ ] Share access with team members

## Optional Post-Deployment Tasks

### 1. Custom Domain
- [ ] Purchase domain (if not already owned)
- [ ] Add domain in DigitalOcean app settings
- [ ] Update DNS records:
  - [ ] Add CNAME: `subdomain` → `your-app.ondigitalocean.app`
  - [ ] Or A record to DigitalOcean IP
- [ ] Wait for DNS propagation (up to 48 hours)
- [ ] Verify SSL certificate auto-provisioned
- [ ] Test access via custom domain

### 2. POC Data Migration
- [ ] Prepare POC data export
- [ ] Review migration script: `scripts/migrate_from_poc.py`
- [ ] Run migration: `poetry run python scripts/migrate_from_poc.py migrate`
- [ ] Verify migrated data:
  - [ ] Sources count matches
  - [ ] Watchers count matches
  - [ ] Snapshots accessible
- [ ] Test migrated watchers

### 3. Email Notifications (Future Feature)
- [ ] Configure SMTP settings
- [ ] Test email delivery
- [ ] Configure email templates
- [ ] Set up alert notifications

### 4. Advanced Monitoring
- [ ] Set up external uptime monitoring (e.g., UptimeRobot)
- [ ] Configure log aggregation (e.g., Papertrail)
- [ ] Set up error tracking (e.g., Sentry)
- [ ] Create monitoring dashboard

### 5. Backup Strategy
- [ ] Verify DigitalOcean automatic backups enabled
- [ ] Document backup retention policy
- [ ] Test database restore procedure
- [ ] Set up snapshot file backup to external storage
- [ ] Schedule periodic backup tests

### 6. Security Hardening
- [ ] Enable 2FA on DigitalOcean account
- [ ] Review user access permissions
- [ ] Implement rate limiting
- [ ] Set up CORS if needed
- [ ] Review and restrict database access
- [ ] Enable audit logging

### 7. Performance Optimization
- [ ] Review response times
- [ ] Optimize slow queries
- [ ] Implement caching if needed
- [ ] Consider CDN for static assets
- [ ] Review and adjust instance sizes

## Rollback Procedure

If deployment fails or issues arise:

### 1. Quick Rollback
- [ ] In DigitalOcean console, go to app
- [ ] Click "Deployments" tab
- [ ] Find last known good deployment
- [ ] Click "Redeploy"

### 2. Git Rollback
- [ ] Identify commit to rollback to: `git log`
- [ ] Revert changes: `git revert <commit-hash>`
- [ ] Or reset: `git reset --hard <commit-hash>`
- [ ] Force push if necessary: `git push --force`
- [ ] DigitalOcean will auto-deploy reverted code

### 3. Database Rollback
- [ ] If migrations caused issues: `alembic downgrade -1`
- [ ] Access app console and run downgrade
- [ ] Or restore from DigitalOcean backup

## Troubleshooting

If you encounter issues, refer to:
- [ ] `docs/DEPLOYMENT.md` - Comprehensive troubleshooting guide
- [ ] DigitalOcean build logs
- [ ] DigitalOcean runtime logs
- [ ] Application health endpoints

## Success Criteria

Deployment is successful when:
- [ ] App is "Healthy" in DigitalOcean
- [ ] All health checks passing
- [ ] Web UI accessible and functional
- [ ] Admin user can login
- [ ] Database populated with initial data
- [ ] No critical errors in logs
- [ ] Basic watcher workflow works end-to-end
- [ ] Scheduler running (if enabled)

---

## Quick Commands Reference

```bash
# Generate SECRET_KEY
openssl rand -hex 32

# Test Docker build locally
docker build -t regsight-test .

# Run Docker Compose
docker-compose up --build

# Check health
curl http://localhost:8000/health

# View logs
docker-compose logs -f web

# User management (inside container)
docker compose exec web regsight-user create admin admin@example.com --password SecurePass
docker compose exec web regsight-user list
docker compose exec web regsight-user reset-password admin

# Deploy via CLI
doctl apps create --spec .do/app.yaml

# Monitor deployment
doctl apps logs APP_ID --follow

# Set secret
doctl apps update APP_ID --env SECRET_KEY=your-key --encrypt
```

---

**Date Completed:** _______________

**Deployed By:** _______________

**Production URL:** _______________

**Notes:**
