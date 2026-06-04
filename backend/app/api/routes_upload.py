"""
The /upload route.

WHY THIS FILE EXISTS
--------------------
This is the HTTP layer for file uploads. Like routes_health.py, it stays thin:
it declares how the request looks (a list of files + optional session_id) and
hands the work to upload_service.

KEY FastAPI pieces:
  * `list[UploadFile] = File(...)` tells FastAPI to expect one or more files in
    a multipart/form-data request. `File(...)` (the ... means "required")
    marks it as a file field rather than JSON.
  * `Form(None)` reads an optional plain text field (session_id) sent alongside
    the files in the same form. You cannot mix a JSON body with file uploads,
    so non-file fields must come through Form.
"""

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.models.upload import UploadResponse
from app.services import upload_service
from app.store.schema_registry import SchemaRegistry, get_registry

router = APIRouter(tags=["Upload"])


@router.post(
    "/upload",
    response_model=UploadResponse,
    response_model_by_alias=True,  # serialize `schemas` as the JSON key "schema"
    summary="Upload one or more CSV files",
    description="Accepts multiple CSVs, stores them in memory, and returns a "
    "summary of each table plus its column schema.",
)
async def upload(
    files: list[UploadFile] = File(..., description="One or more .csv files."),
    session_id: str | None = Form(default=None),
    registry: SchemaRegistry = Depends(get_registry),
) -> UploadResponse:
    """Handle POST /upload by delegating to the upload service."""
    return await upload_service.handle_upload(files, session_id, registry)
