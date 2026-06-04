"""
Chat orchestration — the full pipeline.

WHY THIS FILE EXISTS
--------------------
This is where every component finally comes together. One question flows
through all five stages:

    registry.get_all_schemas   (what data exists)
        -> llm_planner.plan     (what to compute)
        -> analysis_executor    (do the pandas)
        -> response_builder     (text + optional chart)

Each stage can fail in its own way, so this service also translates those
failures into clear HTTP errors for the frontend.
"""

from fastapi import HTTPException

from app.core.logging import get_logger
from app.llm.client import MissingAPIKeyError
from app.models.chat import ChatMeta, ChatRequest, ChatResponse
from app.services import analysis_executor, llm_planner, response_builder
from app.services.analysis_executor import ExecutionError
from app.services.llm_planner import PlanningError
from app.store.conversation_store import get_conversation_store
from app.store.schema_registry import SchemaRegistry, TableNotFoundError

logger = get_logger(__name__)


def handle_chat(request: ChatRequest, registry: SchemaRegistry) -> ChatResponse:
    """Run a question through the planner, executor, and response builder."""

    # Stage 0: what data does this session have?
    schemas = registry.get_all_schemas(request.session_id)
    if not schemas:
        return _no_data_response(request)

    logger.info(
        "Chat session=%s message=%r tables=%s",
        request.session_id, request.message, list(schemas),
    )

    # If the user named specific tables, narrow the schemas we plan over.
    if request.table_ids:
        schemas = {tid: schemas[tid] for tid in request.table_ids if tid in schemas}
        if not schemas:
            raise HTTPException(400, detail="None of the requested table_ids exist.")

    # Pull recent conversation so the planner can resolve follow-up questions.
    conversations = get_conversation_store()
    history = conversations.get(request.session_id)

    # Stage 1: ask the LLM HOW to answer (schema + history in, plan out).
    try:
        plan = llm_planner.plan(request.message, schemas, history=history)
    except MissingAPIKeyError as exc:
        raise HTTPException(503, detail=str(exc))            # server not configured
    except PlanningError as exc:
        raise HTTPException(502, detail=f"Planning failed: {exc}")

    # Stage 2: run the plan on the real DataFrames (pandas does the math).
    try:
        result = analysis_executor.run(plan, request.session_id, registry)
    except (ExecutionError, TableNotFoundError) as exc:
        raise HTTPException(
            400, detail=f"Could not answer that with the uploaded data: {exc}"
        )

    # Stage 3: assemble the final text (+ chart) answer.
    response = response_builder.build(request.message, plan, result)

    # Record this turn so the NEXT question has context.
    conversations.append(request.session_id, "user", request.message)
    conversations.append(request.session_id, "assistant", response.text or "")

    return response


def _no_data_response(request: ChatRequest) -> ChatResponse:
    """Friendly answer when the session has no uploaded tables yet."""
    return ChatResponse(
        response_type="text",
        text="I don't see any uploaded data for this session yet. "
        "Please upload one or more CSV files first.",
        chart=None,
        meta=ChatMeta(
            received_message=request.message,
            table_ids=None,
            analysis_type=None,
            note="No tables in session.",
        ),
    )
