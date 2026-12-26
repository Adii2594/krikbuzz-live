from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.redis_client import redis_manager
from app.services.ai_service import ai_service
from app.services.ws_manager import ws_hub

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check(db: Session = Depends(get_db)):
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    redis_ok = await redis_manager.ping()
    status_str = "ok" if db_ok and redis_ok else "degraded"

    return {
        "status": status_str,
        "service": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "database": "connected" if db_ok else "error",
        "redis": "connected" if redis_ok else "disconnected",
        "redis_backend": redis_manager.backend,
        "ai_provider": settings.AI_PROVIDER if ai_service.is_configured else "fallback",
        "ws_connections": ws_hub.active_connections_count(),
    }
