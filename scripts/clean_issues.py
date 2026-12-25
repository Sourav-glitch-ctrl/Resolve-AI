import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = BASE_DIR / "data/raw/issues.json"
OUTPUT_PATH = BASE_DIR / "data/processed/cleaned_issues.json"


def clean_text(text):

    if not text:
        return ""

    # Remove HTML comments
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)

    # Remove Markdown images
    text = re.sub(r"!\[.*?\]\(.*?\)", " ", text)

    # Remove HTML images
    text = re.sub(r"<img\b[^>]*>", " ", text, flags=re.IGNORECASE)

    # Remove common HTML formatting tags
    text = re.sub(
        r"</?(?:details|summary|br|b|strong|p|div)\b[^>]*>",
        " ",
        text,
        flags=re.IGNORECASE
    )

    # Remove excessive whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def clean_issues(issues):

    cleaned_issues = []
    seen = set()

    for issue in issues:

        issue_number = issue["issue_number"]

        # Remove repeated records
        if issue_number in seen:
            continue

        title = clean_text(issue["title"])
        body = clean_text(issue["body"])

        if not title and not body:
            continue

        cleaned_issue = {
            **issue,
            "clean_title": title,
            "clean_body": body,
            "search_text": f"{title} {body}".strip()
        }

        cleaned_issues.append(cleaned_issue)
        seen.add(issue_number)

    return cleaned_issues


def main():

    with open(INPUT_PATH, "r", encoding="utf-8") as file:
        issues = json.load(file)

    cleaned_issues = clean_issues(issues)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(
            cleaned_issues,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"Original issues: {len(issues)}")
    print(f"Cleaned issues: {len(cleaned_issues)}")
    print(f"Removed records: {len(issues) - len(cleaned_issues)}")
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()