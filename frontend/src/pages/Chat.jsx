import React, { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import {
  AlertTriangle,
  ArrowDown,
  ArrowLeftRight,
  ArrowUp,
  ArrowUpRight,
  BarChart3,
  Blocks,
  BookOpen,
  Building2,
  Check,
  ChevronDown,
  Copy,
  Globe,
  ImagePlus,
  LoaderCircle,
  MessageSquare,
  Monitor,
  MoreHorizontal,
  PanelLeft,
  Pencil,
  Pin,
  PinOff,
  Plug,
  Plus,
  Search,
  ShieldCheck,
  Sparkles,
  Square,
  ThumbsDown,
  ThumbsUp,
  Trash2,
  User as UserIcon,
  Users,
  Wifi,
  X,
} from "lucide-react";

import { Brand, Orb } from "../components/Art";
import OrgView from "../components/OrgView";
import SettingsModal from "../components/SettingsModal";
import ToolsModal from "../components/ToolsModal";


// --------------------------------------------------
// Helpers
// --------------------------------------------------

const prompts = [
  [Monitor, "App crashes", "My application crashes when "],
  [Wifi, "Connectivity", "I can’t connect to "],
  [Globe, "Browser issues", "My browser stops responding when "],
];

const ALLOWED_IMAGE_TYPES = new Set([
  "image/png",
  "image/jpeg",
  "image/webp",
  "image/gif",
]);
const MAX_IMAGES = 4;
const MAX_IMAGE_BYTES = 4 * 1024 * 1024;

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function readFileAsDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => reject(new Error("Could not read image file."));
    reader.readAsDataURL(file);
  });
}

function displayTitle(ticket) {
  return ticket?.title?.trim() || ticket?.query || "Untitled chat";
}

function sortTickets(list) {
  return [...list].sort((a, b) => {
    if (Boolean(a.isPinned) !== Boolean(b.isPinned)) {
      return a.isPinned ? -1 : 1;
    }
    const timeA = Date.parse(a.updatedAt || a.date || 0) || 0;
    const timeB = Date.parse(b.updatedAt || b.date || 0) || 0;
    if (timeA !== timeB) return timeB - timeA;
    return (b.id || 0) - (a.id || 0);
  });
}

function sourceBadgeLabel(source) {
  if (source === "verified_kb") return "Verified KB";
  if (source === "org_kb") return "Org KB";
  if (source === "rag") return "Knowledge Base";
  return null;
}


// --------------------------------------------------
// Modal component
// --------------------------------------------------

function Modal({ close, wide = false, children }) {
  const ref = useRef();

  useEffect(() => {
    const el = ref.current;
    el.showModal();
    return () => el.close();
  }, []);

  return (
    <dialog
      ref={ref}
      className={wide ? "dialog-wide" : ""}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) {
          close();
        }
      }}
    >
      <section>
        <button className="icon close" aria-label="Close" onClick={close}>
          <X />
        </button>
        {children}
      </section>
    </dialog>
  );
}


// --------------------------------------------------
// Markdown renderer
// --------------------------------------------------

const MarkdownResponse = React.memo(function MarkdownResponse({ content }) {
  return (
    <Markdown
      skipHtml
      components={{
        img: () => null,
        a: ({ href, children }) =>
          /^https?:\/\//i.test(href) ? (
            <a href={href} target="_blank" rel="noopener noreferrer">
              {children}
            </a>
          ) : (
            children
          ),
      }}
    >
      {content || ""}
    </Markdown>
  );
});


// --------------------------------------------------
// Inline feedback & correction drawer (18 + 19)
// --------------------------------------------------

function FeedbackEditor({
  initialDecision,
  initialFeedback,
  defaultSaveToKb,
  busy,
  onCancel,
  onSubmit,
}) {
  const [decision, setDecision] = useState(
    initialDecision || initialFeedback?.decision || "not_helpful"
  );
  const [comments, setComments] = useState(initialFeedback?.comments || "");
  const [corrected, setCorrected] = useState(
    initialFeedback?.corrected_response || ""
  );
  const [saveToKb, setSaveToKb] = useState(
    initialFeedback?.saved_to_kb ?? defaultSaveToKb
  );

  return (
    <form
      className="feedback-drawer"
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit({
          decision,
          comments: comments.trim() || null,
          corrected_response: corrected.trim() || null,
          save_to_kb: saveToKb,
        });
      }}
    >
      <div className="feedback-drawer-head">
        <b>{decision === "helpful" ? "Refine verified solution" : "Help improve this answer"}</b>
        <div className="feedback-pill-toggle">
          <button
            type="button"
            className={decision === "helpful" ? "active good" : ""}
            onClick={() => setDecision("helpful")}
          >
            <ThumbsUp /> Helpful
          </button>
          <button
            type="button"
            className={decision === "not_helpful" ? "active bad" : ""}
            onClick={() => setDecision("not_helpful")}
          >
            <ThumbsDown /> Needs fix
          </button>
        </div>
      </div>

      <label>
        Comment (optional)
        <textarea
          rows={2}
          maxLength={2000}
          placeholder="What worked or what was wrong?"
          value={comments}
          onChange={(e) => setComments(e.target.value)}
        />
      </label>

      <label>
        Corrected response (optional)
        <textarea
          rows={3}
          maxLength={5000}
          placeholder="Share the exact fix that worked so Resolve can reuse it for similar issues…"
          value={corrected}
          onChange={(e) => setCorrected(e.target.value)}
        />
      </label>

      <label className="feedback-checkbox">
        <input
          type="checkbox"
          checked={saveToKb}
          onChange={(e) => setSaveToKb(e.target.checked)}
        />
        <span>Save verified solution to my private Knowledge Base</span>
      </label>

      <div className="feedback-drawer-actions">
        <button type="button" onClick={onCancel} disabled={busy}>
          Cancel
        </button>
        <button type="submit" className="primary" disabled={busy}>
          {busy ? <LoaderCircle className="spin" /> : "Save feedback"}
        </button>
      </div>
    </form>
  );
}


// --------------------------------------------------
// Main chat component
// --------------------------------------------------

export default function Chat({
  api,
  workspace = { type: "personal" },
  onSwitchWorkspace,
  onOrgUpdated,
  onOrgDeleted,
  logout,
  theme,
  themeMode,
  onThemeChange,
}) {
  const isOrg = workspace?.type === "org";
  const org = isOrg ? workspace.org : null;
  const orgId = org ? org.id : null;
  const isOrgAdmin = isOrg && org?.role === "admin";

  // User and conversation states
  const [user, setUser] = useState(null);
  const [items, setItems] = useState([]);
  const [active, setActive] = useState(null);
  const [messages, setMessages] = useState([]);
  const [filter, setFilter] = useState("");
  const [draft, setDraft] = useState("");
  const [attachments, setAttachments] = useState([]);
  const [isDraggingFiles, setIsDraggingFiles] = useState(false);
  const [lightboxImage, setLightboxImage] = useState(null);
  const [pending, setPending] = useState(false);
  const [streamPhase, setStreamPhase] = useState("");
  const [isStreamingText, setIsStreamingText] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [historyFailed, setHistoryFailed] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [dialog, setDialog] = useState("");
  const [toolsTab, setToolsTab] = useState("tools");
  const [mainView, setMainView] = useState("chat"); // "chat" | "org"
  const [orgHubTab, setOrgHubTab] = useState("knowledge");
  const [escPriority, setEscPriority] = useState("medium");
  const [escReason, setEscReason] = useState("");
  const [escBusy, setEscBusy] = useState(false);
  const [copied, setCopied] = useState(null);
  const [showScrollButton, setShowScrollButton] = useState(false);

  // Chat management (17D)
  const [menuOpenId, setMenuOpenId] = useState(null);
  const [renameTarget, setRenameTarget] = useState(null);
  const [renameValue, setRenameValue] = useState("");
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [managingId, setManagingId] = useState(null);

  // Feedback (18)
  const [feedbackOpenIndex, setFeedbackOpenIndex] = useState(null);
  const [feedbackBusyIndex, setFeedbackBusyIndex] = useState(null);
  const [feedbackInitDecision, setFeedbackInitDecision] = useState("not_helpful");

  // References
  const field = useRef(null);
  const fileInputRef = useRef(null);
  const chatContainer = useRef(null);
  const autoScroll = useRef(true);
  const requestId = useRef(0);
  const sending = useRef(false);
  const abortRef = useRef(null);
  const toastTimer = useRef(null);
  const renameInputRef = useRef(null);

  // Responsive sidebar
  const mobile = () => window.matchMedia("(max-width:760px)").matches;
  const [open, setOpen] = useState(!mobile());

  function showToast(message) {
    clearTimeout(toastTimer.current);
    setToast(message);
    toastTimer.current = setTimeout(() => setToast(""), 2800);
  }

  // --------------------------------------------------
  // Load authenticated user and chat history
  // --------------------------------------------------

  async function load() {
    setError("");
    try {
      const [me, history] = await Promise.all([api.me(), api.history(orgId)]);
      setItems(sortTickets(history));
      setUser(me);
      if (me.preferred_theme && me.preferred_theme !== themeMode) {
        onThemeChange?.(me.preferred_theme);
      }
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
    return () => {
      abortRef.current?.abort();
      clearTimeout(toastTimer.current);
      requestId.current += 1;
    };
  }, []);

  // Close sidebar dropdown menu on outside click / Escape
  useEffect(() => {
    if (menuOpenId === null) return;
    function onDocClick(e) {
      if (!e.target.closest?.(".chat-item")) {
        setMenuOpenId(null);
      }
    }
    function onKey(e) {
      if (e.key === "Escape") setMenuOpenId(null);
    }
    document.addEventListener("mousedown", onDocClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDocClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [menuOpenId]);

  // Autofocus rename input when modal opens
  useEffect(() => {
    if (dialog === "rename") {
      requestAnimationFrame(() => renameInputRef.current?.select());
    }
  }, [dialog]);

  // Automatically resize textarea
  useEffect(() => {
    if (field.current) {
      field.current.style.height = "auto";
      field.current.style.height = field.current.scrollHeight + "px";
    }
  }, [draft, active, messages.length]);

  // Scroll to latest message
  function scrollToBottom(smooth = false) {
    const container = chatContainer.current;
    if (!container) return;
    container.scrollTo({
      top: container.scrollHeight,
      behavior: smooth ? "smooth" : "auto",
    });
  }

  useEffect(() => {
    if (autoScroll.current) {
      scrollToBottom();
    }
  }, [messages, pending, isStreamingText, loadingHistory]);

  function handleScroll() {
    const container = chatContainer.current;
    if (!container) return;
    const distanceFromBottom =
      container.scrollHeight - container.scrollTop - container.clientHeight;
    autoScroll.current = distanceFromBottom < 100;
    setShowScrollButton(distanceFromBottom > 150);
  }

  // --------------------------------------------------
  // Image attachments (picker, paste, drag & drop)
  // --------------------------------------------------

  async function addImageFiles(fileList) {
    const files = Array.from(fileList || []).filter((f) =>
      f.type.startsWith("image/")
    );
    if (!files.length) return;

    const remaining = MAX_IMAGES - attachments.length;
    if (remaining <= 0) {
      setError(`You can attach up to ${MAX_IMAGES} images per message.`);
      return;
    }

    const toProcess = files.slice(0, remaining);
    if (files.length > remaining) {
      setError(`Only the first ${remaining} image(s) were added (max ${MAX_IMAGES}).`);
    } else {
      setError("");
    }

    const added = [];
    for (const file of toProcess) {
      if (!ALLOWED_IMAGE_TYPES.has(file.type)) {
        setError("Unsupported format. Use PNG, JPEG, WebP, or GIF.");
        continue;
      }
      if (file.size > MAX_IMAGE_BYTES) {
        setError(`"${file.name}" exceeds the 4 MB limit.`);
        continue;
      }
      try {
        const dataUrl = await readFileAsDataUrl(file);
        const comma = dataUrl.indexOf(",");
        if (comma === -1) continue;
        added.push({
          id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
          filename: file.name || "screenshot.png",
          mime_type: file.type,
          size_bytes: file.size,
          data_url: dataUrl,
          data_base64: dataUrl.slice(comma + 1),
        });
      } catch {
        setError(`Could not read "${file.name}".`);
      }
    }

    if (added.length) {
      setAttachments((prev) => [...prev, ...added].slice(0, MAX_IMAGES));
      requestAnimationFrame(() => field.current?.focus());
    }
  }

  function removeAttachment(id) {
    setAttachments((prev) => prev.filter((item) => item.id !== id));
  }

  function handlePaste(e) {
    const items = Array.from(e.clipboardData?.items || []);
    const imageFiles = items
      .filter((item) => item.kind === "file" && item.type.startsWith("image/"))
      .map((item) => item.getAsFile())
      .filter(Boolean);
    if (imageFiles.length) {
      e.preventDefault();
      addImageFiles(imageFiles);
    }
  }

  function handleDragOver(e) {
    if (e.dataTransfer?.types?.includes("Files")) {
      e.preventDefault();
      setIsDraggingFiles(true);
    }
  }

  function handleDragLeave(e) {
    if (e.currentTarget.contains(e.relatedTarget)) return;
    setIsDraggingFiles(false);
  }

  function handleDrop(e) {
    if (!e.dataTransfer?.files?.length) return;
    e.preventDefault();
    setIsDraggingFiles(false);
    addImageFiles(e.dataTransfer.files);
  }

  // --------------------------------------------------
  // Stop active real-time stream
  // --------------------------------------------------

  function stopStreaming() {
    if (!abortRef.current) return;
    abortRef.current.abort();
  }

  // --------------------------------------------------
  // Start new chat or load existing conversation
  // --------------------------------------------------

  async function select(item) {
    if (sending.current) return;

    const currentRequest = ++requestId.current;
    setMainView("chat");
    setActive(item);
    setMessages([]);
    setDraft("");
    setAttachments([]);
    setError("");
    setFilter("");
    setCopied(null);
    setHistoryFailed(false);
    setFeedbackOpenIndex(null);
    setMenuOpenId(null);
    setShowScrollButton(false);
    autoScroll.current = true;

    if (mobile()) {
      setOpen(false);
    }

    if (!item) {
      setLoadingHistory(false);
      requestAnimationFrame(() => field.current?.focus());
      return;
    }

    setLoadingHistory(true);
    try {
      const history = await api.getConversation(item.id);
      if (currentRequest !== requestId.current) return;
      setMessages(history);
    } catch (err) {
      if (currentRequest !== requestId.current) return;
      setHistoryFailed(true);
      setError(err.message || "Unable to load conversation.");
    } finally {
      if (currentRequest === requestId.current) {
        setLoadingHistory(false);
      }
    }
  }

  // --------------------------------------------------
  // Send new message or follow-up with real-time streaming (20)
  // --------------------------------------------------

  async function send() {
    const originalDraft = draft.trim();
    const currentAttachments = [...attachments];
    const hasImages = currentAttachments.length > 0;
    const defaultPrompt = active
      ? "Please inspect the attached screenshot(s) and continue helping with this issue."
      : "Please inspect the attached screenshot(s) and help me resolve the issue.";
    let question = originalDraft || (hasImages ? defaultPrompt : "");
    const minimumLength = active || hasImages ? 1 : 5;

    if (
      sending.current ||
      pending ||
      loadingHistory ||
      historyFailed ||
      question.length < minimumLength ||
      question.length > 5000
    ) {
      return;
    }

    // Preference 17E: optionally append browser context on first message
    if (
      !active &&
      user?.auto_include_context &&
      !question.includes("Browser details:")
    ) {
      const suffix = "\n\nBrowser details: " + navigator.userAgent;
      if (question.length + suffix.length <= 5000) {
        question = question + suffix;
      }
    }

    const imagePayload = currentAttachments.map(
      ({ filename, mime_type, data_base64 }) => ({
        filename,
        mime_type,
        data_base64,
      })
    );

    const controller = new AbortController();
    abortRef.current = controller;
    sending.current = true;
    const currentRequest = ++requestId.current;

    setPending(true);
    setStreamPhase(active ? "generating" : "searching");
    setIsStreamingText(false);
    setError("");
    setDraft("");
    setAttachments([]);
    setCopied(null);
    setFeedbackOpenIndex(null);
    autoScroll.current = true;
    setShowScrollButton(false);

    const userMessage = {
      role: "user",
      content: question,
      message_type: active ? "followup" : "ticket",
      followup_id: null,
      response_source: null,
      is_verified: false,
      feedback: null,
      attachments: currentAttachments.map(
        ({ id, filename, mime_type, size_bytes, data_url }) => ({
          id,
          filename,
          mime_type,
          size_bytes,
          data_url,
        })
      ),
    };

    setMessages((previous) => [...previous, userMessage]);

    let receivedAnyToken = false;
    let streamedSource = null;
    let completed = false;
    let accumulated = "";

    const handlers = {
      onMeta: (meta) => {
        if (currentRequest !== requestId.current) return;
        if (meta?.phase) setStreamPhase(meta.phase);
        if (meta?.response_source) streamedSource = meta.response_source;
      },
      onToken: (delta) => {
        if (currentRequest !== requestId.current || !delta) return;
        accumulated += delta;
        if (!receivedAnyToken) {
          receivedAnyToken = true;
          setIsStreamingText(true);
          setMessages((previous) => [
            ...previous,
            {
              role: "assistant",
              content: accumulated,
              message_type: active ? "followup" : "ticket",
              followup_id: null,
              response_source: streamedSource,
              is_verified: false,
              feedback: null,
              streaming: true,
            },
          ]);
        } else {
          const snapshot = accumulated;
          setMessages((previous) => {
            if (!previous.length) return previous;
            const next = [...previous];
            const last = next[next.length - 1];
            next[next.length - 1] = {
              ...last,
              content: snapshot,
              response_source: streamedSource || last.response_source,
            };
            return next;
          });
        }
      },
      onDone: (saved) => {
        if (currentRequest !== requestId.current) return;
        completed = true;

        if (!active) {
          setActive(saved);
          setItems((previous) => sortTickets([saved, ...previous]));
          setMessages((previous) => {
            const assistantMsg = {
              role: "assistant",
              content: saved.answer || accumulated || "No response received.",
              message_type: "ticket",
              followup_id: null,
              response_source: saved.responseSource || streamedSource,
              is_verified: Boolean(saved.isVerified),
              feedback: null,
              streaming: false,
            };
            if (receivedAnyToken) {
              const next = [...previous];
              next[next.length - 1] = assistantMsg;
              return next;
            }
            return [...previous, assistantMsg];
          });
        } else {
          const bumped = {
            ...active,
            updatedAt: saved.created_at || new Date().toISOString(),
          };
          setActive(bumped);
          setItems((previous) =>
            sortTickets([
              bumped,
              ...previous.filter((item) => item.id !== active.id),
            ])
          );
          setMessages((previous) => {
            const assistantMsg = {
              role: "assistant",
              content:
                saved.ai_response || accumulated || "No response received.",
              message_type: "followup",
              followup_id: saved.id,
              response_source: null,
              is_verified: false,
              feedback: null,
              streaming: false,
            };
            if (receivedAnyToken) {
              const next = [...previous];
              next[next.length - 1] = assistantMsg;
              return next;
            }
            return [...previous, assistantMsg];
          });
        }
      },
    };

    try {
      if (!active) {
        await api.streamNewTicket(
          question,
          imagePayload,
          handlers,
          controller.signal,
          orgId
        );
      } else {
        await api.streamFollowup(
          active.id,
          question,
          imagePayload,
          handlers,
          controller.signal
        );
      }

      if (!completed && currentRequest === requestId.current) {
        throw Error("Stream ended unexpectedly. Please try again.");
      }
    } catch (err) {
      if (currentRequest !== requestId.current) return;

      if (err?.name === "AbortError") {
        if (receivedAnyToken) {
          setMessages((previous) => {
            const next = [...previous];
            const last = next[next.length - 1];
            next[next.length - 1] = {
              ...last,
              streaming: false,
              stopped: true,
            };
            return next;
          });
          showToast("Generation stopped.");
        } else {
          setDraft(originalDraft);
          setAttachments(currentAttachments);
          setMessages((previous) => previous.slice(0, -1));
        }
      } else {
        setError(err.message || "Unable to generate a response.");
        if (!receivedAnyToken) {
          setDraft(originalDraft);
          setAttachments(currentAttachments);
          setMessages((previous) => previous.slice(0, -1));
        } else {
          setMessages((previous) => {
            const next = [...previous];
            next[next.length - 1] = {
              ...next[next.length - 1],
              streaming: false,
            };
            return next;
          });
        }
      }
    } finally {
      abortRef.current = null;
      sending.current = false;
      if (currentRequest === requestId.current) {
        setPending(false);
        setIsStreamingText(false);
        setStreamPhase("");
        if (!mobile()) {
          requestAnimationFrame(() => field.current?.focus());
        }
      }
    }
  }

  // --------------------------------------------------
  // Chat management actions (17D: pin, rename, delete)
  // --------------------------------------------------

  async function togglePin(ticket) {
    setMenuOpenId(null);
    setManagingId(ticket.id);
    setError("");
    try {
      const updated = await api.updateTicket(ticket.id, {
        is_pinned: !ticket.isPinned,
      });
      setItems((prev) =>
        sortTickets(prev.map((item) => (item.id === updated.id ? updated : item)))
      );
      if (active?.id === updated.id) setActive(updated);
      showToast(updated.isPinned ? "Conversation pinned." : "Conversation unpinned.");
    } catch (err) {
      setError(err.message);
    } finally {
      setManagingId(null);
    }
  }

  function openRename(ticket) {
    setMenuOpenId(null);
    setRenameTarget(ticket);
    setRenameValue(displayTitle(ticket));
    setDialog("rename");
  }

  async function confirmRename(e) {
    e.preventDefault();
    const cleaned = renameValue.trim();
    if (!renameTarget || !cleaned) return;
    setManagingId(renameTarget.id);
    setError("");
    try {
      const updated = await api.updateTicket(renameTarget.id, {
        title: cleaned,
      });
      setItems((prev) =>
        sortTickets(prev.map((item) => (item.id === updated.id ? updated : item)))
      );
      if (active?.id === updated.id) setActive(updated);
      setDialog("");
      setRenameTarget(null);
      showToast("Conversation renamed.");
    } catch (err) {
      setError(err.message);
    } finally {
      setManagingId(null);
    }
  }

  function openDelete(ticket) {
    setMenuOpenId(null);
    setDeleteTarget(ticket);
    setDialog("delete");
  }

  async function confirmDelete() {
    if (!deleteTarget) return;
    const targetId = deleteTarget.id;
    setManagingId(targetId);
    setError("");
    try {
      await api.deleteTicket(targetId);
      setItems((prev) => prev.filter((item) => item.id !== targetId));
      if (active?.id === targetId) {
        setActive(null);
        setMessages([]);
        setDraft("");
        setAttachments([]);
        setHistoryFailed(false);
        setFeedbackOpenIndex(null);
      }
      setDialog("");
      setDeleteTarget(null);
      showToast("Conversation deleted.");
    } catch (err) {
      setError(err.message);
    } finally {
      setManagingId(null);
    }
  }

  // --------------------------------------------------
  // Feedback & Knowledge Base actions (18 + 19)
  // --------------------------------------------------

  async function saveFeedback(index, message, payload) {
    if (!active?.id) return;
    setFeedbackBusyIndex(index);
    setError("");
    try {
      const saved = await api.submitFeedback(active.id, {
        followup_id:
          message.message_type === "followup" ? message.followup_id : null,
        ...payload,
      });

      const isNowVerified =
        saved.decision === "helpful" || Boolean(saved.corrected_response);

      setMessages((prev) =>
        prev.map((msg, i) =>
          i === index
            ? {
                ...msg,
                is_verified: isNowVerified,
                feedback: saved,
              }
            : msg
        )
      );

      if (message.message_type === "ticket") {
        setActive((curr) =>
          curr ? { ...curr, isVerified: isNowVerified } : curr
        );
        setItems((prev) =>
          prev.map((item) =>
            item.id === active.id
              ? { ...item, isVerified: isNowVerified }
              : item
          )
        );
      }

      setFeedbackOpenIndex(null);
      showToast(
        saved.saved_to_kb
          ? "Feedback saved & added to your Knowledge Base."
          : "Feedback saved."
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setFeedbackBusyIndex(null);
    }
  }

  function handleThumbsUp(index, message) {
    const existing = message.feedback;
    saveFeedback(index, message, {
      decision: "helpful",
      comments: existing?.comments || null,
      corrected_response: existing?.corrected_response || null,
      save_to_kb: user?.save_verified_to_kb !== false,
    });
  }

  function handleOpenCorrection(index, message, initialDecision) {
    setFeedbackInitDecision(initialDecision);
    setFeedbackOpenIndex((curr) =>
      curr === index && feedbackInitDecision === initialDecision ? null : index
    );
  }

  // --------------------------------------------------
  // Ticket escalation to Organization IT Support (22G)
  // --------------------------------------------------

  async function submitEscalation(e) {
    e.preventDefault();
    if (!isOrg || !active?.id || !escReason.trim()) return;
    setEscBusy(true);
    setError("");
    try {
      await api.escalateTicket(orgId, active.id, {
        priority: escPriority,
        reason: escReason.trim(),
      });
      const updated = { ...active, isEscalated: true };
      setActive(updated);
      setItems((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item))
      );
      setDialog("");
      setEscReason("");
      setEscPriority("medium");
      showToast("Escalated to your organization IT team.");
      try {
        const refreshed = await api.getOrganization(orgId);
        onOrgUpdated?.(refreshed);
      } catch {
        // Ignore refresh error
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setEscBusy(false);
    }
  }

  // --------------------------------------------------
  // Copy an AI response
  // --------------------------------------------------

  async function copyResponse(content, index) {
    try {
      await navigator.clipboard.writeText(content);
      setCopied(index);
      setTimeout(() => {
        setCopied((current) => (current === index ? null : current));
      }, 2000);
    } catch {
      setError("Please copy the text manually.");
    }
  }

  // --------------------------------------------------
  // Loading screen
  // --------------------------------------------------

  if (!user) {
    return (
      <main className="loading">
        {error ? (
          <>
            <p role="alert">{error}</p>
            <button onClick={load}>Retry</button>
            <button onClick={() => logout()}>Sign out</button>
          </>
        ) : (
          <LoaderCircle className="spin" />
        )}
      </main>
    );
  }

  // --------------------------------------------------
  // Filtered & grouped conversations
  // --------------------------------------------------

  const needle = filter.toLowerCase().trim();
  const matches = items.filter((ticket) => {
    if (!needle) return true;
    return (
      displayTitle(ticket).toLowerCase().includes(needle) ||
      ticket.query.toLowerCase().includes(needle)
    );
  });

  const pinnedMatches = matches.filter((t) => t.isPinned);
  const recentMatches = matches.filter((t) => !t.isPinned);

  const avatar = (
    <span className="avatar">{user.name[0]?.toUpperCase() || "U"}</span>
  );

  const inChat = !!active || messages.length > 0 || pending;
  const minimumLength = active || attachments.length > 0 ? 1 : 5;
  const canSend =
    !loadingHistory &&
    !historyFailed &&
    draft.trim().length <= 5000 &&
    (attachments.length > 0 || draft.trim().length >= minimumLength);

  function renderChatRow(ticket) {
    const label = displayTitle(ticket);
    const isMenuOpen = menuOpenId === ticket.id;
    return (
      <div
        key={ticket.id}
        className={
          active?.id === ticket.id
            ? "chat-item selected-wrap"
            : "chat-item"
        }
      >
        <button
          disabled={pending || managingId === ticket.id}
          title={label}
          className={active?.id === ticket.id ? "chat-link selected" : "chat-link"}
          onClick={() => select(ticket)}
        >
          {ticket.isPinned ? (
            <Pin className="pin-indicator" />
          ) : (
            <MessageSquare />
          )}
          <span>{label}</span>
        </button>

        <button
          type="button"
          className={isMenuOpen ? "chat-more open" : "chat-more"}
          aria-label={`Options for ${label}`}
          aria-expanded={isMenuOpen}
          disabled={pending || managingId === ticket.id}
          onClick={(e) => {
            e.stopPropagation();
            setMenuOpenId((curr) => (curr === ticket.id ? null : ticket.id));
          }}
        >
          <MoreHorizontal />
        </button>

        {isMenuOpen && (
          <div className="chat-menu" role="menu">
            <button
              type="button"
              role="menuitem"
              onClick={() => togglePin(ticket)}
            >
              {ticket.isPinned ? <PinOff /> : <Pin />}
              {ticket.isPinned ? "Unpin" : "Pin"}
            </button>
            <button
              type="button"
              role="menuitem"
              onClick={() => openRename(ticket)}
            >
              <Pencil />
              Rename
            </button>
            <button
              type="button"
              role="menuitem"
              className="danger-item"
              onClick={() => openDelete(ticket)}
            >
              <Trash2 />
              Delete
            </button>
          </div>
        )}
      </div>
    );
  }

  // --------------------------------------------------
  // Reusable message input component
  // --------------------------------------------------

  const composer = (
    <div
      className={
        [
          "composer",
          inChat ? "chat-composer" : "",
          isDraggingFiles ? "drag-over" : "",
          attachments.length ? "has-attachments" : "",
        ]
          .filter(Boolean)
          .join(" ")
      }
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      {isDraggingFiles && (
        <div className="drop-overlay" aria-hidden="true">
          <ImagePlus />
          <span>Drop screenshot(s) to attach</span>
        </div>
      )}

      {attachments.length > 0 && (
        <div className="attachment-strip" aria-label="Attached images">
          {attachments.map((att) => (
            <div key={att.id} className="attachment-thumb">
              <img
                src={att.data_url}
                alt={att.filename}
                onClick={() => setLightboxImage(att)}
              />
              <button
                type="button"
                className="attachment-remove"
                aria-label={`Remove ${att.filename}`}
                onClick={() => removeAttachment(att.id)}
              >
                <X />
              </button>
              <span className="attachment-size">
                {formatBytes(att.size_bytes)}
              </span>
            </div>
          ))}
        </div>
      )}

      <div className="composer-row">
        <textarea
          rows="1"
          ref={field}
          aria-label="Support question"
          placeholder={
            pending
              ? "Generating response…"
              : attachments.length
                ? "Describe the screenshot (optional)…"
                : inChat
                  ? "Ask a follow-up or paste a screenshot…"
                  : "Describe your issue or drop a screenshot…"
          }
          value={draft}
          disabled={pending || loadingHistory || historyFailed}
          onPaste={handlePaste}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (
              e.key === "Enter" &&
              !e.shiftKey &&
              !e.nativeEvent.isComposing
            ) {
              e.preventDefault();
              send();
            }
          }}
        />

        <div className="actions">
          <input
            ref={fileInputRef}
            type="file"
            accept="image/png,image/jpeg,image/webp,image/gif"
            multiple
            hidden
            onChange={(e) => {
              addImageFiles(e.target.files);
              e.target.value = "";
            }}
          />

          <button
            type="button"
            className={attachments.length ? "attach-btn active" : "attach-btn"}
            aria-label="Attach screenshot or image"
            title={`Attach images (${attachments.length}/${MAX_IMAGES})`}
            disabled={pending || loadingHistory || attachments.length >= MAX_IMAGES}
            onClick={() => fileInputRef.current?.click()}
          >
            <ImagePlus />
            {attachments.length > 0 && (
              <span className="attach-count">{attachments.length}</span>
            )}
          </button>

          <button
            type="button"
            aria-label="Tools"
            disabled={pending || loadingHistory}
            onClick={() => {
              setToolsTab("tools");
              setDialog("tools");
            }}
          >
            <Blocks />
            {!inChat && "Tools"}
          </button>

          <small>
            {draft.length > 4500
              ? draft.length + "/5000"
              : !active &&
                  attachments.length === 0 &&
                  draft &&
                  draft.trim().length < 5
                ? "Enter at least 5 characters"
                : ""}
          </small>

          {pending ? (
            <button
              type="button"
              className="send stop-btn"
              aria-label="Stop generating"
              onClick={stopStreaming}
            >
              <Square />
            </button>
          ) : (
            <button
              className="send"
              aria-label="Send question"
              disabled={!canSend}
              onClick={send}
            >
              <ArrowUp />
            </button>
          )}
        </div>
      </div>
    </div>
  );

  // --------------------------------------------------
  // Main UI
  // --------------------------------------------------

  return (
    <>
      {/* Sidebar */}
      {open && (
        <>
          <div className="shade" onClick={() => setOpen(false)} />

          <aside>
            <header>
              <Brand />
              <button
                className="icon"
                aria-label="Close sidebar"
                onClick={() => setOpen(false)}
              >
                <PanelLeft />
              </button>
            </header>

            {onSwitchWorkspace && (
              <button
                type="button"
                className="workspace-switcher"
                disabled={pending}
                onClick={onSwitchWorkspace}
                title="Switch workspace"
              >
                <span className={isOrg ? "ws-icon org" : "ws-icon"}>
                  {isOrg ? <Building2 /> : <UserIcon />}
                </span>
                <div className="ws-meta">
                  <b>{isOrg ? org.name : "Personal"}</b>
                  <small>
                    {isOrg
                      ? org.role === "admin"
                        ? "Organization · Admin"
                        : "Organization · Employee"
                      : "Private workspace"}
                  </small>
                </div>
                <ArrowLeftRight className="ws-swap" />
              </button>
            )}

            <button
              className="primary"
              disabled={pending}
              onClick={() => select(null)}
            >
              <Plus />
              New chat
            </button>

            <label className="search">
              <Search />
              <input
                type="search"
                placeholder="Search chats"
                aria-label="Search chats"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              />
            </label>

            <nav>
              {!matches.length && (
                <p>
                  {filter
                    ? "No matching chats"
                    : "Your chats will appear here."}
                </p>
              )}

              {pinnedMatches.length > 0 && (
                <>
                  <h4>Pinned</h4>
                  {pinnedMatches.map(renderChatRow)}
                </>
              )}

              {recentMatches.length > 0 && (
                <>
                  <h4>Recent chats</h4>
                  {recentMatches.map(renderChatRow)}
                </>
              )}
            </nav>

            <div className="sidebar-section">
              {isOrg ? (
                <>
                  {isOrgAdmin && (
                    <button
                      className={
                        mainView === "org" && orgHubTab === "dashboard"
                          ? "tools-btn active"
                          : "tools-btn"
                      }
                      disabled={pending}
                      onClick={() => {
                        setOrgHubTab("dashboard");
                        setMainView("org");
                        if (mobile()) setOpen(false);
                      }}
                    >
                      <BarChart3 />
                      Admin Dashboard
                    </button>
                  )}

                  <button
                    className={
                      mainView === "org" && orgHubTab === "knowledge"
                        ? "tools-btn active"
                        : "tools-btn"
                    }
                    disabled={pending}
                    onClick={() => {
                      setOrgHubTab("knowledge");
                      setMainView("org");
                      if (mobile()) setOpen(false);
                    }}
                  >
                    <BookOpen />
                    Org Knowledge
                  </button>

                  <button
                    className={
                      mainView === "org" && orgHubTab === "escalations"
                        ? "tools-btn active"
                        : "tools-btn"
                    }
                    disabled={pending}
                    onClick={() => {
                      setOrgHubTab("escalations");
                      setMainView("org");
                      if (mobile()) setOpen(false);
                    }}
                  >
                    <AlertTriangle />
                    Escalations
                    {org?.open_escalations > 0 && (
                      <span className="nav-count">{org.open_escalations}</span>
                    )}
                  </button>

                  {isOrgAdmin && (
                    <button
                      className={
                        mainView === "org" && orgHubTab === "integrations"
                          ? "tools-btn active"
                          : "tools-btn"
                      }
                      disabled={pending}
                      onClick={() => {
                        setOrgHubTab("integrations");
                        setMainView("org");
                        if (mobile()) setOpen(false);
                      }}
                    >
                      <Plug />
                      Integrations
                    </button>
                  )}

                  <button
                    className={
                      mainView === "org" && orgHubTab === "members"
                        ? "tools-btn active"
                        : "tools-btn"
                    }
                    disabled={pending}
                    onClick={() => {
                      setOrgHubTab("members");
                      setMainView("org");
                      if (mobile()) setOpen(false);
                    }}
                  >
                    <Users />
                    Members
                  </button>
                </>
              ) : (
                <button
                  className="tools-btn"
                  disabled={pending}
                  onClick={() => {
                    setToolsTab("kb");
                    setDialog("tools");
                  }}
                >
                  <BookOpen />
                  Knowledge Base
                </button>
              )}

              <button
                className="tools-btn"
                disabled={pending}
                onClick={() => {
                  setToolsTab("tools");
                  setDialog("tools");
                }}
              >
                <Blocks />
                Tools
              </button>
            </div>

            <button
              className="profile"
              onClick={() => setDialog("account")}
            >
              {avatar}
              <div>
                <b>{user.name}</b>
                <small>{user.email}</small>
              </div>
              <ChevronDown />
            </button>
          </aside>
        </>
      )}

      {/* Main workspace */}
      <main
        className={
          mainView === "org"
            ? "workspace org-mode"
            : inChat
              ? "workspace conversation-mode"
              : "workspace"
        }
      >
        <header>
          <div className="header-left">
            {!open && (
              <button
                className="icon"
                aria-label="Open sidebar"
                onClick={() => setOpen(true)}
              >
                <PanelLeft />
              </button>
            )}

            <span className="header-title">
              <span className="status-dot" aria-hidden="true" />
              <span className="header-title-text">
                {mainView === "org" && isOrg
                  ? `${org.name} · ${orgHubTab.charAt(0).toUpperCase() + orgHubTab.slice(1)}`
                  : active
                    ? displayTitle(active)
                    : isOrg
                      ? `${org.name} · Support assistant`
                      : "Support assistant"}
              </span>
            </span>

            {mainView === "chat" && isOrg && active && !active.isEscalated && (
              <button
                type="button"
                className="escalate-header-btn"
                disabled={pending}
                onClick={() => {
                  setError("");
                  setDialog("escalate");
                }}
              >
                <AlertTriangle />
                <span>Escalate to IT</span>
              </button>
            )}
            {mainView === "chat" && isOrg && active?.isEscalated && (
              <span className="meta-badge esc-badge">
                <ShieldCheck />
                Escalated
              </span>
            )}
          </div>

          {theme}
        </header>

        {/* Subtle toast banner */}
        {toast && (
          <div className="toast" role="status" aria-live="polite">
            <Check />
            {toast}
          </div>
        )}

        {/* Full-pane Organization views (22A-22H) */}
        {mainView === "org" && isOrg ? (
          <OrgView
            api={api}
            org={org}
            currentUserId={user.id}
            activeTab={orgHubTab}
            onTabChange={setOrgHubTab}
            onBackToChat={() => setMainView("chat")}
            onOrgUpdated={onOrgUpdated}
            onOrgDeleted={onOrgDeleted}
          />
        ) : inChat ? (
          <>
            <article
              ref={chatContainer}
              onScroll={handleScroll}
              className="conversation-container"
            >
              <div className="thread">
                {loadingHistory && (
                  <div className="thinking">
                    <LoaderCircle className="spin" />
                    Loading conversation…
                  </div>
                )}

                {messages.map((message, index) => {
                  const isUser = message.role === "user";
                  if (isUser) {
                    const userImgs = message.attachments || [];
                    return (
                      <div key={index} className="user-message">
                        <div className="user-message-stack">
                          {userImgs.length > 0 && (
                            <div
                              className={
                                userImgs.length === 1
                                  ? "msg-attachments single"
                                  : "msg-attachments"
                              }
                            >
                              {userImgs.map((att, imgIdx) => (
                                <button
                                  type="button"
                                  key={att.id || imgIdx}
                                  className="msg-attachment-btn"
                                  aria-label={`View ${att.filename || "screenshot"}`}
                                  onClick={() => setLightboxImage(att)}
                                >
                                  <img
                                    src={att.data_url}
                                    alt={att.filename || "Attached screenshot"}
                                  />
                                </button>
                              ))}
                            </div>
                          )}
                          <div className="bubble">{message.content}</div>
                        </div>
                      </div>
                    );
                  }

                  const sourceLabel = sourceBadgeLabel(message.response_source);
                  const isStreamingMsg = Boolean(message.streaming);
                  const canRate =
                    Boolean(active?.id) &&
                    !isStreamingMsg &&
                    !message.stopped &&
                    (message.message_type === "ticket" ||
                      message.followup_id != null);
                  const fb = message.feedback;
                  const isBusy = feedbackBusyIndex === index;

                  return (
                    <div key={index} className="assistant-message">
                      <div className="author">
                        <Orb size={30} spinning={isStreamingMsg} />
                        <span>Resolve</span>
                        {sourceLabel && (
                          <span
                            className={
                              message.response_source === "verified_kb"
                                ? "meta-badge verified-kb"
                                : "meta-badge"
                            }
                          >
                            <Sparkles />
                            {sourceLabel}
                          </span>
                        )}
                        {message.is_verified && (
                          <span className="meta-badge verified">
                            <Check />
                            Verified
                          </span>
                        )}
                        {fb?.saved_to_kb && (
                          <span className="meta-badge saved-kb">
                            <BookOpen />
                            In KB
                          </span>
                        )}
                      </div>

                      <div
                        className="response-content"
                        aria-busy={isStreamingMsg}
                      >
                        <MarkdownResponse content={message.content} />
                        {isStreamingMsg && (
                          <span className="typing-cursor" />
                        )}
                        {message.stopped && (
                          <p className="stopped-note">Generation stopped.</p>
                        )}
                      </div>

                      {!isStreamingMsg && (
                        <div className="message-actions">
                          <button
                            type="button"
                            className="copy"
                            onClick={() => copyResponse(message.content, index)}
                          >
                            {copied === index ? (
                              <>
                                <Check />
                                Copied
                              </>
                            ) : (
                              <>
                                <Copy />
                                Copy answer
                              </>
                            )}
                          </button>

                          {canRate && (
                            <>
                              <button
                                type="button"
                                className={
                                  fb?.decision === "helpful"
                                    ? "rate-btn active good"
                                    : "rate-btn"
                                }
                                aria-label="Mark answer helpful"
                                aria-pressed={fb?.decision === "helpful"}
                                disabled={isBusy}
                                onClick={() => handleThumbsUp(index, message)}
                              >
                                <ThumbsUp />
                              </button>

                              <button
                                type="button"
                                className={
                                  fb?.decision === "not_helpful"
                                    ? "rate-btn active bad"
                                    : "rate-btn"
                                }
                                aria-label="Mark answer not helpful or add correction"
                                aria-pressed={fb?.decision === "not_helpful"}
                                disabled={isBusy}
                                onClick={() =>
                                  handleOpenCorrection(
                                    index,
                                    message,
                                    "not_helpful"
                                  )
                                }
                              >
                                <ThumbsDown />
                              </button>

                              <button
                                type="button"
                                className="rate-btn"
                                aria-label="Add or edit response correction"
                                title="Suggest correction"
                                disabled={isBusy}
                                onClick={() =>
                                  handleOpenCorrection(
                                    index,
                                    message,
                                    fb?.decision || "helpful"
                                  )
                                }
                              >
                                <Pencil />
                              </button>
                            </>
                          )}
                        </div>
                      )}

                      {fb?.corrected_response && feedbackOpenIndex !== index && (
                        <div className="saved-correction">
                          <b>
                            <Check /> Saved correction
                          </b>
                          <p>{fb.corrected_response}</p>
                        </div>
                      )}

                      {feedbackOpenIndex === index && (
                        <FeedbackEditor
                          key={`${index}-${feedbackInitDecision}`}
                          initialDecision={feedbackInitDecision}
                          initialFeedback={fb}
                          defaultSaveToKb={user?.save_verified_to_kb !== false}
                          busy={isBusy}
                          onCancel={() => setFeedbackOpenIndex(null)}
                          onSubmit={(payload) =>
                            saveFeedback(index, message, payload)
                          }
                        />
                      )}
                    </div>
                  );
                })}

                {/* Thinking indicator before first token arrives */}
                {pending && !isStreamingText && (
                  <div className="assistant-message">
                    <div className="author">
                      <Orb size={30} spinning />
                      Resolve
                    </div>
                    <div className="thinking" role="status">
                      <span className="thinking-label">
                        {streamPhase === "searching"
                          ? "Searching knowledge base"
                          : "Thinking"}
                      </span>
                      <div className="thinking-dots">
                        <span />
                        <span />
                        <span />
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </article>

            <div className="chat-bottom">
              {showScrollButton && (
                <button
                  className="scroll-bottom"
                  aria-label="Scroll to latest message"
                  onClick={() => {
                    autoScroll.current = true;
                    scrollToBottom(true);
                  }}
                >
                  <ArrowDown />
                </button>
              )}

              {error && <p role="alert">{error}</p>}

              {historyFailed && (
                <button className="link" onClick={() => select(active)}>
                  Retry loading conversation
                </button>
              )}

              {composer}
            </div>
          </>
        ) : (
          /* Welcome screen */
          <div className="center">
            <div className="hero">
              <div className="hero-orb">
                <Orb size={108} />
              </div>

              <h1>
                Hello, <span>{user.name.trim().split(/\s+/)[0]}</span>
              </h1>

              <h2>How can I help you today?</h2>

              {composer}

              {error && <p role="alert">{error}</p>}

              <div className="prompts">
                {prompts.map(([Icon, label, value]) => (
                  <button
                    key={label}
                    onClick={() => {
                      setDraft((d) => d || value);
                      field.current?.focus();
                    }}
                  >
                    <span className="prompt-icon">
                      <Icon />
                    </span>
                    <span className="prompt-label">{label}</span>
                    <ArrowUpRight className="prompt-arrow" />
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        <footer>AI can make mistakes. Check important information.</footer>
      </main>

      {/* Modals */}
      {dialog === "account" && (
        <Modal wide close={() => setDialog("")}>
          <SettingsModal
            user={user}
            avatar={avatar}
            api={api}
            themeMode={themeMode}
            onUserUpdated={(updated) => setUser(updated)}
            onThemeChange={onThemeChange}
            onSwitchAccount={() => {
              abortRef.current?.abort();
              logout("Sign in or create another account.");
            }}
            onLogout={() => {
              abortRef.current?.abort();
              logout();
            }}
          />
        </Modal>
      )}

      {dialog === "tools" && (
        <Modal wide={toolsTab === "kb"} close={() => setDialog("")}>
          <ToolsModal
            api={api}
            initialTab={toolsTab}
            disableInsert={pending || loadingHistory || historyFailed}
            onInsertBrowserDetails={() => {
              setDialog("");
              setError("");
              setDraft((d) => d + "\nBrowser details: " + navigator.userAgent);
              if (mobile()) setOpen(false);
              requestAnimationFrame(() => field.current?.focus());
            }}
          />
        </Modal>
      )}

      {dialog === "rename" && renameTarget && (
        <Modal close={() => setDialog("")}>
          <h2>Rename conversation</h2>
          <form className="settings-form" onSubmit={confirmRename}>
            <label>
              Title
              <input
                ref={renameInputRef}
                type="text"
                maxLength={120}
                required
                value={renameValue}
                onChange={(e) => setRenameValue(e.target.value)}
                placeholder="Enter a short title"
              />
            </label>
            <div className="feedback-drawer-actions">
              <button type="button" onClick={() => setDialog("")}>
                Cancel
              </button>
              <button
                type="submit"
                className="primary"
                disabled={!renameValue.trim() || managingId === renameTarget.id}
              >
                {managingId === renameTarget.id ? (
                  <LoaderCircle className="spin" />
                ) : (
                  "Save"
                )}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {dialog === "delete" && deleteTarget && (
        <Modal close={() => setDialog("")}>
          <h2>Delete conversation?</h2>
          <p>
            “{displayTitle(deleteTarget)}” and its messages, feedback, and
            linked private Knowledge Base entries will be permanently removed.
          </p>
          <div className="feedback-drawer-actions">
            <button type="button" onClick={() => setDialog("")}>
              Cancel
            </button>
            <button
              type="button"
              className="danger-solid-btn"
              disabled={managingId === deleteTarget.id}
              onClick={confirmDelete}
            >
              {managingId === deleteTarget.id ? (
                <LoaderCircle className="spin" />
              ) : (
                "Delete"
              )}
            </button>
          </div>
        </Modal>
      )}

      {lightboxImage && (
        <Modal wide close={() => setLightboxImage(null)}>
          <div className="lightbox">
            <img
              src={lightboxImage.data_url}
              alt={lightboxImage.filename || "Screenshot preview"}
            />
            <div className="lightbox-meta">
              <b>{lightboxImage.filename || "screenshot.png"}</b>
              {lightboxImage.size_bytes ? (
                <small>{formatBytes(lightboxImage.size_bytes)}</small>
              ) : null}
            </div>
          </div>
        </Modal>
      )}

      {dialog === "escalate" && isOrg && active && (
        <Modal close={() => setDialog("")}>
          <h2>Escalate to IT support</h2>
          <p>
            Send this unresolved conversation to <b>{org.name}</b>’s IT support
            team{org.it_support_email ? ` (${org.it_support_email})` : ""}.
          </p>
          <form className="settings-form" onSubmit={submitEscalation}>
            <label>
              Priority
              <select
                value={escPriority}
                onChange={(e) => setEscPriority(e.target.value)}
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </select>
            </label>
            <label>
              Why does this need IT support?
              <textarea
                rows={3}
                required
                minLength={5}
                maxLength={2000}
                placeholder="Describe what you already tried and any impact…"
                value={escReason}
                onChange={(e) => setEscReason(e.target.value)}
              />
            </label>
            <div className="feedback-drawer-actions">
              <button type="button" onClick={() => setDialog("")}>
                Cancel
              </button>
              <button type="submit" className="primary" disabled={escBusy}>
                {escBusy ? (
                  <LoaderCircle className="spin" />
                ) : (
                  "Escalate ticket"
                )}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
