# Chat-with-CSVs — Frontend

A simple React (Vite) UI for uploading CSVs and chatting with them. Renders
text answers and Plotly charts returned by the backend.

## Component structure

```
src/
├── main.jsx              # boots React into #root
├── App.jsx               # owns ALL shared state (sessionId, tables, messages)
├── api/client.js         # the only file that calls the backend
└── components/
    ├── FileUpload.jsx    # pick + upload CSVs
    ├── ChatWindow.jsx    # message list + input box
    ├── MessageBubble.jsx # one message (text and/or chart)
    └── ChartRenderer.jsx # wraps Plotly; draws plotly_json
```

**Data flow:** `App` holds state and passes data + callbacks down. Children
report events up (`onUploaded`, `onSend`). Only `api/client.js` touches the
network; only `ChartRenderer` knows about Plotly.

## Setup & run

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

The backend must be running at http://localhost:8000 (override with a `.env`
file: `VITE_API_URL=...`). The backend already allows the Vite dev origin via
CORS.

## How a question flows

1. `FileUpload` → `POST /upload` → backend returns `session_id` + table list.
2. `ChatWindow` → `App.handleSend` → `POST /chat` with `{ session_id, message }`.
3. Backend returns `{ response_type, text, chart }`.
4. `MessageBubble` shows `text`; if `chart` is present, `ChartRenderer` draws it.
