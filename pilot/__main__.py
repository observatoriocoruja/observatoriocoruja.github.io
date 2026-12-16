"""Run or administer the Surface local pilot. Tokens written only to private files."""
import argparse,os
from pathlib import Path
from wsgiref.simple_server import make_server,WSGIRequestHandler
from .store import initialize,issue,revoke,export_public,backup,provenance
from .app import create_app
class SafeHandler(WSGIRequestHandler):
    def log_message(self,format,*args):
        # Do not log URL queries, credentials, IP addresses, or request contents.
        pass
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,default=Path.home()/".local/share/surface-pilot/pilot.sqlite3")
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("init")
    issuep=sub.add_parser("issue");issuep.add_argument("client");issuep.add_argument("--out",type=Path,required=True);issuep.add_argument("--days",type=int,default=7)
    rp=sub.add_parser("revoke");rp.add_argument("client")
    for name in ("export-public","backup"):
        s=sub.add_parser(name);s.add_argument("--out",type=Path,required=True)
    sp=sub.add_parser("serve");sp.add_argument("--port",type=int,default=8766);sp.add_argument("--container",action="store_true")
    a=p.parse_args()
    if a.cmd=="init":print("Estado local inicializado:",initialize(a.db))
    elif a.cmd=="issue":print("Credencial registrada em arquivo privado:",issue(a.db,a.client,a.out,a.days))
    elif a.cmd=="revoke":print("Credenciais revogadas:",revoke(a.db,a.client))
    elif a.cmd=="export-public":print("Exportação sem credenciais:",export_public(a.db,a.out))
    elif a.cmd=="backup":print("Backup privado; contém credenciais em hash e cotas:",backup(a.db,a.out))
    elif a.cmd=="serve":
        provenance(a.db)
        if a.container and os.environ.get("SURFACE_CONTAINER")!="1":p.error("modo container exige SURFACE_CONTAINER=1")
        bind="0.0.0.0" if a.container else "127.0.0.1"
        with make_server(bind,a.port,create_app(a.db),handler_class=SafeHandler) as server:
            print("Piloto local ativo. Não exponha diretamente à internet.",flush=True); server.serve_forever()
if __name__=="__main__":main()
