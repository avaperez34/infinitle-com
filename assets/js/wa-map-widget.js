(function(){var host=document.currentScript;var mount=document.getElementById('wa-neighbourhood-map');if(!mount)return;
mount.innerHTML='<section style="max-width:1100px;margin:24px auto;padding:20px;font-family:system-ui,sans-serif" translate="no"><h2>Neighbourhood map — 21 WestAsia countries</h2><p>252 verified neighbourhood pins (12 per country), OpenStreetMap registry coordinates, checked 2026-12-28. No guessed coordinates. <a href="https://infinitle.com/map.html">Full Infinitle map</a></p><label>Country <select id="wa-w-select" style="font-size:16px;max-width:100%"></select></label><div style="position:relative;margin-top:12px"><div id="wa-w-box" role="application" aria-label="Neighbourhood map" style="position:relative;height:380px;overflow:hidden;border-radius:16px;border:1px solid #d7e1ee;background:#e8eff8;touch-action:none"></div><button type="button" id="wa-w-zin" aria-label="Zoom in" style="position:absolute;right:10px;top:10px;width:38px;height:38px;border-radius:10px;border:1px solid #ccc;background:#fff;font-size:20px;cursor:pointer">+</button><button type="button" id="wa-w-zout" aria-label="Zoom out" style="position:absolute;right:10px;top:54px;width:38px;height:38px;border-radius:10px;border:1px solid #ccc;background:#fff;font-size:20px;cursor:pointer">-</button></div><p id="wa-w-info">Select a pin or a neighbourhood below.</p><div id="wa-w-list"></div><p id="wa-w-link"></p></section>';
var sel=mount.querySelector('#wa-w-select'),box=mount.querySelector('#wa-w-box'),list=mount.querySelector('#wa-w-list'),info=mount.querySelector('#wa-w-info'),link=mount.querySelector('#wa-w-link');
var data=null,pins=[],z=5,cx=0,cy=0;
function proj(lat,lon,zz){var s=256*Math.pow(2,zz);return[(lon+180)/360*s,(1-Math.log(Math.tan(lat*Math.PI/180)+1/Math.cos(lat*Math.PI/180))/Math.PI)/2*s]}
function fit(){if(!pins.length)return;var xs=pins.map(p=>proj(p.lat,p.lon,10)[0]),ys=pins.map(p=>proj(p.lat,p.lon,10)[1]),w=box.clientWidth||600,h=380;
z=Math.max(3,Math.min(13,Math.floor(10-Math.log2(Math.max((Math.max(...xs)-Math.min(...xs)||1)/(w-60),(Math.max(...ys)-Math.min(...ys)||1)/(h-60))))));
var la=pins.map(p=>p.lat),lo=pins.map(p=>p.lon),c=proj((Math.min(...la)+Math.max(...la))/2,(Math.min(...lo)+Math.max(...lo))/2,z);cx=c[0];cy=c[1];draw()}
function draw(){box.innerHTML='';var w=box.clientWidth||600,h=380,x0=cx-w/2,y0=cy-h/2;
for(var i=Math.floor(x0/256);i<Math.floor(x0/256)+w/256+1;i++)for(var j=Math.floor(y0/256);j<Math.floor(y0/256)+h/256+1;j++){if(j<0||j>=Math.pow(2,z))continue;var img=document.createElement('img');img.alt='';img.loading='lazy';img.src='https://tile.openstreetmap.org/'+z+'/'+(((i%Math.pow(2,z))+Math.pow(2,z))%Math.pow(2,z))+'/'+j+'.png';img.style.cssText='position:absolute;width:256px;height:256px;left:'+(i*256-x0)+'px;top:'+(j*256-y0)+'px';box.appendChild(img)}
pins.forEach(function(p,idx){var xy=proj(p.lat,p.lon,z),b=document.createElement('button');b.type='button';b.title=p.name;b.setAttribute('aria-label',p.name);b.textContent=idx+1;b.style.cssText='position:absolute;left:'+(xy[0]-x0-11)+'px;top:'+(xy[1]-y0-11)+'px;width:22px;height:22px;border-radius:50%;border:2px solid #fff;background:#1F4E8C;color:#fff;font-size:11px;cursor:pointer;padding:0';b.onclick=function(){show(p)};box.appendChild(b)});
var a=document.createElement('div');a.innerHTML='© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';a.style.cssText='position:absolute;right:4px;bottom:4px;background:rgba(255,255,255,.85);font-size:11px;padding:2px 6px';box.appendChild(a)}
function show(p){info.innerHTML='<b></b> · '+p.type+' · '+p.lat.toFixed(5)+', '+p.lon.toFixed(5)+' · <a href="'+p.url+'" rel="noopener">OpenStreetMap source</a> · checked 2026-12-28';info.querySelector('b').textContent=p.name;z=Math.max(z,11);var xy=proj(p.lat,p.lon,z);cx=xy[0];cy=xy[1];draw()}
function load(c){pins=data[c].pins;list.innerHTML='';info.textContent=data[c].name+': '+pins.length+' verified neighbourhood pins. Select a pin or a neighbourhood below.';
link.innerHTML='<a href="https://westasia.ai/'+c+'-neighbourhoods.html#map">'+data[c].name+' neighbourhood guide on westasia.ai</a> · <a href="https://infinitle.com/map.html?view=wa-'+c+'">Open in Infinitle map</a>';
pins.forEach(function(p,idx){var b=document.createElement('button');b.type='button';b.textContent=(idx+1)+'. '+p.name;b.style.cssText='margin:3px;padding:7px 10px;border:1px solid #1F4E8C;border-radius:999px;background:#E8EFF8;color:#1F4E8C;cursor:pointer';b.onclick=function(){show(p)};list.appendChild(b)});fit()}
fetch('https://infinitle.com/assets/data/westasia-pins.json').then(r=>r.json()).then(function(d){data=d;Object.keys(d).forEach(function(c){var o=document.createElement('option');o.value=c;o.textContent=d[c].name+' — '+d[c].pins.length+' neighbourhood pins';sel.appendChild(o)});sel.value='uae';load('uae')}).catch(function(){info.textContent='Map data could not be loaded. See https://infinitle.com/map.html'});
sel.addEventListener('change',function(){if(data)load(this.value)});
mount.querySelector('#wa-w-zin').onclick=function(){if(z<16){cx*=2;cy*=2;z++;draw()}};
mount.querySelector('#wa-w-zout').onclick=function(){if(z>3){cx/=2;cy/=2;z--;draw()}};
var drag=null;box.addEventListener('pointerdown',e=>{drag=[e.clientX,e.clientY,cx,cy]});box.addEventListener('pointermove',e=>{if(drag){cx=drag[2]-(e.clientX-drag[0]);cy=drag[3]-(e.clientY-drag[1]);draw()}});box.addEventListener('pointerup',()=>drag=null);
window.addEventListener('resize',function(){if(pins.length)draw()});
})();

/* Infinitle Jobs Ticker — top West Asia job offers, verified strong sources only.
   Data: https://infinitle.com/assets/jobs.json (dated, official apply links).
   Light: transform-only marquee, pause on hover/focus/touch, reduced-motion = static scroll. */
(function(){
  if(window.__INFINITLE_JOBS_TICKER__)return;window.__INFINITLE_JOBS_TICKER__=true;
  try{if(sessionStorage.getItem('inf-jobs-closed')==='1')return;}catch(e){}
  var lang=(document.documentElement.lang||'en').toLowerCase().split('-')[0];
  var L={en:{t:'Top jobs — West Asia',a:'Apply',c:'closes',v:'verified sources'},ar:{t:'أفضل الوظائف — غرب آسيا',a:'قدّم الآن',c:'يُغلق',v:'مصادر موثّقة'},fr:{t:'Top emplois — Asie de l’Ouest',a:'Postuler',c:'clôture',v:'sources vérifiées'},tr:{t:'Öne çıkan işler — Batı Asya',a:'Başvur',c:'son tarih',v:'doğrulanmış kaynaklar'},ckb:{t:'باشترین کارەکان — ڕۆژئاوای ئاسیا',a:'داواکاری',c:'داخستن',v:'سەرچاوەی پشتڕاستکراو'}}[lang]||null;
  if(!L)L={t:'Top jobs — West Asia',a:'Apply',c:'closes',v:'verified sources'};
  fetch('https://infinitle.com/assets/jobs.json?d='+new Date().toISOString().slice(0,10)).then(function(r){return r.json();}).then(function(d){
    if(!d||!d.jobs||!d.jobs.length)return;
    var today=new Date().toISOString().slice(0,10);
    var jobs=d.jobs.filter(function(j){return j.closes==='rolling'||j.closes>=today;});
    if(!jobs.length)return;
    var style=document.createElement('style');
    style.textContent='.inf-jobs{position:relative;z-index:60;background:#0b1f4b;color:#fff;font-family:system-ui,sans-serif;font-size:14px;line-height:1.35;border-bottom:2px solid #f97316}'
      +'.inf-jobs-in{display:flex;align-items:center;gap:10px;max-width:1200px;margin:0 auto;padding:7px 12px}'
      +'.inf-jobs-tag{flex:0 0 auto;font-weight:800;color:#fbbf24;white-space:nowrap}'
      +'.inf-jobs-view{flex:1 1 auto;overflow:hidden;mask-image:linear-gradient(90deg,transparent,#000 24px,#000 calc(100% - 24px),transparent)}'
      +'.inf-jobs-track{display:inline-flex;gap:34px;white-space:nowrap;will-change:transform;animation:inf-jobs-scroll 55s linear infinite;padding-inline-start:12px}'
      +'.inf-jobs:hover .inf-jobs-track,.inf-jobs:focus-within .inf-jobs-track,.inf-jobs.paused .inf-jobs-track{animation-play-state:paused}'
      +'@keyframes inf-jobs-scroll{from{transform:translateX(0)}to{transform:translateX(-50%)}}'
      +'[dir=rtl] .inf-jobs-track{animation-name:inf-jobs-scroll-rtl}'
      +'@keyframes inf-jobs-scroll-rtl{from{transform:translateX(0)}to{transform:translateX(50%)}}'
      +'.inf-jobs a{color:#fff;text-decoration:none}.inf-jobs a b{color:#7dd3fc}.inf-jobs a:hover{text-decoration:underline}'
      +'.inf-jobs .apply{color:#fbbf24;font-weight:700}'
      +'.inf-jobs-x{flex:0 0 auto;background:none;border:1px solid rgba(255,255,255,.4);color:#fff;border-radius:999px;width:30px;height:30px;cursor:pointer;font-size:15px}'
      +'@media(max-width:640px){.inf-jobs-tag{font-size:12px}.inf-jobs-meta{display:none}.inf-jobs-in{gap:7px;padding:6px 8px}}@media(prefers-reduced-motion:reduce){.inf-jobs-track{animation:none}.inf-jobs-view{overflow-x:auto}}';
    document.head.appendChild(style);
    function esc(s){return String(s||'').replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
    var items=jobs.map(function(j){
      var close=j.closes==='rolling'?'':(' · '+L.c+' '+esc(j.closes));
      return '<a href="'+esc(j.url)+'" target="_blank" rel="noopener"><b>'+esc(j.title)+'</b> — '+esc(j.org)+' · '+esc(j.city)+close+' · <span class="apply">'+L.a+' ↗</span></a>';
    }).join('');
    var bar=document.createElement('div');
    bar.className='inf-jobs';bar.setAttribute('role','region');bar.setAttribute('aria-label',L.t);
    bar.innerHTML='<div class="inf-jobs-in"><span class="inf-jobs-tag">💼 '+L.t+'</span>'
      +'<div class="inf-jobs-view"><div class="inf-jobs-track">'+items+items+'</div></div>'
      +'<span class="inf-jobs-meta" style="flex:0 0 auto;opacity:.75;font-size:12px">'+L.v+' · '+esc(d.checked_at)+'</span>'
      +'<button type="button" class="inf-jobs-x" aria-label="Close jobs">×</button></div>';
    document.body.insertBefore(bar,document.body.firstChild);
    bar.querySelector('.inf-jobs-x').addEventListener('click',function(){bar.remove();try{sessionStorage.setItem('inf-jobs-closed','1');}catch(e){}});
    bar.addEventListener('touchstart',function(){bar.classList.add('paused');},{passive:true});
  }).catch(function(){});
})();
