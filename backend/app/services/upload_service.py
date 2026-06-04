"""
Upload orchestration.

WHY THIS FILE EXISTS
--------------------
The router should stay thin, so the multi-step work of an upload lives here:
  1. Make sure we have a session to attach files to.
  2. For each uploaded file: validate it, parse the CSV into a DataFrame,
     store the DataFrame, and extract its schema.
  3. Assemble the final response.

No HTTP details and no LLM here — just the logic that connects parsing,
storage, and schema extraction.
"""

import io

import pandas as pd
from fastapi import HTTPException, UploadFile

from app.core.logging import get_logger
from app.models.upload import TableSchema, TableSummary, UploadResponse
from app.services import data_cleaner
from app.store.schema_registry import SchemaRegistry

logger = get_logger(__name__)


async def handle_upload(
    files: list[UploadFile],
    session_id: str | None,
    registry: SchemaRegistry,
) -> UploadResponse:
    """Process one or more uploaded CSV files and return tables + schema."""

    if not files:
        raise HTTPException(status_code=400, detail="No files were uploaded.")

    # All files in this request belong to the same session.
    session_id = registry.ensure_session(session_id)

    tables: list[TableSummary] = []
    schemas: dict[str, TableSchema] = {}

    for file in files:
        raw_df = await _read_csv(file)

        # Clean BEFORE storing, so the registry only ever holds tidy data.
        clean_df, report = data_cleaner.clean(raw_df)

        # One call stores the cleaned DataFrame AND its extracted schema.
        record = registry.register(session_id, file.filename, clean_df)

        # Short summary (for the chat UI's file list), including what we cleaned.
        tables.append(
            TableSummary(
                table_id=record.table_id,
                filename=record.filename,
                row_count=int(clean_df.shape[0]),   # shape = (rows, columns)
                column_count=int(clean_df.shape[1]),
                columns=[str(c) for c in clean_df.columns],
                cleaning_report=report,
            )
        )

        # The schema the registry just extracted and stored.
        schemas[record.table_id] = record.schema

        logger.info(
            "Registered table '%s' from %s (%d rows x %d cols)",
            record.table_id, file.filename, clean_df.shape[0], clean_df.shape[1],
        )

    return UploadResponse(session_id=session_id, tables=tables, schemas=schemas)


async def _read_csv(file: UploadFile) -> pd.DataFrame:
    """Validate one upload and parse it into a DataFrame, or raise HTTP 400."""

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail=f"'{file.filename}' is not a .csv file.",
        )

    # Read the whole uploaded file into memory as raw bytes.
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail=f"'{file.filename}' is empty.")

    try:
        # Wrap the bytes in a file-like buffer so pandas can read them as if
        # they were a file on disk.
        df = pd.read_csv(io.BytesIO(raw))
    except Exception as exc:  # malformed CSV, bad encoding, etc.
        raise HTTPException(
            status_code=400,
            detail=f"Could not parse '{file.filename}' as CSV: {exc}",
        )

    if df.empty:
        raise HTTPException(
            status_code=400,
            detail=f"'{file.filename}' has no data rows.",
        )

    return df
