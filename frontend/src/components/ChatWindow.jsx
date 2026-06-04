import { useEffect, useRef, useState } from "react";

import MessageBubble from "./MessageBubble.jsx";

// Shows the conversation and captures the next question. It owns only the
// text input; the message list comes from App via props.
export default function ChatWindow({ messages, loading, onSend }) {
  const [input, setInput] = useState("");
  const endRef = useRef(null);

  // Auto-scroll to the newest message whenever the list changes.
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  function submit(e) {
    e.preventDefault();
    const question = input.trim();
    if (!question) return;
    onSend(question);
    setInput("");
  }

  return (
    <div className="chat">
      <div className="messages">
        {messages.length === 0 && (
          <p className="empty">
            Upload CSVs and ask a question to get started.
          </p>
        )}
        {messages.map((m, i) => (
          <MessageBubble key={i} message={m} />
        ))}
        {loading && <div className="bubble assistant">Thinking…</div>}
        <div ref={endRef} />
      </div>

      <form className="composer" onSubmit={submit}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about your data…"
        />
        <button type="submit" disabled={loading}>
          Send
        </button>
      </form>
    </div>
  );
}
