import json
import hashlib
import numpy as np

from pathlib import Path

from backend.app.database.session import SessionLocal
from backend.app.models.user import User
from backend.app.models.ticket import Ticket
from backend.app.models.knowledge_base import KnowledgeBase


BASE_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BASE_DIR / "data/processed/cleaned_issues.json"

EMBEDDINGS_PATH = (
    BASE_DIR / "data/processed/issue_embeddings.npz"
)


def migrate_issues():

    # Load historical issues

    dataset_bytes = DATA_PATH.read_bytes()

    issues = json.loads(dataset_bytes)

    # Load existing embeddings

    with np.load(EMBEDDINGS_PATH) as data:

        embeddings = data["embeddings"]

        model_name = data["model_name"].item()

        saved_hash = data["dataset_hash"].item()

    # Validate dataset

    current_hash = hashlib.sha256(dataset_bytes).hexdigest()

    if current_hash != saved_hash:
        raise ValueError("Dataset and embeddings do not match.")

    if embeddings.shape != (len(issues), 384):
        raise ValueError("Invalid embedding dimensions.")

    print("Historical issues:", len(issues))
    print("Embedding shape:", embeddings.shape)
    print("Embedding model:", model_name)

    db = SessionLocal()

    try:

        existing_issues = {
            row[0]
            for row in db.query(
                KnowledgeBase.issue_number
            ).all()
        }

        inserted = 0
        skipped = 0

        for issue, embedding in zip(issues, embeddings):

            issue_number = issue["issue_number"]

            if issue_number in existing_issues:
                skipped += 1
                continue

            record = KnowledgeBase(
                issue_number=issue_number,
                title=issue["title"],
                description=issue["clean_body"],
                labels=issue.get("labels", []),
                source_url=issue["url"],
                source_type="github",
                visibility="public",
                embedding=embedding.tolist(),
                embedding_model=model_name
            )

            db.add(record)

            existing_issues.add(issue_number)

            inserted += 1

        db.commit()

        total = db.query(KnowledgeBase).count()

        print("\n----- Migration Summary -----")
        print("Inserted:", inserted)
        print("Skipped:", skipped)
        print("Total records:", total)

    except Exception:

        db.rollback()
        raise

    finally:

        db.close()


if __name__ == "__main__":
    migrate_issues()