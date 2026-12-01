"""API phát triển độc lập trên cổng riêng, không import API/mô hình cũ."""

import asyncio
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from starlette.concurrency import run_in_threadpool

from src.static_v2.archive import DEFAULT_LIMITS
from src.static_v2.extractor import extract_static_apk
from src.static_v2.schema import StaticExtraction, schema_document


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    application.state.capacity = asyncio.Semaphore(2)
    yield


app = FastAPI(
    title="static_v2 - Chỉ trích xuất", version="1.0.0", lifespan=lifespan
)


@app.get("/dev/static-v2/schema")
def schema() -> dict[str, Any]:
    return schema_document()


@app.post("/dev/static-v2/extract", response_model=StaticExtraction)
async def extract(
    request: Request, file: UploadFile = File(...)
) -> StaticExtraction:
    try:
        if not file.filename or not file.filename.lower().endswith(".apk"):
            raise HTTPException(status_code=422, detail="Cần tệp .apk.")
        data = await file.read(DEFAULT_LIMITS.upload_bytes + 1)
        if len(data) > DEFAULT_LIMITS.upload_bytes:
            raise HTTPException(status_code=413, detail="APK vượt 25 MiB.")
        if not data:
            raise HTTPException(status_code=422, detail="APK trống.")
        async with request.app.state.capacity:
            return await run_in_threadpool(extract_static_apk, data)
    finally:
        await file.close()
