-- Run once against the existing PostgreSQL database before enabling protected routes.
-- Existing documents and conversations must be assigned to a real user explicitly.

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE,
    mobile_number VARCHAR(30) UNIQUE,
    password_hash VARCHAR(255),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE users ADD COLUMN IF NOT EXISTS mobile_number VARCHAR(30);
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE users ALTER COLUMN email DROP NOT NULL;
ALTER TABLE users ALTER COLUMN password_hash DROP NOT NULL;

CREATE TABLE IF NOT EXISTS otp_challenges (
    id SERIAL PRIMARY KEY,
    identifier VARCHAR(255) NOT NULL,
    channel VARCHAR(10) NOT NULL,
    purpose VARCHAR(20) NOT NULL,
    code_hash VARCHAR(255) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS otp_challenges_identifier_idx
    ON otp_challenges(identifier);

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