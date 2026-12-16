import json, threading, unittest, urllib.request, urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer
from worker.preview import Handler
from worker.surface import open_bank
class GatewayHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.server.surface_db=open_bank();cls.server.surface_lock=threading.Lock()
        cls.base=f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.server.surface_db.close();cls.thread.join()
    def get(self,path,headers={}):
        req=urllib.request.Request(self.base+path,headers=headers)
        try:
            with urllib.request.urlopen(req,timeout=2) as r:return r.status,r.read()
        except urllib.error.HTTPError as e:return e.code,e.read()
    def test_page_and_resources(self):
        for p in ["/surface.html","/assets/surface.js","/assets/surface.css","/api/surface/registry.json","/api/surface/snapshot.json","/api/surface/openapi-local.json"]:
            with self.subTest(p=p):self.assertEqual(self.get(p)[0],200)
    def test_gateway_query(self):
        code,body=self.get("/surface/v1/query?resource=apis&q=PNCP")
        self.assertEqual(code,200);self.assertEqual(json.loads(body)["items"][0]["id"],"pncp")
    def test_gateway_sample(self):
        code,body=self.get("/surface/v1/query?resource=procurements")
        self.assertEqual(code,200);data=json.loads(body);self.assertEqual(data["total"],10);self.assertFalse(data["external_request"])
    def test_reject_duplicate(self):self.assertEqual(self.get("/surface/v1/query?q=a&q=b")[0],400)
    def test_reject_url(self):self.assertEqual(self.get("/surface/v1/query?url=https%3A%2F%2Fexample.com")[0],400)
    def test_reject_foreign_origin(self):self.assertEqual(self.get("/surface/v1/query",{"Origin":"https://example.org"})[0],403)
    def test_reject_foreign_host(self):self.assertEqual(self.get("/surface/v1/query",{"Host":"example.org"})[0],403)
if __name__=="__main__":unittest.main()
