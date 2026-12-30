import { useEffect, useState } from "react";

type View = "overlay" | "settings";

const busyStates = new Set(["recording", "processing", "transcribing", "cleaning"]);

export default function App() {
  const [state, setState] = useState("idle");
  const [status, setStatus] = useState("Ready");
  const [result, setResult] = useState("");
  const [error, setError] = useState("");
  const [view, setView] = useState<View>("overlay");
  const [model, setModel] = useState("");
  const [keepAlive, setKeepAlive] = useState("5m");
  const [autoType, setAutoType] = useState(true);

  useEffect(() => window.yapScribe.onWorkerEvent((message) => {
    if (message.type === "state") {
      setState(message.state);
      setStatus(message.status);
    } else if (message.type === "result") {
      setResult(message.text);
      setError("");
    } else if (message.type === "error") {
      setError(message.message);
    } else if (message.type === "preferences") {
      setModel(message.model);
      setKeepAlive(message.keep_alive);
      setAutoType(message.auto_type);
    }
  }), []);

  const busy = busyStates.has(state);
  const toggleRecording = () => {
    setError("");
    window.yapScribe.sendWorkerCommand({
      command: state === "recording" ? "stop_recording" : "start_recording",
    });
  };

  const savePreferences = () => {
    window.yapScribe.sendWorkerCommand({
      command: "preferences",
      model,
      keep_alive: keepAlive,
      auto_type: autoType,
    });
    setView("overlay");
  };

  if (view === "settings") {
    return (
      <main className="panel settings-panel">
        <header className="panel-header drag-region">
          <div>
            <p className="eyebrow">YAP SCRIBE</p>
            <h1>Settings</h1>
          </div>
          <button className="icon-button no-drag" onClick={() => setView("overlay")} aria-label="Close settings">×</button>
        </header>

        <label>
          Cleanup model
          <input value={model} onChange={(event) => setModel(event.target.value)} placeholder="qwen3:1.7b" />
        </label>
        <label>
          Keep model loaded
          <input value={keepAlive} onChange={(event) => setKeepAlive(event.target.value)} placeholder="5m, -1, or 0" />
          <span className="hint">Use -1 to keep it loaded indefinitely, or 0 to unload after each request.</span>
        </label>
        <label className="checkbox-row">
          <input type="checkbox" checked={autoType} onChange={(event) => setAutoType(event.target.checked)} />
          Automatically type completed text
        </label>

        <div className="settings-actions no-drag">
          <button className="secondary" onClick={() => window.yapScribe.resetPosition()}>Reset overlay position</button>
          <button className="primary" onClick={savePreferences}>Save settings</button>
        </div>
      </main>
    );
  }

  return (
    <main className={`panel overlay-panel ${state === "recording" ? "recording" : ""}`}>
      <header className="panel-header drag-region">
        <div className="brand-lockup">
          <span className={`status-dot ${state}`} />
          <div>
            <p className="eyebrow">YAP SCRIBE</p>
            <h1>{status}</h1>
          </div>
        </div>
        <div className="header-actions no-drag">
          <button className="icon-button" onClick={() => setView("settings")} aria-label="Open settings">⚙</button>
          <button className="icon-button" onClick={() => window.yapScribe.hideOverlay()} aria-label="Hide overlay">×</button>
        </div>
      </header>

      {error && <div className="error-message">{error}</div>}

      {result && (
        <textarea className="result" value={result} readOnly aria-label="Latest cleaned text" />
      )}

      <div className="actions no-drag">
        <button className={`primary record-button ${state === "recording" ? "stop" : ""}`} disabled={busy && state !== "recording"} onClick={toggleRecording}>
          <span>{state === "recording" ? "■" : "●"}</span>
          {state === "recording" ? "Stop recording" : "Start recording"}
        </button>
        {result && <button className="secondary" onClick={() => window.yapScribe.sendWorkerCommand({ command: "copy_latest" })}>Copy</button>}
        {result && <button className="secondary" onClick={() => window.yapScribe.sendWorkerCommand({ command: "type_latest" })}>Type</button>}
        {error && <button className="secondary" onClick={() => window.yapScribe.sendWorkerCommand({ command: "retry_cleanup" })}>Retry</button>}
      </div>

      <p className="footer-hint drag-region">Click to record · drag this panel to move it</p>
    </main>
  );
}
