import sys
import json
import requests
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))

from backend.app.core.config import settings

API_URL = "https://api.github.com/search/issues"

headers = {
    "Accept": "application/vnd.github+json"
}

if settings.github_token:
    headers["Authorization"] = f"Bearer {settings.github_token}"


def fetch_issues():
    issues = []
    page = 1
    limit = settings.github_issue_limit

    while len(issues) < limit:

        params = {
            "q": f"repo:{settings.github_repo} is:issue is:closed",
            "per_page": 100,
            "page": page,
            "sort": "created",
            "order": "desc"
        }

        response = requests.get(
            API_URL,
            headers=headers,
            params=params,
            timeout=30
        )

        if not response.ok:
            print(response.text)
            response.raise_for_status()

        data = response.json()["items"]

        if not data:
            break

        for issue in data:
            issues.append({
                "issue_number": issue["number"],
                "title": issue["title"],
                "body": issue["body"] or "",
                "labels": [
                    label["name"]
                    for label in issue["labels"]
                ],
                "state": issue["state"],
                "created_at": issue["created_at"],
                "closed_at": issue["closed_at"],
                "comments_count": issue["comments"],
                "url": issue["html_url"]
            })

            if len(issues) >= limit:
                break

        print(f"Page {page}: Collected {len(issues)} issues")

        page += 1

    return issues


def save_issues(issues):

    output_path = BASE_DIR / "data" / "raw" / "issues.json"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(issues, file, indent=4, ensure_ascii=False)

    print(f"Successfully saved {len(issues)} issues.")
    print(f"File location: {output_path}")


if __name__ == "__main__":
    issues = fetch_issues()
    save_issues(issues)