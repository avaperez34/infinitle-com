
(function(){document.querySelectorAll('.wa-map').forEach(function(root){
var pins=JSON.parse(root.querySelector('script[type="application/json"]').textContent);
var box=root.querySelector('.wa-map-box'),list=root.querySelector('.wa-map-list'),info=root.querySelector('.wa-map-info');
var z=5,cx=0,cy=0;
function proj(lat,lon,zz){var s=256*Math.pow(2,zz),x=(lon+180)/360*s,y=(1-Math.log(Math.tan(lat*Math.PI/180)+1/Math.cos(lat*Math.PI/180))/Math.PI)/2*s;return[x,y]}
function fit(){var xs=pins.map(p=>proj(p.lat,p.lon,10)[0]),ys=pins.map(p=>proj(p.lat,p.lon,10)[1]);
var w=box.clientWidth||600,h=380,spanx=Math.max(...xs)-Math.min(...xs)||1,spany=Math.max(...ys)-Math.min(...ys)||1;
z=Math.max(3,Math.min(13,Math.floor(10-Math.log2(Math.max(spanx/(w-60),spany/(h-60))))));
var c=proj((Math.min(...pins.map(p=>p.lat))+Math.max(...pins.map(p=>p.lat)))/2,(Math.min(...pins.map(p=>p.lon))+Math.max(...pins.map(p=>p.lon)))/2,z);cx=c[0];cy=c[1];draw()}
function draw(){box.innerHTML='';var w=box.clientWidth||600,h=380;
var x0=cx-w/2,y0=cy-h/2,tx=Math.floor(x0/256),ty=Math.floor(y0/256);
for(var i=tx;i<tx+w/256+1;i++)for(var j=ty;j<ty+h/256+1;j++){if(j<0||j>=Math.pow(2,z))continue;var img=document.createElement('img');img.alt='';img.loading='lazy';
img.src='https://tile.openstreetmap.org/'+z+'/'+((i%Math.pow(2,z))+Math.pow(2,z))%Math.pow(2,z)+'/'+j+'.png';
img.style.cssText='position:absolute;width:256px;height:256px;left:'+(i*256-x0)+'px;top:'+(j*256-y0)+'px';box.appendChild(img)}
pins.forEach(function(p,idx){var xy=proj(p.lat,p.lon,z),b=document.createElement('button');b.type='button';b.title=p.name;b.setAttribute('aria-label',p.name);
b.style.cssText='position:absolute;left:'+(xy[0]-x0-11)+'px;top:'+(xy[1]-y0-11)+'px;width:22px;height:22px;border-radius:50%;border:2px solid #fff;background:#1F4E8C;color:#fff;font-size:11px;cursor:pointer;padding:0;box-shadow:0 1px 4px rgba(0,0,0,.4)';
b.textContent=idx+1;b.onclick=function(){show(p)};box.appendChild(b)});
var a=document.createElement('div');a.innerHTML='© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
a.style.cssText='position:absolute;right:4px;bottom:4px;background:rgba(255,255,255,.85);font-size:11px;padding:2px 6px';box.appendChild(a)}
function show(p){info.innerHTML='<b></b> · '+p.type+' · '+p.lat.toFixed(5)+', '+p.lon.toFixed(5)+' · <a href="'+p.url+'" rel="noopener">OpenStreetMap source</a> · checked 2026-12-28';
info.querySelector('b').textContent=p.name;var xy=proj(p.lat,p.lon,Math.max(z,11));z=Math.max(z,11);cx=xy[0];cy=xy[1];draw()}
pins.forEach(function(p,idx){var b=document.createElement('button');b.type='button';b.textContent=(idx+1)+'. '+p.name;
b.style.cssText='margin:3px;padding:7px 10px;border:1px solid #1F4E8C;border-radius:999px;background:#E8EFF8;color:#1F4E8C;cursor:pointer';
b.onclick=function(){show(p);box.scrollIntoView({behavior:'smooth',block:'center'})};list.appendChild(b)});
root.querySelector('.wa-zin').onclick=function(){if(z<16){cx*=2;cy*=2;z++;draw()}};
root.querySelector('.wa-zout').onclick=function(){if(z>3){cx/=2;cy/=2;z--;draw()}};
var drag=null;box.addEventListener('pointerdown',e=>{drag=[e.clientX,e.clientY,cx,cy]});box.addEventListener('pointermove',e=>{if(drag){cx=drag[2]-(e.clientX-drag[0]);cy=drag[3]-(e.clientY-drag[1]);draw()}});
box.addEventListener('pointerup',()=>drag=null);if(box.clientWidth)fit();window.addEventListener('resize',function(){if(box.clientWidth&&!cx)fit();else if(box.clientWidth)draw()});
})})();
