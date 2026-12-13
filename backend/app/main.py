"""FastAPI application."""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.errors import DomainError
from app.routers import admin, auth, catalog, compare, orders, vendor
from app.services.users import ensure_admin


def create_app() -> FastAPI:
    app = FastAPI(title="KiranaHub API", version="1.0.0",
                  description="Quick-commerce price comparison and multi-vendor marketplace")
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_credentials=True,
                       allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(DomainError)
    async def domain_error(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    for module in (auth, catalog, orders, vendor, admin, compare):
        app.include_router(module.router)

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    return app


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_admin(db, settings.admin_email, settings.admin_password)


init_db()
app = create_app()
