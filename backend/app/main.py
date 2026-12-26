from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, auth, health, matches, predictions
from app.core.config import settings
from app.core.errors import register_error_handlers
from app.simulator.engine import ensure_demo_match
from app.simulator.runner import simulator
from app.ws import routes as ws_routes


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    ensure_demo_match()
    if settings.simulator_autostart:
        await simulator.start()
    yield
    await simulator.stop(pause=False)


app = FastAPI(title="Krikbuzz Live API", version="0.6.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
register_error_handlers(app)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(matches.router)
app.include_router(predictions.router)
app.include_router(ws_routes.router)
