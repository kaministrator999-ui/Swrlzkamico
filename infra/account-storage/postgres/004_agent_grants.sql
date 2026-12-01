-- Add a dedicated encrypted connection-grant record collection.
-- Apply only to the reviewed account database through its normal migration gate.
-- No identity, login, cookie, key, or existing record is changed.
BEGIN;
ALTER TABLE swrlz_account.record DROP CONSTRAINT IF EXISTS record_collection_check;
ALTER TABLE swrlz_account.record ADD CONSTRAINT record_collection_check
    CHECK (collection IN (
        'chat_thread','chat_message','chat_job','chat_event','chat_memory',
        'profile','lore','rapport','proposal','engine_project','engine_asset',
        'engine_workspace','agent_grant'
    ));
COMMIT;
