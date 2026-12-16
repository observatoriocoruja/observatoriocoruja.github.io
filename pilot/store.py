"""Persistent pilot data and access state. All writes are operator/transaction controlled."""
from __future__ import annotations
import hashlib,json,os,re,secrets,sqlite3,time
from datetime import datetime,timezone
from pathlib import Path
from worker.surface import ROOT,SNAPSHOT,open_bank

SCHEMA_VERSION="surface.pilot.db.v1"
MAX_CLIENTS=5
PER_CLIENT_DAY=100
PER_CLIENT_MINUTE=10
GLOBAL_DAY=500
CLIENT_PATTERN=re.compile(r"[a-z0-9][a-z0-9_-]{0,39}")
TOKEN_PATTERN=re.compile(r"sfp_[A-Za-z0-9_-]{43}")

def utc_now(): return datetime.now(timezone.utc)
def safe_path(path):
    p=Path(path).expanduser().resolve()
    if p.is_relative_to(ROOT.resolve()):
        raise ValueError("estado privado não pode estar na árvore do site")
    return p

def secure_new(path):
    p=safe_path(path);p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    return p,fd
def connect(path):
    p=safe_path(path)
    if not p.is_file():raise ValueError("banco não inicializado")
    if os.name=="posix" and p.stat().st_mode&0o077:raise ValueError("permissões do banco devem ser privadas")
    con=sqlite3.connect(str(p),timeout=5,isolation_level=None)
    con.execute("PRAGMA foreign_keys=ON")
    return con

DDL="""
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS records (
 resource TEXT NOT NULL, id TEXT NOT NULL, scope TEXT NOT NULL, topic TEXT NOT NULL,
 state TEXT NOT NULL, source TEXT NOT NULL, search TEXT NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(resource,id));
CREATE INDEX IF NOT EXISTS lookup ON records(resource,scope,topic,state,source);
CREATE TABLE IF NOT EXISTS clients(
 id TEXT PRIMARY KEY, created_at TEXT NOT NULL, active INTEGER NOT NULL CHECK(active IN (0,1)));
CREATE TABLE IF NOT EXISTS credentials(
 token_hash TEXT PRIMARY KEY, client_id TEXT NOT NULL REFERENCES clients(id),
 created_at TEXT NOT NULL, expires_at INTEGER NOT NULL, revoked INTEGER NOT NULL CHECK(revoked IN (0,1)));
CREATE INDEX IF NOT EXISTS credentials_client ON credentials(client_id);
CREATE TABLE IF NOT EXISTS daily_usage(
 client_id TEXT NOT NULL REFERENCES clients(id), day TEXT NOT NULL,
 calls INTEGER NOT NULL CHECK(calls>=0), PRIMARY KEY(client_id,day));
CREATE TABLE IF NOT EXISTS minute_usage(
 client_id TEXT NOT NULL REFERENCES clients(id), minute INTEGER NOT NULL,
 calls INTEGER NOT NULL CHECK(calls>=0), PRIMARY KEY(client_id,minute));
"""
def initialize(path):
    p=safe_path(path)
    if not p.exists():
        p,fd=secure_new(p);os.close(fd)
    c=connect(p)
    try:
        if p.stat().st_size>0:
            try: existing=c.execute("SELECT value FROM meta WHERE key='schema'").fetchone()
            except sqlite3.Error: raise ValueError("arquivo SQLite não pertence ao piloto")
            if not existing or existing[0]!=SCHEMA_VERSION:raise ValueError("arquivo SQLite não pertence ao piloto")
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript(DDL)
        digest=hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest()
        c.execute("BEGIN IMMEDIATE")
        old=c.execute("SELECT value FROM meta WHERE key='snapshot_sha256'").fetchone()
        if old and old[0]!=digest:raise ValueError("snapshot mudou; exige importação versionada explícita")
        if not old:
            source=open_bank()
            try:c.executemany("INSERT INTO records VALUES (?,?,?,?,?,?,?,?)",source.execute("SELECT * FROM records"))
            finally:source.close()
            c.executemany("INSERT INTO meta VALUES (?,?)",[("schema",SCHEMA_VERSION),("snapshot_sha256",digest),("created_at",utc_now().isoformat())])
        c.commit()
    except BaseException:
        if c.in_transaction:c.rollback()
        raise
    finally:c.close()
    return p

def hash_token(token): return hashlib.sha256(token.encode("ascii")).hexdigest()
def issue(path,client_id,output,days=7):
    if not CLIENT_PATTERN.fullmatch(client_id) or not 1<=days<=30:raise ValueError("cliente/duração inválidos")
    token="sfp_"+secrets.token_urlsafe(32)
    out,fd=secure_new(output)
    c=None
    try:
        c=connect(path);c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT 1 FROM clients WHERE id=?",(client_id,)).fetchone():
            if c.execute("SELECT active FROM clients WHERE id=?",(client_id,)).fetchone()[0]!=1:raise ValueError("cliente inativo")
        else:
            if c.execute("SELECT COUNT(*) FROM clients").fetchone()[0]>=MAX_CLIENTS:raise ValueError("limite de clientes")
            c.execute("INSERT INTO clients VALUES (?,?,1)",(client_id,utc_now().isoformat()))
        # Rotate: one active credential per client. Retain revoked hashes for audit.
        c.execute("UPDATE credentials SET revoked=1 WHERE client_id=? AND revoked=0",(client_id,))
        c.execute("INSERT INTO credentials VALUES (?,?,?,?,0)",(hash_token(token),client_id,utc_now().isoformat(),int(time.time())+days*86400))
        with os.fdopen(fd,"w") as f:
            fd=None;f.write(token+"\n");f.flush();os.fsync(f.fileno())
        c.commit()
    except BaseException:
        if c is not None and c.in_transaction:c.rollback()
        if fd is not None:os.close(fd)
        out.unlink(missing_ok=True)
        raise
    finally:
        if c is not None:c.close()
    return out
def revoke(path,client_id):
    c=connect(path)
    try:
        c.execute("BEGIN IMMEDIATE")
        n=c.execute("UPDATE credentials SET revoked=1 WHERE client_id=? AND revoked=0",(client_id,)).rowcount
        c.commit();return n
    finally:c.close()

def lookup(c,token,now):
    if not isinstance(token,str) or not TOKEN_PATTERN.fullmatch(token):return None
    row=c.execute("SELECT c.client_id FROM credentials c JOIN clients t ON t.id=c.client_id WHERE c.token_hash=? AND c.revoked=0 AND c.expires_at>? AND t.active=1",(hash_token(token),now)).fetchone()
    return row[0] if row else None
def authorize(path,token,charge=True,now=None):
    ts=int(time.time()) if now is None else int(now)
    day=datetime.fromtimestamp(ts,timezone.utc).date().isoformat()
    minute=ts//60
    c=connect(path)
    try:
        c.execute("BEGIN IMMEDIATE")
        client=lookup(c,token,ts)
        if not client:c.rollback();return None,"invalid",0
        daily=c.execute("SELECT calls FROM daily_usage WHERE client_id=? AND day=?",(client,day)).fetchone()
        calls=daily[0] if daily else 0
        minute_row=c.execute("SELECT calls FROM minute_usage WHERE client_id=? AND minute=?",(client,minute)).fetchone()
        m=minute_row[0] if minute_row else 0
        daily_all=c.execute("SELECT COALESCE(SUM(calls),0) FROM daily_usage WHERE day=?",(day,)).fetchone()[0]
        if charge and (calls>=PER_CLIENT_DAY or daily_all>=GLOBAL_DAY):
            c.rollback();return None,"daily",86400-ts%86400
        if charge and m>=PER_CLIENT_MINUTE:
            c.rollback();return None,"minute",60-ts%60
        if charge:
            c.execute("INSERT INTO daily_usage VALUES (?,?,1) ON CONFLICT(client_id,day) DO UPDATE SET calls=calls+1",(client,day))
            c.execute("INSERT INTO minute_usage VALUES (?,?,1) ON CONFLICT(client_id,minute) DO UPDATE SET calls=calls+1",(client,minute))
            # Retain only recent short-window counters. No request text, IP, or token recorded.
            c.execute("DELETE FROM minute_usage WHERE client_id=? AND minute<?",(client,minute-1440))
            # Retain counters for 30 days in the local pilot.
            cutoff=datetime.fromtimestamp(ts-30*86400,timezone.utc).date().isoformat()
            c.execute("DELETE FROM daily_usage WHERE client_id=? AND day<?",(client,cutoff))
            calls+=1
        c.commit();return {"client":client,"day_utc":day,"calls":calls,"daily_limit":PER_CLIENT_DAY,"remaining":max(0,PER_CLIENT_DAY-calls),"minute_limit":PER_CLIENT_MINUTE},"ok",0
    except BaseException:
        if c.in_transaction:c.rollback()
        raise
    finally:c.close()

def provenance(path):
    c=connect(path)
    try:return dict(c.execute("SELECT key,value FROM meta"))
    finally:c.close()

def export_public(path,output):
    c=connect(path)
    try:
        data={"schema":"surface.portable-public.v1","provenance":dict(c.execute("SELECT key,value FROM meta")),"records":{}}
        for resource,id,payload in c.execute("SELECT resource,id,payload FROM records ORDER BY resource,id"):
            data["records"].setdefault(resource,[]).append(json.loads(payload))
    finally:c.close()
    out,fd=secure_new(output)
    with os.fdopen(fd,"w",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write("\n")
    return out

def backup(path,output):
    out,fd=secure_new(output);os.close(fd)
    src=dst=None
    try:
        src=connect(path);dst=sqlite3.connect(str(out));src.backup(dst)
        if dst.execute("PRAGMA integrity_check").fetchone()[0]!="ok":raise ValueError("backup inválido")
    except BaseException:
        out.unlink(missing_ok=True);raise
    finally:
        if src:src.close()
        if dst:dst.close()
    return out
