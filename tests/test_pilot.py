import concurrent.futures,datetime,hashlib,io,json,os,tempfile,time,unittest
from pathlib import Path
from pilot import store
from pilot.app import create_app
class PilotTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name);self.db=self.path/"pilot.sqlite3"
        store.initialize(self.db);self.keyfile=self.path/"a.token"
        store.issue(self.db,"agent-a",self.keyfile);self.token=self.keyfile.read_text().strip()
        self.app=create_app(self.db)
    def tearDown(self):self.tmp.cleanup()
    def call(self,path="/surface/v1/query",q="",token=None,method="GET",host="127.0.0.1:8766",origin=None):
        env={"PATH_INFO":path,"REQUEST_METHOD":method,"QUERY_STRING":q,"HTTP_HOST":host,"wsgi.input":io.BytesIO()}
        if token is not None:env["HTTP_AUTHORIZATION"]="Bearer "+token
        if origin is not None:env["HTTP_ORIGIN"]=origin
        result={}
        def start(status,headers):result.update(status=int(status.split()[0]),headers=dict(headers))
        value=json.loads(b"".join(self.app(env,start)));return result["status"],value,result["headers"]
    def test_health(self):self.assertEqual(self.call("/health")[0],200)
    def test_capabilities(self):
        st,r,_=self.call("/surface/v1/capabilities");self.assertEqual(st,200);self.assertFalse(r["provider_keys_received"]);self.assertFalse(r["outbound_network"])
    def test_auth_required(self):self.assertEqual(self.call()[0],401)
    def test_bad_key(self):self.assertEqual(self.call(token="fake")[0],401)
    def test_query(self):
        st,r,_=self.call(q="resource=apis&q=PNCP",token=self.token)
        self.assertEqual(st,200);self.assertEqual(r["items"][0]["id"],"pncp");self.assertEqual(r["mode"],"persistent_local_pilot");self.assertFalse(r["external_request"]);self.assertEqual(len(r["provenance"]["snapshot_sha256"]),64)
    def test_pncp(self):self.assertEqual(self.call(q="resource=procurements",token=self.token)[1]["total"],10)
    def test_no_arbitrary_url(self):self.assertEqual(self.call(q="url=https%3A%2F%2Fexample.org",token=self.token)[0],400)
    def test_duplicate_query(self):self.assertEqual(self.call(q="q=a&q=b",token=self.token)[0],400)
    def test_not_write(self):self.assertEqual(self.call(method="POST",token=self.token)[0],405)
    def test_host_restriction(self):self.assertEqual(self.call(token=self.token,host="external.example")[0],403)
    def test_origin_restriction(self):self.assertEqual(self.call(token=self.token,origin="https://external.example")[0],403)
    def test_private_path(self):
        from worker.surface import ROOT
        with self.assertRaises(ValueError):store.safe_path(ROOT/"private.sqlite3")
    def test_hash_at_rest(self):
        db=store.connect(self.db)
        try:
            h=db.execute("SELECT token_hash FROM credentials").fetchone()[0]
            self.assertEqual(h,hashlib.sha256(self.token.encode()).hexdigest());self.assertNotEqual(h,self.token)
        finally:db.close()
        if os.name=="posix":self.assertEqual(self.keyfile.stat().st_mode&0o777,0o600)
    def test_restart_persistence(self):
        self.assertEqual(self.call(token=self.token)[0],200)
        store.initialize(self.db);self.app=create_app(self.db)
        self.assertEqual(self.call("/surface/v1/usage",token=self.token)[1]["usage"]["calls"],1)
    def test_clients_isolated(self):
        store.issue(self.db,"agent-b",self.path/"b.token");b=(self.path/"b.token").read_text().strip()
        self.call(token=self.token);self.call(token=self.token)
        r=self.call("/surface/v1/usage",token=b)[1]["usage"];self.assertEqual(r["client"],"agent-b");self.assertEqual(r["calls"],0)
        self.assertEqual(self.call("/surface/v1/usage",q="client=agent-a",token=b)[1]["usage"]["client"],"agent-b")
    def test_revocation(self):
        self.assertEqual(store.revoke(self.db,"agent-a"),1);self.assertEqual(self.call(token=self.token)[0],401)
    def test_rotation(self):
        new=self.path/"new.token";store.issue(self.db,"agent-a",new)
        self.assertEqual(self.call(token=self.token)[0],401);self.assertEqual(self.call(token=new.read_text().strip())[0],200)
    def test_expired(self):
        db=store.connect(self.db);db.execute("UPDATE credentials SET expires_at=0");db.close()
        self.assertEqual(self.call(token=self.token)[0],401)
    def test_minute_quota(self):
        ts=int(time.time())//60*60
        for _ in range(10):self.assertEqual(store.authorize(self.db,self.token,now=ts)[1],"ok")
        self.assertEqual(store.authorize(self.db,self.token,now=ts)[1],"minute")
        self.assertEqual(store.authorize(self.db,self.token,now=ts+60)[1],"ok")
    def test_atomic_minute(self):
        ts=int(time.time())//60*60
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:states=list(ex.map(lambda _:store.authorize(self.db,self.token,now=ts)[1],range(18)))
        self.assertEqual(states.count("ok"),10);self.assertEqual(states.count("minute"),8)
    def test_day_quota(self):
        ts=int(time.time())//86400*86400+3600
        for i in range(100):self.assertEqual(store.authorize(self.db,self.token,now=ts+(i//10)*60)[1],"ok")
        self.assertEqual(store.authorize(self.db,self.token,now=ts+1000)[1],"daily")
        self.assertEqual(store.authorize(self.db,self.token,now=ts+86400)[1],"ok")
    def test_client_cap(self):
        for i in range(4):store.issue(self.db,"agent-"+str(i),self.path/f"{i}.token")
        with self.assertRaises(ValueError):store.issue(self.db,"extra",self.path/"extra.token")
        self.assertFalse((self.path/"extra.token").exists())
    def test_export_no_secrets(self):
        out=self.path/"export.json";store.export_public(self.db,out);raw=out.read_text();r=json.loads(raw)
        self.assertIn("apis",r["records"]);self.assertNotIn(self.token,raw);self.assertNotIn("credentials",r);self.assertNotIn("clients",r)
        self.assertEqual(len(r["records"]["procurements"]),10)
    def test_backup(self):
        out=self.path/"backup.sqlite3";store.backup(self.db,out)
        self.assertEqual(store.authorize(out,self.token,charge=False)[1],"ok")
    def test_refuse_unrelated_db(self):
        import sqlite3
        path=self.path/"other.db";fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        con=sqlite3.connect(path);con.execute("CREATE TABLE other (v INTEGER)");con.close()
        with self.assertRaises(ValueError):store.initialize(path)
if __name__=="__main__":unittest.main()
