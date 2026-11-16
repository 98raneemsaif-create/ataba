"""FastAPI application factory for the ATABA Public Demo API.

Exposes strictly read-only GET endpoints with input validation, CORS support,
and sanitized error handling to prevent sensitive information leakage.
"""
from __future__ import annotations

try:
    from typing import Annotated
except ImportError:
    from typing_extensions import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from gate.api.models import (
    HealthResponse,
    PolicyResponse,
    RunDetailResponse,
    RunsListResponse,
    TableDataResponse,
)
from gate.api.service import (
    ArtifactReadError,
    DemoService,
    DemoServiceError,
    RunNotFoundError,
    TableNotFoundError,
)

# Global singleton service for default app runtime
_service_instance: DemoService | None = None


def get_demo_service() -> DemoService:
    """Dependency provider for DemoService."""
    global _service_instance
    if _service_instance is None:
        _service_instance = DemoService()
    return _service_instance


def create_app(service: DemoService | None = None) -> FastAPI:
    """Create and configure the read-only ATABA FastAPI application."""
    app = FastAPI(
        title="ATABA API | عَتَبة",
        description="Safe, read-only API serving verified synthetic data release gate evidence.",
        version="0.2.1",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Enable CORS for local Vite dev server and frontend integration
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["GET", "OPTIONS"],
        allow_headers=["*"],
    )

    # Override dependency if custom service injected (useful for tests)
    if service is not None:
        app.dependency_overrides[get_demo_service] = lambda: service

    # Exception Handlers: Guarantee no stack traces or filesystem paths are leaked
    @app.exception_handler(RunNotFoundError)
    async def run_not_found_handler(request: Request, exc: RunNotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @app.exception_handler(TableNotFoundError)
    async def table_not_found_handler(request: Request, exc: TableNotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @app.exception_handler(ArtifactReadError)
    async def artifact_read_handler(request: Request, exc: ArtifactReadError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Evaluation artifact is unavailable or corrupt."},
        )

    @app.exception_handler(DemoServiceError)
    async def demo_service_handler(request: Request, exc: DemoServiceError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "Invalid demo request."},
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        # Return generic safe message without internal stack traces
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An internal error occurred processing the request."},
        )

    # Endpoint 1: Health & System Identity
    @app.get(
        "/api/health",
        response_model=HealthResponse,
        summary="Service Health and Identity",
        tags=["System"],
    )
    async def health(
        svc: Annotated[DemoService, Depends(get_demo_service)],
    ) -> HealthResponse:
        return svc.get_health()

    # Endpoint 2: List Public Demo Runs
    @app.get(
        "/api/demo/runs",
        response_model=RunsListResponse,
        summary="List Verified Public Demo Runs",
        tags=["Public Demo"],
    )
    async def list_runs(
        svc: Annotated[DemoService, Depends(get_demo_service)],
    ) -> RunsListResponse:
        return svc.list_runs()

    # Endpoint 3: Run Detail & Evaluation Evidence
    @app.get(
        "/api/demo/runs/{run_id}",
        response_model=RunDetailResponse,
        summary="Get Verified Run Evaluation Detail",
        tags=["Public Demo"],
    )
    async def get_run_detail(
        run_id: str,
        svc: Annotated[DemoService, Depends(get_demo_service)],
    ) -> RunDetailResponse:
        return svc.get_run_detail(run_id)

    # Endpoint 4: Paginated Table Data Preview
    @app.get(
        "/api/demo/runs/{run_id}/tables/{table_name}",
        response_model=TableDataResponse,
        summary="Preview Tabular Synthetic Data",
        tags=["Public Demo"],
    )
    async def get_table_data(
        run_id: str,
        table_name: str,
        svc: Annotated[DemoService, Depends(get_demo_service)],
        limit: Annotated[int, Query(ge=1, le=100, description="Page row limit")] = 50,
        offset: Annotated[int, Query(ge=0, description="Row offset")] = 0,
    ) -> TableDataResponse:
        return svc.get_table_data(run_id, table_name, limit=limit, offset=offset)

    # Endpoint 5: Active Policy Specification
    @app.get(
        "/api/demo/policy",
        response_model=PolicyResponse,
        summary="Active Release Policy Specification",
        tags=["Public Demo"],
    )
    async def get_policy(
        svc: Annotated[DemoService, Depends(get_demo_service)],
    ) -> PolicyResponse:
        return svc.get_policy()

    return app


# Default app instance for ASGI servers: uvicorn gate.api.app:app
app = create_app()
