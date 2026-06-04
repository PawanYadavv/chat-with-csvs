"""
The /chat route.

WHY THIS FILE EXISTS
--------------------
The HTTP layer for the conversation feature. It receives a JSON body (parsed
into ChatRequest), injects the shared SchemaRegistry (so the pipeline can read
the session's data), and hands both to chat_service.

Stays thin: no pipeline logic here — that all lives in chat_service.
"""

from fastapi import APIRouter, Depends

from app.models.chat import ChatRequest, ChatResponse
from app.services import chat_service
from app.store.schema_registry import SchemaRegistry, get_registry

router = APIRouter(tags=["Chat"])


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Ask a question about the uploaded CSVs",
    description="Runs the full pipeline: schema -> LLM plan -> pandas -> "
    "text and/or chart. Requires that CSVs were uploaded in this session.",
)
def chat(
    request: ChatRequest,
    registry: SchemaRegistry = Depends(get_registry),
) -> ChatResponse:
    """Handle POST /chat by delegating to the chat service."""
    return chat_service.handle_chat(request, registry)
