from app.database import SessionLocal

# Important:
# Import Document so SQLAlchemy knows about the
# intelligence_document_system table when the
# DocumentChunk model is used.
from app.models import Document

from app.chunk_models import DocumentChunk

from app.services.embedding_service import (
    embed_missing_chunks,
)


def main():
    """
    Generate embeddings for all document chunks
    that do not already have an embedding.
    """

    db = SessionLocal()

    try:
        result = embed_missing_chunks(
            db=db,
            batch_size=5,
        )

        print()
        print("===================================")
        print("Embedding Summary")
        print("===================================")
        print(
            f"Processed : {result['processed']}"
        )
        print(
            f"Failed    : {result['failed']}"
        )
        print(
            f"Remaining : {result['remaining']}"
        )
        print("===================================")

    finally:
        db.close()


if __name__ == "__main__":
    main()