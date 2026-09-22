-- Run once against the existing PostgreSQL database before uploading new files.
-- This migration is idempotent and preserves existing chunk rows.

-- Replace legacy UUID public IDs with stable, sortable IDs such as FD000001.
UPDATE intelligence_document_system
SET file_id = 'FD' || LPAD(id::text, 6, '0')
WHERE file_id !~ '^FD[0-9]+$';

ALTER TABLE document_chunks
    ADD COLUMN IF NOT EXISTS embedding_text TEXT;

ALTER TABLE document_chunks
    ADD COLUMN IF NOT EXISTS chunking_strategy VARCHAR(50);

ALTER TABLE document_chunks
    ADD COLUMN IF NOT EXISTS modality VARCHAR(30);

ALTER TABLE document_chunks
    ADD COLUMN IF NOT EXISTS table_data JSONB;

CREATE INDEX IF NOT EXISTS document_chunks_chunk_text_fts_idx
ON document_chunks
USING GIN (to_tsvector('english', chunk_text));

UPDATE document_chunks
SET embedding_text = CONCAT(
        'Document page ', COALESCE(page_number::text, '1'),
        '. Section: ', COALESCE(section_title, 'Document Introduction'),
        E'\n\n',
        chunk_text
    )
WHERE embedding_text IS NULL;

UPDATE document_chunks
SET chunking_strategy = 'hierarchical_semantic'
WHERE chunking_strategy IS NULL;

UPDATE document_chunks
SET modality = 'text'
WHERE modality IS NULL;

UPDATE document_chunks
SET embedding = NULL;

ALTER TABLE document_chunks
    ALTER COLUMN embedding_text SET NOT NULL;

ALTER TABLE document_chunks
    ALTER COLUMN chunking_strategy SET NOT NULL;

ALTER TABLE document_chunks
    ALTER COLUMN modality SET NOT NULL;
