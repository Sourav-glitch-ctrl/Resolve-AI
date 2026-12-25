import csv
import json
import hashlib
import numpy as np

from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.app.rag.embeddings import EmbeddingModel, MODEL_NAME
from scripts.clean_issues import clean_text


BASE_DIR = Path(__file__).resolve().parents[1]

EVAL_DIR = BASE_DIR / "data/evaluation"

PAIRS_PATH = EVAL_DIR / "verified_duplicate_pairs.json"
CORPUS_PATH = EVAL_DIR / "evaluation_corpus.json"
EMBEDDINGS_PATH = EVAL_DIR / "evaluation_embeddings.npz"

RESULTS_PATH = EVAL_DIR / "evaluation_results.json"
DETAILS_PATH = EVAL_DIR / "detailed_results.csv"

TOP_K = 3
CANDIDATE_K = 20
RRF_K = 60


def rank_scores(scores, issue_ids, top_k, positive_only=False):

    ranked_indices = np.argsort(-scores, kind="stable")

    results = []

    for index in ranked_indices:

        if positive_only and scores[index] <= 0:
            continue

        results.append(int(issue_ids[index]))

        if len(results) == top_k:
            break

    return results


def keyword_search(query, issues):

    documents = [
        issue["search_text"]
        for issue in issues
    ]

    issue_ids = [
        issue["issue_number"]
        for issue in issues
    ]

    vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        sublinear_tf=True
    )

    document_vectors = vectorizer.fit_transform(documents)

    query_vector = vectorizer.transform([query])

    scores = cosine_similarity(
        query_vector,
        document_vectors
    )[0]

    return rank_scores(
        scores,
        issue_ids,
        CANDIDATE_K,
        positive_only=True
    )


def semantic_search(query, issues, embeddings, model):

    issue_ids = [
        issue["issue_number"]
        for issue in issues
    ]

    query_embedding = model.embed_query(query)

    scores = cosine_similarity(
        query_embedding.reshape(1, -1),
        embeddings
    )[0]

    return rank_scores(
        scores,
        issue_ids,
        CANDIDATE_K
    )


def hybrid_search(keyword_results, semantic_results):

    rrf_scores = {}

    for results in [keyword_results, semantic_results]:

        for rank, issue_number in enumerate(results, start=1):

            rrf_scores[issue_number] = (
                rrf_scores.get(issue_number, 0)
                + 1 / (RRF_K + rank)
            )

    ranked_issues = sorted(
        rrf_scores,
        key=lambda issue: (-rrf_scores[issue], issue)
    )

    return ranked_issues[:TOP_K]


def evaluate_result(results, expected_issue):

    if expected_issue in results:

        rank = results.index(expected_issue) + 1

        return {
            "hit": 1,
            "precision": 1 / TOP_K,
            "recall": 1,
            "reciprocal_rank": 1 / rank,
            "rank": rank
        }

    return {
        "hit": 0,
        "precision": 0,
        "recall": 0,
        "reciprocal_rank": 0,
        "rank": None
    }


def calculate_metrics(results):

    total = len(results)

    return {
        "queries": total,

        "hits": sum(
            result["hit"] for result in results
        ),

        "hit_rate_at_3": round(
            sum(result["hit"] for result in results) / total, 4
        ),

        "precision_at_3": round(
            sum(result["precision"] for result in results) / total, 4
        ),

        "recall_at_3": round(
            sum(result["recall"] for result in results) / total, 4
        ),

        "mrr_at_3": round(
            sum(result["reciprocal_rank"] for result in results) / total, 4
        )
    }


def main():

    with open(PAIRS_PATH, encoding="utf-8") as file:
        pairs = json.load(file)

    corpus_bytes = CORPUS_PATH.read_bytes()

    corpus = json.loads(corpus_bytes)

    # Verify that the embeddings belong to this exact corpus

    current_hash = hashlib.sha256(corpus_bytes).hexdigest()

    with np.load(EMBEDDINGS_PATH) as embedding_data:

        embeddings = embedding_data["embeddings"]

        saved_hash = embedding_data["dataset_hash"].item()

        saved_model = embedding_data["model_name"].item()

    if saved_hash != current_hash:
        raise ValueError(
            "Corpus has changed. Regenerate evaluation embeddings."
        )

    if saved_model != MODEL_NAME:
        raise ValueError("Embedding model mismatch.")

    if len(corpus) != len(embeddings):
        raise ValueError("Corpus and embedding count mismatch.")

    if not pairs:
        raise ValueError("Evaluation dataset is empty.")

    print(f"Evaluation queries: {len(pairs)}")
    print(f"Evaluation corpus: {len(corpus)}")

    model = EmbeddingModel()

    all_results = {
        "keyword": [],
        "semantic": [],
        "hybrid": []
    }

    detailed_results = []

    for index, pair in enumerate(pairs, start=1):

        query_issue = pair["query_issue_number"]

        expected_issue = pair["target_issue_number"]

        query_date = pair["query_created_at"]

        query = clean_text(
            f"{pair['query_title']} {pair['query_body'] or ''}"
        )

        # Only search issues that existed before the query

        eligible_indices = [
            i for i, issue in enumerate(corpus)
            if issue["created_at"] < query_date
            and issue["issue_number"] != query_issue
        ]

        eligible_issues = [
            corpus[i] for i in eligible_indices
        ]

        eligible_embeddings = embeddings[eligible_indices]

        eligible_ids = {
            issue["issue_number"]
            for issue in eligible_issues
        }

        if expected_issue not in eligible_ids:
            raise ValueError(
                f"Expected issue #{expected_issue} is missing "
                f"for query #{query_issue}"
            )

        # Run all three retrieval methods

        keyword_results = keyword_search(
            query,
            eligible_issues
        )

        semantic_results = semantic_search(
            query,
            eligible_issues,
            eligible_embeddings,
            model
        )

        hybrid_results = hybrid_search(
            keyword_results,
            semantic_results
        )

        methods = {
            "keyword": keyword_results[:TOP_K],
            "semantic": semantic_results[:TOP_K],
            "hybrid": hybrid_results
        }

        print(f"\nQuery {index}/{len(pairs)}")
        print(f"Query issue: #{query_issue}")
        print(f"Expected issue: #{expected_issue}")

        for method, results in methods.items():

            evaluation = evaluate_result(
                results,
                expected_issue
            )

            all_results[method].append(evaluation)

            detailed_results.append({
                "query_issue": query_issue,
                "target_issue": expected_issue,
                "method": method,
                "retrieved_issues": json.dumps(results),
                "rank": evaluation["rank"],
                "hit": evaluation["hit"]
            })

            print(
                f"{method.capitalize()}: {results} "
                f"| Hit: {evaluation['hit']}"
            )

    # Calculate overall metrics

    summary = {
        method: calculate_metrics(results)
        for method, results in all_results.items()
    }

    # Save overall results

    with open(RESULTS_PATH, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    # Save individual query results

    with open(
        DETAILS_PATH,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "query_issue",
                "target_issue",
                "method",
                "retrieved_issues",
                "rank",
                "hit"
            ]
        )

        writer.writeheader()
        writer.writerows(detailed_results)

    print("\n-------- Retrieval Evaluation Summary --------")

    for method, metrics in summary.items():

        print(f"\n{method.upper()}")

        for metric, value in metrics.items():
            print(f"{metric}: {value}")

    print(f"\nResults saved to: {RESULTS_PATH}")
    print(f"Detailed results saved to: {DETAILS_PATH}")


if __name__ == "__main__":
    main()