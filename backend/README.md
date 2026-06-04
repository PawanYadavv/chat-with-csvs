# Chat-with-CSVs — Backend

FastAPI backend for chatting with multiple CSV files. This is the **skeleton**:
only `GET /health` is implemented so far. Upload and chat come next.

## Folder structure

```
backend/
├── app/
│   ├── main.py              # Creates & assembles the FastAPI app (entry point)
│   ├── api/                 # HTTP layer — thin routers, one file per feature
│   │   └── routes_health.py # GET /health
│   ├── core/                # Cross-cutting concerns
│   │   ├── config.py        # Typed settings loaded from .env
│   │   └── logging.py       # Central logging setup
│   ├── services/            # Business logic (no HTTP here)
│   │   └── health_service.py
│   ├── models/              # Pydantic request/response shapes (API contract)
│   │   └── health.py
│   ├── llm/                 # (placeholder) OpenAI client + prompts — later
│   └── store/               # (placeholder) session & file storage — later
├── tests/
│   └── test_health.py
├── requirements.txt
├── .env.example             # Copy to .env and fill in
└── .gitignore
```

## The layering rule

**Routers handle HTTP. Services handle logic. Models define the data shapes.**
A request flows: `router → service → model → back out as JSON`. We follow this
even for `/health` so the pattern is set before the real features arrive.

## Setup & run

```bash
cd backend

# 1. Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
copy .env.example .env        # Windows  (cp on macOS/Linux)

# 4. Run the dev server (auto-reloads on code changes)
uvicorn app.main:app --reload
```

Then open:
- **API:** http://localhost:8000/health
- **Interactive docs (Swagger):** http://localhost:8000/docs
- **Alternative docs (ReDoc):** http://localhost:8000/redoc

## Run the test

```bash
pip install pytest httpx
pytest
```

## The /chat pipeline (now complete)

A question flows through five stages:

```
registry.get_all_schemas  →  llm_planner.plan  →  analysis_executor.run  →  response_builder.build
   (what data exists)         (what to compute)     (do the pandas)          (text + optional chart)
```

- `services/llm_planner.py` — schema + question → `QueryPlan` (OpenAI structured output).
- `services/analysis_executor.py` — runs sum / count / average / top_n on real DataFrames.
- `services/chart_builder.py` — turns results into Plotly JSON (line / bar / pie).
- `services/response_builder.py` — assembles the final text (+ chart) answer.
- `services/chat_service.py` — orchestrates all of the above with graceful errors.

`/chat` needs `OPENAI_API_KEY` in `.env`. Without it, the endpoint returns HTTP 503.

## Done

- `services/data_cleaner.py` — cleans data between parse and store (column names,
  duplicates, date inference, missing values), with a per-file cleaning report.
- React frontend — see [../frontend/](../frontend/).

## Possible next steps

- `filter` support in the query plan (conditions / date ranges).
- Multi-turn conversation history in the planner prompt (bonus).
- Dockerfiles + docker-compose (bonus).
```
