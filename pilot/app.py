"""Portable WSGI application. Local pilot; no provider keys, arbitrary URLs or external I/O."""
import json,sqlite3,uuid
from urllib.parse import parse_qs,urlsplit
from .store import authorize,connect,provenance,PER_CLIENT_DAY,PER_CLIENT_MINUTE,GLOBAL_DAY
from worker.surface import query

CAPABILITIES={"schema":"surface.pilot.capabilities.v1","mode":"closed_local_pilot",
 "model":"BYOAI","provider_keys_received":False,"outbound_network":False,
 "api":{"query":"/surface/v1/query","usage":"/surface/v1/usage","health":"/health"},
 "resources":["apis","evidence","procurements"],"operations":["read_public_metadata","read_own_quota"],
 "limits":{"per_client_day":PER_CLIENT_DAY,"per_client_minute":PER_CLIENT_MINUTE,"global_day":GLOBAL_DAY,"max_page":100},
 "mcp":"planned_not_implemented","status":"no_remote_deployment"}
def create_app(db_path,allowed_hosts=("127.0.0.1","localhost","[::1]")):
    def app(environ,start_response):
        rid=str(uuid.uuid4())
        def send(status,obj,headers=()):
            obj=dict(obj);obj["request_id"]=rid
            data=json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode("utf-8")
            start_response(status,[("Content-Type","application/json; charset=utf-8"),("Content-Length",str(len(data))),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff"),*headers]);return [data]
        host=environ.get("HTTP_HOST","")
        try:
            u=urlsplit("//"+host)
            if u.username or u.password or u.path or u.query or u.fragment:raise ValueError
            hostname=("["+u.hostname+"]") if u.hostname and ":" in u.hostname else u.hostname
            if hostname not in allowed_hosts:raise ValueError
            port=u.port
        except ValueError:return send("403 Forbidden",{"error":"host_not_allowed"})
        origin=environ.get("HTTP_ORIGIN")
        if origin and origin not in ("http://"+host,"https://"+host):return send("403 Forbidden",{"error":"origin_not_allowed"})
        if environ.get("REQUEST_METHOD")!="GET":return send("405 Method Not Allowed",{"error":"read_only"},[("Allow","GET")])
        route=environ.get("PATH_INFO","")
        if route=="/health":
            try:provenance(db_path)
            except (ValueError,sqlite3.Error):return send("503 Service Unavailable",{"status":"not_ready"})
            return send("200 OK",{"status":"ok","mode":"local_pilot"})
        if route=="/surface/v1/capabilities":return send("200 OK",CAPABILITIES)
        if route not in ("/surface/v1/query","/surface/v1/usage"):return send("404 Not Found",{"error":"not_found"})
        auth=environ.get("HTTP_AUTHORIZATION","")
        token=auth[7:] if auth.startswith("Bearer ") and len(auth)<=100 else ""
        try:usage,status,retry=authorize(db_path,token,charge=(route.endswith("/query")))
        except (ValueError,sqlite3.Error):return send("503 Service Unavailable",{"error":"store_unavailable"})
        if status=="invalid":return send("401 Unauthorized",{"error":"invalid_credentials"},[("WWW-Authenticate","Bearer")])
        if status!="ok":return send("429 Too Many Requests",{"error":"quota_exceeded","window":status},[("Retry-After",str(retry))])
        if route.endswith("/usage"):return send("200 OK",{"usage":usage})
        try:
            qs=environ.get("QUERY_STRING","")
            if len(qs)>1200:raise ValueError("consulta muito longa")
            p=parse_qs(qs,keep_blank_values=True,strict_parsing=True,max_num_fields=8,errors="strict")
            if any(len(v)!=1 for v in p.values()):raise ValueError("parâmetro duplicado")
            c=connect(db_path)
            try:result=query(c,{k:v[0] for k,v in p.items()})
            finally:c.close()
            result["mode"]="persistent_local_pilot";result["provenance"]=provenance(db_path);result["usage"]=usage
            return send("200 OK",result)
        except (ValueError,UnicodeError) as e:return send("400 Bad Request",{"error":"invalid_query","detail":str(e)})
        except sqlite3.Error:return send("503 Service Unavailable",{"error":"store_unavailable"})
    return app
