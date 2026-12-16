"""Local browser smoke and negative checks. No external URL navigation."""
import subprocess,time,urllib.request,urllib.error,json,hashlib,sys,os
from pathlib import Path
from html.parser import HTMLParser
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
out=Path(os.environ.get("CORUJA_TEST_OUTPUT",str(root.parent/"private-review"))).resolve();out.mkdir(parents=True,exist_ok=True)
port=8765; base=f"http://127.0.0.1:{port}"
server=subprocess.Popen([sys.executable,"-m","worker.preview","--port",str(port)],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
checks=[]
def check(name,cond):
    assert cond,name
    checks.append(name);print("PASS",name)
class Links(HTMLParser):
    def __init__(self):super().__init__();self.paths=[];self.ids=set()
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if a.get('id'):self.ids.add(a['id'])
        for k in ('href','src'):
            if a.get(k):self.paths.append(a[k])
try:
    for i in range(40):
        try: urllib.request.urlopen(base,timeout=.4).close();break
        except Exception:time.sleep(.1)
    else:raise RuntimeError("Local preview unavailable")
    for name in ['index.html','pesquisa.html','surface.html']:
        h=Links();h.feed((root/name).read_text())
        for path in h.paths:
            if path.startswith(('http:','https:','mailto:')):continue
            f,_,anchor=path.partition('#');target=root/(f or name)
            check('link '+name+' '+path,target.is_file())
            if anchor:
                h2=Links();h2.feed(target.read_text());check('anchor '+path,anchor in h2.ids)
    api=json.loads((root/'api/v1/openapi.json').read_text())
    for path in api['paths']:
        with urllib.request.urlopen(base+'/api/v1'+path) as r:check("API "+path,r.status==200 and isinstance(json.load(r),dict))
    def post(path,payload,origin=base):
        req=urllib.request.Request(base+path,data=json.dumps(payload).encode(),method="POST",headers={"Content-Type":"application/json","Origin":origin})
        try:
            with urllib.request.urlopen(req) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
    s,v=post('/local-api/v1/triage',{'url':'https://observatoriocoruja.github.io/'})
    check('local worker triage offline',s==200 and v['state']=='OFFLINE_PILOT_CANDIDATE' and not v['external_request'])
    s,v=post('/local-api/v1/triage',{'url':'https://127.0.0.1/'})
    check('local worker private host denied',s==200 and not v['valid'])
    s,v=post('/local-api/v1/fixture',{})
    check('local worker actual fixture hash',s==200 and v['synthetic'] and v['sha256']==hashlib.sha256(v['text'].encode()).hexdigest())
    s,v=post('/local-api/v1/fixture',{},origin='https://example.org')
    check('local worker foreign origin denied',s==403)
    s,v=post('/local-api/v1/fixture',{'x':'a'*5000});check('local worker request size limit',s==413)
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        ctx=b.new_context(viewport={'width':1440,'height':1000},accept_downloads=True,reduced_motion='reduce')
        page=ctx.new_page();errors=[];outside=[];post_requests=[]
        page.on('pageerror',lambda err:errors.append(str(err)))
        def on_request(req):
            if not req.url.startswith(base) and not req.url.startswith("blob:"):outside.append(req.url)
            if req.method!='GET':post_requests.append(req.url)
        page.on('request',on_request)
        page.goto(base,wait_until='networkidle')
        check('desktop title', 'Independência' in page.title())
        check('official visual loads',page.locator('.owl-visual img').evaluate('x=>x.complete && x.naturalWidth>0'))
        check('desktop no horizontal overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        page.screenshot(path=str(out/'portal-desktop.png'),full_page=True)
        page.get_by_role('button',name='Preparar investigação').click();check('empty rejected',page.locator('#report').inner_text().find('ENTRADA RECUSADA')>=0)
        for url in ['https://127.0.0.1/','https://foo.example/?token=secret','http://example.org/','https://user:pass@example.org/','https://good.org\\@bad.org/']:
            page.locator('#url').fill(url);page.get_by_role('button',name='Preparar investigação').click();check('browser deny '+url.split('?')[0], 'ENTRADA RECUSADA' in page.locator('#report').inner_text())
        page.locator('#url').fill('https://observatoriocoruja.github.io/')
        page.get_by_role('button',name='Preparar investigação').click();check('no invented remote result','NÃO TESTADO' in page.locator('#report').inner_text() and 'PILOTO PROPOSTO' in page.locator('#report').inner_text())
        page.locator('#url').fill('https://www.example.org/doc')
        page.get_by_role('button',name='Preparar investigação').click();check('manual triage unapproved','REVISÃO MANUAL' in page.locator('#report').inner_text())
        page.get_by_role('button',name='Testar exemplo local').click();page.wait_for_function("document.querySelector('#report').innerText.includes('EXEMPLO SINTÉTICO')")
        check('browser fixture exact SHA',hashlib.sha256(b"PUBLIC SYNTHETIC FIXTURE\nDocumento de teste: acesso e extra\xc3\xa7\xc3\xa3o.\n").hexdigest() in page.locator('#report').inner_text())
        with page.expect_download() as info:page.get_by_role('button',name='Baixar relatório JSON').click()
        payload=json.loads(Path(info.value.path()).read_text());check('downloaded JSON real',payload['state']=='EXEMPLO SINTÉTICO — SEM REDE')
        page.screenshot(path=str(out/'portal-resultado.png'),full_page=True)
        page.goto(base+'/pesquisa.html',wait_until='networkidle');page.locator('#catalog-search').fill('inexistente');check('catalog zero results',page.locator('#catalog-empty').is_visible())
        page.locator('#catalog-search').fill('portal');check('catalog matching result',page.locator('.catalog-row').is_visible())
        page.screenshot(path=str(out/'portal-pesquisa.png'),full_page=True)
        page.goto(base+'/surface.html',wait_until='networkidle')
        page.wait_for_function("document.querySelector('#m-total').textContent==='15'")
        check('surface catalog loads',page.locator('.source-card').count()==15)
        page.locator('#surface-search').fill('PNCP');page.get_by_role('button',name='Consultar índice').click()
        page.wait_for_function("document.querySelector('#surface-count').textContent==='1 resultado(s)'")
        check('surface filter matches',page.locator('.source-card').count()==1)
        page.locator('#surface-resource').select_option('procurements')
        page.get_by_role('button',name='Limpar').click()
        check('surface desktop no overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        page.screenshot(path=str(out/'portal-surface.png'),full_page=True)
        check('no browser external requests',not outside);check('no form POST',not post_requests);check('no JS errors',not errors)
        mobile=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce').new_page()
        mobile.goto(base,wait_until='networkidle');check('mobile no horizontal overflow',mobile.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        mobile.locator('#menu').click();check('mobile menu open',mobile.locator('#nav').is_visible())
        mobile.locator('#nav').get_by_text('Investigar um link').click();check('mobile menu closes',not mobile.locator('#nav').is_visible())
        mobile.goto(base,wait_until='networkidle');mobile.screenshot(path=str(out/'portal-mobile.png'),full_page=True)
        b.close()
    print('TOTAL',len(checks))
finally:
    server.terminate();server.wait(timeout=5)
