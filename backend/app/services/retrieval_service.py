import json
import numpy as np
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


BASE_DIR = Path(__file__).resolve().parents[3]

DATA_PATH = BASE_DIR / "data/processed/cleaned_issues.json"


class KeywordRetriever:

    def __init__(self, dataset_path=DATA_PATH):

        with open(dataset_path, "r", encoding="utf-8") as file:
            self.issues = json.load(file)

        documents = [
            issue["search_text"]
            for issue in self.issues
        ]

        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            sublinear_tf=True
        )

        self.document_vectors = self.vectorizer.fit_transform(
            documents
        )


    def search(self, query, top_k=3):

        if not query.strip():
            return []

        query_vector = self.vectorizer.transform([query])

        scores = cosine_similarity(
            query_vector,
            self.document_vectors
        ).flatten()

        top_indices = np.argsort(scores)[::-1][:top_k]

        results = []

        for index in top_indices:

            if scores[index] <= 0:
                continue

            issue = self.issues[index]

            results.append({
                "issue_number": issue["issue_number"],
                "title": issue["title"],
                "body": issue["clean_body"],
                "labels": issue["labels"],
                "url": issue["url"],
                "similarity_score": round(float(scores[index]), 4)
            })

        return results

class SemanticRetriever:

    def __init__(self, dataset_path=DATA_PATH):

        import hashlib

        from ..rag.embeddings import EmbeddingModel, MODEL_NAME

        raw_data = Path(dataset_path).read_bytes()

        self.issues = json.loads(raw_data)

        index_path = (
            BASE_DIR / "data/processed/issue_embeddings.npz"
        )

        with np.load(index_path, allow_pickle=False) as index:

            if index["dataset_hash"].item() != hashlib.sha256(raw_data).hexdigest():
                raise ValueError(
                    "Dataset changed. Run index_issues.py again."
                )

            if index["model_name"].item() != MODEL_NAME:
                raise ValueError("Embedding model mismatch.")

            self.document_vectors = index["embeddings"]

        self.embedding_model = EmbeddingModel()


    def search(self, query, top_k=3):

        if not query.strip() or top_k <= 0:
            return []

        query_vector = self.embedding_model.embed_query(query)

        scores = cosine_similarity(
            [query_vector],
            self.document_vectors
        ).flatten()

        top_indices = np.argsort(scores)[::-1][:top_k]

        results = []

        for index in top_indices:

            issue = self.issues[index]

            results.append({
                "issue_number": issue["issue_number"],
                "title": issue["title"],
                "body": issue["clean_body"],
                "labels": issue["labels"],
                "url": issue["url"],
                "similarity_score": round(
                    float(scores[index]), 4
                )
            })

        return results

class HybridRetriever:

    def __init__(
        self,
        keyword_retriever,
        semantic_retriever,
        k=60,
        candidate_k=20
    ):

        self.keyword_retriever = keyword_retriever
        self.semantic_retriever = semantic_retriever
        self.k = k
        self.candidate_k = candidate_k


    def search(self, query, top_k=3):

        if not query.strip() or top_k <= 0:
            return []

        candidate_k = max(self.candidate_k, top_k)

        keyword_results = self.keyword_retriever.search(
            query,
            top_k=candidate_k
        )

        semantic_results = self.semantic_retriever.search(
            query,
            top_k=candidate_k
        )

        combined = {}

        rankings = {
            "keyword": keyword_results,
            "semantic": semantic_results
        }

        for method, results in rankings.items():

            for rank, result in enumerate(results, start=1):

                issue_number = result["issue_number"]

                if issue_number not in combined:

                    combined[issue_number] = {
                        **result,
                        "keyword_rank": None,
                        "semantic_rank": None,
                        "keyword_score": None,
                        "semantic_score": None,
                        "rrf_score": 0.0
                    }

                    combined[issue_number].pop(
                        "similarity_score", None
                    )

                combined[issue_number][f"{method}_rank"] = rank

                combined[issue_number][f"{method}_score"] = (
                    result["similarity_score"]
                )

                combined[issue_number]["rrf_score"] += (
                    1 / (self.k + rank)
                )

        ranked_results = sorted(
            combined.values(),
            key=lambda result: (
                -result["rrf_score"],
                result["issue_number"]
            )
        )

        return ranked_results[:top_k]

if __name__ == "__main__":

    keyword_retriever = KeywordRetriever()

    semantic_retriever = SemanticRetriever()

    hybrid_retriever = HybridRetriever(
        keyword_retriever,
        semantic_retriever
    )

    query = input("\nEnter support ticket: ")

    retrievers = {
        "Keyword Search": keyword_retriever,
        "Semantic Search": semantic_retriever,
        "Hybrid Search": hybrid_retriever
    }

    for name, retriever in retrievers.items():

        print(f"\n--- {name} ---")

        results = retriever.search(query, top_k=3)

        for rank, result in enumerate(results, start=1):

            print(f"\nResult {rank}")
            print(f"Title: {result['title']}")

            if "rrf_score" in result:

                print(f"RRF Score: {result['rrf_score']:.6f}")
                print(f"Keyword Rank: {result['keyword_rank']}")
                print(f"Semantic Rank: {result['semantic_rank']}")

            else:

                print(f"Score: {result['similarity_score']}")

            print(f"URL: {result['url']}")