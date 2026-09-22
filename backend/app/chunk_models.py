from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)

from pgvector.sqlalchemy import Vector

from app.database import Base


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    document_id = Column(
        Integer,
        ForeignKey(
            "intelligence_document_system.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    parent_chunk_id = Column(
        Integer,
        ForeignKey(
            "document_chunks.id",
            ondelete="CASCADE",
        ),
        nullable=True,
        index=True,
    )

    chunk_index = Column(
        Integer,
        nullable=False,
    )

    chunk_level = Column(
        String(20),
        nullable=False,
    )

    section_index = Column(
        Integer,
        nullable=True,
    )

    section_title = Column(
        String(500),
        nullable=True,
    )

    chunk_text = Column(
        Text,
        nullable=False,
    )

    embedding_text = Column(
        Text,
        nullable=False,
    )

    chunking_strategy = Column(
        String(50),
        nullable=False,
        default="hierarchical_semantic",
    )

    modality = Column(
        String(30),
        nullable=False,
        default="text",
    )

    table_data = Column(
        JSON,
        nullable=True,
    )

    page_number = Column(
        Integer,
        nullable=True,
    )

    embedding = Column(
        Vector(768),
        nullable=True,
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )