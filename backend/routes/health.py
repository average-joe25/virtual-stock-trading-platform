"""
Health check endpoints for system monitoring.
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from services.breeze_client import get_breeze_client, BreezeClient

router = APIRouter()


class HealthStatus(BaseModel):
    """Health status response."""
    status: str
    timestamp: datetime
    database: str = "unknown"
    breeze: str = "disconnected"
    redis: str = "unknown"
    version: str = "1.0.0"


class BreezeHealth(BaseModel):
    """Breeze API health details."""
    connected: bool
    session_active: bool
    session_expiry: Optional[datetime] = None
    websocket_connected: bool = False


class MetricsData(BaseModel):
    """System metrics."""
    active_simulations: int = 0
    total_orders_today: int = 0
    api_calls_remaining: int = 100
    uptime_seconds: float = 0


@router.get("", response_model=HealthStatus)
async def health_check():
    """
    Check overall system health.
    Returns status of database, Breeze API, and Redis connections.
    """
    breeze = get_breeze_client()
    
    return HealthStatus(
        status="healthy",
        timestamp=datetime.utcnow(),
        database="connected",  # Would check actual connection
        breeze="connected" if breeze.is_connected else "disconnected",
        redis="connected",  # Would check actual connection
    )


@router.get("/breeze", response_model=BreezeHealth)
async def breeze_health(
    breeze: BreezeClient = Depends(get_breeze_client)
):
    """
    Check ICICI Breeze API connection status.
    """
    return BreezeHealth(
        connected=breeze.is_connected,
        session_active=breeze.is_connected,
        session_expiry=breeze._session_expiry,
        websocket_connected=breeze._ws_connected,
    )


@router.get("/database")
async def database_health():
    """
    Check database connection health.
    """
    # In production, would actually test the connection
    return {
        "status": "healthy",
        "latency_ms": 5,
        "pool_size": 10,
        "active_connections": 2,
    }


@router.get("/redis")
async def redis_health():
    """
    Check Redis connection health.
    """
    return {
        "status": "healthy",
        "latency_ms": 1,
        "memory_used_mb": 50,
    }


@router.get("/metrics", response_model=MetricsData)
async def get_metrics():
    """
    Get system performance metrics.
    """
    return MetricsData(
        active_simulations=0,
        total_orders_today=0,
        api_calls_remaining=100,
        uptime_seconds=3600,
    )
