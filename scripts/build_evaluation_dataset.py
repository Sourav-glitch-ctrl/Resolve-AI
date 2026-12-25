import json
import re
import requests

from pathlib import Path
from backend.app.core.config import settings


# -------------------- PATH CONFIGURATION --------------------

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BASE_DIR / "data/processed/cleaned_issues.json"

OUTPUT_PATH = (
    BASE_DIR / "data/evaluation/targeted_duplicate_candidates.json"
)


# -------------------- API CONFIGURATION --------------------

headers = {
    "Accept": "application/vnd.github+json"
}

if settings.github_token:
    headers["Authorization"] = f"Bearer {settings.github_token}"


# -------------------- FETCH DUPLICATE REPORTS --------------------

def fetch_duplicate_reports(limit=40):

    url = "https://api.github.com/search/issues"

    params = {
        "q": (
            f'repo:{settings.github_repo} '
            f'is:issue is:closed label:"*duplicate"'
        ),
        "per_page": min(limit, 100),
        "sort": "created",
        "order": "desc"
    }

    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    reports = []

    for issue in response.json()["items"]:

        reports.append({
            "issue_number": issue["number"],
            "title": issue["title"],
            "body": issue["body"] or "",
            "created_at": issue["created_at"],
            "url": issue["html_url"]
        })

    print(f"Fetched {len(reports)} duplicate-labelled reports")

    return reports


# -------------------- FETCH ISSUE COMMENTS --------------------

def fetch_comments(issue_number):

    url = (
        f"https://api.github.com/repos/"
        f"{settings.github_repo}/issues/"
        f"{issue_number}/comments?per_page=100"
    )

    comments = []

    while url:

        response = requests.get(
            url,
            headers=headers,
            timeout=30
        )

        response.raise_for_status()

        comments.extend(response.json())

        url = response.links.get("next", {}).get("url")

    return comments


# -------------------- BUILD EVALUATION CANDIDATES --------------------

def build_candidates(issues, duplicate_issues):

    issue_lookup = {
        issue["issue_number"]: issue
        for issue in issues
    }

    candidates = []

    print(f"Duplicate-labelled issues: {len(duplicate_issues)}")

    for issue in duplicate_issues:

        issue_number = issue["issue_number"]

        print(f"Inspecting issue #{issue_number}")

        try:

            comments = fetch_comments(issue_number)

        except requests.RequestException as error:

            print(f"API request failed: {error}")
            print("Saving candidates collected so far.")

            break

        for comment in comments:

            body = comment["body"] or ""

            # Only inspect duplicate-related comments
            if "duplicate" not in body.lower():
                continue

            # Extract referenced issue numbers
            references = re.findall(
                rf"(?:#|https://github\.com/"
                rf"{re.escape(settings.github_repo)}/issues/)(\d+)",
                body
            )

            for reference in sorted(set(references)):

                target_number = int(reference)

                # Ignore references to the same issue
                if target_number == issue_number:
                    continue

                target = issue_lookup.get(target_number)

                # Check corpus availability and chronological order
                eligible = (
                    target is not None
                    and target["created_at"] < issue["created_at"]
                )

                candidates.append({

                    "query_issue_number": issue_number,
                    "query_title": issue["title"],
                    "query_body": issue["body"],
                    "query_created_at": issue["created_at"],
                    "query_url": issue["url"],

                    "target_issue_number": target_number,

                    "target_title": (
                        target["title"] if target else None
                    ),

                    "target_in_corpus": target is not None,
                    "eligible": eligible,

                    "evidence": body,
                    "evidence_url": comment["html_url"],

                    "verified": False

                })

    return candidates


# -------------------- MAIN FUNCTION --------------------

def main():

    # Load existing historical issues
    with open(DATA_PATH, "r", encoding="utf-8") as file:

        issues = json.load(file)

    print(f"Existing historical issues: {len(issues)}")

    # Fetch targeted duplicate reports
    duplicate_issues = fetch_duplicate_reports(limit=40)

    # Extract potential duplicate relationships
    candidates = build_candidates(
        issues,
        duplicate_issues
    )

    # Create output directory
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Save evaluation candidates
    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:

        json.dump(
            candidates,
            file,
            indent=4,
            ensure_ascii=False
        )

    eligible_count = sum(
        candidate["eligible"]
        for candidate in candidates
    )

    unique_pairs = {
        (
            candidate["query_issue_number"],
            candidate["target_issue_number"]
        )
        for candidate in candidates
    }

    print("\n-------- Evaluation Dataset Summary --------")

    print(f"Historical issues: {len(issues)}")
    print(f"Duplicate reports: {len(duplicate_issues)}")
    print(f"Candidate records: {len(candidates)}")
    print(f"Unique candidate pairs: {len(unique_pairs)}")
    print(f"Eligible candidate records: {eligible_count}")
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":

    main()