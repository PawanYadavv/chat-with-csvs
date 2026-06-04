"""
Data cleaning service.

WHY THIS FILE EXISTS
--------------------
Raw CSVs are messy: inconsistent column names, blank cells, duplicate rows,
dates stored as text. If we analyze them as-is, results are wrong or the code
crashes. This service runs BETWEEN parsing and storage, so everything in the
registry is already analysis-ready.

Order matters and is deliberate:
    1. normalize column names   (so later steps reference clean names)
    2. remove duplicate rows     (before we compute on them)
    3. convert date columns      (before filling, so dates aren't filled as text)
    4. fill missing values       (last, once types are settled)

Returns the cleaned DataFrame AND a CleaningReport describing every change.
"""

import re
import warnings

import pandas as pd

from app.core.logging import get_logger
from app.models.cleaning import CleaningReport

logger = get_logger(__name__)

# A column is treated as dates only if at least this fraction of its non-null
# values parse as dates — high, to avoid misfiring on id/zip/text columns.
_DATE_PARSE_THRESHOLD = 0.9


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean a raw DataFrame and return (cleaned_df, report)."""
    original_rows, original_columns = df.shape
    df = df.copy()  # never mutate the caller's DataFrame

    renamed = _normalize_columns(df)
    duplicates_removed = _drop_duplicates(df)
    date_columns = _convert_dates(df)
    missing_filled = _fill_missing(df)

    report = CleaningReport(
        original_rows=int(original_rows),
        original_columns=int(original_columns),
        duplicates_removed=duplicates_removed,
        missing_values_filled=missing_filled,
        columns_renamed=renamed,
        date_columns_converted=date_columns,
        final_rows=int(df.shape[0]),
        final_columns=int(df.shape[1]),
    )
    logger.info("Cleaning report: %s", report.model_dump())
    return df, report


# ---------------------------------------------------------------------------
# 1. Normalize column names
# ---------------------------------------------------------------------------

def _normalize_columns(df: pd.DataFrame) -> dict[str, str]:
    """Lowercase, trim, and snake_case headers; de-duplicate collisions."""
    renamed: dict[str, str] = {}
    counts: dict[str, int] = {}
    final: list[str] = []

    for original in df.columns:
        base = _normalize_name(str(original))
        if base in counts:                 # two headers normalized to the same name
            counts[base] += 1
            name = f"{base}_{counts[base]}"
        else:
            counts[base] = 0
            name = base
        final.append(name)
        if name != str(original):
            renamed[str(original)] = name

    df.columns = final
    return renamed


def _normalize_name(name: str) -> str:
    """'  Total Revenue ($) ' -> 'total_revenue'."""
    name = name.strip().lower()
    name = re.sub(r"[^\w]+", "_", name)   # non-word chars -> underscore
    name = re.sub(r"_+", "_", name).strip("_")
    return name or "column"


# ---------------------------------------------------------------------------
# 2. Remove duplicate rows
# ---------------------------------------------------------------------------

def _drop_duplicates(df: pd.DataFrame) -> int:
    """Drop fully-identical rows in place; return how many were removed."""
    before = len(df)
    df.drop_duplicates(inplace=True, ignore_index=True)
    return before - len(df)


# ---------------------------------------------------------------------------
# 3. Infer and convert date columns
# ---------------------------------------------------------------------------

def _convert_dates(df: pd.DataFrame) -> list[str]:
    """Convert text columns that are really dates into datetime columns."""
    converted: list[str] = []

    for col in df.columns:
        if df[col].dtype != object:        # only text columns are candidates
            continue
        series = df[col]
        non_null = series.dropna()
        if non_null.empty or _looks_numeric(non_null):
            continue                       # skip ids/zips/phone-like columns

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # silence "could not infer format"
            parsed = pd.to_datetime(series, errors="coerce")

        success_ratio = parsed.notna().sum() / len(non_null)
        if success_ratio >= _DATE_PARSE_THRESHOLD:
            df[col] = parsed
            converted.append(col)

    return converted


def _looks_numeric(series: pd.Series) -> bool:
    """True if the sampled values are plain numbers (so NOT dates)."""
    sample = series.astype(str).head(20)
    return all(re.fullmatch(r"\d+(\.\d+)?", v.strip()) for v in sample)


# ---------------------------------------------------------------------------
# 4. Handle missing values
# ---------------------------------------------------------------------------

def _fill_missing(df: pd.DataFrame) -> int:
    """Fill blanks: numbers -> median, text -> 'Unknown'. Return count filled."""
    filled = 0

    for col in df.columns:
        missing = int(df[col].isna().sum())
        if missing == 0:
            continue

        if pd.api.types.is_numeric_dtype(df[col]):
            median = df[col].median()
            if pd.isna(median):            # entire column is empty -> can't fill
                continue
            df[col] = df[col].fillna(median)
            filled += missing
        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            continue                       # leave missing dates as NaT (don't invent)
        else:
            df[col] = df[col].fillna("Unknown")
            filled += missing

    return filled
