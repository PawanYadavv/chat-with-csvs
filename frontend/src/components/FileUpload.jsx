import { useState } from "react";

import { uploadFiles } from "../api/client.js";

// Lets the user pick multiple CSVs and upload them. On success it reports the
// result up to App via onUploaded(). It only owns transient local UI state
// (the picked files, busy flag, error).
export default function FileUpload({ sessionId, onUploaded }) {
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  async function handleUpload() {
    if (files.length === 0) return;
    setBusy(true);
    setError(null);
    try {
      // Pass the existing sessionId so extra files attach to the same session.
      const data = await uploadFiles(files, sessionId);
      onUploaded(data);
      setFiles([]);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="upload">
      <input
        type="file"
        accept=".csv"
        multiple
        onChange={(e) => setFiles(Array.from(e.target.files))}
      />
      <button onClick={handleUpload} disabled={busy || files.length === 0}>
        {busy ? "Uploading…" : `Upload ${files.length || ""} CSV(s)`}
      </button>
      {error && <p className="error">{error}</p>}
    </div>
  );
}
