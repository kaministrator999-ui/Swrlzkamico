-- Synthetic CI-only tests; never execute against the live account database.
\set ON_ERROR_STOP on
BEGIN;
INSERT INTO swrlz_account.identity(owner_id,provider,provider_subject)
VALUES ('00000000-0000-4000-8000-000000000001','google','synthetic-a'),
       ('00000000-0000-4000-8000-000000000002','google','synthetic-b');
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=current_user
             AND (rolsuper OR rolbypassrls)) THEN
    RAISE EXCEPTION 'Tests require non-superuser without BYPASSRLS';
  END IF;
  BEGIN
    INSERT INTO swrlz_account.identity(owner_id,provider,provider_subject)
    VALUES ('00000000-0000-4000-8000-000000000003','google','synthetic-a');
    RAISE EXCEPTION 'Duplicate identity accepted';
  EXCEPTION WHEN unique_violation THEN NULL;
  END;
END $$;
SELECT set_config('swrlz.owner_id','00000000-0000-4000-8000-000000000001',true);
INSERT INTO swrlz_account.record(owner_id,collection,record_id,key_id,ciphertext)
VALUES ('00000000-0000-4000-8000-000000000001','chat_thread','test','ci',decode('deadbeef','hex'));
DO $$
DECLARE changed integer;
BEGIN
  UPDATE swrlz_account.record SET version=version+1
    WHERE collection='chat_thread' AND record_id='test' AND version=1;
  GET DIAGNOSTICS changed=ROW_COUNT;
  IF changed<>1 THEN RAISE EXCEPTION 'CAS failed'; END IF;
  UPDATE swrlz_account.record SET version=version+1
    WHERE collection='chat_thread' AND record_id='test' AND version=1;
  GET DIAGNOSTICS changed=ROW_COUNT;
  IF changed<>0 THEN RAISE EXCEPTION 'Stale CAS accepted'; END IF;
  BEGIN
    INSERT INTO swrlz_account.record(owner_id,collection,record_id,key_id,ciphertext)
    VALUES ('00000000-0000-4000-8000-000000000002','profile','test','ci',decode('deadbeef','hex'));
    RAISE EXCEPTION 'Cross-owner insert accepted';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;
END $$;
SELECT set_config('swrlz.owner_id','00000000-0000-4000-8000-000000000002',true);
DO $$
DECLARE changed integer;
BEGIN
  IF EXISTS (SELECT 1 FROM swrlz_account.record) THEN
    RAISE EXCEPTION 'Cross-owner read accepted';
  END IF;
  UPDATE swrlz_account.record SET version=99;
  GET DIAGNOSTICS changed=ROW_COUNT;
  IF changed<>0 THEN RAISE EXCEPTION 'Cross-owner update accepted'; END IF;
  DELETE FROM swrlz_account.record;
  GET DIAGNOSTICS changed=ROW_COUNT;
  IF changed<>0 THEN RAISE EXCEPTION 'Cross-owner delete accepted'; END IF;
END $$;
INSERT INTO swrlz_account.record(owner_id,collection,record_id,key_id,ciphertext)
VALUES ('00000000-0000-4000-8000-000000000002','engine_project','test','ci',decode('abcdef','hex'));
SELECT set_config('swrlz.owner_id','',true);
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM swrlz_account.record) THEN
    RAISE EXCEPTION 'Unscoped read accepted';
  END IF;
END $$;
INSERT INTO swrlz_account.login_session(token_digest,owner_id,expires_at)
VALUES (decode(repeat('ab',32),'hex'),'00000000-0000-4000-8000-000000000001',
        clock_timestamp()+interval '1 hour');
UPDATE swrlz_account.login_session SET revoked_at=clock_timestamp()
  WHERE token_digest=decode(repeat('ab',32),'hex');
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM swrlz_account.login_session WHERE
      token_digest=decode(repeat('ab',32),'hex') AND revoked_at IS NULL AND expires_at>clock_timestamp()) THEN
    RAISE EXCEPTION 'Revocation filter failed';
  END IF;
END $$;
ROLLBACK;
\echo SWRLZ_POSTGRES_SCHEMA_TESTS_OK
