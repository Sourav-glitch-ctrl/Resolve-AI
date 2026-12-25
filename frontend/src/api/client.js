// Only expose customer-facing ticket information

function ticket({
  id,
  query,
  title,
  ai_response,
  created_at,
  updated_at,
  is_pinned,
  is_verified,
  is_escalated,
  organization_id,
  response_source,
  category,
}) {
  return {
    id,
    query,
    title: title || "",
    answer: ai_response,
    date: created_at,
    updatedAt: updated_at || created_at,
    isPinned: Boolean(is_pinned),
    isVerified: Boolean(is_verified),
    isEscalated: Boolean(is_escalated),
    organizationId: organization_id ?? null,
    responseSource: response_source || null,
    category: category || null,
  };
}

async function readErrorMessage(res, path) {
  try {
    const body = await res.json();
    if (typeof body?.detail === "string" && body.detail.trim()) {
      return body.detail;
    }
    if (Array.isArray(body?.detail) && body.detail[0]?.msg) {
      return body.detail[0].msg;
    }
  } catch {
    // Ignore JSON parse errors and fall back to friendly defaults
  }

  if (res.status >= 500) return "Support is unavailable. Please try again.";
  if (path === "/auth/login") return "Check your email and password.";
  if (path === "/auth/register") return "Could not create account.";
  if (res.status === 404) return "Conversation not found.";
  return "Request failed. Please try again.";
}

async function consumeSse(res, handlers) {
  const reader = res.body?.getReader();
  if (!reader) {
    throw Error("Streaming is not supported in this browser.");
  }

  const decoder = new TextDecoder();
  let buffer = "";

  function processFrame(rawFrame) {
    const frame = rawFrame.replace(/\r/g, "");
    if (!frame.trim()) return;

    let eventName = "message";
    const dataLines = [];

    for (const line of frame.split("\n")) {
      if (line.startsWith("event:")) {
        eventName = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trimStart());
      }
    }

    if (!dataLines.length) return;

    let payload;
    try {
      payload = JSON.parse(dataLines.join("\n"));
    } catch {
      return;
    }

    if (eventName === "meta") handlers.onMeta?.(payload);
    else if (eventName === "token") handlers.onToken?.(payload.text || "");
    else if (eventName === "done") handlers.onDone?.(payload);
    else if (eventName === "error") {
      throw Error(payload.detail || "Unable to generate a response.");
    }
  }

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    let separatorIndex = buffer.indexOf("\n\n");
    while (separatorIndex !== -1) {
      const frame = buffer.slice(0, separatorIndex);
      buffer = buffer.slice(separatorIndex + 2);
      processFrame(frame);
      separatorIndex = buffer.indexOf("\n\n");
    }
  }

  if (buffer.trim()) {
    processFrame(buffer);
  }
}

export function client(token, expire) {

  async function request(path, { method = "GET", data } = {}) {
    const form = data instanceof URLSearchParams;
    const multipart = data instanceof FormData;
    const headers = token ? { Authorization: "Bearer " + token } : {};

    if (data !== undefined && !form && !multipart) {
      headers["Content-Type"] = "application/json";
    }

    let res;
    try {
      res = await fetch("/api" + path, {
        method,
        headers,
        body:
          data === undefined
            ? undefined
            : form || multipart
              ? data
              : JSON.stringify(data),
        cache: "no-store",
      });
    } catch {
      throw Error("Connection lost. Please check your network.");
    }

    if (res.status === 401 && token && path !== "/auth/change-password") {
      expire(token);
    }

    if (!res.ok) {
      throw Error(await readErrorMessage(res, path));
    }

    if (res.status === 204) return null;
    return res.json();
  }

  async function stream(path, data, handlers, signal) {
    const headers = {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    };
    if (token) {
      headers.Authorization = "Bearer " + token;
    }

    let res;
    try {
      res = await fetch("/api" + path, {
        method: "POST",
        headers,
        body: JSON.stringify(data),
        cache: "no-store",
        signal,
      });
    } catch (err) {
      if (err?.name === "AbortError") throw err;
      throw Error("Connection lost. Please check your network.");
    }

    if (res.status === 401 && token) {
      expire(token);
    }

    if (!res.ok) {
      throw Error(await readErrorMessage(res, path));
    }

    await consumeSse(res, handlers);
  }

  return {
    // Authentication & profile settings (17E)
    register: (details) =>
      request("/auth/register", { method: "POST", data: details }),

    login: (username, password) =>
      request("/auth/login", {
        method: "POST",
        data: new URLSearchParams({ username, password }),
      }),

    authProviders: () => request("/auth/providers"),

    loginWithGoogle: (id_token) =>
      request("/auth/google", {
        method: "POST",
        data: { id_token },
      }),

    loginWithApple: (id_token, name) =>
      request("/auth/apple", {
        method: "POST",
        data: name ? { id_token, name } : { id_token },
      }),

    me: () => request("/auth/me"),

    updateProfile: (updates) =>
      request("/auth/me", { method: "PATCH", data: updates }),

    changePassword: (current_password, new_password) =>
      request("/auth/change-password", {
        method: "POST",
        data: current_password
          ? { current_password, new_password }
          : { new_password },
      }),

    // Ticket & chat management (17D + 22C workspace isolation)
    history: async (organizationId = null) => {
      const qs =
        organizationId !== null && organizationId !== undefined
          ? `?organization_id=${encodeURIComponent(organizationId)}`
          : "";
      return (await request("/tickets" + qs)).map(ticket);
    },

    send: async (query, images = [], organizationId = null) => {
      const payload = { query };
      if (images.length) payload.images = images;
      if (organizationId !== null && organizationId !== undefined) {
        payload.organization_id = organizationId;
      }
      return ticket(await request("/tickets", { method: "POST", data: payload }));
    },

    updateTicket: async (ticketId, updates) =>
      ticket(
        await request(`/tickets/${ticketId}`, {
          method: "PATCH",
          data: updates,
        })
      ),

    deleteTicket: (ticketId) =>
      request(`/tickets/${ticketId}`, { method: "DELETE" }),

    getConversation: (ticketId) =>
      request(`/tickets/${ticketId}/conversation`),

    sendFollowup: (ticketId, query, images = []) =>
      request(`/tickets/${ticketId}/followup`, {
        method: "POST",
        data: images.length ? { query, images } : { query },
      }),

    // Feedback system (18)
    submitFeedback: (ticketId, payload) =>
      request(`/tickets/${ticketId}/feedback`, {
        method: "POST",
        data: payload,
      }),

    // Knowledge base expansion (19)
    listKnowledge: () => request("/knowledge"),

    deleteKnowledge: (entryId) =>
      request(`/knowledge/${entryId}`, { method: "DELETE" }),

    // Real-time streaming (20)
    streamNewTicket: (query, images, handlers, signal, organizationId = null) => {
      const payload = { query };
      if (images?.length) payload.images = images;
      if (organizationId !== null && organizationId !== undefined) {
        payload.organization_id = organizationId;
      }
      return stream(
        "/tickets/stream",
        payload,
        {
          ...handlers,
          onDone: (raw) => handlers.onDone?.(ticket(raw)),
        },
        signal
      );
    },

    streamFollowup: (ticketId, query, images, handlers, signal) =>
      stream(
        `/tickets/${ticketId}/followup/stream`,
        images?.length ? { query, images } : { query },
        handlers,
        signal
      ),

    // Phase 22A & 22B: Organizations & Roles
    listOrganizations: () => request("/organizations"),

    createOrganization: (data) =>
      request("/organizations", { method: "POST", data }),

    joinOrganization: (invite_code) =>
      request("/organizations/join", { method: "POST", data: { invite_code } }),

    getOrganization: (orgId) => request(`/organizations/${orgId}`),

    updateOrganization: (orgId, data) =>
      request(`/organizations/${orgId}`, { method: "PATCH", data }),

    deleteOrganization: (orgId) =>
      request(`/organizations/${orgId}`, { method: "DELETE" }),

    listOrgMembers: (orgId) => request(`/organizations/${orgId}/members`),

    addOrgMember: (orgId, email, role) =>
      request(`/organizations/${orgId}/members`, {
        method: "POST",
        data: { email, role },
      }),

    updateOrgMemberRole: (orgId, memberId, role) =>
      request(`/organizations/${orgId}/members/${memberId}`, {
        method: "PATCH",
        data: { role },
      }),

    removeOrgMember: (orgId, memberId) =>
      request(`/organizations/${orgId}/members/${memberId}`, {
        method: "DELETE",
      }),

    // Phase 22C & 22D: Organization Knowledge & Ingestion
    listOrgKnowledge: (orgId) => request(`/organizations/${orgId}/knowledge`),

    uploadOrgDocument: (orgId, file) => {
      const fd = new FormData();
      fd.append("file", file);
      return request(`/organizations/${orgId}/knowledge/upload`, {
        method: "POST",
        data: fd,
      });
    },

    addManualOrgKnowledge: (orgId, data) =>
      request(`/organizations/${orgId}/knowledge/manual`, {
        method: "POST",
        data,
      }),

    deleteOrgDocument: (orgId, documentId) =>
      request(
        `/organizations/${orgId}/knowledge/document/${encodeURIComponent(documentId)}`,
        { method: "DELETE" }
      ),

    // Phase 22E & 22F: Google Drive, GitHub & Jira Integrations
    listOrgIntegrations: (orgId) =>
      request(`/organizations/${orgId}/integrations`),

    saveOrgIntegration: (orgId, provider, data) =>
      request(`/organizations/${orgId}/integrations/${provider}`, {
        method: "PUT",
        data,
      }),

    deleteOrgIntegration: (orgId, provider) =>
      request(`/organizations/${orgId}/integrations/${provider}`, {
        method: "DELETE",
      }),

    syncOrgIntegration: (orgId, provider) =>
      request(`/organizations/${orgId}/integrations/${provider}/sync`, {
        method: "POST",
      }),

    // Phase 22G: Unresolved Ticket Escalations
    escalateTicket: (orgId, ticketId, data) =>
      request(`/organizations/${orgId}/tickets/${ticketId}/escalate`, {
        method: "POST",
        data,
      }),

    listOrgEscalations: (orgId) =>
      request(`/organizations/${orgId}/escalations`),

    updateOrgEscalation: (orgId, escId, data) =>
      request(`/organizations/${orgId}/escalations/${escId}`, {
        method: "PATCH",
        data,
      }),

    // Phase 22H: Admin Dashboard & Analytics
    getOrgAnalytics: (orgId) => request(`/organizations/${orgId}/analytics`),
  };
}
