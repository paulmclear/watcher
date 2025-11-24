"""Main FastAPI application."""

from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from regsight.web.routes import alerts, auth, pages, watchers

# Create FastAPI application
app = FastAPI(
    title='RegSight Watcher',
    description='Automated regulatory horizon scanning service',
    version='3.0.0',
)

# Include page routers FIRST (these handle HTML responses)
# Pages router must be included before API routers to handle HTML properly
app.include_router(pages.router)

# Include API routers (these handle JSON responses)
app.include_router(auth.router)
app.include_router(alerts.router)
app.include_router(watchers.router)

app.mount("/static", StaticFiles(directory="src/regsight/web/static"), name="static")


# Store startup time for uptime calculation
_startup_time = datetime.now(timezone.utc)


@app.get('/health')
def health_check():
    """
    Health check endpoint.

    Returns:
        Health status including uptime
    """
    uptime = (datetime.now(timezone.utc) - _startup_time).total_seconds()
    return {
        'status': 'healthy',
        'service': 'RegSight Watcher Web',
        'version': '3.0.0',
        'uptime_seconds': uptime,
    }


@app.get('/health/worker')
def worker_health_check():
    """
    Worker health check endpoint.

    Returns:
        Worker process health status
    """
    try:
        # Import here to avoid circular dependency
        from regsight.worker import get_health_status

        status = get_health_status()
        return {'status': 'healthy' if status['is_healthy'] else 'unhealthy', **status}
    except Exception as e:
        return {
            'status': 'unknown',
            'error': f'Unable to check worker status: {str(e)}',
        }
