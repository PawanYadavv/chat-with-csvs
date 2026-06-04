import { useState } from "react";

import FileUpload from "./components/FileUpload.jsx";
import ChatWindow from "./components/ChatWindow.jsx";
import { sendChat } from "./api/client.js";

// App is the "brain": it owns the shared state and passes data + callbacks
// down to the child components. Children stay simple and stateless-ish.
export default function App() {
  const [sessionId, setSessionId] = useState(null); // from /upload
  const [tables, setTables] = useState([]); // uploaded table summaries
  const [messages, setMessages] = useState([]); // chat history
  const [loading, setLoading] = useState(false); // waiting on /chat

  // FileUpload calls this when an upload succeeds.
  function handleUploaded(data) {
    setSessionId(data.session_id);
    setTables(data.tables);
    setMessages((prev) => [
      ...prev,
      {
        role: "system",
        text: `Uploaded ${data.tables.length} file(s). Ask me anything about your data.`,
      },
    ]);
  }

  // ChatWindow calls this when the user sends a question.
  async function handleSend(question) {
    if (!sessionId) {
      setMessages((prev) => [
        ...prev,
        { role: "system", text: "Please upload a CSV first." },
      ]);
      return;
    }

    setMessages((prev) => [...prev, { role: "user", text: question }]);
    setLoading(true);
    try {
      const resp = await sendChat(sessionId, question);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: resp.text, chart: resp.chart },
      ]);
    } catch (e) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: `Error: ${e.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <h1>Chat with CSVs</h1>
        <FileUpload sessionId={sessionId} onUploaded={handleUploaded} />

        {tables.length > 0 && (
          <div className="tables">
            <h3>Loaded tables</h3>
            <ul>
              {tables.map((t) => (
                <li key={t.table_id}>
                  <b>{t.table_id}</b> — {t.row_count}×{t.column_count}
                </li>
              ))}
            </ul>
          </div>
        )}
      </aside>

      <main className="main">
        <ChatWindow messages={messages} loading={loading} onSend={handleSend} />
      </main>
    </div>
  );
}
