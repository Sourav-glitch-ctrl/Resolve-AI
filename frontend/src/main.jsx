import React, { useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import { Crown, Moon, Sun } from "lucide-react";
import "@fontsource-variable/manrope/index.css";
import "./style.css";
import Login from "./pages/Login";
import Chat from "./pages/Chat";
import WorkspacePicker from "./components/WorkspacePicker";
import { client } from "./api/client";

function readInitialMode() {
  const saved = localStorage.theme;
  if (saved === "dark" || saved === "premium") return saved;
  return "light";
}

function App() {
  const [mode, setMode] = useState(readInitialMode);
  const [lastStandard, setLastStandard] = useState(() =>
    localStorage.theme === "dark" ? "dark" : "light",
  );
  const [token, setToken] = useState(sessionStorage.getItem("session"));
  const [workspace, setWorkspace] = useState(null); // null = picker | {type:"personal"} | {type:"org", org}
  const [notice, setNotice] = useState("");

  const isPremium = mode === "premium";
  const isDark = mode === "dark";

  function applyMode(next) {
    if (next !== "light" && next !== "dark" && next !== "premium") return;
    if (next === "light" || next === "dark") {
      setLastStandard(next);
    }
    localStorage.theme = next;
    setMode(next);
  }

  function changeSession(next, message = "") {
    if (next) {
      sessionStorage.setItem("session", next);
      setWorkspace(null); // Always offer workspace choice after login
    } else {
      sessionStorage.removeItem("session");
      setWorkspace(null);
    }
    setNotice(message);
    setToken(next);
  }

  const api = useMemo(
    () =>
      client(token, (old) => {
        if (sessionStorage.getItem("session") === old)
          changeSession(null, "Session expired. Sign in again.");
      }),
    [token],
  );

  async function switchMode(next) {
    applyMode(next);
    if (token) {
      try {
        await api.updateProfile({ preferred_theme: next });
      } catch {
        // Keep local preference active even if background sync fails
      }
    }
  }

  const theme = (
    <div className="theme-controls">
      <button
        type="button"
        className={isPremium ? "premium-btn active" : "premium-btn"}
        aria-pressed={isPremium}
        aria-label={
          isPremium
            ? "Exit premium black and gold theme"
            : "Enable premium black and gold theme"
        }
        onClick={() => switchMode(isPremium ? lastStandard : "premium")}
      >
        <Crown className="premium-icon" aria-hidden="true" />
        <span>Premium</span>
      </button>
      <button
        type="button"
        className="icon theme"
        aria-label={isDark ? "Switch to light theme" : "Switch to dark theme"}
        onClick={() => switchMode(isDark ? "light" : "dark")}
      >
        {isDark ? <Sun /> : <Moon />}
      </button>
    </div>
  );

  const appClass =
    mode === "premium"
      ? "app dark premium"
      : mode === "dark"
        ? "app dark"
        : "app";

  const workspaceKey =
    workspace?.type === "org" ? `org-${workspace.org.id}` : "personal";

  return (
    <div className={appClass}>
      {!token ? (
        <Login api={api} notice={notice} login={changeSession} theme={theme} />
      ) : !workspace ? (
        <WorkspacePicker
          api={api}
          theme={theme}
          logout={(message) => changeSession(null, message)}
          onSelectPersonal={() => setWorkspace({ type: "personal" })}
          onSelectOrg={(org) => setWorkspace({ type: "org", org })}
        />
      ) : (
        <Chat
          key={workspaceKey}
          api={api}
          workspace={workspace}
          onSwitchWorkspace={() => setWorkspace(null)}
          onOrgUpdated={(updated) =>
            setWorkspace((curr) =>
              curr?.type === "org" && curr.org.id === updated.id
                ? { type: "org", org: updated }
                : curr
            )
          }
          onOrgDeleted={() => setWorkspace(null)}
          logout={(message) => changeSession(null, message)}
          theme={theme}
          themeMode={mode}
          onThemeChange={applyMode}
        />
      )}
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
