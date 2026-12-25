import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Building2,
  KeyRound,
  LoaderCircle,
  LogOut,
  Plus,
  ShieldCheck,
  User,
  Users,
  X,
} from "lucide-react";

import { Brand, Orb } from "./Art";

export default function WorkspacePicker({
  api,
  theme,
  logout,
  onSelectPersonal,
  onSelectOrg,
}) {
  const [user, setUser] = useState(null);
  const [orgs, setOrgs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [mode, setMode] = useState(""); // "" | "create" | "join"

  // Create org form
  const [orgName, setOrgName] = useState("");
  const [orgDesc, setOrgDesc] = useState("");
  const [itEmail, setItEmail] = useState("");

  // Join org form
  const [inviteCode, setInviteCode] = useState("");
  const [busy, setBusy] = useState(false);

  async function loadAll() {
    setLoading(true);
    setError("");
    try {
      const [me, myOrgs] = await Promise.all([
        api.me(),
        api.listOrganizations(),
      ]);
      setUser(me);
      setOrgs(myOrgs || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAll();
  }, [api]);

  async function handleCreate(e) {
    e.preventDefault();
    if (!orgName.trim()) return;
    setBusy(true);
    setError("");
    try {
      const created = await api.createOrganization({
        name: orgName.trim(),
        description: orgDesc.trim() || null,
        it_support_email: itEmail.trim() || null,
      });
      setOrgs((prev) => [...prev, created]);
      setMode("");
      setOrgName("");
      setOrgDesc("");
      setItEmail("");
      onSelectOrg(created);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleJoin(e) {
    e.preventDefault();
    if (!inviteCode.trim()) return;
    setBusy(true);
    setError("");
    try {
      const joined = await api.joinOrganization(inviteCode.trim());
      setOrgs((prev) =>
        prev.some((o) => o.id === joined.id)
          ? prev.map((o) => (o.id === joined.id ? joined : o))
          : [...prev, joined]
      );
      setMode("");
      setInviteCode("");
      onSelectOrg(joined);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="workspace-picker-page">
      <header className="picker-header">
        <Brand />
        <div className="picker-header-right">
          {theme}
          <button
            type="button"
            className="icon"
            aria-label="Log out"
            title="Log out"
            onClick={() => logout()}
          >
            <LogOut />
          </button>
        </div>
      </header>

      <div className="picker-content">
        <div className="hero-orb">
          <Orb size={86} />
        </div>

        <h1>
          Choose your <span>workspace</span>
        </h1>
        <p className="picker-subtitle">
          {user
            ? `Welcome, ${user.name.trim().split(/\s+/)[0]}. Select Personal or an Organization workspace to continue.`
            : "Select Personal or an Organization workspace to continue."}
        </p>

        {error && !mode && <p role="alert">{error}</p>}

        {loading ? (
          <div className="picker-loading">
            <LoaderCircle className="spin" />
            Loading workspaces…
          </div>
        ) : (
          <div className="workspace-grid">
            {/* Personal Workspace */}
            <button
              type="button"
              className="workspace-card personal-card"
              onClick={onSelectPersonal}
            >
              <div className="workspace-card-icon">
                <User />
              </div>
              <div className="workspace-card-body">
                <div className="workspace-card-head">
                  <b>Personal Workspace</b>
                  <span className="meta-badge">Private</span>
                </div>
                <p>
                  Your existing AI troubleshooting assistant, personal
                  conversations, screenshots, and verified solutions.
                </p>
              </div>
              <ArrowRight className="workspace-card-arrow" />
            </button>

            {/* Organization Workspaces */}
            {orgs.map((org) => (
              <button
                type="button"
                key={org.id}
                className="workspace-card org-card"
                onClick={() => onSelectOrg(org)}
              >
                <div className="workspace-card-icon org">
                  <Building2 />
                </div>
                <div className="workspace-card-body">
                  <div className="workspace-card-head">
                    <b>{org.name}</b>
                    <span
                      className={
                        org.role === "admin"
                          ? "meta-badge verified-kb"
                          : "meta-badge"
                      }
                    >
                      {org.role === "admin" && <ShieldCheck />}
                      {org.role === "admin" ? "Admin" : "Employee"}
                    </span>
                  </div>
                  <p>
                    {org.description ||
                      "Company-specific documentation, verified fixes, and IT support escalation."}
                  </p>
                  <div className="workspace-stats">
                    <span>
                      <Users /> {org.member_count}
                    </span>
                    <span>
                      <BookOpen /> {org.kb_document_count} docs
                    </span>
                    {org.open_escalations > 0 && (
                      <span className="esc-pill">
                        <AlertTriangle /> {org.open_escalations} open
                      </span>
                    )}
                  </div>
                </div>
                <ArrowRight className="workspace-card-arrow" />
              </button>
            ))}

            {/* Create or Join actions */}
            <div className="workspace-actions-card">
              <button
                type="button"
                className="workspace-action-btn primary"
                onClick={() => {
                  setError("");
                  setMode("create");
                }}
              >
                <Plus />
                Create organization
              </button>
              <button
                type="button"
                className="workspace-action-btn"
                onClick={() => {
                  setError("");
                  setMode("join");
                }}
              >
                <KeyRound />
                Join with invite code
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Create / Join overlay */}
      {mode && (
        <div
          className="picker-modal-backdrop"
          onClick={(e) => {
            if (e.target === e.currentTarget) setMode("");
          }}
        >
          <div className="picker-modal" role="dialog" aria-modal="true">
            <button
              type="button"
              className="icon close"
              aria-label="Close"
              onClick={() => setMode("")}
            >
              <X />
            </button>

            {mode === "create" ? (
              <form className="settings-form" onSubmit={handleCreate}>
                <h2>Create organization</h2>
                <p className="settings-hint">
                  You will become the organization Admin and can invite employees,
                  upload PDF/DOCX/CSV docs, and connect Google Drive, GitHub, or Jira.
                </p>

                <label>
                  Organization name
                  <input
                    type="text"
                    required
                    minLength={2}
                    maxLength={120}
                    placeholder="e.g. Acme Corp IT"
                    value={orgName}
                    onChange={(e) => setOrgName(e.target.value)}
                  />
                </label>

                <label>
                  Description (optional)
                  <input
                    type="text"
                    maxLength={1000}
                    placeholder="Internal IT support and troubleshooting workspace"
                    value={orgDesc}
                    onChange={(e) => setOrgDesc(e.target.value)}
                  />
                </label>

                <label>
                  IT support email (optional)
                  <input
                    type="email"
                    placeholder="it-support@company.com"
                    value={itEmail}
                    onChange={(e) => setItEmail(e.target.value)}
                  />
                </label>

                {error && <p role="alert">{error}</p>}

                <div className="feedback-drawer-actions">
                  <button type="button" onClick={() => setMode("")}>
                    Cancel
                  </button>
                  <button type="submit" className="primary" disabled={busy}>
                    {busy ? <LoaderCircle className="spin" /> : "Create workspace"}
                  </button>
                </div>
              </form>
            ) : (
              <form className="settings-form" onSubmit={handleJoin}>
                <h2>Join organization</h2>
                <p className="settings-hint">
                  Enter the invite code shared by your organization administrator.
                </p>

                <label>
                  Invite code
                  <input
                    type="text"
                    required
                    minLength={4}
                    maxLength={32}
                    placeholder="e.g. A1B2C3D4"
                    value={inviteCode}
                    onChange={(e) => setInviteCode(e.target.value.toUpperCase())}
                  />
                </label>

                {error && <p role="alert">{error}</p>}

                <div className="feedback-drawer-actions">
                  <button type="button" onClick={() => setMode("")}>
                    Cancel
                  </button>
                  <button type="submit" className="primary" disabled={busy}>
                    {busy ? <LoaderCircle className="spin" /> : "Join workspace"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </main>
  );
}
