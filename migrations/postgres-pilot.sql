-- Draft portable schema for future authorized migration; NOT applied/tested against Postgres.
-- Data import must be version checked. Do not copy client secrets into a public schema.
BEGIN;
CREATE SCHEMA IF NOT EXISTS surface_pilot;
CREATE TABLE IF NOT EXISTS surface_pilot.meta(key text PRIMARY KEY,value text NOT NULL);
CREATE TABLE IF NOT EXISTS surface_pilot.records(
  resource text NOT NULL,id text NOT NULL,scope text NOT NULL,topic text NOT NULL,
  state text NOT NULL,source text NOT NULL,search text NOT NULL,payload jsonb NOT NULL,
  PRIMARY KEY(resource,id));
CREATE INDEX IF NOT EXISTS surface_lookup ON surface_pilot.records(resource,scope,topic,state,source);
CREATE TABLE IF NOT EXISTS surface_pilot.clients(
  id text PRIMARY KEY,created_at timestamptz NOT NULL,active boolean NOT NULL);
CREATE TABLE IF NOT EXISTS surface_pilot.credentials(
  token_hash text PRIMARY KEY,client_id text NOT NULL REFERENCES surface_pilot.clients(id),
  created_at timestamptz NOT NULL,expires_at bigint NOT NULL,revoked boolean NOT NULL);
CREATE TABLE IF NOT EXISTS surface_pilot.daily_usage(
  client_id text NOT NULL REFERENCES surface_pilot.clients(id),day date NOT NULL,
  calls integer NOT NULL CHECK(calls>=0),PRIMARY KEY(client_id,day));
CREATE TABLE IF NOT EXISTS surface_pilot.minute_usage(
  client_id text NOT NULL REFERENCES surface_pilot.clients(id),minute bigint NOT NULL,
  calls integer NOT NULL CHECK(calls>=0),PRIMARY KEY(client_id,minute));
-- Future migration gate: roles, explicit privileges, RLS or service-only isolation,
-- atomic global quotas, backup/rollback, load/security tests and exact data parity.
COMMIT;
