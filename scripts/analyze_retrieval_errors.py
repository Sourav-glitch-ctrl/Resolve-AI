import csv
import json
import hashlib
import numpy as np

from pathlib import Path
from sklearn.metrics.pairwise import cosine_similarity

from backend.app.rag.embeddings import EmbeddingModel, MODEL_NAME
from scripts.clean_issues import clean_text
from scripts.evaluate_retrieval import keyword_search


BASE_DIR = Path(__file__).resolve().parents[1]

EVAL_DIR = BASE_DIR / "data/evaluation"

PAIRS_PATH = EVAL_DIR / "verified_duplicate_pairs.json"
CORPUS_PATH = EVAL_DIR / "evaluation_corpus.json"
EMBEDDINGS_PATH = EVAL_DIR / "evaluation_embeddings.npz"
DETAILS_PATH = EVAL_DIR / "detailed_results.csv"

OUTPUT_PATH = EVAL_DIR / "retrieval_error_analysis.json"


def load_failed_queries():

    failed_queries = set()

    with open(DETAILS_PATH, encoding="utf-8") as file:

        reader = csv.DictReader(file)

        for row in reader:

            if row["method"] == "semantic" and row["hit"] == "0":

                failed_queries.add(
                    (
                        int(row["query_issue"]),
                        int(row["target_issue"])
                    )
                )

    return failed_queries


def main():

    failed_queries = load_failed_queries()

    print(f"Failed semantic queries: {len(failed_queries)}")

    with open(PAIRS_PATH, encoding="utf-8") as file:
        pairs = json.load(file)

    corpus_bytes = CORPUS_PATH.read_bytes()

    corpus = json.loads(corpus_bytes)

    # Validate stored embeddings

    with np.load(EMBEDDINGS_PATH) as data:

        embeddings = data["embeddings"]

        if data["dataset_hash"].item() != hashlib.sha256(
            corpus_bytes
        ).hexdigest():
            raise ValueError("Corpus and embeddings do not match.")

        if data["model_name"].item() != MODEL_NAME:
            raise ValueError("Embedding model mismatch.")

    if len(corpus) != len(embeddings):
        raise ValueError("Embedding count mismatch.")

    model = EmbeddingModel()

    error_report = []

    for pair in pairs:

        query_number = pair["query_issue_number"]

        target_number = pair["target_issue_number"]

        if (query_number, target_number) not in failed_queries:
            continue

        query = clean_text(
            f"{pair['query_title']} {pair['query_body'] or ''}"
        )

        query_date = pair["query_created_at"]

        # Apply the same historical filtering as evaluation

        eligible_indices = [
            i for i, issue in enumerate(corpus)
            if issue["created_at"] < query_date
            and issue["issue_number"] != query_number
        ]

        eligible_issues = [
            corpus[i] for i in eligible_indices
        ]

        eligible_embeddings = embeddings[eligible_indices]

        # Semantic retrieval

        query_embedding = model.embed_query(query)

        scores = cosine_similarity(
            query_embedding.reshape(1, -1),
            eligible_embeddings
        )[0]

        ranked_indices = np.argsort(-scores, kind="stable")

        ranked_results = []

        for rank, index in enumerate(ranked_indices, start=1):

            issue = eligible_issues[index]

            ranked_results.append({
                "rank": rank,
                "issue_number": issue["issue_number"],
                "title": issue["title"],
                "body": issue["clean_body"],
                "labels": issue["labels"],
                "score": round(float(scores[index]), 4),
                "url": issue["url"]
            })

        # Locate the expected issue in the complete ranking

        target = next(
            result for result in ranked_results
            if result["issue_number"] == target_number
        )

        top_three = ranked_results[:3]

        # Compare with keyword search

        keyword_results = keyword_search(
            query,
            eligible_issues
        )

        keyword_rank = (
            keyword_results.index(target_number) + 1
            if target_number in keyword_results
            else None
        )

        # Display the failed query

        print("\n" + "=" * 65)

        print(f"QUERY ISSUE: #{query_number}")
        print(f"Title: {pair['query_title']}")
        print(f"Description: {str(pair['query_body'] or '')[:500]}")

        print(f"\nEXPECTED ISSUE: #{target_number}")
        print(f"Title: {target['title']}")
        print(f"Description: {target['body'][:500]}")
        print(f"Semantic rank: {target['rank']}")
        print(f"Similarity score: {target['score']}")

        if keyword_rank is None:
            print("Keyword rank: Not in top 20")
        else:
            print(f"Keyword rank: {keyword_rank}")

        print("\nTOP THREE RETRIEVED ISSUES")

        for result in top_three:

            print(
                f"\nRank {result['rank']} | "
                f"Issue #{result['issue_number']}"
            )

            print(f"Title: {result['title']}")
            print(f"Score: {result['score']}")
            print(f"Description: {result['body'][:300]}")

        error_report.append({
            "query_issue": query_number,
            "query_title": pair["query_title"],
            "query_body": pair["query_body"],
            "expected_issue": target,
            "keyword_rank": keyword_rank,
            "top_three_results": top_three
        })

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:

        json.dump(
            error_report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n-------- Error Analysis Complete --------")

    print(f"Queries analyzed: {len(error_report)}")
    print(f"Report saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()