-- Additive migration for the exact OVH station session contract.
-- Run as the dedicated account database owner, not a superuser.
BEGIN;
ALTER TABLE swrlz_account.login_session
    ADD COLUMN IF NOT EXISTS user_key_id text,
    ADD COLUMN IF NOT EXISTS user_ciphertext bytea;
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint
        WHERE conrelid='swrlz_account.login_session'::regclass
        AND conname='station_login_payload_pair') THEN
        ALTER TABLE swrlz_account.login_session ADD CONSTRAINT station_login_payload_pair
            CHECK ((user_key_id IS NULL AND user_ciphertext IS NULL) OR
            (user_key_id IS NOT NULL AND length(user_key_id) BETWEEN 1 AND 128
             AND user_ciphertext IS NOT NULL AND octet_length(user_ciphertext) BETWEEN 29 AND 16384));
    END IF;
END $$;
COMMIT;
