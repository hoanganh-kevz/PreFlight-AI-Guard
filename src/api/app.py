"""FastAPI phục vụ giao diện và kiểm tra APK trước luồng mở ví mô phỏng."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import time
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.staticfiles import StaticFiles

from src.feature_extractor import MAX_UPLOAD_BYTES, build_features, extract_apk
from src.inference import GuardEngine
from src.logging_config import configure_logging
from src.paths import REAL_MODELS, ROOT
from src.scenarios import scenario_app
from src.schemas import (
    ExtractionResult,
    HealthResponse,
    ScanResult,
    SimulationRequest,
)
from src.static_inspection.routes import router as static_router

LOGGER = logging.getLogger("preflight.api")
configure_logging()


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    application.state.engine = await run_in_threadpool(GuardEngine)
    application.state.capacity = asyncio.Semaphore(2)
    LOGGER.info("guard_ready")
    yield
    LOGGER.info("guard_stopped")


app = FastAPI(
    title="Pre-Flight AI Guard",
    version="1.0.0",
    lifespan=lifespan,
    description=(
        "Kiểm tra tín hiệu tĩnh từ APK và giải thích SHAP. "
        "Dữ liệu huấn luyện là tổng hợp."
    ),
)
app.include_router(static_router)
app.mount(
    "/assets", StaticFiles(directory=ROOT / "frontend/assets"), name="assets"
)
origins = os.getenv(
    "PREFLIGHT_CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000"
).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next: Any) -> Any:
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    LOGGER.exception("scan_failed", exc_info=exc)
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Chưa thể hoàn tất kiểm tra. Vui lòng thử lại.",
            "wallet_allowed": False,
        },
    )


@app.get("/", response_class=FileResponse)
def home() -> FileResponse:
    return FileResponse(ROOT / "frontend/index.html")


@app.get("/api/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    engine: GuardEngine = request.app.state.engine
    return HealthResponse.model_validate(
        {
            "status": "ok",
            "active_model": engine.name,
            "runtime": "ONNX Runtime CPU",
            "feature_count": 35,
            "synthetic_training": True,
            "benchmark": engine.report,
            "active_model_version": "synthetic_v1",
            "model_versions": {
                "synthetic_v1": {"active": True, "feature_count": 35},
                "real_v2": {
                    "active": False,
                    "trained": (
                        REAL_MODELS / "benchmark_report.json"
                    ).exists(),
                    "feature_count": 470,
                    "activation_allowed": False,
                    "reason": (
                        "Mô hình nghiên cứu trace động, không khớp APK tĩnh."
                    ),
                },
            },
        }
    )


@app.post("/api/simulate-scan", response_model=ScanResult)
async def simulate(payload: SimulationRequest, request: Request) -> ScanResult:
    started = time.perf_counter()
    application = (
        scenario_app(payload.scenario_id)
        if payload.scenario_id is not None
        else payload.custom
    )
    if application is None:
        raise HTTPException(
            status_code=422, detail="Thiếu thông tin ứng dụng mô phỏng."
        )
    extracted = ExtractionResult(
        app_name=application.app_name,
        package_name=application.package_name,
        sha256=hashlib.sha256(
            application.model_dump_json().encode()
        ).hexdigest(),
        analysis_mode="SIMULATION",
        analysis_complete=True,
        features=build_features(application),
        warnings=[
            (
                "Kịch bản mô phỏng, không đại diện ứng dụng thật đã"
                " được kiểm định."
            )
        ],
    )
    async with request.app.state.capacity:
        return await run_in_threadpool(
            request.app.state.engine.scan, extracted, started
        )


@app.post("/api/scan-apk", response_model=ScanResult)
async def scan_apk(
    request: Request, file: UploadFile = File(...)
) -> ScanResult:
    started = time.perf_counter()
    try:
        if not file.filename or not file.filename.lower().endswith(".apk"):
            raise HTTPException(
                status_code=422, detail="Hãy chọn tệp có phần mở rộng .apk."
            )
        data = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413, detail="APK vượt giới hạn 25 MiB."
            )
        if not data:
            raise HTTPException(status_code=422, detail="Tệp APK trống.")
        async with request.app.state.capacity:
            extracted = await run_in_threadpool(
                extract_apk, data, file.filename
            )
            return await run_in_threadpool(
                request.app.state.engine.scan, extracted, started
            )
    finally:
        await file.close()
