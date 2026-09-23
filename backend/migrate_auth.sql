-- Run once against the existing PostgreSQL database before enabling protected routes.
-- Existing documents and conversations must be assigned to a real user explicitly.

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE intelligence_document_system
    ADD COLUMN IF NOT EXISTS user_id INTEGER;

ALTER TABLE conversations
    ADD COLUMN IF NOT EXISTS user_id INTEGER;

-- After creating an owner account, assign legacy rows before making ownership required:
-- UPDATE intelligence_document_system SET user_id = <owner_id> WHERE user_id IS NULL;
-- UPDATE conversations SET user_id = <owner_id> WHERE user_id IS NULL;
-- ALTER TABLE intelligence_document_system ALTER COLUMN user_id SET NOT NULL;
-- ALTER TABLE conversations ALTER COLUMN user_id SET NOT NULL;
-- ALTER TABLE intelligence_document_system ADD CONSTRAINT documents_user_fk
--     FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
-- ALTER TABLE conversations ADD CONSTRAINT conversations_user_fk
--     FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;