import assert from "node:assert/strict";
import test from "node:test";
import worker from "./worker.mjs";

class Statement {
  constructor(db, sql) { this.db=db; this.sql=sql; this.args=[]; }
  bind(...args) { this.args=args; return this; }
  async first() {
    this.db.firstCalls++;
    if (this.sql.startsWith("SELECT client_id")) return {client_id:"surface-test-human"};
    if (this.sql.startsWith("SELECT count(*) AS n FROM calls")) return {n:3};
    if (this.sql.startsWith("SELECT value FROM meta")) return {value:"snapshot"};
    throw new Error("unexpected first: "+this.sql);
  }
  async run() { this.db.runCalls++; return {meta:{changes:1}}; }
}

class DB {
  constructor() { this.firstCalls=0; this.runCalls=0; this.batchCalls=0; }
  prepare(sql) { return new Statement(this,sql); }
  async batch(statements) {
    this.batchCalls++;
    assert.equal(statements.length,4);
    return [
      {results:[{n:4}]},
      {results:[{n:10}]},
      {results:[{payload:JSON.stringify({id:"api-1"})},{payload:JSON.stringify({id:"api-2"})}]},
      {results:[{key:"snapshot_sha256",value:"abc123"}]},
    ];
  }
}

test("authenticated query batches the four final reads", async () => {
  const DBbinding=new DB();
  const token="sfp_"+"A".repeat(43);
  const req=new Request("https://example.test/surface/v1/query?resource=apis&scope=Federal&limit=2",{headers:{Authorization:`Bearer ${token}`}});
  const response=await worker.fetch(req,{DB:DBbinding});
  const body=await response.json();
  assert.equal(response.status,200);
  assert.equal(body.schema,"surface.query.v1");
  assert.equal(body.total,10);
  assert.equal(body.items.length,2);
  assert.equal(body.usage.calls,4);
  assert.match(response.headers.get("Server-Timing"),/auth;dur=/);
  assert.match(response.headers.get("Server-Timing"),/quota;dur=/);
  assert.match(response.headers.get("Server-Timing"),/store;dur=/);
  assert.equal(DBbinding.firstCalls,1);
  assert.equal(DBbinding.runCalls,1);
  assert.equal(DBbinding.batchCalls,1);
});

test("usage keeps the read-only path and returns timings", async () => {
  const DBbinding=new DB();
  const token="sfp_"+"B".repeat(43);
  const req=new Request("https://example.test/surface/v1/usage",{headers:{Authorization:`Bearer ${token}`}});
  const response=await worker.fetch(req,{DB:DBbinding});
  const body=await response.json();
  assert.equal(response.status,200);
  assert.equal(body.usage.calls,3);
  assert.equal(DBbinding.firstCalls,2);
  assert.equal(DBbinding.runCalls,0);
  assert.equal(DBbinding.batchCalls,0);
});
