"""Example for client-owned agents; local-only, reads a separate Surface key file."""
import argparse,json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key-file",type=Path,required=True)
    p.add_argument("--port",type=int,default=8766)
    p.add_argument("--resource",choices=["apis","evidence","procurements"],default="apis")
    p.add_argument("--q",default="")
    a=p.parse_args()
    if not 1<=a.port<=65535:p.error("invalid port")
    token=a.key_file.read_text().strip()
    req=Request("http://127.0.0.1:"+str(a.port)+"/surface/v1/query?"+urlencode({"resource":a.resource,"q":a.q}),headers={"Authorization":"Bearer "+token,"Accept":"application/json"})
    with urlopen(req,timeout=5) as r:print(json.dumps(json.load(r),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
