import json
import hashlib
import numpy as np

from pathlib import Path

from backend.app.rag.embeddings import (
    EmbeddingModel,
    MODEL_NAME
)


BASE_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BASE_DIR / "data/processed/cleaned_issues.json"

OUTPUT_PATH = BASE_DIR / "data/processed/issue_embeddings.npz"


def main():

    raw_data = DATA_PATH.read_bytes()

    issues = json.loads(raw_data)

    documents = [
        issue["search_text"]
        for issue in issues
    ]

    print(f"Generating embeddings for {len(documents)} issues")

    embedding_model = EmbeddingModel()

    embeddings = embedding_model.embed_documents(
        documents
    )

    np.savez_compressed(
        OUTPUT_PATH,
        embeddings=embeddings,
        model_name=MODEL_NAME,
        dataset_hash=hashlib.sha256(raw_data).hexdigest()
    )

    print(f"Embedding shape: {embeddings.shape}")
    print(f"Embeddings saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()