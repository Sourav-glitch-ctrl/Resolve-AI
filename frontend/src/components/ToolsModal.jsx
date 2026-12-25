import React, { useEffect, useState } from "react";
import { BookOpen, Globe, LoaderCircle, Trash2 } from "lucide-react";

export default function ToolsModal({
  api,
  initialTab = "tools",
  disableInsert,
  onInsertBrowserDetails,
}) {
  const [tab, setTab] = useState(initialTab);
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [deletingId, setDeletingId] = useState(null);

  useEffect(() => {
    if (tab !== "kb") return;
    let active = true;
    setLoading(true);
    setError("");
    api
      .listKnowledge()
      .then((data) => {
        if (active) setEntries(data || []);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [tab, api]);

  async function removeEntry(entryId) {
    setDeletingId(entryId);
    setError("");
    try {
      await api.deleteKnowledge(entryId);
      setEntries((prev) => prev.filter((item) => item.id !== entryId));
    } catch (err) {
      setError(err.message);
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <div className="tools-modal">
      <h2>Tools &amp; Knowledge Base</h2>

      <div className="modal-tabs" role="tablist" aria-label="Tools sections">
        <button
          type="button"
          role="tab"
          aria-selected={tab === "tools"}
          className={tab === "tools" ? "modal-tab active" : "modal-tab"}
          onClick={() => setTab("tools")}
        >
          <Globe />
          Diagnostics
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === "kb"}
          className={tab === "kb" ? "modal-tab active" : "modal-tab"}
          onClick={() => setTab("kb")}
        >
          <BookOpen />
          Knowledge Base
        </button>
      </div>

      {tab === "tools" ? (
        <div className="settings-panel">
          <h3>
            <Globe />
            Browser details
          </h3>
          <p>
            Insert your browser and system information into your message. Edit it
            before sending. Your question is saved and shared with the AI provider.
          </p>
          <button
            disabled={disableInsert}
            className="primary"
            onClick={onInsertBrowserDetails}
          >
            Insert into draft
          </button>
        </div>
      ) : (
        <div className="settings-panel">
          <p className="settings-hint">
            Verified solutions saved from your thumbs-up feedback and corrections
            are reused privately to improve your future answers.
          </p>

          {error && <p role="alert">{error}</p>}

          {loading ? (
            <div className="kb-loading">
              <LoaderCircle className="spin" />
              Loading saved solutions…
            </div>
          ) : !entries.length ? (
            <div className="kb-empty">
              <BookOpen />
              <p>
                No verified solutions saved yet. Mark an answer helpful or submit
                a correction to grow your Knowledge Base.
              </p>
            </div>
          ) : (
            <div className="kb-list">
              {entries.map((entry) => (
                <div className="kb-item" key={entry.id}>
                  <div className="kb-item-head">
                    <b>{entry.title}</b>
                    <button
                      type="button"
                      className="icon danger-icon"
                      aria-label="Remove from Knowledge Base"
                      disabled={deletingId === entry.id}
                      onClick={() => removeEntry(entry.id)}
                    >
                      {deletingId === entry.id ? (
                        <LoaderCircle className="spin" />
                      ) : (
                        <Trash2 />
                      )}
                    </button>
                  </div>
                  <p className="kb-solution">
                    {(entry.solution || "").slice(0, 220)}
                    {(entry.solution || "").length > 220 ? "…" : ""}
                  </p>
                  {entry.labels?.length > 0 && (
                    <div className="kb-tags">
                      {entry.labels.map((label) => (
                        <span key={label} className="meta-badge">
                          {label}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
