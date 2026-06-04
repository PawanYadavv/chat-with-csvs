"""
In-memory conversation history (for multi-turn chat).

WHY THIS FILE EXISTS
--------------------
To answer follow-ups like "now break it down by category", the LLM planner
needs to see the EARLIER turns of the conversation. This store keeps a short
rolling history per session, so the planner can resolve references like "it"
or "that" against what was asked before.

Kept separate from the schema registry on purpose: the registry holds DATA,
this holds the CONVERSATION. Both are keyed by session_id.
"""

from collections import defaultdict


class ConversationStore:
    """Holds a rolling window of recent chat turns per session."""

    def __init__(self, max_turns: int = 6) -> None:
        # session_id -> list of {"role": "user"|"assistant", "content": str}
        self._history: dict[str, list[dict[str, str]]] = defaultdict(list)
        self._max_messages = max_turns * 2  # a turn = 1 user + 1 assistant

    def append(self, session_id: str, role: str, content: str) -> None:
        """Record one message, trimming to the most recent window."""
        messages = self._history[session_id]
        messages.append({"role": role, "content": content})
        # Keep only the latest messages so the prompt stays small.
        if len(messages) > self._max_messages:
            self._history[session_id] = messages[-self._max_messages:]

    def get(self, session_id: str) -> list[dict[str, str]]:
        """Return a copy of the recent history for a session."""
        return list(self._history.get(session_id, []))

    def clear(self, session_id: str) -> None:
        """Forget a session's history."""
        self._history.pop(session_id, None)


# Module-level singleton: one shared history store for the whole app process.
_store = ConversationStore()


def get_conversation_store() -> ConversationStore:
    """Return the shared ConversationStore."""
    return _store
