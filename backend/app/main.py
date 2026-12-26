import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.redis_client import redis_manager
import app.models  # noqa: F401
from app.routers import (
    admin,
    ai,
    auth,
    chat,
    health,
    leaderboard,
    matches,
    predictions,
    simulator,
    ws,
)
from app.scripts.seed import seed_database
from app.services.simulator import simulator_manager
from app.services.ws_manager import ws_hub

logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure schema exists (Alembic migrations are authoritative in production)
    if settings.DATABASE_URL.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    else:
        try:
            Base.metadata.create_all(bind=engine)
        except Exception as exc:
            logger.warning("Skipping auto create_all (run Alembic migrations): %s", exc)

    await redis_manager.connect()

    # Seed initial demo match and admin user idempotently
    db = SessionLocal()
    try:
        seed_database(db)
    except Exception as exc:
        logger.warning("Seed skipped or failed: %s", exc)
    finally:
        db.close()

    if settings.SIMULATOR_AUTO_START:
        await simulator_manager.start(
            settings.DEMO_MATCH_ID,
            interval_seconds=settings.SIMULATOR_INTERVAL_SECONDS,
        )

    yield

    await simulator_manager.stop_all()
    await ws_hub.shutdown()
    await redis_manager.close()


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.APP_NAME,
        description=(
            "Production-ready real-time cricket match centre with FastAPI, PostgreSQL, "
            "Redis Pub/Sub, WebSockets, AI commentary, grounded match Q&A, predictions, and fan chat."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    prefix = settings.API_PREFIX
    application.include_router(health.router, prefix=prefix)
    application.include_router(auth.router, prefix=prefix)
    application.include_router(matches.router, prefix=prefix)
    application.include_router(predictions.router, prefix=prefix)
    application.include_router(leaderboard.router, prefix=prefix)
    application.include_router(chat.router, prefix=prefix)
    application.include_router(ai.router, prefix=prefix)
    application.include_router(simulator.router, prefix=prefix)
    application.include_router(admin.router, prefix=prefix)
    application.include_router(ws.router)

    @application.get("/")
    def root():
        return {
            "app": settings.APP_NAME,
            "docs": "/docs",
            "health": f"{prefix}/health",
            "websocket": "/ws?matchId=demo&since=0",
        }

    return application


app = create_app()
