import ipaddress
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx
from sqlalchemy.orm import Session

from backend.app.core.crypto import decrypt_secret_dict
from backend.app.models.integration import OrgIntegration
from backend.app.services.ingestion_service import (
    chunk_text,
    ingest_chunks,
    ingest_uploaded_file,
)


def _validate_https_url(raw_url: str, label: str) -> str:
    url = (raw_url or "").strip().rstrip("/")
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError(f"{label} must be a valid https:// URL.")
    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        raise ValueError(f"{label} cannot point to localhost.")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ValueError(f"{label} cannot point to a private IP address.")
    except ValueError as exc:
        if "cannot point" in str(exc):
            raise
    return url


def _adf_to_text(node) -> str:
    """Recursively flatten Atlassian Document Format (Jira v3) JSON to plain text."""
    if not node:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, dict):
        if node.get("type") == "text":
            return node.get("text", "")
        children = node.get("content") or []
        text = " ".join(_adf_to_text(c) for c in children)
        if node.get("type") in ("paragraph", "heading", "listItem"):
            return text.strip() + "\n"
        return text
    if isinstance(node, list):
        return " ".join(_adf_to_text(item) for item in node)
    return ""


def _refresh_google_access_token(secrets: dict) -> str:
    access_token = (secrets.get("access_token") or "").strip()
    refresh_token = (secrets.get("refresh_token") or "").strip()
    client_id = (secrets.get("client_id") or "").strip()
    client_secret = (secrets.get("client_secret") or "").strip()

    if refresh_token and client_id and client_secret:
        resp = httpx.post(
            "https://oauth2.googleapis.com/token",
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": client_id,
                "client_secret": client_secret,
            },
            timeout=15,
        )
        if resp.status_code >= 400:
            raise ValueError("Failed to refresh Google Drive access token.")
        token = resp.json().get("access_token", "").strip()
        if token:
            return token

    if not access_token:
        raise ValueError(
            "Provide a Google Drive access token (or refresh token + client ID/secret)."
        )
    return access_token


def sync_google_drive(
    db: Session,
    integration: OrgIntegration,
    owner_id: int,
) -> int:
    secrets = decrypt_secret_dict(integration.credentials_encrypted)
    token = _refresh_google_access_token(secrets)
    config = integration.config or {}
    folder_id = (config.get("folder_id") or "").strip()
    max_files = min(int(config.get("max_files") or 20), 50)

    if folder_id and not re.fullmatch(r"[a-zA-Z0-9_-]{3,128}", folder_id):
        raise ValueError("Invalid Google Drive folder ID.")

    q_parts = ["trashed = false"]
    if folder_id:
        q_parts.append(f"'{folder_id}' in parents")
    supported = [
        "application/vnd.google-apps.document",
        "application/vnd.google-apps.spreadsheet",
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "text/csv",
        "text/plain",
        "text/markdown",
    ]
    q_parts.append(
        "(" + " or ".join(f"mimeType = '{m}'" for m in supported) + ")"
    )

    headers = {"Authorization": f"Bearer {token}"}
    with httpx.Client(headers=headers, timeout=25) as client:
        list_resp = client.get(
            "https://www.googleapis.com/drive/v3/files",
            params={
                "q": " and ".join(q_parts),
                "pageSize": max_files,
                "fields": "files(id,name,mimeType,webViewLink)",
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true",
            },
        )
        if list_resp.status_code == 401:
            raise ValueError("Google Drive token is invalid or expired.")
        list_resp.raise_for_status()
        files = list_resp.json().get("files", [])

        ingested = 0
        for f in files:
            file_id = f["id"]
            name = f.get("name", "drive_document")
            mime = f.get("mimeType", "")
            web_url = f.get("webViewLink")

            if mime == "application/vnd.google-apps.document":
                r = client.get(
                    f"https://www.googleapis.com/drive/v3/files/{file_id}/export",
                    params={"mimeType": "text/plain"},
                )
                r.raise_for_status()
                raw_bytes = r.content
                fname = name if name.lower().endswith(".txt") else f"{name}.txt"
            elif mime == "application/vnd.google-apps.spreadsheet":
                r = client.get(
                    f"https://www.googleapis.com/drive/v3/files/{file_id}/export",
                    params={"mimeType": "text/csv"},
                )
                r.raise_for_status()
                raw_bytes = r.content
                fname = name if name.lower().endswith(".csv") else f"{name}.csv"
            else:
                r = client.get(
                    f"https://www.googleapis.com/drive/v3/files/{file_id}",
                    params={"alt": "media"},
                )
                r.raise_for_status()
                raw_bytes = r.content
                fname = name

            ingest_uploaded_file(
                db,
                organization_id=integration.organization_id,
                owner_id=owner_id,
                filename=fname,
                data=raw_bytes,
                source_type_override="google_drive",
                source_url=web_url,
                document_id=f"gdrive:{file_id}",
                labels=["Google Drive"],
            )
            ingested += 1

    return ingested


def sync_github_org(
    db: Session,
    integration: OrgIntegration,
    owner_id: int,
) -> int:
    config = integration.config or {}
    repo = (config.get("repo") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("GitHub repository must look like 'owner/repo'.")

    state = config.get("state") or "all"
    if state not in ("open", "closed", "all"):
        state = "all"
    label_filter = (config.get("labels") or "").strip()
    max_issues = min(int(config.get("max_issues") or 25), 100)

    secrets = decrypt_secret_dict(integration.credentials_encrypted)
    pat = (secrets.get("token") or "").strip()

    headers = {"Accept": "application/vnd.github+json"}
    if pat:
        headers["Authorization"] = f"Bearer {pat}"

    params = {"state": state, "per_page": min(max_issues, 100)}
    if label_filter:
        params["labels"] = label_filter

    with httpx.Client(headers=headers, timeout=20) as client:
        resp = client.get(f"https://api.github.com/repos/{repo}/issues", params=params)
        if resp.status_code == 401:
            raise ValueError("GitHub token is invalid.")
        if resp.status_code == 404:
            raise ValueError(f"Repository '{repo}' not found or token lacks access.")
        resp.raise_for_status()
        items = [it for it in resp.json() if "pull_request" not in it][:max_issues]

        ingested = 0
        for issue in items:
            num = issue["number"]
            title = issue.get("title") or f"Issue #{num}"
            body = (issue.get("body") or "").strip()
            html_url = issue.get("html_url")
            labels = [
                lbl.get("name", "")
                for lbl in (issue.get("labels") or [])
                if lbl.get("name")
            ] + ["GitHub"]

            comments_text = []
            if issue.get("comments", 0) > 0:
                cr = client.get(
                    f"https://api.github.com/repos/{repo}/issues/{num}/comments",
                    params={"per_page": 5},
                )
                if cr.status_code == 200:
                    for c in cr.json():
                        c_body = (c.get("body") or "").strip()[:1000]
                        if c_body:
                            author = c.get("user", {}).get("login", "user")
                            comments_text.append(f"{author}: {c_body}")

            full_solution = "\n\n".join(
                p for p in [body[:2500], "\n---\n".join(comments_text)] if p
            ) or title
            raw_chunks = chunk_text(full_solution, max_chunks=4)
            chunks = [
                {
                    "title": f"#{num}: {title}" if idx == 1 else f"#{num}: {title} (Part {idx})",
                    "description": part,
                    "solution": part,
                }
                for idx, part in enumerate(raw_chunks, start=1)
            ]
            ingest_chunks(
                db,
                organization_id=integration.organization_id,
                owner_id=owner_id,
                document_name=f"{repo}#{num} · {title[:120]}",
                source_type="github_org",
                chunks=chunks,
                labels=labels[:10],
                source_url=html_url,
                document_id=f"gh:{repo}:{num}",
            )
            ingested += 1

    return ingested


def sync_jira(
    db: Session,
    integration: OrgIntegration,
    owner_id: int,
) -> int:
    config = integration.config or {}
    base_url = _validate_https_url(config.get("base_url", ""), "Jira Base URL")
    email = (config.get("email") or "").strip()
    project_key = (config.get("project_key") or "").strip()
    max_issues = min(int(config.get("max_issues") or 25), 100)

    if not email:
        raise ValueError("Jira account email is required.")
    if project_key and not re.fullmatch(r"[A-Za-z0-9_]{1,32}", project_key):
        raise ValueError("Invalid Jira project key.")

    secrets = decrypt_secret_dict(integration.credentials_encrypted)
    api_token = (secrets.get("api_token") or "").strip()
    if not api_token:
        raise ValueError("Jira API token is required.")

    jql = (
        f'project = "{project_key}" ORDER BY updated DESC'
        if project_key
        else "ORDER BY updated DESC"
    )

    with httpx.Client(
        auth=(email, api_token),
        headers={"Accept": "application/json"},
        timeout=25,
    ) as client:
        # Use Jira v3 search/jql endpoint with fallback to v2 search
        resp = client.get(
            f"{base_url}/rest/api/3/search/jql",
            params={
                "jql": jql,
                "maxResults": max_issues,
                "fields": "summary,description,status,resolution,labels,comment",
            },
        )
        if resp.status_code == 404:
            resp = client.get(
                f"{base_url}/rest/api/2/search",
                params={
                    "jql": jql,
                    "maxResults": max_issues,
                    "fields": "summary,description,status,resolution,labels,comment",
                },
            )
        if resp.status_code in (401, 403):
            raise ValueError("Jira authentication failed. Verify email and API token.")
        resp.raise_for_status()
        issues = resp.json().get("issues", [])

        ingested = 0
        for issue in issues:
            key = issue.get("key", "ISSUE")
            fields = issue.get("fields") or {}
            summary = (fields.get("summary") or key).strip()
            desc = _adf_to_text(fields.get("description")).strip()
            status_name = (fields.get("status") or {}).get("name", "")
            resolution_name = (fields.get("resolution") or {}).get("name", "")
            labels = list(fields.get("labels") or []) + ["Jira"]
            if status_name:
                labels.append(status_name)

            comments = []
            for c in ((fields.get("comment") or {}).get("comments") or [])[-5:]:
                body_txt = _adf_to_text(c.get("body")).strip()[:800]
                if body_txt:
                    comments.append(body_txt)

            solution_parts = [p for p in [desc[:2500], "\n---\n".join(comments)] if p]
            if resolution_name:
                solution_parts.insert(0, f"Resolution: {resolution_name}")
            combined = "\n\n".join(solution_parts) or summary

            chunks = [
                {
                    "title": f"{key}: {summary}" if idx == 1 else f"{key}: {summary} (Part {idx})",
                    "description": part,
                    "solution": part,
                }
                for idx, part in enumerate(chunk_text(combined, max_chunks=4), start=1)
            ]

            ingest_chunks(
                db,
                organization_id=integration.organization_id,
                owner_id=owner_id,
                document_name=f"{key} · {summary[:120]}",
                source_type="jira",
                chunks=chunks,
                labels=labels[:10],
                source_url=f"{base_url}/browse/{key}",
                document_id=f"jira:{key}",
            )
            ingested += 1

    return ingested


def run_integration_sync(
    db: Session,
    integration: OrgIntegration,
    owner_id: int,
) -> dict:
    try:
        if integration.provider == "google_drive":
            count = sync_google_drive(db, integration, owner_id)
        elif integration.provider == "github":
            count = sync_github_org(db, integration, owner_id)
        elif integration.provider == "jira":
            count = sync_jira(db, integration, owner_id)
        else:
            raise ValueError(f"Unsupported provider: {integration.provider}")

        integration.last_synced_at = datetime.now(timezone.utc)
        integration.last_sync_status = "success"
        integration.last_sync_message = f"Synced {count} item(s) into the organization Knowledge Base."
        integration.last_synced_count = count
        db.commit()
        db.refresh(integration)
        return {"status": "success", "synced_count": count, "message": integration.last_sync_message}
    except Exception as exc:
        db.rollback()
        integration.last_synced_at = datetime.now(timezone.utc)
        integration.last_sync_status = "error"
        integration.last_sync_message = str(exc)[:500]
        db.commit()
        db.refresh(integration)
        return {"status": "error", "synced_count": 0, "message": integration.last_sync_message}
