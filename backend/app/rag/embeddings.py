from functools import lru_cache

from sentence_transformers import SentenceTransformer


MODEL_NAME = "BAAI/bge-small-en-v1.5"

QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class EmbeddingModel:

    def __init__(self):

        self.model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

    def embed_documents(self, documents):

        return self.model.encode(
            documents,
            batch_size=16,
            normalize_embeddings=True,
            show_progress_bar=False
        )

    def embed_query(self, query):

        return self.model.encode(
            QUERY_PREFIX + query,
            normalize_embeddings=True
        )


@lru_cache(maxsize=1)
def get_embedding_model() -> EmbeddingModel:
    return EmbeddingModel()
