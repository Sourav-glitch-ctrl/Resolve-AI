import os
import re
import requests


LOCAL_SOURCE_TYPES = {
    "verified_solution",
    "org_verified",
    "pdf",
    "docx",
    "csv",
    "txt",
    "md",
    "google_drive",
    "github_org",
    "jira",
}


class EvidenceExtractor:

    def __init__(self):

        self.base_url = (
            "https://api.github.com/repos/microsoft/vscode/issues"
        )

        self.headers = {
            "Accept": "application/vnd.github+json"
        }

        token = os.getenv("GITHUB_TOKEN")

        if token:
            self.headers["Authorization"] = f"Bearer {token}"

    def clean_text(self, text):

        text = re.sub(
            r"<!--.*?-->",
            "",
            text or "",
            flags=re.DOTALL
        )

        return text.strip()

    def fetch_comments(self, issue_number):

        if issue_number is None:
            return []

        url = f"{self.base_url}/{issue_number}/comments"

        try:

            response = requests.get(
                url,
                headers=self.headers,
                params={"per_page": 5},
                timeout=10
            )

            response.raise_for_status()

            comments = response.json()

            return [
                {
                    "author": comment["user"]["login"],
                    "body": self.clean_text(comment["body"])[:1500],
                    "url": comment["html_url"]
                }
                for comment in comments
            ]

        except requests.RequestException as error:

            print(f"Unable to fetch comments: {error}")

            return []

    def extract(self, results):

        evidence = []

        for issue in results:

            source_type = issue.get("source_type", "github")

            # Verified solutions & organization knowledge entries live locally — never fetch public GitHub comments
            if source_type in LOCAL_SOURCE_TYPES:
                is_verified = source_type in ("verified_solution", "org_verified")
                entry = {
                    "source_type": source_type,
                    "verified": is_verified,
                    "title": issue["title"],
                    "document_name": issue.get("document_name"),
                    "problem": self.clean_text(issue.get("body"))[:2000],
                    "verified_solution": self.clean_text(
                        issue.get("solution")
                    )[:3500],
                    "similarity_score": issue["similarity_score"],
                    "source": (
                        "Verified Knowledge Base"
                        if is_verified
                        else f"Organization KB ({source_type})"
                    ),
                }
                raw_url = issue.get("url") or ""
                if raw_url.startswith("http://") or raw_url.startswith("https://"):
                    entry["url"] = raw_url
                evidence.append(entry)
                continue

            comments = self.fetch_comments(
                issue.get("issue_number")
            )

            evidence.append({
                "source_type": source_type,
                "verified": False,
                "issue_number": issue.get("issue_number"),
                "title": issue["title"],
                "description": self.clean_text(
                    issue.get("body")
                )[:2000],
                "similarity_score": issue["similarity_score"],
                "comments": comments,
                "source": issue.get("url")
            })

        return evidence
