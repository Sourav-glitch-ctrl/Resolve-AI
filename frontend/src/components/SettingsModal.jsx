import React, { useState } from "react";
import {
  Check,
  Crown,
  Eye,
  EyeOff,
  LoaderCircle,
  Lock,
  LogOut,
  Moon,
  SlidersHorizontal,
  Sun,
  User,
  UserPlus,
} from "lucide-react";

const THEMES = [
  { id: "light", label: "Light", Icon: Sun },
  { id: "dark", label: "Dark", Icon: Moon },
  { id: "premium", label: "Premium Gold", Icon: Crown },
];

const STYLES = [
  { id: "concise", label: "Concise", desc: "Short, direct steps" },
  { id: "balanced", label: "Balanced", desc: "Clear & practical" },
  { id: "detailed", label: "Detailed", desc: "Thorough explanations" },
];

export default function SettingsModal({
  user,
  avatar,
  api,
  themeMode,
  onUserUpdated,
  onThemeChange,
  onSwitchAccount,
  onLogout,
}) {
  const [tab, setTab] = useState("profile");

  // Profile form state
  const [name, setName] = useState(user.name || "");
  const [profileBusy, setProfileBusy] = useState(false);
  const [profileMsg, setProfileMsg] = useState("");
  const [profileErr, setProfileErr] = useState("");

  // Password form state
  const hasPassword = user.has_password !== false;
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPasswords, setShowPasswords] = useState(false);
  const [pwBusy, setPwBusy] = useState(false);
  const [pwMsg, setPwMsg] = useState("");
  const [pwErr, setPwErr] = useState("");

  // Preferences state
  const [preferredTheme, setPreferredTheme] = useState(
    user.preferred_theme || themeMode || "light"
  );
  const [responseStyle, setResponseStyle] = useState(
    user.response_style || "balanced"
  );
  const [autoContext, setAutoContext] = useState(
    Boolean(user.auto_include_context)
  );
  const [saveToKb, setSaveToKb] = useState(
    user.save_verified_to_kb !== false
  );
  const [prefBusy, setPrefBusy] = useState(false);
  const [prefMsg, setPrefMsg] = useState("");
  const [prefErr, setPrefErr] = useState("");

  async function saveProfile(e) {
    e.preventDefault();
    const cleaned = name.trim();
    if (cleaned.length < 2) {
      setProfileErr("Name must be at least 2 characters.");
      return;
    }
    setProfileBusy(true);
    setProfileErr("");
    setProfileMsg("");
    try {
      const updated = await api.updateProfile({ name: cleaned });
      onUserUpdated(updated);
      setProfileMsg("Profile updated.");
    } catch (err) {
      setProfileErr(err.message);
    } finally {
      setProfileBusy(false);
    }
  }

  async function savePassword(e) {
    e.preventDefault();
    setPwErr("");
    setPwMsg("");

    if (newPassword.length < 12) {
      setPwErr("New password must be at least 12 characters.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setPwErr("New passwords do not match.");
      return;
    }

    setPwBusy(true);
    try {
      const res = await api.changePassword(
        hasPassword ? currentPassword : null,
        newPassword
      );
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      if (!hasPassword) {
        onUserUpdated({ ...user, has_password: true });
      }
      setPwMsg(
        res.message ||
          (hasPassword ? "Password updated." : "Password set successfully.")
      );
    } catch (err) {
      setPwErr(err.message);
    } finally {
      setPwBusy(false);
    }
  }

  async function savePreferences(e) {
    e.preventDefault();
    setPrefBusy(true);
    setPrefErr("");
    setPrefMsg("");
    try {
      const updated = await api.updateProfile({
        preferred_theme: preferredTheme,
        response_style: responseStyle,
        auto_include_context: autoContext,
        save_verified_to_kb: saveToKb,
      });
      onUserUpdated(updated);
      onThemeChange(preferredTheme);
      setPrefMsg("Preferences saved.");
    } catch (err) {
      setPrefErr(err.message);
    } finally {
      setPrefBusy(false);
    }
  }

  return (
    <div className="settings-modal">
      <h2>Account &amp; Settings</h2>

      <div className="modal-tabs" role="tablist" aria-label="Settings sections">
        <button
          type="button"
          role="tab"
          aria-selected={tab === "profile"}
          className={tab === "profile" ? "modal-tab active" : "modal-tab"}
          onClick={() => setTab("profile")}
        >
          <User />
          Profile
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === "security"}
          className={tab === "security" ? "modal-tab active" : "modal-tab"}
          onClick={() => setTab("security")}
        >
          <Lock />
          Password
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === "preferences"}
          className={tab === "preferences" ? "modal-tab active" : "modal-tab"}
          onClick={() => setTab("preferences")}
        >
          <SlidersHorizontal />
          Preferences
        </button>
      </div>

      {tab === "profile" && (
        <div className="settings-panel">
          <div className="identity">
            {avatar}
            <div>
              <b>{user.name}</b>
              <small>{user.email}</small>
            </div>
          </div>

          <form className="settings-form" onSubmit={saveProfile}>
            <label>
              Display name
              <input
                type="text"
                value={name}
                minLength={2}
                maxLength={100}
                required
                onChange={(e) => setName(e.target.value)}
                placeholder="Your name"
              />
            </label>

            <label>
              Email
              <input type="email" value={user.email} disabled />
            </label>

            {profileErr && <p role="alert">{profileErr}</p>}
            {profileMsg && (
              <p className="success-msg">
                <Check /> {profileMsg}
              </p>
            )}

            <button className="primary" type="submit" disabled={profileBusy}>
              {profileBusy ? <LoaderCircle className="spin" /> : "Save profile"}
            </button>
          </form>

          <div className="settings-divider" />

          <div className="settings-account-actions">
            <button type="button" onClick={onSwitchAccount}>
              <UserPlus />
              Add or switch account
            </button>
            <button type="button" className="danger-btn" onClick={onLogout}>
              <LogOut />
              Log out
            </button>
          </div>
        </div>
      )}

      {tab === "security" && (
        <form className="settings-form settings-panel" onSubmit={savePassword}>
          <p className="settings-hint">
            {hasPassword
              ? "Use a strong password with at least 12 characters."
              : "You signed in with Google or Apple. Set up a password (at least 12 characters) so you can also sign in with email and password."}
          </p>

          {hasPassword && (
            <label>
              Current password
              <div className="password">
                <input
                  type={showPasswords ? "text" : "password"}
                  required
                  autoComplete="current-password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  placeholder="Enter current password"
                />
                <button
                  type="button"
                  className="icon"
                  aria-label={showPasswords ? "Hide passwords" : "Show passwords"}
                  onClick={() => setShowPasswords((v) => !v)}
                >
                  {showPasswords ? <EyeOff /> : <Eye />}
                </button>
              </div>
            </label>
          )}

          <label>
            {hasPassword ? "New password" : "Set up a password"}
            <div className="password">
              <input
                type={showPasswords ? "text" : "password"}
                required
                minLength={12}
                maxLength={128}
                autoComplete="new-password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="At least 12 characters"
              />
              {!hasPassword && (
                <button
                  type="button"
                  className="icon"
                  aria-label={showPasswords ? "Hide passwords" : "Show passwords"}
                  onClick={() => setShowPasswords((v) => !v)}
                >
                  {showPasswords ? <EyeOff /> : <Eye />}
                </button>
              )}
            </div>
          </label>

          <label>
            {hasPassword ? "Confirm new password" : "Type the new password again"}
            <input
              type={showPasswords ? "text" : "password"}
              required
              minLength={12}
              maxLength={128}
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Repeat new password"
            />
          </label>

          {pwErr && <p role="alert">{pwErr}</p>}
          {pwMsg && (
            <p className="success-msg">
              <Check /> {pwMsg}
            </p>
          )}

          <button className="primary" type="submit" disabled={pwBusy}>
            {pwBusy ? (
              <LoaderCircle className="spin" />
            ) : hasPassword ? (
              "Update password"
            ) : (
              "Set password"
            )}
          </button>
        </form>
      )}

      {tab === "preferences" && (
        <form className="settings-form settings-panel" onSubmit={savePreferences}>
          <div className="pref-group">
            <span className="pref-label">Theme</span>
            <div className="option-grid three">
              {THEMES.map(({ id, label, Icon }) => (
                <button
                  key={id}
                  type="button"
                  className={
                    preferredTheme === id ? "option-card active" : "option-card"
                  }
                  onClick={() => setPreferredTheme(id)}
                >
                  <Icon />
                  <span>{label}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="pref-group">
            <span className="pref-label">AI response style</span>
            <div className="option-grid three">
              {STYLES.map(({ id, label, desc }) => (
                <button
                  key={id}
                  type="button"
                  className={
                    responseStyle === id ? "option-card active" : "option-card"
                  }
                  onClick={() => setResponseStyle(id)}
                >
                  <b>{label}</b>
                  <small>{desc}</small>
                </button>
              ))}
            </div>
          </div>

          <label className="toggle-row">
            <div>
              <b>Save verified answers to Knowledge Base</b>
              <small>
                Reuse thumbs-up and corrected fixes for your future similar questions.
              </small>
            </div>
            <input
              type="checkbox"
              checked={saveToKb}
              onChange={(e) => setSaveToKb(e.target.checked)}
            />
          </label>

          <label className="toggle-row">
            <div>
              <b>Auto-include browser details</b>
              <small>
                Automatically attach browser &amp; OS info when starting a new chat.
              </small>
            </div>
            <input
              type="checkbox"
              checked={autoContext}
              onChange={(e) => setAutoContext(e.target.checked)}
            />
          </label>

          {prefErr && <p role="alert">{prefErr}</p>}
          {prefMsg && (
            <p className="success-msg">
              <Check /> {prefMsg}
            </p>
          )}

          <button className="primary" type="submit" disabled={prefBusy}>
            {prefBusy ? <LoaderCircle className="spin" /> : "Save preferences"}
          </button>
        </form>
      )}
    </div>
  );
}
