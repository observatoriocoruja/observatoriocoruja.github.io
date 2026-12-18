PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS records(resource TEXT NOT NULL,id TEXT NOT NULL,scope TEXT NOT NULL,topic TEXT NOT NULL,state TEXT NOT NULL,source TEXT NOT NULL,search TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(resource,id));
CREATE INDEX IF NOT EXISTS records_filter ON records(resource,scope,topic,state,source);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS credentials(token_hash TEXT PRIMARY KEY,client_id TEXT UNIQUE NOT NULL,expires_at INTEGER NOT NULL,revoked INTEGER NOT NULL DEFAULT 0 CHECK(revoked IN (0,1)));
CREATE TABLE IF NOT EXISTS calls(id TEXT PRIMARY KEY,client_id TEXT NOT NULL,day TEXT NOT NULL,minute INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS calls_day ON calls(day,client_id,minute);
