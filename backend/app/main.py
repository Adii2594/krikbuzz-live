from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, auth, health
from app.core.config import settings
from app.core.errors import register_error_handlers
from app.ws import routes as ws_routes

app = FastAPI(title="Krikbuzz Live API", version="0.3.0")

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
app.include_router(ws_routes.router)
