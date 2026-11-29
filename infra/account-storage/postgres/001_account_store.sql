-- SWRLZ OVH fresh account storage foundation.
-- Apply to a dedicated database using its non-superuser application owner.
-- No migration or modification of external Redis/Upstash data.
-- This schema is NOT wired to the live account routes.
BEGIN;
CREATE SCHEMA IF NOT EXISTS swrlz_account;
REVOKE ALL ON SCHEMA swrlz_account FROM PUBLIC;

-- Google 'sub' is the owner authority after server-side token verification.
-- Neither email nor browser-supplied claims confer ownership.
CREATE TABLE IF NOT EXISTS swrlz_account.identity (
    owner_id uuid PRIMARY KEY,
    provider text NOT NULL CHECK (provider = 'google'),
    provider_subject text NOT NULL CHECK (length(provider_subject) BETWEEN 1 AND 255),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (provider, provider_subject)
);

-- The adapter must encrypt each payload with authenticated encryption, binding
-- owner_id, collection, record_id and version as associated data.
-- A separate versioned key outside PostgreSQL is required.
CREATE TABLE IF NOT EXISTS swrlz_account.record (
    owner_id uuid NOT NULL REFERENCES swrlz_account.identity(owner_id),
    collection text NOT NULL CHECK (collection IN (
        'chat_thread','chat_message','chat_job','chat_event','chat_memory',
        'profile','lore','rapport','proposal','engine_project','engine_asset',
        'engine_workspace'
    )),
    record_id text NOT NULL CHECK (length(record_id) BETWEEN 1 AND 512),
    version bigint NOT NULL DEFAULT 1 CHECK (version > 0),
    key_id text NOT NULL CHECK (length(key_id) BETWEEN 1 AND 128),
    ciphertext bytea NOT NULL CHECK (octet_length(ciphertext) > 0),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (owner_id, collection, record_id)
);
CREATE INDEX IF NOT EXISTS swrlz_record_owner_updated
    ON swrlz_account.record (owner_id, collection, updated_at DESC, record_id);

-- Store only a hash of an opaque, high-entropy session token.
-- Revocation is enforced by the server on each authenticated request.
CREATE TABLE IF NOT EXISTS swrlz_account.login_session (
    token_digest bytea PRIMARY KEY CHECK (octet_length(token_digest) = 32),
    owner_id uuid NOT NULL REFERENCES swrlz_account.identity(owner_id),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    expires_at timestamptz NOT NULL,
    revoked_at timestamptz,
    CHECK (expires_at > created_at)
);
CREATE INDEX IF NOT EXISTS swrlz_session_owner_expiry
    ON swrlz_account.login_session (owner_id, expires_at);

-- Scope each transaction to the verified owner using SET LOCAL via the adapter.
-- FORCE RLS protects against accidental unscoped owner-table queries even if
-- the dedicated non-superuser runtime role owns these tables. Never run the
-- application as a superuser or a role with BYPASSRLS. Identity resolution and
-- session lookup are separate server-only authority operations.
ALTER TABLE swrlz_account.record ENABLE ROW LEVEL SECURITY;
ALTER TABLE swrlz_account.record FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS record_owner ON swrlz_account.record;
CREATE POLICY record_owner ON swrlz_account.record
    USING (owner_id = NULLIF(current_setting('swrlz.owner_id', true), '')::uuid)
    WITH CHECK (owner_id = NULLIF(current_setting('swrlz.owner_id', true), '')::uuid);

REVOKE ALL ON ALL TABLES IN SCHEMA swrlz_account FROM PUBLIC;
COMMIT;
