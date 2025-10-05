"""Main FastAPI application."""

from fastapi import FastAPI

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


@app.get('/health')
def health_check():
    """
    Health check endpoint.

    Returns:
        Health status
    """
    return {'status': 'healthy', 'service': 'RegSight Watcher'}
