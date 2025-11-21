"""
Main FastAPI application for ConfigVault.

This module sets up the FastAPI application, configures middleware,
registers routers, and serves static files for the web interface.
"""

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Callable

from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from api import auth, courses, search, compliance
from core.config import settings
from core.logging import setup_logging

# Set up logging
logger = setup_logging(level="INFO")

# Create FastAPI app
app = FastAPI(
    title="ConfigVault API",
    description="REST API for ConfigVault - Infrastructure Configuration Management System",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS (Cross-Origin Resource Sharing)
# In production, restrict origins to specific domains
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, use specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple in-memory rate limiting (for demo purposes)
# In production, use Redis or a dedicated rate limiting service
rate_limit_store: defaultdict[str, list[float]] = defaultdict(list)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next: Callable) -> Response:
    """
    Rate limiting middleware to prevent API abuse.

    This middleware tracks the number of requests per IP address and enforces
    a maximum requests per minute limit. If the limit is exceeded, it returns
    a 429 Too Many Requests response.

    Implementation details:
    - Uses in-memory dictionary to track request timestamps per IP
    - Automatically removes timestamps older than 60 seconds
    - Adds rate limit information to response headers

    Note: This is a simple in-memory implementation suitable for development.
    For production use, consider Redis-based rate limiting or Nginx rate limiting.

    Args:
        request: The incoming HTTP request
        call_next: Function to call the next middleware/route handler

    Returns:
        HTTP response, either processed request or 429 error
    """
    # Extract client IP address from request
    # Used to track requests per client
    client_ip = request.client.host if request.client else "unknown"

    # Get current Unix timestamp
    # Used to determine which requests are within the time window
    current_time = time.time()

    # Clean up old entries - remove timestamps older than 60 seconds
    # This prevents the list from growing indefinitely
    rate_limit_store[client_ip] = [
        timestamp
        for timestamp in rate_limit_store[client_ip]
        if current_time - timestamp < 60
    ]

    # Check if client has exceeded rate limit
    # Compare number of recent requests against configured limit
    if len(rate_limit_store[client_ip]) >= settings.rate_limit_per_minute:
        # Return 429 Too Many Requests error
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "detail": f"Rate limit exceeded. Maximum {settings.rate_limit_per_minute} requests per minute."
            },
        )

    # Record this request's timestamp
    # This will be checked in future requests
    rate_limit_store[client_ip].append(current_time)

    # Process the actual request
    # This calls the route handler and gets the response
    response = await call_next(request)

    # Add rate limit information to response headers
    # This allows clients to know their current rate limit status
    response.headers["X-RateLimit-Limit"] = str(settings.rate_limit_per_minute)
    response.headers["X-RateLimit-Remaining"] = str(
        settings.rate_limit_per_minute - len(rate_limit_store[client_ip])
    )

    return response


# Register API routers
# Each router handles a group of related endpoints
# The prefix is added to all routes in that router
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(courses.router, prefix="/environments", tags=["Environments"])
app.include_router(courses.router, prefix="/courses", tags=["Courses"])  # Backward compatibility alias
app.include_router(search.router, prefix="/search", tags=["Search"])
app.include_router(compliance.router, prefix="/compliance", tags=["Compliance & Audit"])

# Serve static files for web interface
# If the web directory exists, mount it so the web interface is accessible at /web
# This allows the frontend to be served by the same API server
web_dir = Path(__file__).parent.parent / "web"
if web_dir.exists():
    app.mount("/web", StaticFiles(directory=str(web_dir), html=True), name="web")
    logger.info(f"Serving static files from {web_dir}")


@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """
    Health check endpoint.

    Returns:
        Health status
    """
    return {
        "status": "healthy",
        "version": "1.0.0",
        "timestamp": time.time(),
    }


@app.get("/", tags=["Root"])
async def root() -> dict:
    """
    Root endpoint.

    Returns:
        API information and available endpoints
    """
    web_dir = Path(__file__).parent.parent / "web"
    return {
        "name": "ConfigVault API",
        "version": "1.0.0",
        "description": "Infrastructure Configuration Management System",
        "docs": "/docs",
        "redoc": "/redoc",
        "web_ui": "/web/index.html" if web_dir.exists() else None,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )

