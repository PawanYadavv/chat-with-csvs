"""
LLM query planner.

WHY THIS FILE EXISTS
--------------------
This turns a natural-language question + the data's schema into a structured
QueryPlan, by calling OpenAI with "structured outputs". It is the first real
step of the chat pipeline:

    schema  -->  [ llm_planner ]  -->  QueryPlan  -->  executor (next phase)

We deliberately send only the SCHEMA, never the CSV rows (see the README /
explanation). The model returns a QueryPlan object directly — the SDK validates
the JSON against our Pydantic model for us.
"""

from openai import OpenAI

from app.core.config import get_settings
from app.core.logging import get_logger
from app.llm.client import get_openai_client
from app.llm.prompts import PLANNER_SYSTEM_PROMPT, build_planner_user_message
from app.models.plan import QueryPlan
from app.models.upload import TableSchema

logger = get_logger(__name__)


class PlanningError(RuntimeError):
    """Raised when the LLM could not produce a usable plan."""


def plan(
    question: str,
    schemas: dict[str, TableSchema],
    history: list[dict[str, str]] | None = None,
    client: OpenAI | None = None,
) -> QueryPlan:
    """
    Ask the LLM how to answer `question` given the table `schemas`.

    `history` is the recent conversation (prior user/assistant messages), used
    so follow-up questions like "now break it down by category" make sense.
    `client` can be injected (e.g. a fake in tests); otherwise the shared
    OpenAI client is used.
    """
    client = client or get_openai_client()
    settings = get_settings()

    # system -> prior turns (for context) -> the current question.
    messages = [{"role": "system", "content": PLANNER_SYSTEM_PROMPT}]
    messages.extend(history or [])
    messages.append(
        {"role": "user", "content": build_planner_user_message(question, schemas)}
    )

    # `parse` is OpenAI's structured-output helper: we pass our Pydantic model
    # as response_format, and the SDK returns a validated QueryPlan instance.
    completion = client.chat.completions.parse(
        model=settings.openai_model,
        messages=messages,
        response_format=QueryPlan,
    )

    message = completion.choices[0].message

    # The model may "refuse" instead of answering; handle that explicitly.
    if getattr(message, "refusal", None):
        raise PlanningError(f"Model refused to plan: {message.refusal}")

    query_plan = message.parsed
    if query_plan is None:
        raise PlanningError("Model returned no parseable plan.")

    logger.info("Planned question %r -> %s", question, query_plan.model_dump())
    return query_plan
