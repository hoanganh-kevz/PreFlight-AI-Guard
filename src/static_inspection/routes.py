"""Route riêng cho static_v2, không thay hợp đồng scanner 35 chiều."""

from typing import Any

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from starlette.concurrency import run_in_threadpool

from src.static_inspection.service import InspectionResult, inspect_bytes
from src.static_v2.archive import DEFAULT_LIMITS
from src.static_v2.schema import schema_document

router = APIRouter(prefix="/api/static", tags=["Kiểm tra APK tĩnh"])


@router.get("/schema")
def schema() -> dict[str, Any]:
    return schema_document()


@router.post("/inspect", response_model=InspectionResult)
async def inspect(
    request: Request, file: UploadFile = File(...)
) -> InspectionResult:
    try:
        if not file.filename or not file.filename.lower().endswith(".apk"):
            raise HTTPException(status_code=422, detail="Hãy chọn tệp .apk.")
        data = await file.read(DEFAULT_LIMITS.upload_bytes + 1)
        if len(data) > DEFAULT_LIMITS.upload_bytes:
            raise HTTPException(
                status_code=413, detail="APK vượt giới hạn 25 MiB."
            )
        if not data:
            raise HTTPException(status_code=422, detail="Tệp APK trống.")
        async with request.app.state.capacity:
            return await run_in_threadpool(inspect_bytes, data)
    finally:
        await file.close()
