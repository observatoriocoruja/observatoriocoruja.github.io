'use strict';
const $=id=>document.getElementById(id);
const menu=$('menu'), nav=$('nav');
if(menu&&nav){menu.addEventListener('click',()=>{const open=menu.getAttribute('aria-expanded')!=='true';menu.setAttribute('aria-expanded',String(open));nav.classList.toggle('open',open);});nav.addEventListener('click',e=>{if(e.target.closest('a')){menu.setAttribute('aria-expanded','false');nav.classList.remove('open');}});}
const purposes={acesso:'Verificar acesso a um documento',fonte:'Identificar fonte original',versoes:'Comparar versões',erro:'Entender uma falha de acesso'};
const pilot=new Set(['observatoriocoruja.github.io']);
const fixture='PUBLIC SYNTHETIC FIXTURE\nDocumento de teste: acesso e extração.\n';
function validate(raw){
 raw=raw.trim();
 if(!raw||raw.length>500||/[\\\s\u0000-\u001f\u007f]/u.test(raw))return {ok:false,reason:'Insira um endereço HTTPS público, sem espaços ou caracteres ambíguos.'};
 if(!/^https:\/\//i.test(raw))return{ok:false,reason:'Use somente endereços HTTPS.'};
 const authority=raw.slice(8).split(/[/?#]/)[0];
 if(!authority||/[@:%]/.test(authority))return{ok:false,reason:'Credenciais, portas explícitas e endereços especiais não são aceitos.'};
 let u;try{u=new URL(raw);}catch{return{ok:false,reason:'Endereço inválido.'};}
 if(u.protocol!=='https:'||u.username||u.password||u.port||u.search||u.hash||u.href.includes('?')||u.href.includes('#')||u.hostname.endsWith('.')||(!u.hostname.includes('.'))||/^\d+(?:\.\d+){3}$/.test(u.hostname)||u.hostname.includes(':')||/(^|\.)(localhost|local|internal|test|invalid)$/.test(u.hostname))return{ok:false,reason:'Não são aceitos endereços internos, IPs, credenciais, portas, consultas ou fragmentos. Remova dados privados do link.'};
 return {ok:true,url:u.href,host:u.hostname,eligible:pilot.has(u.hostname)&&u.pathname==='/'};
}
function add(parent,tag,text,cls){const el=document.createElement(tag);if(cls)el.className=cls;el.textContent=text;parent.appendChild(el);return el;}
function download(report){const b=new Blob([JSON.stringify(report,null,2)+'\n'],{type:'application/json'}),u=URL.createObjectURL(b),a=document.createElement('a');a.href=u;a.download='coruja-relatorio-local.json';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000);}
function render(r){
 const root=$('report');root.replaceChildren();root.hidden=false;root.classList.toggle('error',!r.valid);add(root,'div',r.state,'result-tag');add(root,'h3',r.title);
 const dl=document.createElement('dl');root.appendChild(dl);
 for(const [key,value] of Object.entries(r.details)){add(dl,'dt',key);add(dl,'dd',String(value));}
 if(r.next){add(root,'p',r.next);}
 if(r.valid){const btn=add(root,'button','Baixar relatório JSON','button outline');btn.type='button';btn.addEventListener('click',()=>download(r));}
 root.scrollIntoView({block:'nearest',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
}
const form=$('audit-form');
if(form){form.addEventListener('submit',e=>{e.preventDefault();const v=validate($('url').value);
 if(!v.ok){$('url').setAttribute('aria-invalid','true');render({valid:false,state:'ENTRADA RECUSADA',title:'Endereço não aceito',details:{Motivo:v.reason},next:'Nenhuma solicitação de rede foi realizada.'});$('url').focus();return;}
 $('url').removeAttribute('aria-invalid');render({schema:'coruja.relatorio.local.v1',valid:true,state:v.eligible?'TRIAGEM LOCAL — PILOTO PROPOSTO':'TRIAGEM LOCAL — REVISÃO MANUAL',title:'Investigação preparada no dispositivo',details:{'Endereço normalizado':v.url,'Finalidade':purposes[$('purpose').value],'Pergunta local':$('question').value.trim()||'Não informada','Data UTC':new Date().toISOString(),'Escopo':v.eligible?'Endereço candidato do portal oficial; sem coleta externa':'Fora do escopo automático; não consultado','HTTP':'NÃO TESTADO','Conteúdo':'NÃO RECUPERADO','SHA-256':'NÃO CALCULADO — não há bytes de origem','Conclusão':'NÃO DETERMINADO'},next:'Abra a fonte pública por um meio autorizado e registre os resultados. A triagem não cria fila nem envia dados ao Observatório.'});
});
$('demo').addEventListener('click',async()=>{let hash='NÃO CALCULADO — Web Crypto indisponível';if(globalThis.crypto?.subtle){const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(fixture));hash=Array.from(new Uint8Array(digest)).map(x=>x.toString(16).padStart(2,'0')).join('');}
 render({schema:'coruja.relatorio.local.v1',valid:true,state:'EXEMPLO SINTÉTICO — SEM REDE',title:'Teste de integridade local',details:{'Origem':'Fixture fictícia embutida no código','Data UTC':new Date().toISOString(),'Bytes':String(new TextEncoder().encode(fixture).length),'Texto recuperado':fixture.trim(),'SHA-256':hash,'HTTP':'Não houve solicitação externa','Conclusão':'A fixture pode ser lida e ter sua integridade calculada; não demonstra acesso a um site real.'},next:'Este exemplo demonstra o formato da evidência; nunca deve ser tratado como investigação de um endereço real.'});});}
const search=$('catalog-search');if(search){search.addEventListener('input',()=>{const q=search.value.toLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu,'').trim();let n=0;document.querySelectorAll('[data-search]').forEach(el=>{const match=el.dataset.search.includes(q);el.hidden=!match;if(match)n++;});$('catalog-empty').hidden=n!==0;});}
