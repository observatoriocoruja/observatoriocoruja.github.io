// Candidate Workers/D1 adapter: public metadata only; no upstream I/O or provider tokens.
const resources = ["apis","evidence","procurements"];
const fields = ["scope","topic","state","source"];
const allowed = new Set(["resource","q","limit","offset",...fields]);
const norm = s=>s.toLowerCase().normalize("NFD").replace(/\p{M}/gu,"");
const caps={schema:"surface.pilot.capabilities.v1",mode:"closed_experiment",model:"BYOAI",provider_keys_received:false,outbound_network:false,resources,limits:{per_client_day:100,per_client_minute:10,global_day:500,max_page:100},mcp:"planned_not_implemented"};
async function hash(s){return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(s))),x=>x.toString(16).padStart(2,"0")).join("");}
export default {async fetch(req,env){
 const rid=crypto.randomUUID();
 const send=(status,obj,headers={})=>new Response(JSON.stringify({...obj,request_id:rid}),{status,headers:{"Content-Type":"application/json; charset=utf-8","Cache-Control":"no-store","X-Content-Type-Options":"nosniff",...headers}});
 const started=performance.now(),timing={};
 const mark=(name,since)=>{timing[name]=performance.now()-since;};
 const serverTiming=()=>Object.entries(timing).map(([name,dur])=>`${name};dur=${dur.toFixed(1)}`).join(", ");
 const url=new URL(req.url),path=url.pathname;
 if(req.headers.has("Origin")&&req.headers.get("Origin")!==url.origin)return send(403,{error:"origin_not_allowed"});
 if(req.method!=="GET")return send(405,{error:"read_only"},{Allow:"GET"});
 try{
 if(path==="/health"){const p=await env.DB.prepare("SELECT value FROM meta WHERE key='snapshot_sha256'").first();return p?send(200,{status:"ok",mode:"closed_experiment"}):send(503,{status:"not_ready"});}
 if(path==="/surface/v1/capabilities")return send(200,caps);
 if(!["/surface/v1/query","/surface/v1/usage"].includes(path))return send(404,{error:"not_found"});
 const auth=req.headers.get("Authorization")||"";
 if(!/^Bearer sfp_[A-Za-z0-9_-]{43}$/.test(auth))return send(401,{error:"invalid_credentials"},{"WWW-Authenticate":"Bearer"});
 let phase=performance.now();
 const digest=await hash(auth.slice(7)),ts=Math.floor(Date.now()/1000),day=new Date(ts*1000).toISOString().slice(0,10),minute=Math.floor(ts/60);
 const credentials=await env.DB.prepare("SELECT client_id FROM credentials WHERE token_hash=? AND expires_at>? AND revoked=0").bind(digest,ts).first();
 if(!credentials)return send(401,{error:"invalid_credentials"},{"WWW-Authenticate":"Bearer"});
 mark("auth",phase);
 const client=credentials.client_id;
 if(path.endsWith("/query")){
 // One atomic write checks credential status and all quota ceilings; no request text stored.
 const sql="INSERT INTO calls(id,client_id,day,minute) SELECT ?,c.client_id,?,? FROM credentials c WHERE c.token_hash=? AND c.revoked=0 AND c.expires_at>? AND (SELECT count(*) FROM calls WHERE day=?)<500 AND (SELECT count(*) FROM calls WHERE day=? AND client_id=c.client_id)<100 AND (SELECT count(*) FROM calls WHERE day=? AND client_id=c.client_id AND minute=?)<10";
 phase=performance.now();
 const r=await env.DB.prepare(sql).bind(rid,day,minute,digest,ts,day,day,day,minute).run();
 if(r.meta.changes!==1)return send(429,{error:"quota_exceeded_or_credential_changed"},{"Retry-After":"60"});
 mark("quota",phase);
 }
 if(path.endsWith("/usage")){
 phase=performance.now();
 const n=await env.DB.prepare("SELECT count(*) AS n FROM calls WHERE day=? AND client_id=?").bind(day,client).first();
 mark("store",phase);
 const usage={client,day_utc:day,calls:n.n,daily_limit:100,remaining:Math.max(0,100-n.n),minute_limit:10};
 mark("total",started);
 return send(200,{usage},{"Server-Timing":serverTiming()});
 }
 const pairs=[...url.searchParams];
 if(url.search.length>1201||pairs.length>8||new Set(pairs.map(x=>x[0])).size!==pairs.length||pairs.some(([k,v])=>!allowed.has(k)||v.length>160||/[\x00-\x1f]/.test(v)))return send(400,{error:"invalid_query"});
 const p=url.searchParams,resource=p.get("resource")??"apis",l=p.get("limit")??"25",o=p.get("offset")??"0";
 if(!resources.includes(resource)||!/^\d+$/.test(l)||!/^\d+$/.test(o)||+l<1||+l>100||+o>10000)return send(400,{error:"invalid_query"});
 let clauses=["resource=?"],args=[resource];
 for(const k of fields){if(p.get(k)){clauses.push(k+"=?");args.push(p.get(k));}}
 if(p.get("q")?.trim()){clauses.push("instr(search,?)>0");args.push(norm(p.get("q").trim()));}
 const where=clauses.join(" AND ");
 phase=performance.now();
 const [usageResult,totalResult,rowsResult,metaResult]=await env.DB.batch([
  env.DB.prepare("SELECT count(*) AS n FROM calls WHERE day=? AND client_id=?").bind(day,client),
  env.DB.prepare("SELECT count(*) AS n FROM records WHERE "+where).bind(...args),
  env.DB.prepare("SELECT payload FROM records WHERE "+where+" ORDER BY id LIMIT ? OFFSET ?").bind(...args,+l,+o),
  env.DB.prepare("SELECT key,value FROM meta")
 ]);
 mark("store",phase);
 const calls=usageResult.results[0].n,total=totalResult.results[0].n;
 const usage={client,day_utc:day,calls,daily_limit:100,remaining:Math.max(0,100-calls),minute_limit:10};
 mark("total",started);
 return send(200,{schema:"surface.query.v1",mode:"closed_experiment",resource,source_state:resource==="apis"?"documentary_catalog":resource==="procurements"?"imported_not_editorially_validated":"published_record_catalog",total,limit:+l,offset:+o,items:rowsResult.results.map(x=>JSON.parse(x.payload)),external_request:false,notice:"Índice reduzido, não é consulta ao vivo nem validação substantiva.",provenance:Object.fromEntries(metaResult.results.map(x=>[x.key,x.value])),usage},{"Server-Timing":serverTiming()});
 }catch{return send(503,{error:"store_unavailable"});}
}};
