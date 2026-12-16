"""Operator-only bounded read of public PNCP publication metadata. No web-service egress."""
import argparse,json,re,ssl
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,build_opener,HTTPSHandler,HTTPRedirectHandler
from .surface import ROOT,normalize_pncp
ENDPOINT="https://pncp.gov.br/api/consulta/v1/contratacoes/publicacao"
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def make_url(start,end,uf,municipality,modality):
    a,b=date.fromisoformat(start),date.fromisoformat(end)
    if not 0<=(b-a).days<=6:raise ValueError("período de até 7 dias")
    if not re.fullmatch(r"[A-Z]{2}",uf) or not re.fullmatch(r"\d{7}",municipality):raise ValueError("UF ou município inválido")
    if not re.fullmatch(r"[1-9]|1[0-9]",modality):raise ValueError("modalidade inválida")
    return ENDPOINT+"?"+urlencode({"dataInicial":a.strftime("%Y%m%d"),"dataFinal":b.strftime("%Y%m%d"),"codigoModalidadeContratacao":modality,"uf":uf,"codigoMunicipioIbge":municipality,"pagina":"1","tamanhoPagina":"10"})
def fetch(url,output):
    # Never allow callers to supply a URL; validate exact fixed scheme/host/path defensively.
    from urllib.parse import urlsplit,parse_qs
    u=urlsplit(url)
    if u.scheme!="https" or u.netloc!="pncp.gov.br" or u.path!="/api/consulta/v1/contratacoes/publicacao" or u.fragment:raise ValueError("destino não permitido")
    params=parse_qs(u.query,strict_parsing=True)
    expect={"dataInicial","dataFinal","codigoModalidadeContratacao","uf","codigoMunicipioIbge","pagina","tamanhoPagina"}
    if set(params)!=expect or any(len(v)!=1 for v in params.values()):raise ValueError("parâmetros inválidos")
    def dt(k):
        d=params[k][0]
        return date(int(d[:4]),int(d[4:6]),int(d[6:8])).isoformat()
    if make_url(dt("dataInicial"),dt("dataFinal"),params["uf"][0],params["codigoMunicipioIbge"][0],params["codigoModalidadeContratacao"][0])!=url:raise ValueError("consulta não canônica")
    if output.resolve().is_relative_to(ROOT.resolve()):raise ValueError("arquivo bruto deve ficar fora da árvore pública")
    opener=build_opener(NoRedirect(),HTTPSHandler(context=ssl.create_default_context()))
    with opener.open(Request(url,headers={"Accept":"application/json","User-Agent":"Surface-PNCP-Operator/1.1"}),timeout=15) as response:
        if response.status!=200:raise ValueError("resposta sem conteúdo utilizável: "+str(response.status))
        if "application/json" not in response.headers.get("Content-Type","").lower():raise ValueError("tipo de conteúdo inesperado")
        raw=response.read(5_000_001)
    if len(raw)>5_000_000:raise ValueError("resposta excede limite")
    parsed=json.loads(raw)
    if not isinstance(parsed,dict) or not isinstance(parsed.get("data"),list):raise ValueError("esquema inesperado")
    with output.open("xb") as f:f.write(raw)
    return normalize_pncp(output)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--start",required=True);p.add_argument("--end",required=True);p.add_argument("--uf",required=True);p.add_argument("--municipality",required=True);p.add_argument("--modality",required=True);p.add_argument("--output",required=True,type=Path)
    a=p.parse_args();url=make_url(a.start,a.end,a.uf,a.municipality,a.modality);print(json.dumps({"query":url,"records":fetch(url,a.output)},ensure_ascii=False,indent=2))
if __name__=="__main__":main()
