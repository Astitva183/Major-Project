"""Loopback-only fictional walkthrough. No account, storage or provider dependencies."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictInt
from starlette.middleware.trustedhost import TrustedHostMiddleware

ORIGINS = [f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in (5173, 4173)]


class Simulation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answers: list[StrictInt] = Field(min_length=60, max_length=60)


def create_demo(predict):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ORIGINS,
        allow_methods=["POST"],
        allow_headers=["Content-Type"],
    )

    @app.middleware("http")
    async def restrict(request: Request, call_next):
        if request.headers.get("origin") not in ORIGINS:
            return JSONResponse({}, 403)
        if request.method == "POST":
            length = request.headers.get("content-length", "")
            if not length.isdecimal() or len(length) > 4 or int(length) > 1024:
                return JSONResponse({}, 413)
            if request.headers.get("content-type") != "application/json":
                return JSONResponse({}, 415)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({}, 422)

    @app.post("/simulate")
    def simulate(payload: Simulation):
        if not all(1 <= n <= 7 for n in payload.answers):
            return JSONResponse({}, 422)
        return predict(payload.answers)

    return app
