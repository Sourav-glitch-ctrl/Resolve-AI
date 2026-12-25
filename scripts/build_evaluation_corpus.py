import json
import requests

from pathlib import Path
from backend.app.core.config import settings
from scripts.clean_issues import clean_issues


BASE_DIR = Path(__file__).resolve().parents[1]

EVAL_DIR = BASE_DIR / "data/evaluation"

PAIRS_PATH = EVAL_DIR / "verified_duplicate_pairs.json"
ORIGINALS_PATH = EVAL_DIR / "verified_original_issues.json"
OUTPUT_PATH = EVAL_DIR / "evaluation_corpus.json"


headers = {
    "Accept": "application/vnd.github+json"
}

if settings.github_token:
    headers["Authorization"] = f"Bearer {settings.github_token}"


def fetch_background_issues(cutoff_date, excluded_ids, limit=500):

    issues = []

    seen = set(excluded_ids)

    url = "https://api.github.com/search/issues"

    for page in range(1, 11):

        params = {
            "q": (
                f"repo:{settings.github_repo} "
                f"is:issue created:<{cutoff_date}"
            ),
            "per_page": 100,
            "page": page,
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

        data = response.json()["items"]

        if not data:
            break

        for issue in data:

            issue_number = issue["number"]

            if issue_number in seen:
                continue

            # Verify issue existed before the cutoff
            if issue["created_at"][:10] >= cutoff_date:
                continue

            issues.append({
                "issue_number": issue_number,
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

            seen.add(issue_number)

            if len(issues) >= limit:
                break

        print(f"Page {page}: Collected {len(issues)} background issues")

        if len(issues) >= limit:
            break

    return issues


def main():

    with open(PAIRS_PATH, encoding="utf-8") as file:
        pairs = json.load(file)

    with open(ORIGINALS_PATH, encoding="utf-8") as file:
        originals = json.load(file)

    # Find the earliest evaluation query date
    cutoff_date = min(
        pair["query_created_at"][:10]
        for pair in pairs
    )

    query_ids = {
        pair["query_issue_number"]
        for pair in pairs
    }

    target_ids = {
        issue["issue_number"]
        for issue in originals
    }

    excluded_ids = query_ids | target_ids

    print(f"Evaluation queries: {len(pairs)}")
    print(f"Verified targets: {len(originals)}")
    print(f"Cutoff date: {cutoff_date}")

    background_issues = fetch_background_issues(
        cutoff_date,
        excluded_ids,
        limit=500
    )

    # Combine verified targets and background issues
    corpus = originals + background_issues

    cleaned_corpus = clean_issues(corpus)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:

        json.dump(
            cleaned_corpus,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nEvaluation Corpus Summary")
    print(f"Verified targets: {len(originals)}")
    print(f"Background issues: {len(background_issues)}")
    print(f"Total cleaned issues: {len(cleaned_corpus)}")
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()