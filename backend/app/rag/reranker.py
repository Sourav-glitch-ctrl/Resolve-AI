from sentence_transformers import CrossEncoder


RERANKER_MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L6-v2"


class CrossEncoderReranker:

    def __init__(self):

        self.model = CrossEncoder(
            RERANKER_MODEL_NAME,
            device="cpu",
            max_length=512
        )

    def rerank(self, query, candidates, top_k=3):

        if not candidates:
            return []

        pairs = [
            (query, issue["search_text"])
            for issue in candidates
        ]

        scores = self.model.predict(
            pairs,
            batch_size=16,
            show_progress_bar=False
        )

        ranked_results = []

        for issue, score in zip(candidates, scores):

            ranked_results.append({
                **issue,
                "reranker_score": float(score)
            })

        ranked_results.sort(
            key=lambda issue: issue["reranker_score"],
            reverse=True
        )

        return ranked_results[:top_k]