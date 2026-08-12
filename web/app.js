const $=id=>document.getElementById(id);
try{if(localStorage.getItem('sidebar')==='0')$('layout').classList.add('collapsed');}catch(e){}
$('burger').addEventListener('click',()=>{
  const l=$('layout');const c=l.classList.toggle('collapsed');
  try{localStorage.setItem('sidebar',c?'0':'1');}catch(e){}
  $('burger').textContent=c?'»':'«';
});
let models=[],modelInfo={},results={},view='grid',limit='all',provider='all',selected=null;
const PLABEL={gpt:'GPT',gem:'Gemini',claude:'Claude',deepseek:'DeepSeek',kimi:'Kimi',glm:'GLM',qwen:'Qwen',llama:'Llama',mistral:'Mistral',grok:'Grok',other:'Other'};
const PROVIDERS=['deepseek','chatgpt','claude','grok','kimi','glm','qwen','manus'];
function pLabel(p){return p.charAt(0).toUpperCase()+p.slice(1);}
function uptime(s){const h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60;return (h?h+'h ':'')+(m?m+'m ':'')+x+'s';}
function esc(x){return String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function prov(m){
  if(m.startsWith('gpt-')||/^o\d/.test(m))return 'gpt';
  if(m.startsWith('gemini-'))return 'gem';
  if(m.startsWith('claude-'))return 'claude';
  if(m.startsWith('deepseek-'))return 'deepseek';
  if(m.startsWith('kimi-')||m.startsWith('moonshot-'))return 'kimi';
  if(m.startsWith('glm-')||m.startsWith('chatglm'))return 'glm';
  if(m.startsWith('qwen'))return 'qwen';
  if(m.startsWith('llama-'))return 'llama';
  if(m.startsWith('mistral-'))return 'mistral';
  if(m.startsWith('grok-'))return 'grok';
  return 'other';
}
function rtext(m){
  const r=results[m];
  if(!r)return {cls:'',txt:'not tested'};
  if(r.ok)return {cls:' pass',txt:'OK in '+r.ms+'ms \u2014 "'+r.reply+'"'};
  return {cls:' fail',txt:'FAIL ('+(r.ms>=0?r.ms+'ms':'')+') \u2014 '+(r.error||'empty')};
}
async function status(){
  try{
    const r=await fetch('/api/status');const d=await r.json();
    $('dot').style.background='var(--ok)';
    $('sub').textContent='Running v'+d.version+' | base: http://'+d.config.host+':'+d.config.port+'/v1 | key: '+(d.config.api_keys?d.config.api_keys+' set':'none');
    $('st-req').textContent=d.requests;$('st-err').textContent=d.errors;
    $('st-models').textContent=d.models.length;$('st-up').textContent=uptime(d.uptime_sec);
    $('st-err').className='value'+(d.errors?' bad':'');
    $('cfg-base').textContent='http://'+d.config.host+':'+d.config.port+'/v1';
    $('cfg-auth').textContent=d.config.api_keys?'Bearer ('+d.config.api_keys+')':'none';
    $('cfg-def').textContent=d.default_model;
    renderSide(d);
    $('ver').textContent='v'+d.version;
    $('c-host').textContent=d.config.host;$('c-port').textContent=d.config.port;
    $('c-log').textContent=d.config.log_requests;$('c-cookie').textContent=d.config.cookie?'yes':'none';
    $('c-proxy').textContent=d.config.proxy||'none';$('c-tmp').textContent=d.config.temporary_chats;
    const ul=$('log');ul.innerHTML='';
    d.recent.slice(-30).reverse().forEach(e=>{
      const li=document.createElement('li');
      li.style.gap='10px';
      li.innerHTML='<span style="width:64px;flex:none;color:var(--muted)">'+e.time+'</span><span class="mono" style="flex:1;text-align:left">'+esc(e.req)+'</span><span class="st'+(e.status>=400?' bad':'')+'" style="width:44px;flex:none;text-align:right">'+e.status+'</span>';
      ul.appendChild(li);
    });
    renderChart(d.recent);
    if(!models.length&&d.models.length){
      models=d.models;modelInfo=d.model_info||{};
      buildProviders();renderAll();
    }
  }catch(e){$('dot').style.background='var(--bad)';$('sub').textContent='Server unreachable';}
}
function renderChart(recent){
  const now=new Date(),buckets=Array(12).fill(0);
  recent.forEach(e=>{
    const p=e.time.split(':').map(Number);
    if(p.length<3)return;
    const t=new Date(now);t.setHours(p[0],p[1],p[2],0);
    const idx=11-Math.round((now-t)/30000);
    if(idx>=0&&idx<12)buckets[idx]++;
  });
  const max=Math.max(1,...buckets),wrap=$('chart');wrap.innerHTML='';
  buckets.forEach((v,i)=>{
    const col=document.createElement('div');col.className='col';
    const val=document.createElement('div');val.className='v';val.textContent=v>0?v:'';
    const b=document.createElement('div');b.className='b';b.style.height=Math.max(3,Math.round(v/max*100))+'%';
    const t=document.createElement('div');t.className='t';t.textContent=(i%2===0)?((30*(11-i))+'s'):'';
    col.appendChild(val);col.appendChild(b);col.appendChild(t);wrap.appendChild(col);
  });
}
function buildProviders(){
  const set={};models.forEach(m=>{set[prov(m)]=1;});
  const keys=Object.keys(set).sort();
  const p=$('f-provider');
  p.innerHTML='<option value="all">All providers</option>'+keys.map(k=>'<option value="'+k+'">'+PLABEL[k]+'</option>').join('');
}
function filtered(){
  let arr=models.slice();
  if(provider!=='all')arr=arr.filter(m=>prov(m)===provider);
  if(limit==='top10'){
    const ok=arr.filter(m=>results[m]&&results[m].ok).sort((a,b)=>results[a].ms-results[b].ms);
    const rest=arr.filter(m=>!(results[m]&&results[m].ok));
    arr=ok.concat(rest).slice(0,10);
  }
  return arr;
}
function renderAll(){
  const list=filtered();
  const gridFlow=view==='grid'||view==='flow';
  $('models').style.display=gridFlow?'grid':'none';
  $('models-list').style.display=(view==='list')?'block':'none';
  if(gridFlow)renderModels(list);
  if(view==='list')renderList(list);
  renderDetailPanel();
}
function renderModels(list){
  const wrap=$('models');wrap.innerHTML='';
  const isFlow=view==='flow';
  if(isFlow){
    const okN=list.filter(m=>results[m]&&results[m].ok).length;
    const sum=document.createElement('div');sum.className='flowstat';
    sum.innerHTML='<div class="flowsum"><b>'+okN+'</b> / '+list.length+' flowing \u2014 air mengalir = model jalan</div><button id="btn-flow-all">Test All</button>';
    wrap.appendChild(sum);
    const fa=$('btn-flow-all');
    if(fa)fa.onclick=async()=>{fa.disabled=true;try{await runAll(list);}finally{fa.disabled=false;}};
  }
  list.forEach(m=>{
    const rt=rtext(m);
    const c=document.createElement('div');c.className='mcard'+(selected===m?' sel':'');
    if(isFlow){
      const track=results[m]?(results[m].ok?' on':(results[m].fail?' fail':'')):'';
      c.innerHTML='<div class="row"><span class="micon gem">X</span><span class="mname">'+m+'</span><span class="mlevel badge gem">Gemini</span></div>'+
        '<div class="flow-track'+track+'"><div class="flow-inner"></div></div>'+
        '<div class="mres'+rt.cls+'">'+rt.txt+'</div>'+
        '<div style="display:flex;gap:8px"><button data-copy-model="'+m+'" class="ghost" style="flex:1;box-shadow:none;border:1px solid rgba(148,163,184,.3)">Copy</button><button data-model="'+m+'" style="flex:1">Test</button></div>';
    }else{
      c.innerHTML='<div class="row"><span class="micon '+prov(m)+'">'+PLABEL[prov(m)][0]+'</span><span class="mname">'+m+'</span><span class="mlevel badge '+prov(m)+'">'+PLABEL[prov(m)]+'</span></div>'+
        '<div class="bar'+(results[m]?(results[m].ok?' ok':' fail'):'')+'"><i style="width:'+(results[m]?'100%':'0')+'"></i></div>'+
        '<div class="mres'+rt.cls+'">'+rt.txt+'</div>'+
        '<div style="display:flex;gap:8px"><button data-copy-model="'+m+'" class="ghost" style="flex:1;box-shadow:none;border:1px solid rgba(148,163,184,.3)">Copy</button><button data-model="'+m+'" style="flex:1">Test</button></div>';
    }
    c.onclick=(ev)=>{if(ev.target.closest('button'))return;select(m);};
    wrap.appendChild(c);
  });
}
function renderList(list){
  const wrap=$('models-list');
  wrap.innerHTML='<table class="ltable"><thead><tr><th>Model</th><th>Provider</th><th>Status</th><th style="text-align:right">Actions</th></tr></thead><tbody></tbody></table>';
  const tb=wrap.querySelector('tbody');
  list.forEach(m=>{
    const rt=rtext(m);
    const tr=document.createElement('tr');
    tr.innerHTML='<td><div class="lrow"><span class="micon '+prov(m)+'">'+PLABEL[prov(m)][0]+'</span><span class="lname">'+m+'</span></div></td>'+
      '<td><span class="badge '+prov(m)+'">'+PLABEL[prov(m)]+'</span></td>'+
      '<td class="lres'+rt.cls+'">'+rt.txt+'</td>'+
      '<td><div style="display:flex;gap:8px;justify-content:flex-end"><button data-copy-model="'+m+'" class="ghost" style="box-shadow:none;border:1px solid rgba(148,163,184,.3);padding:5px 12px">Copy</button><button data-model="'+m+'" style="padding:5px 12px">Test</button></div></td>';
    tr.onclick=(ev)=>{if(ev.target.closest('button'))return;select(m);};
    tb.appendChild(tr);
  });
}
function renderDetailPanel(){
  const panel=$('detail');
  if(!selected){panel.style.display='none';panel.innerHTML='';return;}
  const m=selected,rt=rtext(m);
  panel.style.display='block';
  panel.innerHTML='<div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap"><span class="micon '+prov(m)+'" style="width:40px;height:40px;font-size:16px">'+PLABEL[prov(m)][0]+'</span><div style="flex:1;min-width:200px"><div class="dname">'+m+'</div><div class="dsub">'+esc(modelInfo[m]||'No description')+'</div></div><span class="badge '+prov(m)+'" style="font-size:11px">'+PLABEL[prov(m)]+'</span></div>'+
    '<div class="dbar'+(results[m]?(results[m].ok?' ok':' fail'):'')+'"><i style="width:'+(results[m]?'100%':'0')+'"></i></div>'+
    '<div class="dmeta">'+
      '<div><div class="l">Status</div><div class="v" style="color:'+(results[m]?(results[m].ok?'var(--ok)':'var(--bad)'):'var(--text)')+'">'+(results[m]?(results[m].ok?'OK':'FAIL'):'not tested')+'</div></div>'+
      '<div><div class="l">Latency</div><div class="v">'+(results[m]?results[m].ms+'ms':'-')+'</div></div>'+
      '<div><div class="l">Reply</div><div class="v" style="font-weight:400;color:var(--muted)">'+(results[m]?esc(results[m].reply||''):'-')+'</div></div>'+
    '</div>'+
    '<div class="dactions"><button data-model="'+m+'">Test Model</button><button data-copy-model="'+m+'" class="ghost" style="box-shadow:none;border:1px solid rgba(148,163,184,.3)">Copy Name</button></div>';
}
function select(m){selected=m;renderAll();}
async function runAll(list){
  const q=[].concat(list);
  const workers=Math.max(1,Math.min(4,q.length));
  const w=async()=>{while(q.length){const m=q.shift();if(m)await testOne(m);}};
  await Promise.all(Array.from({length:workers},w));
}
async function testOne(m){
  try{
    const r=await fetch('/api/test',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({model:m})});
    const d=await r.json();
    results[m]={ok:d.ok,ms:d.ms,reply:d.reply,error:d.error||null};
  }catch(e){results[m]={ok:false,ms:-1,reply:null,error:String(e)};}
  renderAll();
}
function copy(txt,btn){
  try{navigator.clipboard.writeText(txt).then(()=>{btn.textContent='Copied!';setTimeout(()=>btn.textContent='Copy',1200);});}catch(e){}
}
async function loadKeys(){
  try{
    const r=await fetch('/api/keys');const d=await r.json();
    const box=$('key-list');box.innerHTML='';
    const ks=d.keys||[];
    if(!ks.length){box.innerHTML='<div class="empty">no keys \u2014 auth disabled</div>';return;}
    ks.forEach(k=>{
      const row=document.createElement('div');row.className='krow';row.style.padding='8px 0';
      row.style.borderBottom='1px solid '+getComputedStyle(document.body).getPropertyValue('--border');
      row.innerHTML='<span class="mono">'+esc(k)+'</span>'+
        '<button data-copy="'+esc(k)+'" class="ghost" style="box-shadow:none;border:1px solid rgba(148,163,184,.3)">Copy</button>'+
        '<button data-revoke="'+esc(k)+'" class="danger" style="box-shadow:none">Revoke</button>';
      box.appendChild(row);
    });
  }catch(e){}
}
async function genKey(){
  const btn=$('btn-key'),out=$('key-out');
  btn.disabled=true;out.className='mres';out.textContent='generating...';
  try{
    const r=await fetch('/api/keygen',{method:'POST'});const d=await r.json();
    if(d.ok){
      out.className='mres pass';out.textContent='New key: '+d.key;
      await loadKeys();
    }else{out.className='mres fail';out.textContent='FAIL \u2014 '+(d.error||'');}
  }catch(e){out.className='mres fail';out.textContent='FAIL \u2014 '+e;}
  btn.disabled=false;
}
async function revokeKey(k){
  const out=$('key-out');
  if(!confirm('Revoke key '+k+'? Clients using it will stop working.'))return;
  out.className='mres';out.textContent='revoking...';
  try{
    const r=await fetch('/api/keyrevoke',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:k})});
    const d=await r.json();
    if(d.ok){out.className='mres pass';out.textContent='Revoked '+k;}
    else{out.className='mres fail';out.textContent='FAIL \u2014 '+(d.error||'');}
    await loadKeys();
  }catch(e){out.className='mres fail';out.textContent='FAIL \u2014 '+e;}
}
function renderSide(d){
  const box=$('side-logins');box.innerHTML='';
  const st=d.login_state||{};
  PROVIDERS.forEach(p=>{
    const logged=!!(d.logins&&d.logins[p]);
    const s=st[p];
    let dot='out',label='Login',dis=false,cancel=false;
    if(logged){dot='in';label='Connected';dis=true;}
    else if(s&&s.status==='running'){dot='run';label='Cancel';cancel=true;}
    else if(s&&s.status==='error'){dot='err';label='Retry';}
    const row=document.createElement('div');row.className='prov';
    row.innerHTML='<span class="pdot '+dot+'"></span><button data-login="'+p+'"'+(dis?' disabled':'')+' data-cancel="'+(cancel?'1':'')+'">'+pLabel(p)+' · '+label+'</button>';
    box.appendChild(row);
  });
}
async function login(provider){
  try{
    await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({provider})});
  }catch(e){}
  setTimeout(status,1200);
}
async function cancelLogin(provider){
  try{
    await fetch('/api/login/cancel',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({provider})});
  }catch(e){}
  setTimeout(status,800);
}
document.addEventListener('click',e=>{
  const b=e.target.closest('button[data-login]');
  if(b){
    if(b.dataset.cancel){cancelLogin(b.dataset.login);}
    else{b.disabled=true;b.textContent='Opening...';login(b.dataset.login);}
    return;
  }
  const t=e.target.closest('button[data-model]');
  const c=e.target.closest('button[data-copy-model]');
  const cb=e.target.closest('button[data-copy]');
  const rv=e.target.closest('button[data-revoke]');
  if(t){testOne(t.dataset.model);return;}
  if(c){copy(c.dataset.copyModel,c);return;}
  if(cb){copy(cb.dataset.copy,cb);return;}
  if(rv){revokeKey(rv.dataset.revoke);}
});
$('seg-view').addEventListener('click',e=>{
  const b=e.target.closest('button[data-view]');if(!b)return;
  view=b.dataset.view;
  document.querySelectorAll('#seg-view button').forEach(x=>x.classList.toggle('active',x===b));
  renderAll();
});
$('f-provider').addEventListener('change',e=>{provider=e.target.value;renderAll();});
$('f-limit').addEventListener('change',e=>{limit=e.target.value;renderAll();});
$('btn-all').addEventListener('click',async()=>{const btn=$('btn-all');btn.disabled=true;try{await runAll(filtered());}finally{btn.disabled=false;}});
$('btn-key').addEventListener('click',genKey);
status();loadKeys();setInterval(status,5000);
