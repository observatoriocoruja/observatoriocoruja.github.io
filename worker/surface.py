"""Surface: catalog registry and reduced metadata bank. No outbound networking."""
import argparse, json, re, sqlite3, unicodedata, hashlib
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SNAPSHOT=ROOT/"api/surface/snapshot.json"
RESOURCES=("apis","evidence","procurements")
ALLOWED={"resource","q","scope","topic","state","source","limit","offset"}
def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD",str(s).lower()) if unicodedata.category(c)!="Mn")
def open_bank(procurement_json=None):
    data=json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    db=sqlite3.connect(":memory:",check_same_thread=False)
    db.execute("CREATE TABLE records (resource TEXT, id TEXT, scope TEXT, topic TEXT, state TEXT, source TEXT, search TEXT, payload TEXT, PRIMARY KEY(resource,id))")
    db.execute("CREATE INDEX lookup ON records(resource,scope,topic,state,source)")
    for resource in RESOURCES:
        items=data[resource]
        if resource=="procurements" and procurement_json:
            items=normalize_pncp(Path(procurement_json))
        for item in items:
            source=item["id"] if resource=="apis" else ("pncp" if resource=="procurements" else "observatorio")
            searchable=norm(" ".join(str(item.get(k,"")) for k in ("id","title","scope","topic","state","access","limits")))
            db.execute("INSERT OR REPLACE INTO records VALUES (?,?,?,?,?,?,?,?)",(resource,item["id"],item["scope"],item["topic"],item["state"],source,searchable,json.dumps(item,ensure_ascii=False)))
    db.commit()
    return db
def query(db, params):
    if set(params)-ALLOWED: raise ValueError("parâmetro desconhecido")
    if any(not isinstance(v,str) or len(v)>160 or any(ord(c)<32 for c in v) for v in params.values()):raise ValueError("parâmetro inválido")
    resource=params.get("resource","apis")
    if resource not in RESOURCES: raise ValueError("recurso desconhecido")
    try: limit=int(params.get("limit","25")); offset=int(params.get("offset","0"))
    except ValueError: raise ValueError("paginação inválida")
    if not 1<=limit<=100 or not 0<=offset<=10000:raise ValueError("paginação fora do limite")
    clauses=["resource=?"]; args=[resource]
    for k in ("scope","topic","state","source"):
        v=params.get(k,"")
        if v:clauses.append(k+"=?");args.append(v)
    q=norm(params.get("q","").strip())
    if q:clauses.append("instr(search,?)>0");args.append(q)
    where=" AND ".join(clauses)
    total=db.execute("SELECT count(*) FROM records WHERE "+where,args).fetchone()[0]
    rows=db.execute("SELECT payload FROM records WHERE "+where+" ORDER BY id LIMIT ? OFFSET ?",[*args,limit,offset]).fetchall()
    return {"schema":"surface.query.v1","mode":"local_index","resource":resource,"source_state":"documentary_catalog" if resource=="apis" else ("imported_not_editorially_validated" if resource=="procurements" else "published_record_catalog"),"total":total,"limit":limit,"offset":offset,"items":[json.loads(x[0]) for x in rows],"external_request":False,"notice":"Resultados do índice reduzido. Não equivale a consulta ao vivo nem validação substantiva de fatos."}
def normalize_pncp(path):
    """Import manually retrieved public response. Keep only safe institutional fields; no publication."""
    if path.stat().st_size>5_000_000:raise ValueError("arquivo excede 5 MB")
    raw=path.read_bytes()
    decoded=json.loads(raw)
    rows=decoded.get("data") if isinstance(decoded,dict) else None
    if not isinstance(rows,list) or len(rows)>500:raise ValueError("formato PNCP esperado: data, até 500 registros")
    digest=hashlib.sha256(raw).hexdigest()
    out=[]
    for row in rows:
        if not isinstance(row,dict):raise ValueError("registro inválido")
        ident=row.get("numeroControlePNCP")
        if not isinstance(ident,str) or not re.fullmatch(r"\d{14}-\d-\d{1,12}/\d{4}",ident):raise ValueError("identificador PNCP inválido")
        d=row.get("dataPublicacaoPncp")
        if not isinstance(d,str):raise ValueError("data de publicação ausente")
        try: day=date.fromisoformat(d[:10]).isoformat()
        except ValueError:raise ValueError("data de publicação inválida")
        unit=row.get("unidadeOrgao") or {}
        uf=unit.get("ufSigla","") if isinstance(unit,dict) else ""
        if not isinstance(uf,str) or not re.fullmatch(r"[A-Z]{2}",uf):uf=""
        ibge=unit.get("codigoIbge","") if isinstance(unit,dict) else ""
        if not re.fullmatch(r"\d{7}",str(ibge)):ibge=""
        # Avoid importing descriptions, supplier names, CPF, attachments, free-text or unreviewed values.
        out.append({"id":ident,"title":"Contratação PNCP "+ident,"scope":uf or "Federal","topic":"Contratações","state":"importado-nao-validado","source_url":"https://pncp.gov.br/app/editais","publication_date":day,"municipality_ibge":str(ibge),"raw_sha256":digest,"limits":"Arquivo fornecido pelo operador; origem alegada PNCP e estrutura verificada. Sem comprovação de autenticidade, execução ou regularidade."})
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--pncp-json",type=Path);p.add_argument("--resource",choices=RESOURCES,default="apis");p.add_argument("--q",default="")
    a=p.parse_args()
    with open_bank(a.pncp_json) as db:print(json.dumps(query(db,{"resource":a.resource,"q":a.q}),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
