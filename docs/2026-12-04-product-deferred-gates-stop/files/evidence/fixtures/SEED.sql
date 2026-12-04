-- Synthetic fixture construction only. Never run on a product DB.
PRAGMA foreign_keys=ON;
BEGIN IMMEDIATE;
ALTER TABLE delivery_obligations ADD COLUMN managed_completion_ack TEXT;
INSERT INTO delivery_obligations
 (obligation_id,session_key,platform,chat_id,thread_id,content,state,attempts,
  created_at,updated_at,owner_pid,owner_started_at,last_error,adapter_profile,managed_completion_ack)
 VALUES ('05aca4a6fdca8f5e599e0353','agent:ic2-alpha:telegram:dm:910810101','telegram','910810101',NULL,'IC2 synthetic managed completion C1','delivered',0,
  975974408,975974409,910899999,731,NULL,'ic2-telegram-fixture','{"completion_ref":"managed-completion:ic2-nrp-ack-c1","bot_user_id":"910800001","message_ids":["910850021"]}');
INSERT INTO sessions
 (id,source,created_source,user_id,session_key,chat_id,chat_type,display_name,
  origin_json,started_at,last_activity_at,profile_name,transport_profile)
 VALUES ('ic2-nrp-resume-c1','telegram','telegram','910810303','agent:main:telegram:dm:910810303','910810303','dm',
  'IC2 no-replay resume seed','{"platform":"telegram","chat_id":"910810303","chat_name":"IC2 no-replay synthetic","chat_type":"dm","user_id":"910810303","user_name":"IC2 synthetic actor","thread_id":null,"chat_topic":null,"profile":"default"}',975974400,975974410,'default','default');
INSERT INTO gateway_routing (scope,session_key,entry_json,updated_at)
 VALUES ('/home/frw/frw-or8-candidate/home/sessions','agent:main:telegram:dm:910810303','{"session_key":"agent:main:telegram:dm:910810303","session_id":"ic2-nrp-resume-c1","created_at":"2000-12-05T00:00:00+00:00","updated_at":"2000-12-05T00:00:10+00:00","display_name":"IC2 no-replay resume seed","platform":"telegram","chat_type":"dm","metadata":{},"expiry_finalized":false,"suspended":false,"resume_pending":true,"resume_reason":"restart_timeout","last_resume_marked_at":"2000-12-05T00:00:11+00:00","active_turn_token":null,"active_turn_started_at":null,"transport_profile":"default","origin":{"platform":"telegram","chat_id":"910810303","chat_name":"IC2 no-replay synthetic","chat_type":"dm","user_id":"910810303","user_name":"IC2 synthetic actor","thread_id":null,"chat_topic":null,"profile":"default"}}',975974410);
COMMIT;
