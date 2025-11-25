# RegSight Watcher - Deployment Quick Start

Get your RegSight Watcher deployed to DigitalOcean in minutes.

## Prerequisites

- GitHub account
- DigitalOcean account
- Docker Desktop (for local testing)

## 5-Minute Deployment

### 1. Update Configuration

Edit `.do/app.yaml` line 17-18:
```yaml
github:
  repo: YOUR_GITHUB_USERNAME/YOUR_REPO_NAME  # Update this
  branch: main
```

### 2. Generate Secret Key

```bash
openssl rand -hex 32
```
Save this key - you'll need it in step 4.

### 3. Push to GitHub

```bash
git add .
git commit -m "Add deployment configuration"
git push origin main
```

### 4. Deploy to DigitalOcean

1. Go to https://cloud.digitalocean.com/apps
2. Click "Create App"
3. Select "GitHub" → Choose your repository → Select `main` branch
4. Enable "Autodeploy"
5. Review configuration (auto-detected from `.do/app.yaml`)
6. **Add SECRET_KEY:**
   - Go to "Environment Variables"
   - Click "Add Variable"
   - Key: `SECRET_KEY`
   - Value: (paste your generated key from step 2)
   - Select "Encrypt" ✓
7. Click "Create Resources"
8. Wait 5-10 minutes for deployment

### 5. Verify

Your app will be live at: `https://your-app-name.ondigitalocean.app`

Check health: `https://your-app-name.ondigitalocean.app/health`

## Test Locally First (Recommended)

Before deploying to production, test with Docker Compose:

```bash
# Build and run
docker-compose up --build

# Access app
open http://localhost:8000

# Create admin user
docker compose exec web regsight-user create admin admin@example.com --password SecurePass

# View logs
docker-compose logs -f web

# Stop
docker-compose down
```

## What Gets Deployed

- **Web Application:** FastAPI app on port 8000
- **Database:** MySQL 8.0 (managed by DigitalOcean)
- **Storage:** Persistent storage for snapshots
- **Auto-scaling:** Health monitoring and auto-restart
- **SSL:** Automatic HTTPS certificate

## Estimated Cost

- ~$20/month for basic configuration
- Includes web app, database, and bandwidth

## Next Steps

1. **Create admin user:**
   ```bash
   # Access DigitalOcean console or use CLI
   regsight-user create admin admin@example.com --password SecurePassword
   ```
2. Add your first regulatory source
3. Create a watcher
4. Monitor for changes

## Full Documentation

For detailed deployment, configuration, and troubleshooting:
- **Comprehensive Guide:** `docs/DEPLOYMENT.md`
- **Deployment Checklist:** `DEPLOYMENT_CHECKLIST.md`

## Support

Having issues? Check:
1. Build logs in DigitalOcean console
2. Runtime logs: `doctl apps logs APP_ID --follow`
3. Troubleshooting section in `docs/DEPLOYMENT.md`

## Quick CLI Commands

```bash
# Install DigitalOcean CLI
brew install doctl  # macOS
# or: snap install doctl  # Linux

# Authenticate
doctl auth init

# Deploy via CLI
doctl apps create --spec .do/app.yaml

# Monitor deployment
doctl apps logs APP_ID --follow

# List apps
doctl apps list
```

---

**Ready to deploy?** Follow the 5-minute guide above or see `docs/DEPLOYMENT.md` for full details.
