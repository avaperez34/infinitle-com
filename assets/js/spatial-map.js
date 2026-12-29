(function () {
  'use strict';
  var root = document.getElementById('spatial-app');
  if (!root) return;
  var T = JSON.parse(document.getElementById('spatial-i18n').textContent);
  var lang = (document.documentElement.lang || 'en').split('-')[0];
  var prefix = lang === 'en' ? '' : '/' + lang;
  var colors = {schools:'#2563eb',developments:'#b45309',dining:'#dc2626',clinics:'#059669',freezones:'#7c3aed',boutiques:'#db2777'};
  var cats = Object.keys(colors);
  var $ = function (id) { return document.getElementById(id); };
  var canvas = $('sp-canvas'), ctx = canvas.getContext('2d');
  var data, view = 'downtown', mode = '3d', selected = null;
  var active = {}; cats.forEach(function (c) { active[c] = true; });
  var cam = {x:0,y:0,zoom:1,angle:0};
  var width = 800, height = 560, rendered = [], listLimit = 60, query = '';
  var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduced || (navigator.deviceMemory && navigator.deviceMemory <= 2) || !ctx) mode = '2d';

  function track(name, params) {
    try {
      if (localStorage.getItem('infinitle_notrack') === '1') return;
      params = Object.assign({language:lang,map_view:view},params || {});
      if (typeof window.InfinitleTrack === 'function') window.InfinitleTrack(name,params);
      else if (typeof window.gtag === 'function') window.gtag('event',name,params);
    } catch (e) {}
  }
  function fmt(s, vars) { return s.replace(/\{(\w+)\}/g,function (_,k) { return vars[k] !== undefined ? vars[k] : ''; }); }
  function el(tag, text, cls) {
    var e = document.createElement(tag);
    if (text !== undefined && text !== null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  }
  function link(text, href) {
    var a = el('a',text); a.href = href; return a;
  }
  function localized(url) {
    try {
      var u = new URL(url);
      if (lang !== 'en') u.pathname = '/' + lang + u.pathname;
      return u.href;
    } catch(e) { return url; }
  }
  function nameOf(p) { return lang === 'ar' && p.name_ar ? p.name_ar : p.name; }
  var byKey = {};
  function points() { return data.views[view].points.map(function (k) { return byKey[k]; }); }
  function visible() { return points().filter(function (p) { return active[p.category]; }); }

  var bounds = {
    downtown:{south:25.185,north:25.216,west:55.265,east:55.302},
    uae:{south:22.6,north:26.2,west:51.5,east:56.5}
  };
  function baseScale() {
    var b=bounds[view], cos=Math.cos((b.south+b.north)/2*Math.PI/180);
    return Math.min((width-50)/((b.east-b.west)*cos),(height-50)/(b.north-b.south));
  }
  function resetCamera() {
    var b=bounds[view];
    cam={x:(b.west+b.east)/2,y:(b.south+b.north)/2,zoom:1,angle:0};
  }
  function project(lon,lat,h) {
    var b=bounds[view], cos=Math.cos((b.south+b.north)/2*Math.PI/180);
    var s=baseScale()*cam.zoom;
    var x=(lon-cam.x)*cos*s, y=-(lat-cam.y)*s;
    var a=cam.angle, rx=x*Math.cos(a)-y*Math.sin(a), ry=x*Math.sin(a)+y*Math.cos(a);
    if(mode==='3d') {
      ry=ry*0.72;
      ry-=(h||0)/111320*s*0.65;
    }
    return [width/2+rx,height/2+ry];
  }
  function unprojectDelta(dx,dy) {
    var b=bounds[view], cos=Math.cos((b.south+b.north)/2*Math.PI/180);
    var s=baseScale()*cam.zoom;
    if(mode==='3d')dy/=0.72;
    var a=-cam.angle;
    var x=dx*Math.cos(a)-dy*Math.sin(a), y=dx*Math.sin(a)+dy*Math.cos(a);
    return [x/s/cos,-y/s];
  }
  function path(p,h) {
    ctx.beginPath();
    for(var i=0;i<p.length;i++){
      var q=project(p[i][0],p[i][1],h);
      if(i===0)ctx.moveTo(q[0],q[1]);else ctx.lineTo(q[0],q[1]);
    }
  }
  function draw() {
    if(!data || !ctx)return;
    var dpr=Math.min(window.devicePixelRatio||1,2);
    ctx.setTransform(dpr,0,0,dpr,0,0);
    ctx.fillStyle=view==='uae'?'#dce8ed':'#f3efe6';
    ctx.fillRect(0,0,width,height);
    var fs=data.base[view];
    if(view==='uae'){
      ctx.fillStyle='#f3efe6';ctx.fillRect(0,0,width,height);
    }
    fs.forEach(function(f){
      if(f.k==='park'||f.k==='water'){
        path(f.p);ctx.closePath();ctx.fillStyle=f.k==='water'?'#b9d9e5':'#d7e5c8';ctx.fill();
      }
    });
    fs.forEach(function(f){
      if(f.k==='road'||f.k==='boundary'){
        path(f.p);ctx.strokeStyle=f.k==='road'?'#ffffff':'#8a9ba3';
        ctx.lineWidth=f.k==='road'?Math.min(5,2+cam.zoom):1.2;ctx.stroke();
      }
    });
    var buildings=fs.filter(function(f){return f.k==='building';});
    if(mode==='3d'){
      buildings=buildings.map(function(f){return {f:f,y:project(f.p[0][0],f.p[0][1])[1]};})
        .sort(function(a,b){return a.y-b.y;}).map(function(o){return o.f;});
    }
    buildings.forEach(function(f){
      var p=f.p,h=mode==='3d'?(f.h||12):0;
      if(h){
        for(var i=0;i<p.length-1;i++){
          var a=project(p[i][0],p[i][1]),b=project(p[i+1][0],p[i+1][1]);
          var c=project(p[i+1][0],p[i+1][1],h),d=project(p[i][0],p[i][1],h);
          ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.lineTo(c[0],c[1]);ctx.lineTo(d[0],d[1]);ctx.closePath();
          ctx.fillStyle='#d5cbb9';ctx.fill();
        }
      }
      path(p,h);ctx.closePath();ctx.fillStyle=f.n?'#e8d7b5':'#e2dacb';ctx.fill();
      ctx.strokeStyle='#c9beaa';ctx.lineWidth=.6;ctx.stroke();
    });
    if(view==='downtown'){
      ctx.font='600 12px Inter, system-ui, sans-serif';ctx.textAlign='center';
      var occupied=[];
      var landmarks=['Burj Khalifa','The Dubai Mall','Dubai Opera','Souk Al Bahar'];
      landmarks.forEach(function(label){
        var f=buildings.find(function(x){return x.n && x.n.toLowerCase()===label.toLowerCase();});
        if(!f)return;
        var lon=f.p.reduce(function(n,p){return n+p[0];},0)/f.p.length;
        var lat=f.p.reduce(function(n,p){return n+p[1];},0)/f.p.length;
        var q=project(lon,lat,mode==='3d'?(f.h||12):0);
        var w=ctx.measureText(label).width+8;
        var x=Math.max(w/2+4,Math.min(width-w/2-4,q[0])),y=q[1]-12;
        if(occupied.some(function(o){return Math.abs(o.x-x)<(o.w+w)/2 && Math.abs(o.y-y)<20;}))return;
        occupied.push({x:x,y:y,w:w});
        ctx.lineWidth=3;ctx.strokeStyle='rgba(255,255,255,.9)';ctx.strokeText(label,x,y);
        ctx.fillStyle='#334155';ctx.fillText(label,x,y);
      });
    }
    rendered=[];
    var ps=visible().slice();
    if(selected)ps.sort(function(a,b){return (a===selected?1:0)-(b===selected?1:0);});
    ps.forEach(function(p){
      var q=project(p.lon,p.lat);
      var r=p===selected?11:(view==='uae'&&cam.zoom<2?4.5:8);
      ctx.beginPath();ctx.arc(q[0],q[1],r,0,Math.PI*2);
      ctx.fillStyle=colors[p.category];ctx.fill();ctx.lineWidth=p===selected?3:1.8;ctx.strokeStyle=p===selected?'#111827':'#fff';ctx.stroke();
      rendered.push({p:p,x:q[0],y:q[1],r:r});
    });
    if(view==='downtown'){
      ctx.font='600 12px Inter, system-ui, sans-serif';
      var a=project(cam.x,cam.y),b=project(cam.x,cam.y+.001);
      var dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy)||1;
      var nx=width-28,ny=30;
      ctx.beginPath();ctx.moveTo(nx-dx/len*10,ny-dy/len*10);ctx.lineTo(nx+dx/len*10,ny+dy/len*10);
      ctx.strokeStyle='#1f2937';ctx.lineWidth=2;ctx.stroke();
      ctx.fillStyle='#1f2937';ctx.textAlign='center';ctx.fillText(T.north,nx+dx/len*20,ny+dy/len*20+4);
    }
  }
  var frame=0;
  function schedule(){if(!frame)frame=requestAnimationFrame(function(){frame=0;draw();});}
  function resize(){
    var rect=canvas.getBoundingClientRect();
    width=Math.max(280,Math.round(rect.width));height=Math.max(320,Math.round(rect.height));
    var dpr=Math.min(window.devicePixelRatio||1,2);
    canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);
    schedule();
  }
  function animateTo(p){
    var start={x:cam.x,y:cam.y,zoom:cam.zoom};
    var end={x:p.lon,y:p.lat,zoom:Math.max(cam.zoom,view==='uae'?5:1.8)};
    if(reduced){Object.assign(cam,end);schedule();return;}
    var t0=performance.now();
    function step(t){
      var k=Math.min(1,(t-t0)/450),e=k*(2-k);
      cam.x=start.x+(end.x-start.x)*e;cam.y=start.y+(end.y-start.y)*e;cam.zoom=start.zoom+(end.zoom-start.zoom)*e;
      draw();if(k<1)requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }
  function select(p,move){
    selected=p;active[p.category]=true;
    var card=$('sp-card');card.replaceChildren();
    var badge=el('span',T.categories[p.category],'sp-badge');badge.style.backgroundColor=colors[p.category];
    card.appendChild(badge);
    card.appendChild(el('h2',nameOf(p)));
    if(p.address){var ad=el('p',p.address);ad.dir='auto';card.appendChild(ad);}
    if(p.rating){
      var rt=el('p',T.rating+': '+(T.ratings[p.rating]||p.rating)+(p.rating_authority?' · '+p.rating_authority:''));
      card.appendChild(rt);
    }
    var dl=el('dl');
    function row(k,v){
      dl.appendChild(el('dt',k));
      var dd=el('dd');if(typeof v==='string')dd.textContent=v;else dd.appendChild(v);dl.appendChild(dd);
    }
    var co=el('span',p.lat.toFixed(6)+', '+p.lon.toFixed(6),'');co.dir='ltr';
    row(T.coordinates,co);
    var src=link(p.method==='osm_object'?'OpenStreetMap '+p.osm_id:new URL(p.source_url).hostname,p.source_url);
    src.dir='ltr';src.target='_blank';src.rel='noopener noreferrer';
    src.addEventListener('click',function(){track('spatial_source_click',{source_site:p.site,category:p.category,entity_id:p.id});});
    row(T.source,src);
    row(T.method,T.methods[p.method]);
    row(T.checked,p.checked);
    card.appendChild(dl);
    if(p.url){
      var a=link(T.record+' — '+p.site,localized(p.url));a.className='sp-primary';
      a.addEventListener('click',function(){track('spatial_record_click',{source_site:p.site,category:p.category,entity_id:p.id});});
      card.appendChild(a);
    }
    if(view==='downtown'){
      var g=link(T.guide,localized('https://dubaimesh.com/neighborhood/downtown-dubai.html'));g.className='sp-secondary';card.appendChild(g);
    }
    var pl=link(T.plan,prefix+'/plan.html');pl.className='sp-secondary';
    pl.addEventListener('click',function(){track('spatial_plan_click',{source_site:p.site,category:p.category,entity_id:p.id});});
    card.appendChild(pl);
    track('spatial_pin_select',{source_site:p.site,category:p.category,entity_id:p.id});
    renderLayers();renderList();
    if(move)animateTo(p);else schedule();
  }
  function renderLayers(){
    var box=$('sp-layers');box.replaceChildren();
    var ps=points();
    cats.forEach(function(c){
      var n=ps.filter(function(p){return p.category===c;}).length;
      var lab=el('label','','sp-layer');
      var input=el('input');input.type='checkbox';input.checked=active[c];input.value=c;
      input.addEventListener('change',function(){
        active[c]=input.checked;listLimit=60;
        track('spatial_layer_toggle',{category:c,enabled:input.checked?'yes':'no'});
        renderList();schedule();
      });
      var dot=el('span','','sp-dot');dot.style.backgroundColor=colors[c];
      lab.appendChild(input);lab.appendChild(dot);lab.appendChild(el('span',T.categories[c]+' ('+n+')'));
      box.appendChild(lab);
    });
  }
  function normalize(s){return String(s||'').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f\u064b-\u065f]/g,'');}
  function matching(){
    var q=normalize(query).trim();
    return visible().filter(function(p){
      if(!q)return true;
      var hay=normalize([p.name,p.name_ar,p.address,p.site,T.categories[p.category],T.english[p.category]].join(' '));
      return q.split(/\s+/).every(function(w){return hay.indexOf(w)>=0;});
    });
  }
  function renderList(){
    var ul=$('sp-list');ul.replaceChildren();
    var ps=matching();
    $('sp-count').textContent=fmt(T.results,{n:ps.length});
    ps.slice(0,listLimit).forEach(function(p){
      var li=el('li'),b=el('button',null,'sp-item');b.type='button';
      var dot=el('span','','sp-dot');dot.style.backgroundColor=colors[p.category];
      b.appendChild(dot);
      var tx=el('span',nameOf(p));tx.dir='auto';b.appendChild(tx);
      if(selected===p)b.setAttribute('aria-current','true');
      b.addEventListener('click',function(){select(p,true);});
      li.appendChild(b);ul.appendChild(li);
    });
    $('sp-more').hidden=ps.length<=listLimit;
  }
  function renderCoverage(){
    var v=data.views[view];
    var line=$('sp-coverage');line.replaceChildren();
    var a=link(fmt(T.coverage,{x:v.located,y:v.total,date:data.checked}),prefix+'/editorial-policy.html#location-method');
    line.appendChild(a);
    $('sp-excluded').textContent=fmt(T.excluded,{n:v.total-v.located});
    $('sp-scope').textContent=view==='downtown'?T.downtownScope:T.uaeScope;
    var tb=$('sp-table');tb.replaceChildren();
    v.coverage.forEach(function(c){
      var tr=el('tr');
      var td=el('td');td.appendChild(link(c.site,'https://'+c.site+'/'+(lang==='en'?'':lang+'/')));
      tr.appendChild(td);tr.appendChild(el('td',T.categories[c.category]));
      tr.appendChild(el('td',String(c.located)));tr.appendChild(el('td',String(c.total)));
      tr.appendChild(el('td',String(c.total-c.located)));tb.appendChild(tr);
    });
  }
  function setView(v,initial){
    view=v;selected=null;listLimit=60;query='';$('sp-search').value='';
    cats.forEach(function(c){active[c]=true;});
    if(view==='uae')mode='2d';
    $('sp-view').value=view;
    resetCamera();
    $('sp-card').replaceChildren(el('p',T.select));
    syncMode();renderCoverage();renderLayers();renderList();schedule();
    if(!initial)track('spatial_view_change',{});
  }
  function syncMode(){
    $('sp-mode').textContent=mode==='3d'?T.to2d:T.to3d;
    $('sp-mode').hidden=view==='uae';
    $('sp-left').hidden=mode!=='3d';$('sp-right').hidden=mode!=='3d';
  }
  function zoom(f){cam.zoom=Math.max(1,Math.min(16,cam.zoom*f));schedule();}
  $('sp-in').addEventListener('click',function(){zoom(1.4);});
  $('sp-out').addEventListener('click',function(){zoom(1/1.4);});
  $('sp-reset').addEventListener('click',function(){resetCamera();schedule();});
  $('sp-left').addEventListener('click',function(){cam.angle-=Math.PI/8;schedule();});
  $('sp-right').addEventListener('click',function(){cam.angle+=Math.PI/8;schedule();});
  $('sp-mode').addEventListener('click',function(){
    mode=mode==='3d'?'2d':'3d';if(mode==='2d')cam.angle=0;
    syncMode();schedule();track('spatial_mode_change',{mode:mode});
  });
  $('sp-view').addEventListener('change',function(){if(this.value.indexOf('wa-')===0)return;setView(this.value,false);});
  $('sp-more').addEventListener('click',function(){listLimit+=60;renderList();});
  $('sp-search').addEventListener('input',function(){query=this.value;listLimit=60;if(data)renderList();});
  $('sp-form').addEventListener('submit',function(e){
    e.preventDefault();if(!data)return;
    query=$('sp-search').value;
    var ps=matching();
    track('spatial_search',{results:ps.length});
    if(ps.length)select(ps[0],true);
  });

  var pointers=new Map(),drag=null,pinch=null;
  canvas.addEventListener('pointerdown',function(e){
    canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
    if(pointers.size===1)drag={x:e.clientX,y:e.clientY,lastX:e.clientX,lastY:e.clientY,moved:false};
    if(pointers.size===2){
      var a=Array.from(pointers.values());pinch=Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y);
      if(drag)drag.moved=true;
    }
  });
  canvas.addEventListener('pointermove',function(e){
    if(!pointers.has(e.pointerId))return;
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
    if(pointers.size===2){
      var a=Array.from(pointers.values()),d=Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y);
      if(pinch&&d)zoom(d/pinch);pinch=d;return;
    }
    if(!drag)return;
    if(Math.hypot(e.clientX-drag.x,e.clientY-drag.y)>5)drag.moved=true;
    if(drag.moved){
      var delta=unprojectDelta(e.clientX-drag.lastX,e.clientY-drag.lastY);
      cam.x-=delta[0];cam.y-=delta[1];schedule();
    }
    drag.lastX=e.clientX;drag.lastY=e.clientY;
  });
  function end(e){
    if(!pointers.has(e.pointerId))return;
    pointers.delete(e.pointerId);
    if(drag&&!drag.moved&&e.type==='pointerup'&&data){
      var rect=canvas.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;
      var best=null,bd=18;
      rendered.forEach(function(r){var d=Math.hypot(r.x-x,r.y-y);if(d<bd){bd=d;best=r.p;}});
      if(best)select(best,false);
    }
    if(pointers.size===0){drag=null;pinch=null;}
    else if(pointers.size===1){var p=Array.from(pointers.values())[0];drag={x:p.x,y:p.y,lastX:p.x,lastY:p.y,moved:true};}
  }
  canvas.addEventListener('pointerup',end);canvas.addEventListener('pointercancel',end);
  canvas.addEventListener('wheel',function(e){
    if(!e.ctrlKey&&!e.metaKey)return;
    e.preventDefault();zoom(e.deltaY<0?1.15:1/1.15);
  },{passive:false});
  canvas.addEventListener('keydown',function(e){
    var moves={ArrowLeft:[-40,0],ArrowRight:[40,0],ArrowUp:[0,-40],ArrowDown:[0,40]};
    if(moves[e.key]){var d=unprojectDelta(moves[e.key][0],moves[e.key][1]);cam.x+=d[0];cam.y+=d[1];}
    else if(e.key==='+'||e.key==='=')zoom(1.4);
    else if(e.key==='-')zoom(1/1.4);
    else return;
    e.preventDefault();schedule();
  });

  if(!ctx){canvas.hidden=true;}
  fetch('/assets/data/spatial.json?v=20261227-map1').then(function(r){
    if(!r.ok)throw new Error('Map data unavailable');return r.json();
  }).then(function(d){
    data=d;d.points.forEach(function(p){byKey[p.key]=p;});
    var params=new URLSearchParams(location.search);
    var initial=params.get('view')==='uae'?'uae':'downtown';if((params.get('view')||'').indexOf('wa-')===0){/* country view handled by selector script */}
    resize();setView(initial,true);
    var q=params.get('q');
    if(q){query=q;$('sp-search').value=q;renderList();}
    var key=params.get('entity');
    if(key&&byKey[key]){
      if(data.views[view].points.indexOf(key)<0)setView('uae',true);
      select(byKey[key],true);
    }
    track('spatial_map_view',{});
    root.setAttribute('data-ready','true');
  }).catch(function(){
    $('sp-card').replaceChildren(el('p',T.error));
  });
  window.addEventListener('resize',resize);
})();
