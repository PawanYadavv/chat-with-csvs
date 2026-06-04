"""
Prompt templates for the query planner.

WHY THIS FILE EXISTS
--------------------
Keeping all prompt text in one place (not scattered through service code)
makes prompts easy to read, tweak, and version. This file has two parts:
  * PLANNER_SYSTEM_PROMPT - the instructions that define the planner's job.
  * build_planner_user_message() - injects the schema + question for one call.
"""

from app.models.upload import TableSchema

PLANNER_SYSTEM_PROMPT = """\
You are a data-analysis query planner. You are given the SCHEMAS of one or more
uploaded tables (their columns and types) and a user's question in plain English.

Your job is NOT to compute the answer. Your job is to decide HOW it should be
computed, and return a plan.

Follow these rules:
1. tables: pick the FEWEST table_ids needed to answer the question. Only include
   a table if the question genuinely needs one of its columns.
2. join_key: if you pick more than one table, choose a single column name that
   exists in ALL chosen tables to join them on (commonly an id like
   'product_id'). If only one table is needed, set join_key to null.
3. analysis_type: choose exactly one of:
     - 'sum'     : add up a numeric column.
     - 'count'   : count rows.
     - 'average' : mean of a numeric column.
     - 'top_n'   : the highest-ranked rows by a numeric column.
4. value_column: the NUMERIC column to aggregate (for sum/average/top_n). For a
   plain 'count' of rows, set value_column to null.
5. group_by: the column to break the result down by (e.g. per product, per
   region). Set to null to compute a single overall value for everything.
6. n: for 'top_n', how many to return (e.g. 5). Null for the other types.
7. chart_required: true only when a visual (trend, comparison across categories,
   distribution) communicates better than a sentence; false for a single number
   or a short factual answer.
8. chart_type: when chart_required is true, choose 'line' (a trend or ordered
   sequence, e.g. over time), 'bar' (compare values across categories), or 'pie'
   (a category's share of a whole). Set to null when chart_required is false.

Only use column and table names that appear in the provided schema. Never invent
columns that are not listed.

If earlier conversation turns are present, use them to resolve follow-up
questions: e.g. "now break it down by category" means repeat the previous
analysis but add the relevant group_by.
"""


def _format_schemas(schemas: dict[str, TableSchema]) -> str:
    """Render the schemas as a compact, readable block for the prompt."""
    lines: list[str] = []
    for table_id, schema in schemas.items():
        cols = ", ".join(f"{c.name} ({c.dtype})" for c in schema.columns)
        lines.append(f"- {table_id}: {cols}")
    return "\n".join(lines)


def build_planner_user_message(
    question: str, schemas: dict[str, TableSchema]
) -> str:
    """Combine the available schemas and the user's question into one message."""
    return (
        "AVAILABLE TABLES AND COLUMNS:\n"
        f"{_format_schemas(schemas)}\n\n"
        f"USER QUESTION:\n{question}"
    )
