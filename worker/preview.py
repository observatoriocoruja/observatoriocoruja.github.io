"""Local-only HTTP preview. Offline fixtures, no network connector.
Run from repo root: python -m worker.preview --port 8765
Public hosting must serve index.html/assets/api/docs only; do not expose this local server.
"""
import argparse
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .audit import triage, example_report
from .surface import open_bank, query
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT),**kw)
    def json(self,status,obj):
        data=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(data)
    def do_GET(self):
        parsed=urlsplit(self.path)
        if parsed.path!="/surface/v1/query":
            return super().do_GET()
        expected=f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host")!=expected or self.headers.get("Origin","http://"+expected)!="http://"+expected:
            return self.json(403,{"error":"local_origin_required"})
        try:
            if len(parsed.query)>1200:raise ValueError("consulta muito longa")
            params=parse_qs(parsed.query,keep_blank_values=True,strict_parsing=True,max_num_fields=8)
            if any(len(v)!=1 for v in params.values()):raise ValueError("parâmetro duplicado")
            with self.server.surface_lock:
                result=query(self.server.surface_db,{k:v[0] for k,v in params.items()})
            return self.json(200,result)
        except (ValueError,UnicodeError) as exc:return self.json(400,{"error":str(exc)})
    def do_POST(self):
        expected=f"http://127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}" or self.headers.get("Origin",expected) != expected:
            return self.json(403,{"state":"REJECTED","reason":"local_origin_required"})
        if self.path not in ("/local-api/v1/triage","/local-api/v1/fixture"):
            return self.json(404,{"state":"NOT_FOUND"})
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=4096: return self.json(413,{"state":"LIMIT"})
            if self.headers.get("Content-Type","").split(";")[0]!="application/json":
                return self.json(415,{"state":"UNSUPPORTED_MEDIA"})
            v=json.loads(self.rfile.read(n))
            if not isinstance(v,dict): raise ValueError()
        except (ValueError, UnicodeError): return self.json(400,{"state":"INVALID_JSON"})
        if self.path.endswith("/fixture"):
            if v: return self.json(400,{"state":"INVALID_FIXTURE_ARGS"})
            return self.json(200,example_report())
        if set(v)!={"url"}: return self.json(400,{"state":"INVALID_TRIAGE_ARGS"})
        return self.json(200,triage(v["url"]))
    def end_headers(self):
        self.send_header("X-Content-Type-Options","nosniff")
        super().end_headers()
def main():
    p=argparse.ArgumentParser();p.add_argument("--port",type=int,default=8765);p.add_argument("--pncp-json",type=Path);args=p.parse_args()
    from threading import Lock
    with ThreadingHTTPServer(("127.0.0.1",args.port),Handler) as server:
        server.surface_db=open_bank(args.pncp_json);server.surface_lock=Lock()
        try:server.serve_forever()
        finally:server.surface_db.close()
if __name__=="__main__": main()
