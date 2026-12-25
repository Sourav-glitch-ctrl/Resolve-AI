import json
import hashlib
import numpy as np

from pathlib import Path
from time import perf_counter

from sklearn.metrics.pairwise import cosine_similarity

from backend.app.rag.embeddings import (
    EmbeddingModel,
    MODEL_NAME
)

from backend.app.rag.reranker import (
    CrossEncoderReranker,
    RERANKER_MODEL_NAME
)

from scripts.clean_issues import clean_text

from scripts.evaluate_retrieval import (
    rank_scores,
    evaluate_result,
    calculate_metrics
)


BASE_DIR = Path(__file__).resolve().parents[1]

EVAL_DIR = BASE_DIR / "data/evaluation"

PAIRS_PATH = EVAL_DIR / "verified_duplicate_pairs.json"
CORPUS_PATH = EVAL_DIR / "evaluation_corpus.json"
EMBEDDINGS_PATH = EVAL_DIR / "evaluation_embeddings.npz"

OUTPUT_PATH = EVAL_DIR / "reranker_evaluation.json"

CANDIDATE_K = 30
TOP_K = 3


def main():

    with open(PAIRS_PATH, encoding="utf-8") as file:
        pairs = json.load(file)

    corpus_bytes = CORPUS_PATH.read_bytes()

    corpus = json.loads(corpus_bytes)

    # Validate the stored embeddings

    with np.load(EMBEDDINGS_PATH) as data:

        embeddings = data["embeddings"]

        current_hash = hashlib.sha256(
            corpus_bytes
        ).hexdigest()

        if data["dataset_hash"].item() != current_hash:

            raise ValueError(
                "Corpus and embeddings do not match."
            )

        if data["model_name"].item() != MODEL_NAME:

            raise ValueError("Embedding model mismatch.")

    if len(corpus) != len(embeddings):
        raise ValueError("Embedding count mismatch.")

    if not pairs:
        raise ValueError("Evaluation dataset is empty.")

    print("Loading embedding model...")

    embedding_model = EmbeddingModel()

    print("Loading cross-encoder reranker...")

    reranker = CrossEncoderReranker()

    semantic_results = []
    reranker_results = []

    detailed_results = []

    candidate_hits = 0
    reranking_times = []

    for index, pair in enumerate(pairs, start=1):

        query_issue = pair["query_issue_number"]

        expected_issue = pair["target_issue_number"]

        query_date = pair["query_created_at"]

        query = clean_text(
            f"{pair['query_title']} {pair['query_body'] or ''}"
        )

        # Only allow historically valid issues

        eligible_indices = [
            i for i, issue in enumerate(corpus)
            if issue["created_at"] < query_date
            and issue["issue_number"] != query_issue
        ]

        eligible_issues = [
            corpus[i] for i in eligible_indices
        ]

        eligible_embeddings = embeddings[eligible_indices]

        issue_lookup = {
            issue["issue_number"]: issue
            for issue in eligible_issues
        }

        if expected_issue not in issue_lookup:
            raise ValueError(
                f"Expected issue #{expected_issue} missing."
            )

        # Stage 1: Semantic search

        query_embedding = embedding_model.embed_query(query)

        scores = cosine_similarity(
            query_embedding.reshape(1, -1),
            eligible_embeddings
        )[0]

        candidate_ids = rank_scores(
            scores,
            list(issue_lookup.keys()),
            CANDIDATE_K
        )

        candidates = [
            issue_lookup[issue_id]
            for issue_id in candidate_ids
        ]

        semantic_top_three = candidate_ids[:TOP_K]

        if expected_issue in candidate_ids:
            candidate_hits += 1

        # Stage 2: Cross-encoder reranking

        start_time = perf_counter()

        reranked = reranker.rerank(
            query,
            candidates,
            top_k=TOP_K
        )

        elapsed_time = perf_counter() - start_time

        reranking_times.append(elapsed_time)

        reranked_ids = [
            issue["issue_number"]
            for issue in reranked
        ]

        # Evaluate both methods

        semantic_evaluation = evaluate_result(
            semantic_top_three,
            expected_issue
        )

        reranker_evaluation = evaluate_result(
            reranked_ids,
            expected_issue
        )

        semantic_results.append(semantic_evaluation)

        reranker_results.append(reranker_evaluation)

        detailed_results.append({
            "query_issue": query_issue,
            "expected_issue": expected_issue,
            "candidate_ids": candidate_ids,
            "semantic_top_three": semantic_top_three,
            "reranked_top_three": reranked_ids,
            "semantic_evaluation": semantic_evaluation,
            "reranker_evaluation": reranker_evaluation,
            "reranking_seconds": round(elapsed_time, 3)
        })

        print(f"\nQuery {index}/{len(pairs)}")

        print(f"Expected issue: #{expected_issue}")

        print(
            f"Semantic: {semantic_top_three} "
            f"| Hit: {semantic_evaluation['hit']}"
        )

        print(
            f"Reranked: {reranked_ids} "
            f"| Hit: {reranker_evaluation['hit']}"
        )

        print(f"Reranking time: {elapsed_time:.2f}s")

    # Calculate final performance

    summary = {
        "reranker_model": RERANKER_MODEL_NAME,
        "candidate_k": CANDIDATE_K,
        "candidate_hit_rate_at_30": round(
            candidate_hits / len(pairs), 4
        ),
        "semantic": calculate_metrics(semantic_results),
        "reranked": calculate_metrics(reranker_results),
        "average_reranking_seconds": round(
            sum(reranking_times) / len(reranking_times), 3
        )
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:

        json.dump({
            "summary": summary,
            "detailed_results": detailed_results
        }, file, indent=4)

    print("\n-------- Reranker Evaluation Summary --------")

    print(json.dumps(summary, indent=4))

    print(f"\nResults saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()