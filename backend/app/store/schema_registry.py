"""
Schema registry: the single source of truth for uploaded data.

WHY THIS FILE EXISTS
--------------------
Earlier, two things were separate:
  * file_store held the DataFrames.
  * schema_service computed a schema during upload, which we returned and
    then forgot.

But the upcoming /chat feature needs BOTH again, at different moments:
  * The LLM PLANNER needs the schema (column names + types) to decide what
    pandas operation answers the question.
  * The EXECUTOR then needs the actual DataFrame to run that operation.

The registry keeps them together so either can be fetched on demand. It is
the one place that "knows" everything about an uploaded table.

Data layout:
    _sessions = {
        session_id: {
            table_id: RegisteredTable(df=..., schema=..., filename=...)
        }
    }
"""

import re
import uuid
from dataclasses import dataclass, field

import pandas as pd

from app.models.upload import TableSchema
from app.services import schema_service


class TableNotFoundError(KeyError):
    """Raised when a requested table_id does not exist in a session."""


@dataclass
class RegisteredTable:
    """Everything we know about one uploaded CSV: its data AND its schema."""

    table_id: str
    filename: str
    df: pd.DataFrame = field(repr=False)  # repr=False: never dump the rows
    schema: TableSchema


class SchemaRegistry:
    """Holds every session's DataFrames and their extracted schemas in RAM."""

    def __init__(self) -> None:
        # session_id -> { table_id -> RegisteredTable }
        self._sessions: dict[str, dict[str, RegisteredTable]] = {}

    # --- sessions ---------------------------------------------------------

    def new_session(self) -> str:
        """Create an empty session and return its id."""
        session_id = uuid.uuid4().hex[:12]
        self._sessions[session_id] = {}
        return session_id

    def ensure_session(self, session_id: str | None) -> str:
        """Return an existing session id, or create one if none was given."""
        if session_id:
            self._sessions.setdefault(session_id, {})
            return session_id
        return self.new_session()

    # --- writing ----------------------------------------------------------

    def register(
        self, session_id: str, filename: str, df: pd.DataFrame
    ) -> RegisteredTable:
        """
        Store a DataFrame, extract+store its schema, and return the record.

        This is the only write path: a table and its schema always enter the
        registry together, so they can never drift apart.
        """
        tables = self._sessions.setdefault(session_id, {})
        table_id = self._make_unique_id(filename, existing=tables.keys())

        # Extract the schema now and keep it next to the DataFrame.
        schema = schema_service.extract_schema(table_id, df)

        record = RegisteredTable(
            table_id=table_id, filename=filename, df=df, schema=schema
        )
        tables[table_id] = record
        return record

    # --- reading (the helper methods you asked for) -----------------------

    def get_record(self, session_id: str, table_id: str) -> RegisteredTable:
        """Fetch the full record (df + schema), or raise TableNotFoundError."""
        try:
            return self._sessions[session_id][table_id]
        except KeyError:
            raise TableNotFoundError(
                f"Table '{table_id}' not found in session '{session_id}'."
            )

    def get_table(self, session_id: str, table_id: str) -> pd.DataFrame:
        """Return the DataFrame for a table (what the executor will run on)."""
        return self.get_record(session_id, table_id).df

    def get_schema(self, session_id: str, table_id: str) -> TableSchema:
        """Return the schema for one table (what the LLM planner will read)."""
        return self.get_record(session_id, table_id).schema

    def get_all_schemas(self, session_id: str) -> dict[str, TableSchema]:
        """
        Return every table's schema in a session, keyed by table_id.

        This is the exact bundle the LLM planner receives so it can reason
        across MULTIPLE CSVs at once (e.g. join sales with regions).
        """
        return {
            table_id: rec.schema
            for table_id, rec in self._sessions.get(session_id, {}).items()
        }

    def list_tables(self, session_id: str) -> list[RegisteredTable]:
        """All records uploaded in a session."""
        return list(self._sessions.get(session_id, {}).values())

    # --- helpers ----------------------------------------------------------

    @staticmethod
    def _make_unique_id(filename: str, existing) -> str:
        """Turn 'Sales 2024.csv' into 'sales_2024', de-duplicating if needed."""
        stem = filename.rsplit(".", 1)[0].lower()
        base = re.sub(r"[^a-z0-9]+", "_", stem).strip("_") or "table"
        candidate = base
        n = 2
        while candidate in existing:
            candidate = f"{base}_{n}"
            n += 1
        return candidate


# Module-level singleton: one shared registry for the whole app process.
_registry = SchemaRegistry()


def get_registry() -> SchemaRegistry:
    """Return the shared SchemaRegistry (via FastAPI Depends or directly)."""
    return _registry
