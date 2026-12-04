-- Read only on a second disposable copy of the exact SQLite triplet.
PRAGMA query_only=ON;
PRAGMA temp_store=MEMORY;
SELECT 'integrity',* FROM pragma_integrity_check;
SELECT 'obligations',count(*),sum(attempts),sum(state='delivered'),
 sum(state='uncertain'),sum(state='uncertain_turn_owned'),
 sum(managed_completion_ack IS NOT NULL) FROM delivery_obligations;
SELECT 'ack',obligation_id,session_key,state,attempts,owner_started_at,
 json_extract(managed_completion_ack,'$.completion_ref'),
 json_extract(managed_completion_ack,'$.bot_user_id'),
 json_extract(managed_completion_ack,'$.message_ids[0]'),
 json_array_length(managed_completion_ack,'$.message_ids')
 FROM delivery_obligations WHERE managed_completion_ack IS NOT NULL ORDER BY obligation_id;
SELECT 'pending_route',r.scope,r.session_key,s.id,
 json_extract(r.entry_json,'$.resume_pending'),json_extract(r.entry_json,'$.suspended'),
 json_extract(r.entry_json,'$.resume_reason'),json_extract(r.entry_json,'$.last_resume_marked_at'),
 json_extract(r.entry_json,'$.transport_profile'),json_extract(r.entry_json,'$.origin.user_id'),
 json_extract(r.entry_json,'$.active_turn_token') IS NULL,
 json_extract(r.entry_json,'$.active_turn_started_at') IS NULL,
 s.ended_at IS NULL
 FROM gateway_routing r JOIN sessions s ON s.id=json_extract(r.entry_json,'$.session_id') AND s.session_key=r.session_key
 WHERE json_extract(r.entry_json,'$.resume_pending')=1 ORDER BY r.scope,r.session_key;
SELECT 'pending_route_obligations',count(*) FROM delivery_obligations
 WHERE session_key='agent:main:telegram:dm:910810303';
SELECT 'durable_attempt_roster',obligation_id,state,attempts
 FROM delivery_obligations ORDER BY obligation_id;
