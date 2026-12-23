"""Runnable API foundation: python -m uvicorn backend.app.main:app --reload."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import configure_logging
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.routes import careers, health, profiles, recommendations, resources, skills


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    application = FastAPI(
        title="Explainable Career Framework",
        description=(
            "Profile validation, occupation browsing and stateless exploration. "
            "Profiles are not saved."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )
    application.state.settings = settings
    application.state.catalogue = CatalogueRepository(settings.catalogue_path)
    application.state.embedding_path = settings.embedding_path
    application.state.chroma_path = settings.chroma_path
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @application.middleware("http")
    async def no_store(request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @application.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        # Return useful locations without echoing the submitted profile in errors.
        detail = [
            {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
            for error in exc.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": detail})

    application.include_router(health.router)
    application.include_router(profiles.router)
    application.include_router(careers.router)
    application.include_router(recommendations.router)
    application.include_router(skills.router)
    application.include_router(resources.router)
    return application


app = create_app()
