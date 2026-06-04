# Chat-with-CSVs — Chat-Based Data Analysis on Multiple CSVs

A Proof of Concept that lets users **upload multiple CSV files and ask
questions about them in plain English**. The system answers with a natural-
language explanation, a chart, or both — choosing the format that best fits the
question.

> Example: upload `orders.csv`, `products.csv`, `reviews.csv` → ask
> *"Compare revenue against target by region as a bar chart"* → get a sentence
> **and** a Plotly bar chart, computed across two joined files.

---

## 1. Problem statement

Analysts often have several related CSV exports (orders, customers, products,
reviews…) and simple questions about them ("what's total revenue?", "which
products are top-rated?", "revenue by region?"). Answering each one normally
means writing pandas/SQL by hand.

This PoC removes that friction: a chat interface where natural-language
questions are turned into correct, data-grounded answers across **multiple**
CSVs at once — with charts when a picture helps.

---

## 2. How the system works

The core idea: **the LLM plans, pandas computes.** The language model never
sees raw data rows and never does arithmetic. It only sees each table's
*schema* (column names + types) and decides *what* to compute. Real pandas then
does the math. This keeps answers accurate and lets the system scale to large
files (the prompt size never grows with the data).

### The pipeline

```
Upload:   CSV ──read_csv──► CLEAN ──► Schema Registry (DataFrame + schema, in memory)

Question: question + schemas ──► [ LLM Planner ]  (OpenAI structured output)
                                       │  returns a QueryPlan (JSON):
                                       │  { tables, join_key, analysis_type,
                                       │    value_column, group_by, n,
                                       │    chart_required, chart_type }
                                       ▼
                                 [ Pandas Executor ]  ── runs sum/count/average/top_n
                                       │                 on the real DataFrame(s)
                                       ▼
                                 [ Response Builder ] ── text + optional Plotly chart
                                       ▼
                                  ChatResponse → React UI (bubble + <Plot>)
```

### Why this design

| Decision | Why |
|---|---|
| Send the **schema**, not rows, to the LLM | Accuracy (pandas does math), scale (constant prompt size), privacy (rows never leave the backend) |
| **Structured outputs** for the plan | OpenAI returns guaranteed-valid JSON matching our `QueryPlan` model — no fragile text parsing |
| **Fixed library** of operations (sum/count/average/top_n) | Safe and predictable — we never execute LLM-generated code |
| **Layered backend** (router → service → model) | Testable, modular, easy to extend |

A more detailed walkthrough lives in [backend/README.md](backend/README.md).

---

## 3. Features (mapped to requirements)

- **Multi-CSV upload** — upload many files at once; each is parsed, cleaned,
  and stored with its schema.
- **Cross-file queries** — questions that need two files are joined on a shared
  key the LLM identifies (e.g. revenue from `orders` vs `target` from `regions`).
- **Conversational interface** — ask in natural language; get text and/or charts.
- **Mixed responses** — the LLM decides text vs. chart per question.
- **Data cleaning** — runs automatically before storage (see below), with an
  auditable per-file report.
- **Frontend + backend over HTTP** — React (Vite) UI ↔ FastAPI JSON API.

### Data cleaning (runs on every upload)

1. **Normalize column names** — `" Total Revenue ($) "` → `total_revenue`.
2. **Remove duplicate rows** — so aggregates don't double-count.
3. **Infer & convert date columns** — text dates → real `datetime` (enables time grouping).
4. **Fill missing values** — numbers → median, text → `"Unknown"`.

Each upload returns a `cleaning_report` describing exactly what changed.

---

## 4. Tech stack & libraries (and why)

### Backend (Python)
| Library | Why |
|---|---|
| **FastAPI** | Modern async API framework; built-in validation + auto Swagger docs at `/docs` |
| **Uvicorn** | ASGI server that runs FastAPI |
| **Pydantic / pydantic-settings** | Typed request/response models and config; the whole API contract is Pydantic |
| **pandas** | Loads CSVs and performs all analysis (the actual math) |
| **openai** | LLM query planning via **structured outputs** (guaranteed JSON plans) |
| **python-multipart** | Lets FastAPI receive uploaded files |

### Frontend (JavaScript)
| Library | Why |
|---|---|
| **React** | Component-based UI |
| **Vite** | Fast dev server and build |
| **react-plotly.js / plotly.js** | Renders the Plotly JSON the backend produces (interactive charts for free) |

---

## 5. Project structure

```
.
├── backend/                  # FastAPI + pandas + OpenAI
│   ├── app/
│   │   ├── main.py           # app assembly (entry point)
│   │   ├── api/              # thin HTTP routers (health, upload, chat)
│   │   ├── core/             # config + logging
│   │   ├── services/         # business logic (cleaner, planner, executor, charts, ...)
│   │   ├── llm/              # OpenAI client + prompts
│   │   ├── models/           # Pydantic request/response shapes
│   │   └── store/            # in-memory schema registry (DataFrames + schemas)
│   ├── tests/                # 26 pytest tests (OpenAI mocked — free to run)
│   ├── sample_data/          # demo CSVs
│   ├── requirements.txt
│   └── run.ps1               # dev server with auto-reload
└── frontend/                 # React (Vite) UI
    └── src/
        ├── App.jsx           # holds all shared state
        ├── api/client.js     # the only file that calls the backend
        └── components/       # FileUpload, ChatWindow, MessageBubble, ChartRenderer
```

---

## 6. Setup & run

**Prerequisites:** Python 3.11+ (developed on 3.14), Node.js 18+, an OpenAI API key.

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows  (source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt

# configure secrets
copy .env.example .env            # cp on macOS/Linux
#   then edit .env and set OPENAI_API_KEY="sk-..."

uvicorn app.main:app --reload     # or, on Windows:  .\run.ps1
```
- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173.

### Or run everything with Docker (one command)
```bash
# from the project root; set your key first (PowerShell example):
$env:OPENAI_API_KEY = "sk-..."
docker compose up --build
```
- Frontend: http://localhost:5173
- Backend:  http://localhost:8000

`docker compose` reads `OPENAI_API_KEY` from your shell or a root `.env` file.

### Run the tests
```bash
cd backend
pip install pytest httpx
pytest                            # 26 tests; OpenAI is mocked, so no key/cost needed
```

### Questions to try (after uploading CSVs)
- "What is the total revenue?"
- "Average revenue per region"
- "Top 5 products by rating"
- "Revenue by region as a bar chart"
- "Compare revenue against target by region" *(joins two files)*

---

## 7. Evaluation strategy

*(Per the assignment, this describes how the system would be evaluated; the
existing `pytest` suite already implements the deterministic parts.)*

### a. Validating the accuracy of AI-generated insights
Accuracy splits into two independently testable layers:

1. **Plan correctness** — did the LLM choose the right table(s), columns,
   operation, and join key? The `meta` block in every `/chat` response exposes
   the plan (`analysis_type`, `table_ids`), so we can build a **golden set** of
   `question → expected plan` pairs and assert exact/near matches. This isolates
   LLM quality from computation.
2. **Computation correctness** — pandas is deterministic, so given a fixed plan
   and fixed data the result is verifiable against hand-computed ground truth.
   The current tests do exactly this (e.g. "average rating of Apple = 4.5").

Practical methods:
- A **curated benchmark** of questions with known answers on fixed sample data;
  measure plan-accuracy (exact match on tables/op/column) and answer-accuracy
  (numeric match within tolerance).
- **Regression suite** (already in `tests/`) that mocks the planner and runs the
  real executor, so logic changes can't silently break results.
- **LLM-as-judge** for the *phrasing* quality of natural-language answers
  (separate from numeric correctness).
- **Hallucination guard checks** — assert the executor rejects plans that
  reference non-existent columns (it already raises a clear error).

### b. Testing performance on large datasets
- The schema-only prompting means **LLM latency/cost stay constant** regardless
  of row count — the main scalability win. Verify this empirically.
- **Benchmark** upload+clean time and per-query latency at 10k / 100k / 1M / 10M
  rows; track peak memory (the registry holds DataFrames in RAM).
- **Identify bottlenecks** and mitigations: chunked CSV reading, dtype
  downcasting, Arrow-backed dtypes, or delegating heavy aggregation to DuckDB/
  Polars / a columnar engine for very large files.
- **Load/concurrency testing** (e.g. Locust) against the API to find throughput
  limits and validate the in-memory store under parallel sessions.

### c. Edge cases & robustness testing
- **Malformed input:** empty files, wrong delimiter/encoding, duplicate or
  blank headers, mixed-type columns, all-null columns. (Upload already returns
  HTTP 400 with a clear message for unparseable files.)
- **Ambiguous / unanswerable questions:** questions with no matching column, or
  needing operations outside the fixed set — assert graceful failure, not wrong
  numbers.
- **Multi-CSV pitfalls:** tables with no shared join key, mismatched keys.
- **External failures:** OpenAI unavailable / rate-limited (→ 502), missing API
  key (→ 503, already handled), chart build failure (→ degrades to text).
- **Numeric robustness:** NaN, infinities, extreme outliers, empty result sets.

---

## 8. Known limitations & scope (honest notes)

This is a PoC, so scope is deliberately bounded:
- **Fixed operation set** (sum, count, average, top_n). No `filter` yet, so
  questions implying a condition ("revenue in North only", "last 6 months")
  aggregate everything. Adding a `filter` field to the `QueryPlan` is the
  natural next step.
- **In-memory storage** — uploaded data lives in RAM and is lost on restart.
  Fine for a PoC; production would use Redis / object storage.

## 9. Bonus items (implemented)
- **Multi-turn conversation** ✅ — recent chat history is kept per session
  ([conversation_store.py](backend/app/store/conversation_store.py)) and passed
  to the planner, so follow-ups like *"now break it down by category"* work.
- **Dockerfiles + docker-compose** ✅ — backend and frontend each have a
  `Dockerfile`; `docker compose up --build` runs the whole stack.
