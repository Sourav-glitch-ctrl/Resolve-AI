import React, { useEffect, useState } from "react";
import { ArrowRight, Eye, EyeOff, LoaderCircle } from "lucide-react";

import { AppleLogo, Brand, GoogleLogo, Orb } from "../components/Art";

const scriptPromises = new Map();

function loadExternalScript(src) {
  if (scriptPromises.has(src)) return scriptPromises.get(src);
  const promise = new Promise((resolve, reject) => {
    const existing = document.querySelector(`script[src="${src}"]`);
    if (existing) {
      if (existing.dataset.loaded === "true") {
        resolve();
        return;
      }
      existing.addEventListener("load", () => resolve(), { once: true });
      existing.addEventListener(
        "error",
        () => reject(new Error("Could not load sign-in SDK.")),
        { once: true },
      );
      return;
    }

    const script = document.createElement("script");
    script.src = src;
    script.async = true;
    script.defer = true;
    script.onload = () => {
      script.dataset.loaded = "true";
      resolve();
    };
    script.onerror = () => {
      scriptPromises.delete(src);
      reject(new Error("Could not load sign-in SDK."));
    };
    document.head.appendChild(script);
  });
  scriptPromises.set(src, promise);
  return promise;
}

export default function Login({ api, notice, login, theme }) {
  const [join, setJoin] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [socialBusy, setSocialBusy] = useState("");
  const [show, setShow] = useState(false);
  const [providers, setProviders] = useState({
    google: { enabled: false, client_id: null },
    apple: { enabled: false, client_id: null, redirect_uri: null },
  });

  useEffect(() => {
    let active = true;
    api
      .authProviders()
      .then((data) => {
        if (active && data) setProviders(data);
      })
      .catch(() => {
        // Leave providers disabled if status check fails
      });
    return () => {
      active = false;
    };
  }, [api]);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const { name, email, password } = Object.fromEntries(
      new FormData(e.currentTarget),
    );
    try {
      if (join)
        await api.register({
          name: name.trim(),
          email: email.trim(),
          password,
        });
      const result = await api.login(email.trim(), password);
      if (!result.access_token) throw Error("Missing access token.");
      login(result.access_token);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleGoogleLogin() {
    setError("");
    if (!providers.google?.enabled || !providers.google?.client_id) {
      setError(
        "Google sign-in isn't configured yet. Add GOOGLE_CLIENT_ID to backend/.env to enable it.",
      );
      return;
    }

    setSocialBusy("google");
    try {
      await loadExternalScript("https://accounts.google.com/gsi/client");
      const google = window.google?.accounts?.id;
      if (!google) throw Error("Google Sign-In failed to initialize.");

      await new Promise((resolve, reject) => {
        let settled = false;
        const finish = (fn, arg) => {
          if (settled) return;
          settled = true;
          fn(arg);
        };

        google.initialize({
          client_id: providers.google.client_id,
          callback: async (response) => {
            try {
              if (!response?.credential) {
                throw Error("Google did not return a sign-in token.");
              }
              const result = await api.loginWithGoogle(response.credential);
              if (!result.access_token) throw Error("Missing access token.");
              login(result.access_token);
              finish(resolve);
            } catch (err) {
              finish(reject, err);
            }
          },
        });

        google.prompt((notification) => {
          if (
            notification.isNotDisplayed?.() ||
            notification.isSkippedMoment?.()
          ) {
            finish(
              reject,
              new Error(
                "Google sign-in prompt was blocked by the browser. Please allow popups/cookies or sign in with email.",
              ),
            );
          } else if (notification.isDismissedMoment?.()) {
            finish(resolve);
          }
        });
      });
    } catch (err) {
      setError(err.message || "Google sign-in failed.");
    } finally {
      setSocialBusy("");
    }
  }

  async function handleAppleLogin() {
    setError("");
    if (!providers.apple?.enabled || !providers.apple?.client_id) {
      setError(
        "Apple sign-in isn't configured yet. Add APPLE_CLIENT_ID to backend/.env to enable it.",
      );
      return;
    }

    setSocialBusy("apple");
    try {
      await loadExternalScript(
        "https://appleid.cdn-apple.com/appleauth/static/jsapi/appleid/1/en_US/appleid.auth.js",
      );
      const appleAuth = window.AppleID?.auth;
      if (!appleAuth) throw Error("Apple Sign In failed to initialize.");

      appleAuth.init({
        clientId: providers.apple.client_id,
        scope: "name email",
        redirectURI: providers.apple.redirect_uri || window.location.origin,
        usePopup: true,
      });

      const response = await appleAuth.signIn();
      const idToken = response?.authorization?.id_token;
      if (!idToken) throw Error("Apple did not return a sign-in token.");

      const first = response?.user?.name?.firstName || "";
      const last = response?.user?.name?.lastName || "";
      const fullName = `${first} ${last}`.trim() || undefined;

      const result = await api.loginWithApple(idToken, fullName);
      if (!result.access_token) throw Error("Missing access token.");
      login(result.access_token);
    } catch (err) {
      if (err?.error === "popup_closed_by_user") return;
      setError(err?.message || "Apple sign-in failed.");
    } finally {
      setSocialBusy("");
    }
  }

  const anyBusy = busy || Boolean(socialBusy);

  return (
    <main className="login">
      <header>
        <Brand />
        {theme}
      </header>
      <form onSubmit={submit}>
        <Orb size={68} />
        <h1>{join ? "Create an account" : "Welcome back"}</h1>
        <p>{notice || "Your personal tech support assistant"}</p>

        <div className="social-auth">
          <button
            type="button"
            className="social-btn google-btn"
            disabled={anyBusy}
            onClick={handleGoogleLogin}
          >
            {socialBusy === "google" ? (
              <LoaderCircle className="spin" />
            ) : (
              <GoogleLogo size={18} />
            )}
            <span>Continue with Google</span>
          </button>

          <button
            type="button"
            className="social-btn apple-btn"
            disabled={anyBusy}
            onClick={handleAppleLogin}
          >
            {socialBusy === "apple" ? (
              <LoaderCircle className="spin" />
            ) : (
              <AppleLogo size={19} />
            )}
            <span>Continue with Apple</span>
          </button>
        </div>

        <div className="auth-divider" aria-hidden="true">
          <span>or</span>
        </div>

        {join && (
          <label>
            Name
            <input
              name="name"
              required
              pattern=".*\S.*"
              autoComplete="name"
              placeholder="Your name"
            />
          </label>
        )}
        <label>
          Email
          <input
            name="email"
            type="email"
            required
            autoComplete="email"
            placeholder="you@example.com"
          />
        </label>
        <label>
          Password
          <div className="password">
            <input
              name="password"
              required
              type={show ? "text" : "password"}
              minLength={join ? 12 : 1}
              autoComplete={join ? "new-password" : "current-password"}
              placeholder={join ? "At least 12 characters" : "Enter password"}
            />
            <button
              type="button"
              className="icon"
              aria-label={show ? "Hide password" : "Show password"}
              onClick={() => setShow(!show)}
            >
              {show ? <EyeOff /> : <Eye />}
            </button>
          </div>
        </label>
        {error && <p role="alert">{error}</p>}
        <button className="primary" disabled={anyBusy}>
          {busy ? "Please wait…" : join ? "Create account" : "Sign in"}
          <ArrowRight />
        </button>
        <p className="auth-switch">
          {join ? "Already have an account?" : "New to Resolve?"}{" "}
          <button
            className="link"
            disabled={anyBusy}
            type="button"
            onClick={() => {
              setJoin(!join);
              setError("");
              setShow(false);
            }}
          >
            {join ? "Sign in" : "Create account"}
          </button>
        </p>
      </form>
    </main>
  );
}
