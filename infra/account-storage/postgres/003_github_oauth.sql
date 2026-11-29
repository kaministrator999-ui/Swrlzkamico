-- Dedicated encrypted GitHub authorization and connection records.
BEGIN;
CREATE TABLE IF NOT EXISTS swrlz_account.github_oauth (
    owner_id uuid NOT NULL REFERENCES swrlz_account.identity(owner_id),
    kind text NOT NULL CHECK (kind IN ('connection','state')),
    record_key bytea NOT NULL CHECK (octet_length(record_key)=32),
    key_id text NOT NULL CHECK (length(key_id) BETWEEN 1 AND 128),
    ciphertext bytea NOT NULL CHECK (octet_length(ciphertext) BETWEEN 29 AND 32768),
    expires_at timestamptz,
    PRIMARY KEY (owner_id,kind,record_key),
    CHECK ((kind='state' AND expires_at IS NOT NULL) OR (kind='connection' AND expires_at IS NULL))
);
CREATE INDEX IF NOT EXISTS github_oauth_expiry ON swrlz_account.github_oauth(owner_id,expires_at) WHERE kind='state';
ALTER TABLE swrlz_account.github_oauth ENABLE ROW LEVEL SECURITY;
ALTER TABLE swrlz_account.github_oauth FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS github_oauth_owner ON swrlz_account.github_oauth;
CREATE POLICY github_oauth_owner ON swrlz_account.github_oauth
    USING (owner_id = NULLIF(current_setting('swrlz.owner_id', true),'')::uuid)
    WITH CHECK (owner_id = NULLIF(current_setting('swrlz.owner_id', true),'')::uuid);
REVOKE ALL ON swrlz_account.github_oauth FROM PUBLIC;
COMMIT;
