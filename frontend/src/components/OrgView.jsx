import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  BarChart3,
  BookOpen,
  Check,
  Copy,
  FileText,
  FolderSync,
  GitBranch,
  HardDrive,
  LoaderCircle,
  Plug,
  Plus,
  RefreshCw,
  ShieldCheck,
  Trash2,
  Upload,
  UserPlus,
  Users,
} from "lucide-react";

const PROVIDER_META = {
  google_drive: {
    label: "Google Drive",
    desc: "Sync Google Docs, Sheets, PDFs, DOCX, CSV, and TXT files from a Drive folder.",
    Icon: HardDrive,
  },
  github: {
    label: "GitHub",
    desc: "Import issues and discussion comments from a private or public repository.",
    Icon: GitBranch,
  },
  jira: {
    label: "Jira",
    desc: "Sync Jira Cloud issues, resolutions, and comments into your org Knowledge Base.",
    Icon: FolderSync,
  },
};

export default function OrgView({
  api,
  org,
  currentUserId,
  activeTab = "knowledge",
  onTabChange,
  onBackToChat,
  onOrgUpdated,
  onOrgDeleted,
}) {
  const isAdmin = org.role === "admin";
  const tab =
    !isAdmin && (activeTab === "dashboard" || activeTab === "integrations")
      ? "knowledge"
      : activeTab;

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  // Knowledge (22C + 22D)
  const [docs, setDocs] = useState([]);
  const [docsLoading, setDocsLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef(null);
  const [manualOpen, setManualOpen] = useState(false);
  const [manualTitle, setManualTitle] = useState("");
  const [manualProblem, setManualProblem] = useState("");
  const [manualSolution, setManualSolution] = useState("");
  const [manualLabels, setManualLabels] = useState("");

  // Escalations (22G)
  const [escalations, setEscalations] = useState([]);
  const [escLoading, setEscLoading] = useState(false);
  const [escDrafts, setEscDrafts] = useState({});
  const [escSavingId, setEscSavingId] = useState(null);

  // Members & org settings (22A + 22B)
  const [members, setMembers] = useState([]);
  const [membersLoading, setMembersLoading] = useState(false);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState("employee");
  const [copiedCode, setCopiedCode] = useState(false);
  const [orgEditName, setOrgEditName] = useState(org.name || "");
  const [orgEditDesc, setOrgEditDesc] = useState(org.description || "");
  const [orgEditEmail, setOrgEditEmail] = useState(org.it_support_email || "");

  // Integrations (22E + 22F)
  const [integrations, setIntegrations] = useState([]);
  const [intLoading, setIntLoading] = useState(false);
  const [intForms, setIntForms] = useState({});
  const [intBusy, setIntBusy] = useState("");

  // Analytics (22H)
  const [analytics, setAnalytics] = useState(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);

  function notify(msg) {
    setError("");
    setSuccess(msg);
    setTimeout(() => setSuccess((c) => (c === msg ? "" : c)), 3200);
  }

  useEffect(() => {
    setOrgEditName(org.name || "");
    setOrgEditDesc(org.description || "");
    setOrgEditEmail(org.it_support_email || "");
  }, [org.id, org.name, org.description, org.it_support_email]);

  useEffect(() => {
    setError("");
    if (tab === "knowledge") loadDocs();
    else if (tab === "escalations") {
      loadEscalations();
      if (isAdmin) loadMembers();
    } else if (tab === "members") loadMembers();
    else if (tab === "integrations" && isAdmin) loadIntegrations();
    else if (tab === "dashboard" && isAdmin) loadAnalytics();
  }, [tab, org.id]);

  async function loadDocs() {
    setDocsLoading(true);
    try {
      setDocs((await api.listOrgKnowledge(org.id)) || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setDocsLoading(false);
    }
  }

  async function loadEscalations() {
    setEscLoading(true);
    try {
      const list = (await api.listOrgEscalations(org.id)) || [];
      setEscalations(list);
      const nextDrafts = {};
      for (const e of list) {
        nextDrafts[e.id] = {
          status: e.status,
          priority: e.priority,
          assigned_to: e.assigned_to ?? "",
          resolution_notes: e.resolution_notes || "",
          save_resolution_to_kb: e.save_resolution_to_kb !== false,
        };
      }
      setEscDrafts(nextDrafts);
    } catch (err) {
      setError(err.message);
    } finally {
      setEscLoading(false);
    }
  }

  async function loadMembers() {
    setMembersLoading(true);
    try {
      setMembers((await api.listOrgMembers(org.id)) || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setMembersLoading(false);
    }
  }

  async function loadIntegrations() {
    setIntLoading(true);
    try {
      const list = (await api.listOrgIntegrations(org.id)) || [];
      setIntegrations(list);
      const forms = {};
      for (const item of list) {
        forms[item.provider] = {
          enabled: item.enabled,
          config: { ...(item.config || {}) },
          credentials: {},
        };
      }
      setIntForms(forms);
    } catch (err) {
      setError(err.message);
    } finally {
      setIntLoading(false);
    }
  }

  async function loadAnalytics() {
    setAnalyticsLoading(true);
    try {
      setAnalytics(await api.getOrgAnalytics(org.id));
    } catch (err) {
      setError(err.message);
    } finally {
      setAnalyticsLoading(false);
    }
  }

  async function refreshOrgMeta() {
    try {
      const updated = await api.getOrganization(org.id);
      onOrgUpdated?.(updated);
    } catch {
      // Ignore refresh error
    }
  }

  async function handleFileUpload(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setUploading(true);
    setError("");
    try {
      const res = await api.uploadOrgDocument(org.id, file);
      notify(`Ingested "${res.document_name}" (${res.chunk_count} chunk(s)).`);
      await loadDocs();
      await refreshOrgMeta();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleAddManual(e) {
    e.preventDefault();
    setUploading(true);
    setError("");
    try {
      await api.addManualOrgKnowledge(org.id, {
        title: manualTitle.trim(),
        problem: manualProblem.trim(),
        solution: manualSolution.trim(),
        labels: manualLabels
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setManualTitle("");
      setManualProblem("");
      setManualSolution("");
      setManualLabels("");
      setManualOpen(false);
      notify("Verified company solution added.");
      await loadDocs();
      await refreshOrgMeta();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleDeleteDoc(docId) {
    setError("");
    try {
      await api.deleteOrgDocument(org.id, docId);
      setDocs((prev) => prev.filter((d) => d.document_id !== docId));
      notify("Document removed from Knowledge Base.");
      await refreshOrgMeta();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleSaveEscalation(escId) {
    const d = escDrafts[escId];
    if (!d) return;
    setEscSavingId(escId);
    setError("");
    try {
      const updated = await api.updateOrgEscalation(org.id, escId, {
        status: d.status,
        priority: d.priority,
        assigned_to: d.assigned_to ? Number(d.assigned_to) : null,
        resolution_notes: d.resolution_notes || null,
        save_resolution_to_kb: d.save_resolution_to_kb,
      });
      setEscalations((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item))
      );
      notify(
        d.status === "resolved" && d.save_resolution_to_kb && d.resolution_notes.trim()
          ? "Escalation resolved & saved to Org KB."
          : "Escalation updated."
      );
      await refreshOrgMeta();
    } catch (err) {
      setError(err.message);
    } finally {
      setEscSavingId(null);
    }
  }

  async function handleAddMember(e) {
    e.preventDefault();
    setError("");
    try {
      const added = await api.addOrgMember(org.id, inviteEmail.trim(), inviteRole);
      setMembers((prev) => [...prev, added]);
      setInviteEmail("");
      notify(`Added ${added.email} as ${added.role}.`);
      await refreshOrgMeta();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleRoleChange(memberId, role) {
    setError("");
    try {
      const updated = await api.updateOrgMemberRole(org.id, memberId, role);
      setMembers((prev) =>
        prev.map((m) => (m.id === updated.id ? { ...m, role: updated.role } : m))
      );
      notify("Member role updated.");
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleRemoveMember(member) {
    setError("");
    try {
      await api.removeOrgMember(org.id, member.id);
      if (member.user_id === currentUserId) {
        onOrgDeleted?.(org.id);
        return;
      }
      setMembers((prev) => prev.filter((m) => m.id !== member.id));
      notify("Member removed.");
      await refreshOrgMeta();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleUpdateOrg(e) {
    e.preventDefault();
    setError("");
    try {
      const updated = await api.updateOrganization(org.id, {
        name: orgEditName.trim(),
        description: orgEditDesc.trim() || null,
        it_support_email: orgEditEmail.trim() || null,
      });
      onOrgUpdated?.(updated);
      notify("Organization settings saved.");
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleRegenerateInvite() {
    setError("");
    try {
      const updated = await api.updateOrganization(org.id, {
        regenerate_invite_code: true,
      });
      onOrgUpdated?.(updated);
      notify("New invite code generated.");
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDeleteOrg() {
    if (!window.confirm(`Permanently delete "${org.name}" and all its data?`)) return;
    setError("");
    try {
      await api.deleteOrganization(org.id);
      onOrgDeleted?.(org.id);
    } catch (err) {
      setError(err.message);
    }
  }

  function patchIntField(provider, section, key, value) {
    setIntForms((prev) => ({
      ...prev,
      [provider]: {
        ...(prev[provider] || { enabled: true, config: {}, credentials: {} }),
        [section]: {
          ...((prev[provider] || {})[section] || {}),
          [key]: value,
        },
      },
    }));
  }

  async function handleSaveIntegration(provider) {
    const form = intForms[provider] || { enabled: true, config: {}, credentials: {} };
    setIntBusy(`save:${provider}`);
    setError("");
    try {
      const saved = await api.saveOrgIntegration(org.id, provider, {
        enabled: form.enabled,
        config: form.config,
        credentials: Object.keys(form.credentials || {}).length ? form.credentials : null,
      });
      setIntegrations((prev) =>
        prev.map((item) => (item.provider === provider ? saved : item))
      );
      setIntForms((prev) => ({
        ...prev,
        [provider]: {
          enabled: saved.enabled,
          config: { ...(saved.config || {}) },
          credentials: {},
        },
      }));
      notify(`${PROVIDER_META[provider].label} settings saved (credentials encrypted).`);
    } catch (err) {
      setError(err.message);
    } finally {
      setIntBusy("");
    }
  }

  async function handleSyncIntegration(provider) {
    setIntBusy(`sync:${provider}`);
    setError("");
    try {
      const res = await api.syncOrgIntegration(org.id, provider);
      if (res.integration) {
        setIntegrations((prev) =>
          prev.map((item) => (item.provider === provider ? res.integration : item))
        );
      }
      if (res.status === "error") {
        setError(res.message || "Sync failed.");
      } else {
        notify(res.message || "Sync complete.");
        await refreshOrgMeta();
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setIntBusy("");
    }
  }

  async function handleDisconnectIntegration(provider) {
    setIntBusy(`del:${provider}`);
    setError("");
    try {
      await api.deleteOrgIntegration(org.id, provider);
      await loadIntegrations();
      notify(`${PROVIDER_META[provider].label} disconnected.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setIntBusy("");
    }
  }

  const maxTrend = Math.max(
    1,
    ...(analytics?.daily_trend?.map((d) => d.count) || [1])
  );

  return (
    <div className="org-view">
      <div className="org-view-head">
        <div>
          <h1>{org.name}</h1>
          <p>
            Organization workspace · {isAdmin ? "Administrator" : "Employee"}
            {org.it_support_email ? ` · ${org.it_support_email}` : ""}
          </p>
        </div>
        <button type="button" onClick={onBackToChat}>
          <ArrowLeft /> Back to chat
        </button>
      </div>

      <div className="org-subnav" role="tablist">
        {isAdmin && (
          <button
            type="button"
            role="tab"
            aria-selected={tab === "dashboard"}
            className={tab === "dashboard" ? "org-subtab active" : "org-subtab"}
            onClick={() => onTabChange("dashboard")}
          >
            <BarChart3 /> Dashboard
          </button>
        )}
        <button
          type="button"
          role="tab"
          aria-selected={tab === "knowledge"}
          className={tab === "knowledge" ? "org-subtab active" : "org-subtab"}
          onClick={() => onTabChange("knowledge")}
        >
          <BookOpen /> Knowledge
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === "escalations"}
          className={tab === "escalations" ? "org-subtab active" : "org-subtab"}
          onClick={() => onTabChange("escalations")}
        >
          <AlertTriangle /> Escalations
        </button>
        {isAdmin && (
          <button
            type="button"
            role="tab"
            aria-selected={tab === "integrations"}
            className={tab === "integrations" ? "org-subtab active" : "org-subtab"}
            onClick={() => onTabChange("integrations")}
          >
            <Plug /> Integrations
          </button>
        )}
        <button
          type="button"
          role="tab"
          aria-selected={tab === "members"}
          className={tab === "members" ? "org-subtab active" : "org-subtab"}
          onClick={() => onTabChange("members")}
        >
          <Users /> Members
        </button>
      </div>

      {error && <p role="alert">{error}</p>}
      {success && (
        <p className="success-msg">
          <Check /> {success}
        </p>
      )}

      {/* 22H: Admin Dashboard & Analytics */}
      {tab === "dashboard" && isAdmin && (
        <div className="org-panel">
          {analyticsLoading ? (
            <div className="kb-loading">
              <LoaderCircle className="spin" /> Loading analytics…
            </div>
          ) : analytics ? (
            <>
              <div className="kpi-grid">
                <div className="kpi-card">
                  <small>Total Tickets</small>
                  <b>{analytics.overview.total_tickets}</b>
                </div>
                <div className="kpi-card">
                  <small>KB-Grounded</small>
                  <b>{analytics.overview.kb_grounded_rate}%</b>
                </div>
                <div className="kpi-card">
                  <small>Helpful Rate</small>
                  <b>
                    {analytics.overview.satisfaction_rate !== null
                      ? `${analytics.overview.satisfaction_rate}%`
                      : "—"}
                  </b>
                </div>
                <div className="kpi-card">
                  <small>Open Escalations</small>
                  <b>{analytics.overview.open_escalations}</b>
                </div>
                <div className="kpi-card">
                  <small>Members</small>
                  <b>{analytics.overview.member_count}</b>
                </div>
                <div className="kpi-card">
                  <small>KB Documents</small>
                  <b>{analytics.overview.kb_document_count}</b>
                </div>
              </div>

              <div className="analytics-card">
                <h4>14-Day Ticket Volume</h4>
                <div className="trend-chart">
                  {analytics.daily_trend.map((d) => (
                    <div
                      key={d.date}
                      className="trend-col"
                      title={`${d.label}: ${d.count}`}
                    >
                      <div
                        className="trend-bar"
                        style={{
                          height: `${Math.max(4, Math.round((d.count / maxTrend) * 100))}%`,
                          opacity: d.count > 0 ? 1 : 0.2,
                        }}
                      />
                      <span>{d.label.split(" ")[1]}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="analytics-split">
                <div className="analytics-card">
                  <h4>By Category</h4>
                  {!analytics.by_category.length ? (
                    <small>No tickets yet.</small>
                  ) : (
                    analytics.by_category.map((row) => (
                      <div key={row.label} className="breakdown-row">
                        <span>{row.label}</span>
                        <div className="breakdown-track">
                          <div
                            className="breakdown-fill"
                            style={{
                              width: `${Math.round(
                                (row.count / Math.max(1, analytics.overview.total_tickets)) * 100
                              )}%`,
                            }}
                          />
                        </div>
                        <b>{row.count}</b>
                      </div>
                    ))
                  )}
                </div>

                <div className="analytics-card">
                  <h4>KB Sources</h4>
                  {!analytics.kb_by_source.length ? (
                    <small>Upload docs or connect integrations to populate KB.</small>
                  ) : (
                    <div className="kb-tags flush">
                      {analytics.kb_by_source.map((s) => (
                        <span key={s.label} className="meta-badge">
                          {s.label}: {s.count}
                        </span>
                      ))}
                    </div>
                  )}

                  <h4 className="section-heading-spaced">Top Members</h4>
                  {analytics.top_members.slice(0, 5).map((m) => (
                    <div key={m.user_id} className="member-stat-row">
                      <span>{m.name}</span>
                      <small>{m.ticket_count} ticket(s)</small>
                    </div>
                  ))}
                </div>
              </div>
            </>
          ) : null}
        </div>
      )}

      {/* 22C + 22D: Org Knowledge & PDF/DOCX/CSV Ingestion */}
      {tab === "knowledge" && (
        <div className="org-panel">
          <p className="settings-hint">
            Knowledge indexed here is strictly isolated to <b>{org.name}</b>.
          </p>

          {isAdmin && (
            <div className="kb-upload-bar">
              <input
                ref={fileRef}
                type="file"
                accept=".pdf,.docx,.csv,.txt,.md"
                hidden
                onChange={handleFileUpload}
              />
              <button
                type="button"
                className="primary"
                disabled={uploading}
                onClick={() => fileRef.current?.click()}
              >
                {uploading ? <LoaderCircle className="spin" /> : <Upload />}
                Upload PDF, DOCX, CSV
              </button>
              <button
                type="button"
                disabled={uploading}
                onClick={() => setManualOpen((v) => !v)}
              >
                <Plus />
                Add verified solution
              </button>
            </div>
          )}

          {isAdmin && manualOpen && (
            <form className="feedback-drawer" onSubmit={handleAddManual}>
              <label>
                Title
                <input
                  type="text"
                  required
                  minLength={3}
                  maxLength={200}
                  value={manualTitle}
                  onChange={(e) => setManualTitle(e.target.value)}
                  placeholder="e.g. VPN error 720 on Windows 11"
                />
              </label>
              <label>
                Problem description (optional)
                <textarea
                  rows={2}
                  value={manualProblem}
                  onChange={(e) => setManualProblem(e.target.value)}
                />
              </label>
              <label>
                Verified solution
                <textarea
                  rows={3}
                  required
                  value={manualSolution}
                  onChange={(e) => setManualSolution(e.target.value)}
                />
              </label>
              <label>
                Labels (comma separated)
                <input
                  type="text"
                  value={manualLabels}
                  onChange={(e) => setManualLabels(e.target.value)}
                  placeholder="VPN, Windows, Network"
                />
              </label>
              <div className="feedback-drawer-actions">
                <button type="button" onClick={() => setManualOpen(false)}>
                  Cancel
                </button>
                <button type="submit" className="primary" disabled={uploading}>
                  Save solution
                </button>
              </div>
            </form>
          )}

          {docsLoading ? (
            <div className="kb-loading">
              <LoaderCircle className="spin" /> Loading organization docs…
            </div>
          ) : !docs.length ? (
            <div className="kb-empty">
              <FileText />
              <p>
                {isAdmin
                  ? "No documents indexed yet. Upload PDF, DOCX, or CSV files, add a verified fix, or sync Drive/GitHub/Jira."
                  : "No organization documentation has been added yet."}
              </p>
            </div>
          ) : (
            <div className="kb-list">
              {docs.map((doc) => (
                <div key={doc.document_id} className="kb-item">
                  <div className="kb-item-head">
                    <b>{doc.document_name}</b>
                    {isAdmin && (
                      <button
                        type="button"
                        className="icon danger-icon"
                        aria-label={`Delete ${doc.document_name}`}
                        onClick={() => handleDeleteDoc(doc.document_id)}
                      >
                        <Trash2 />
                      </button>
                    )}
                  </div>
                  <p className="kb-solution">{doc.preview}</p>
                  <div className="kb-tags">
                    <span className="meta-badge verified-kb">{doc.source_type}</span>
                    <span className="meta-badge">{doc.chunk_count} chunk(s)</span>
                    {doc.source_url && /^https?:\/\//i.test(doc.source_url) && (
                      <a
                        className="meta-badge"
                        href={doc.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        Open source
                      </a>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* 22G: Unresolved Ticket Escalations */}
      {tab === "escalations" && (
        <div className="org-panel">
          {escLoading ? (
            <div className="kb-loading">
              <LoaderCircle className="spin" /> Loading escalations…
            </div>
          ) : !escalations.length ? (
            <div className="kb-empty">
              <AlertTriangle />
              <p>
                No escalated tickets yet. Employees can escalate unresolved org
                conversations directly from chat.
              </p>
            </div>
          ) : (
            <div className="kb-list">
              {escalations.map((esc) => {
                const draft = escDrafts[esc.id] || {};
                return (
                  <div key={esc.id} className="kb-item">
                    <div className="kb-item-head">
                      <div>
                        <b>{esc.ticket_title}</b>
                        <small>
                          From {esc.requested_by_name} ({esc.requested_by_email})
                        </small>
                      </div>
                      <div className="kb-tags flush">
                        <span className={`meta-badge priority-${esc.priority}`}>
                          {esc.priority}
                        </span>
                        <span className="meta-badge">
                          {esc.status.replace("_", " ")}
                        </span>
                      </div>
                    </div>
                    <p className="kb-solution">
                      <b>Reason:</b> {esc.reason}
                    </p>

                    {isAdmin ? (
                      <div className="esc-controls">
                        <div className="esc-row">
                          <select
                            value={draft.status || esc.status}
                            onChange={(e) =>
                              setEscDrafts((prev) => ({
                                ...prev,
                                [esc.id]: { ...draft, status: e.target.value },
                              }))
                            }
                          >
                            <option value="open">Open</option>
                            <option value="in_progress">In Progress</option>
                            <option value="resolved">Resolved</option>
                            <option value="closed">Closed</option>
                          </select>
                          <select
                            value={draft.priority || esc.priority}
                            onChange={(e) =>
                              setEscDrafts((prev) => ({
                                ...prev,
                                [esc.id]: { ...draft, priority: e.target.value },
                              }))
                            }
                          >
                            <option value="low">Low</option>
                            <option value="medium">Medium</option>
                            <option value="high">High</option>
                            <option value="critical">Critical</option>
                          </select>
                          <select
                            value={draft.assigned_to ?? ""}
                            onChange={(e) =>
                              setEscDrafts((prev) => ({
                                ...prev,
                                [esc.id]: { ...draft, assigned_to: e.target.value },
                              }))
                            }
                          >
                            <option value="">Unassigned</option>
                            {members.map((m) => (
                              <option key={m.user_id} value={m.user_id}>
                                {m.name} ({m.role})
                              </option>
                            ))}
                          </select>
                        </div>
                        <textarea
                          rows={2}
                          placeholder="Add IT resolution notes (promoted to Org KB when resolved)…"
                          value={draft.resolution_notes || ""}
                          onChange={(e) =>
                            setEscDrafts((prev) => ({
                              ...prev,
                              [esc.id]: {
                                ...draft,
                                resolution_notes: e.target.value,
                              },
                            }))
                          }
                        />
                        <div className="esc-footer">
                          <label className="feedback-checkbox">
                            <input
                              type="checkbox"
                              checked={draft.save_resolution_to_kb !== false}
                              onChange={(e) =>
                                setEscDrafts((prev) => ({
                                  ...prev,
                                  [esc.id]: {
                                    ...draft,
                                    save_resolution_to_kb: e.target.checked,
                                  },
                                }))
                              }
                            />
                            <span>Save resolution to Org KB</span>
                          </label>
                          <button
                            type="button"
                            className="primary"
                            disabled={escSavingId === esc.id}
                            onClick={() => handleSaveEscalation(esc.id)}
                          >
                            {escSavingId === esc.id ? (
                              <LoaderCircle className="spin" />
                            ) : (
                              "Update"
                            )}
                          </button>
                        </div>
                      </div>
                    ) : (
                      esc.resolution_notes && (
                        <div className="saved-correction">
                          <b>
                            <Check /> IT Support Resolution
                          </b>
                          <p>{esc.resolution_notes}</p>
                        </div>
                      )
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* 22E & 22F: Google Drive, GitHub & Jira Integrations */}
      {tab === "integrations" && isAdmin && (
        <div className="org-panel">
          <p className="settings-hint">
            API tokens are encrypted at rest with Fernet and never returned to the
            browser. Leave token fields blank when updating settings to keep saved
            credentials.
          </p>
          {intLoading ? (
            <div className="kb-loading">
              <LoaderCircle className="spin" /> Loading integrations…
            </div>
          ) : (
            <div className="integrations-grid">
              {integrations.map((item) => {
                const meta = PROVIDER_META[item.provider];
                const Icon = meta.Icon;
                const form = intForms[item.provider] || {
                  enabled: item.enabled,
                  config: {},
                  credentials: {},
                };

                return (
                  <div key={item.provider} className="integration-card">
                    <div className="kb-item-head">
                      <div className="integration-title">
                        <span className="integration-icon">
                          <Icon />
                        </span>
                        <div>
                          <b>{meta.label}</b>
                          <small>{meta.desc}</small>
                        </div>
                      </div>
                    </div>

                    <div className="kb-tags flush">
                      <span
                        className={
                          item.has_credentials ? "meta-badge verified" : "meta-badge"
                        }
                      >
                        {item.has_credentials ? "Credentials saved" : "Not configured"}
                      </span>
                    </div>

                    <div className="settings-form">
                      {item.provider === "google_drive" && (
                        <>
                          <label>
                            Folder ID (optional)
                            <input
                              type="text"
                              placeholder="Google Drive folder ID"
                              value={form.config.folder_id || ""}
                              onChange={(e) =>
                                patchIntField(item.provider, "config", "folder_id", e.target.value)
                              }
                            />
                          </label>
                          <label>
                            OAuth Access Token
                            <input
                              type="password"
                              placeholder={
                                item.has_credentials
                                  ? "Saved — leave blank to keep"
                                  : "ya29.a0..."
                              }
                              value={form.credentials.access_token || ""}
                              onChange={(e) =>
                                patchIntField(
                                  item.provider,
                                  "credentials",
                                  "access_token",
                                  e.target.value
                                )
                              }
                            />
                          </label>
                        </>
                      )}

                      {item.provider === "github" && (
                        <>
                          <label>
                            Repository (owner/repo)
                            <input
                              type="text"
                              placeholder="acme/support-docs"
                              value={form.config.repo || ""}
                              onChange={(e) =>
                                patchIntField(item.provider, "config", "repo", e.target.value)
                              }
                            />
                          </label>
                          <label>
                            Personal Access Token
                            <input
                              type="password"
                              placeholder={
                                item.has_credentials
                                  ? "Saved — leave blank to keep"
                                  : "ghp_..."
                              }
                              value={form.credentials.token || ""}
                              onChange={(e) =>
                                patchIntField(item.provider, "credentials", "token", e.target.value)
                              }
                            />
                          </label>
                        </>
                      )}

                      {item.provider === "jira" && (
                        <>
                          <label>
                            Jira Base URL (HTTPS)
                            <input
                              type="text"
                              placeholder="https://company.atlassian.net"
                              value={form.config.base_url || ""}
                              onChange={(e) =>
                                patchIntField(item.provider, "config", "base_url", e.target.value)
                              }
                            />
                          </label>
                          <label>
                            Account Email
                            <input
                              type="email"
                              placeholder="admin@company.com"
                              value={form.config.email || ""}
                              onChange={(e) =>
                                patchIntField(item.provider, "config", "email", e.target.value)
                              }
                            />
                          </label>
                          <label>
                            Project Key (optional)
                            <input
                              type="text"
                              placeholder="SUP"
                              value={form.config.project_key || ""}
                              onChange={(e) =>
                                patchIntField(
                                  item.provider,
                                  "config",
                                  "project_key",
                                  e.target.value
                                )
                              }
                            />
                          </label>
                          <label>
                            API Token
                            <input
                              type="password"
                              placeholder={
                                item.has_credentials
                                  ? "Saved — leave blank to keep"
                                  : "Atlassian API token"
                              }
                              value={form.credentials.api_token || ""}
                              onChange={(e) =>
                                patchIntField(
                                  item.provider,
                                  "credentials",
                                  "api_token",
                                  e.target.value
                                )
                              }
                            />
                          </label>
                        </>
                      )}

                      {item.last_sync_message && (
                        <small
                          className={
                            item.last_sync_status === "error"
                              ? "sync-msg error"
                              : "sync-msg"
                          }
                        >
                          {item.last_sync_message}
                        </small>
                      )}

                      <div className="integration-actions">
                        <button
                          type="button"
                          className="primary"
                          disabled={intBusy === `save:${item.provider}`}
                          onClick={() => handleSaveIntegration(item.provider)}
                        >
                          {intBusy === `save:${item.provider}` ? (
                            <LoaderCircle className="spin" />
                          ) : (
                            "Save"
                          )}
                        </button>
                        <button
                          type="button"
                          disabled={
                            !item.configured || intBusy === `sync:${item.provider}`
                          }
                          onClick={() => handleSyncIntegration(item.provider)}
                        >
                          {intBusy === `sync:${item.provider}` ? (
                            <LoaderCircle className="spin" />
                          ) : (
                            <RefreshCw />
                          )}
                          Sync
                        </button>
                        {item.configured && (
                          <button
                            type="button"
                            className="danger-btn"
                            disabled={intBusy === `del:${item.provider}`}
                            onClick={() => handleDisconnectIntegration(item.provider)}
                          >
                            Disconnect
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* 22A & 22B: Members & Roles + Org Settings */}
      {tab === "members" && (
        <div className="org-panel">
          {isAdmin && org.invite_code && (
            <div className="invite-banner">
              <div>
                <small>Organization invite code</small>
                <b className="invite-code">{org.invite_code}</b>
              </div>
              <div className="invite-btns">
                <button
                  type="button"
                  onClick={() => {
                    navigator.clipboard?.writeText(org.invite_code);
                    setCopiedCode(true);
                    setTimeout(() => setCopiedCode(false), 1800);
                  }}
                >
                  {copiedCode ? <Check /> : <Copy />}
                  {copiedCode ? "Copied" : "Copy"}
                </button>
                <button type="button" onClick={handleRegenerateInvite}>
                  <RefreshCw /> Rotate
                </button>
              </div>
            </div>
          )}

          {isAdmin && (
            <form className="invite-member-form" onSubmit={handleAddMember}>
              <input
                type="email"
                required
                placeholder="Add existing Resolve user by email…"
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
              />
              <select
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value)}
              >
                <option value="employee">Employee</option>
                <option value="admin">Admin</option>
              </select>
              <button type="submit" className="primary">
                <UserPlus /> Add
              </button>
            </form>
          )}

          {membersLoading ? (
            <div className="kb-loading">
              <LoaderCircle className="spin" /> Loading members…
            </div>
          ) : (
            <div className="kb-list">
              {members.map((m) => (
                <div key={m.id} className="kb-item member-row">
                  <div>
                    <b>
                      {m.name}{" "}
                      {m.user_id === currentUserId && (
                        <small className="inline-note">(you)</small>
                      )}
                    </b>
                    <small>{m.email}</small>
                  </div>
                  <div className="member-controls">
                    {isAdmin ? (
                      <select
                        value={m.role}
                        onChange={(e) => handleRoleChange(m.id, e.target.value)}
                      >
                        <option value="employee">Employee</option>
                        <option value="admin">Admin</option>
                      </select>
                    ) : (
                      <span
                        className={
                          m.role === "admin"
                            ? "meta-badge verified-kb"
                            : "meta-badge"
                        }
                      >
                        {m.role === "admin" && <ShieldCheck />}
                        {m.role}
                      </span>
                    )}
                    {(isAdmin || m.user_id === currentUserId) && (
                      <button
                        type="button"
                        className="icon danger-icon"
                        aria-label={
                          m.user_id === currentUserId
                            ? "Leave organization"
                            : `Remove ${m.name}`
                        }
                        onClick={() => handleRemoveMember(m)}
                      >
                        <Trash2 />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}

          {isAdmin && (
            <div className="org-settings-card">
              <form className="settings-form" onSubmit={handleUpdateOrg}>
                <h4>Organization Details</h4>
                <label>
                  Name
                  <input
                    type="text"
                    required
                    value={orgEditName}
                    onChange={(e) => setOrgEditName(e.target.value)}
                  />
                </label>
                <label>
                  Description
                  <input
                    type="text"
                    value={orgEditDesc}
                    onChange={(e) => setOrgEditDesc(e.target.value)}
                  />
                </label>
                <label>
                  IT support email
                  <input
                    type="email"
                    value={orgEditEmail}
                    onChange={(e) => setOrgEditEmail(e.target.value)}
                  />
                </label>
                <div className="integration-actions">
                  <button type="submit" className="primary">
                    Save details
                  </button>
                  <button
                    type="button"
                    className="danger-btn"
                    onClick={handleDeleteOrg}
                  >
                    Delete organization
                  </button>
                </div>
              </form>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
