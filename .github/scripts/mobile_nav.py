"""Responsive navigation shared by the Infinitle network builds."""
import html, os, re
from pathlib import Path

L = {
 "en": {"open":"Open menu","close":"Close menu","nav":"Main navigation","languages":"Languages","map":"Neighbourhood map","cta":"Request a briefing"},
 "ar": {"open":"فتح القائمة","close":"إغلاق القائمة","nav":"التنقل الرئيسي","languages":"اللغات","map":"خريطة الأحياء","cta":"اطلب إحاطة"},
 "fr": {"open":"Ouvrir le menu","close":"Fermer le menu","nav":"Navigation principale","languages":"Langues","map":"Carte des quartiers","cta":"Demander un briefing"},
 "tr": {"open":"Menüyü aç","close":"Menüyü kapat","nav":"Ana gezinme","languages":"Diller","map":"Semt haritası","cta":"Bilgilendirme talep edin"},
 "ckb": {"open":"کردنەوەی لیست","close":"داخستنی لیست","nav":"گەڕانی سەرەکی","languages":"زمانەکان","map":"نەخشەی گەڕەکەکان","cta":"داوای زانیاریی تایبەت بکە"}
}
HUB = {
 "en":["Home","Plan my move","Indices","Compare","Coverage","Corrections"],
 "ar":["الرئيسية","خطّط لانتقالك","المؤشرات","المقارنة","خريطة التغطية","سجل التصحيحات"],
 "fr":["Accueil","Planifier mon installation","Indices","Comparer","Couverture","Corrections"],
 "tr":["Ana Sayfa","Taşınmamı planla","Endeksler","Karşılaştır","Kapsam","Düzeltmeler"],
 "ckb":["سەرەتا","پلانی گواستنەوەم","پێوەرەکان","بەراوردکردن","داپۆشین","ڕاستکردنەوەکان"]
}
E=lambda x:html.escape(str(x),quote=True)
A=re.compile(r'<a\b([^>]*)>(.*?)</a>',re.S|re.I)

def attr(attrs,name):
 m=re.search(r'(?:^|\s)'+name+r'\s*=\s*(["\'])(.*?)\1',attrs,re.S|re.I)
 return html.unescape(m.group(2)) if m else ''

CSS="""
.inf-mobile-toggle,.inf-mobile-panel{display:none}
@media(max-width:899.98px){
 header.inf-mobile-header{display:block!important;width:100%!important;max-width:100%!important;min-width:0!important;box-sizing:border-box!important;height:auto!important;min-height:0!important;padding:0!important;margin-inline:0!important;z-index:1000!important}
 header.inf-mobile-header>.inf-mobile-bar{display:flex!important;flex-wrap:wrap!important;align-items:center!important;justify-content:space-between!important;gap:0!important;width:100%!important;max-width:100%!important;min-width:0!important;height:auto!important;min-height:60px!important;margin:0!important;padding:8px 14px!important;box-sizing:border-box!important;overflow:visible!important}
 header.inf-mobile-header>.inf-mobile-bar>*:not(.brand):not(.inf-mobile-toggle):not(.inf-mobile-panel):not(.atlas-topnav):not(.inf-visible-bar){display:none!important}
 header.inf-mobile-header .brand{display:flex!important;align-items:center!important;flex:0 1 auto!important;min-width:0!important;max-width:calc(100% - 60px)!important;margin:0!important;order:0!important}
 header.inf-mobile-header .brand img{max-width:100%!important;max-height:40px!important;object-fit:contain!important;object-position:left center}
 html[dir=rtl] header.inf-mobile-header .brand img{object-position:right center}
 header.inf-mobile-header .brand picture{display:flex!important;flex:none}
 header.inf-mobile-header .brand-logo{width:auto!important;height:32px!important}
 header.inf-mobile-header .brand-name{font-size:clamp(14px,4.2vw,19px)!important;overflow-wrap:anywhere!important;white-space:normal!important}
 header.inf-mobile-header .inf-mobile-toggle{display:inline-flex!important;align-items:center!important;justify-content:center!important;flex:0 0 46px!important;width:46px!important;height:46px!important;min-width:46px!important;margin:0 0 0 auto!important;padding:0!important;border:1px solid rgba(127,127,127,.55)!important;border-radius:10px!important;background:transparent!important;color:inherit!important;cursor:pointer!important;box-shadow:none!important;order:1!important}
 html[dir=rtl] header.inf-mobile-header .inf-mobile-toggle{margin:0 auto 0 0!important}
 header.inf-mobile-header .inf-mobile-toggle:focus-visible{outline:3px solid #38bdf8!important;outline-offset:2px!important}
 .inf-mobile-toggle svg{display:block;width:24px;height:24px;pointer-events:none}
 header.inf-mobile-header .inf-mobile-panel{display:none!important;flex:0 0 100%!important;width:100%!important;max-width:100%!important;max-height:calc(100vh - 80px);max-height:calc(100dvh - 80px);overflow-x:hidden;overflow-y:auto;box-sizing:border-box!important;margin:8px 0 0!important;padding:10px 12px 14px!important;background:#0b1220!important;color:#f8fafc!important;border:1px solid #334155;border-radius:12px;order:2!important;text-align:start!important;box-shadow:0 12px 30px rgba(0,0,0,.25)}
 header.inf-mobile-header.inf-menu-open .inf-mobile-panel{display:block!important}
 header.inf-mobile-header .inf-mobile-panel a{box-sizing:border-box!important;color:#f8fafc!important;text-decoration:none!important;font-size:16px!important;line-height:1.4!important;white-space:normal!important;overflow-wrap:anywhere!important;margin:0!important}
 header.inf-mobile-header .inf-mobile-links{display:flex!important;flex-direction:column!important;gap:0!important;width:100%!important}
 header.inf-mobile-header .inf-mobile-links a{display:block!important;padding:9px 4px!important;border:0!important;border-bottom:1px solid #263244!important;border-radius:0!important;background:transparent!important}
 header.inf-mobile-header .inf-mobile-links a.inf-mobile-map{display:flex!important;align-items:center!important;gap:9px!important;color:#67e8f9!important;background:rgba(103,232,249,.10)!important;border:0!important;border-inline-start:3px solid #67e8f9!important;border-radius:8px!important;padding:9px 10px!important;margin:4px 0!important;font-weight:700!important}
 header.inf-mobile-header .inf-mobile-links a.inf-mobile-map:hover{background:rgba(103,232,249,.16)!important;color:#67e8f9!important}
 header.inf-mobile-header .inf-mobile-links a.inf-mobile-map:focus-visible{outline:3px solid #f8fafc!important;outline-offset:2px!important}
 header.inf-mobile-header .inf-mobile-map-icon{display:inline-block!important;width:18px!important;height:18px!important;flex:0 0 18px!important}
 header.inf-mobile-header .inf-mobile-lang-label{display:block;margin:14px 0 8px;color:#cbd5e1;font-size:13px;font-weight:600}
 header.inf-mobile-header .inf-mobile-langs{display:flex!important;flex-wrap:wrap!important;gap:8px!important;width:100%!important}
 header.inf-mobile-header .inf-mobile-langs a,header.inf-mobile-header .inf-mobile-langs span{display:inline-flex!important;align-items:center!important;justify-content:center!important;min-height:40px!important;padding:6px 10px!important;border:1px solid #475569!important;border-radius:8px!important;font-size:14px!important;color:#f8fafc!important;box-sizing:border-box!important}
 header.inf-mobile-header .inf-mobile-langs [aria-current]{background:#1e3a5f!important;border-color:#7dd3fc!important}
 header.inf-mobile-header .inf-mobile-panel a.inf-mobile-cta{display:block!important;margin-top:14px!important;padding:12px 14px!important;text-align:center!important;background:#67e8f9!important;color:#07111f!important;border:0!important;border-radius:10px!important;font-weight:700!important}
 img,svg,video,canvas{max-width:100%}
 .hero-copy,.hero-vis,.hero-grid{min-width:0;max-width:100%;box-sizing:border-box}
 .hero .cta-row{display:flex;flex-wrap:wrap;justify-content:center;max-width:100%;gap:10px}
 .hero .cta-row .btn{max-width:100%;box-sizing:border-box;white-space:normal;text-align:center}
}
@media(max-width:899.98px){
 .iaw-brand{max-width:100%;min-width:0;flex-shrink:1}
 .iaw-brand-text{min-width:0;max-width:100%}
 .iaw-brand-sub,.iaw-brand-name{white-space:normal;overflow-wrap:anywhere}
 .mea-hero{grid-template-columns:minmax(0,1fr)!important}
 .mea-hero>*{min-width:0;max-width:100%}
 .mea-hero form.search{box-sizing:border-box;width:100%;max-width:100%}
 .mea-hero form.search input{min-width:0}
 .mea-hero img{max-width:100%;height:auto}
}
@media(max-width:899.98px){
 .dir-grid{grid-template-columns:minmax(0,1fr)!important;max-width:100%!important}
 .dir-grid>*{min-width:0!important;max-width:100%!important;box-sizing:border-box!important}
 .dir-grid .filters,.toolbar{max-width:100%!important;min-width:0!important;box-sizing:border-box!important;flex-wrap:wrap!important}
 .dir-grid .filters>*,.toolbar>*{min-width:0!important;max-width:100%!important;box-sizing:border-box!important}
 .dir-grid select,.dir-grid input,.toolbar select,.toolbar input{max-width:100%!important;box-sizing:border-box!important}
 .results{grid-template-columns:minmax(0,1fr)!important}
 .p-tbl{display:block!important;width:100%!important;max-width:100%!important;overflow-x:auto!important;box-sizing:border-box!important;}
 .p-grid-3,.p-grid-2,.p-sec{min-width:0;max-width:100%;box-sizing:border-box}
}
@media(min-width:900px){
 header.inf-mobile-header .inf-mobile-toggle,header.inf-mobile-header .inf-mobile-panel{display:none!important}
}
/* Ghost black */header,.site-header,.inf-mobile-header,.inf-mobile-bar{background:#000!important;color:#fff!important;border-color:#2e2e2e!important}.inf-mobile-panel,.menu-panel{background:#0d0d0d!important;color:#f5f5f5!important;border-color:#3a3a3a!important}.inf-mobile-panel a,.inf-mobile-langs a{color:#f0f0f0!important;border-color:#2e2e2e!important}.inf-mobile-map,.inf-mobile-cta{background:#f5f5f5!important;color:#000!important}

"""

JS="""
(function(){
 function init(){
  document.querySelectorAll('header.inf-mobile-header').forEach(function(h){
   var b=h.querySelector('.inf-mobile-toggle'),p=h.querySelector('.inf-mobile-panel');
   if(!b||!p||b.dataset.bound)return;
   b.dataset.bound='1';
   var lines=b.querySelector('path');
   function set(open){
    h.classList.toggle('inf-menu-open',open);
    b.setAttribute('aria-expanded',open?'true':'false');
    b.setAttribute('aria-label',open?b.dataset.close:b.dataset.open);
    if(lines)lines.setAttribute('d',open?'M6 6l12 12M18 6L6 18':'M4 6h16M4 12h16M4 18h16');
   }
   b.addEventListener('click',function(){set(b.getAttribute('aria-expanded')!=='true');});
   p.addEventListener('click',function(e){if(e.target.closest('a'))set(false);});
   document.addEventListener('keydown',function(e){
    if(e.key==='Escape'&&b.getAttribute('aria-expanded')==='true'){set(false);b.focus();}
   });
   document.addEventListener('click',function(e){if(!h.contains(e.target))set(false);});
   var mq=window.matchMedia('(min-width:900px)');
   function changed(){if(mq.matches)set(false);}
   if(mq.addEventListener)mq.addEventListener('change',changed);
  });
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
"""

def transform(h,domain,lang,rel):
 if 'data-inf-mobile="1"' in h:
  # Refresh the shared mobile CSS on already-marked pages so CSS fixes
  # (e.g. header-bar exemptions) reach homepages/agents.html on deploy.
  return re.sub(r'(<style id="inf-mobile-nav-css"[^>]*>).*?(</style>)',
                lambda m:m.group(1)+CSS+m.group(2),h,count=1,flags=re.S)
 t=L[lang]
 prefix='' if lang=='en' else '/'+lang
 hm=re.search(r'<header\b[^>]*>.*?</header>',h,re.S|re.I)
 if hm:
  header=hm.group(0)
  inner=re.match(r'(<header\b[^>]*>)(\s*)(<div\b[^>]*>)',header,re.S|re.I)
  if not inner:raise SystemExit('BUILD CHECK FAILED: unexpected header in '+domain+'/'+rel)
  nav=re.search(r'<nav\b[^>]*class="nav"[^>]*>(.*?)</nav>',header,re.S|re.I)
  links=[]
  seen=set()
  def add(href,label,raw=False):
   if not href or href in seen:return
   seen.add(href)
   links.append('<a href="'+E(href)+'">'+(label if raw else E(label))+'</a>')
  map_hub=prefix+'/map.html'
  map_url=map_hub if domain=='infinitle.com' else 'https://infinitle.com'+map_hub
  if nav:
   for m in A.finditer(nav.group(1)):
    href=attr(m.group(1),'href')
    if 'map.html' in href:continue
    add(href,m.group(2),raw=True)
  if domain=='infinitle.com':
   existing=[html.unescape(re.search(r'href="([^"]*)"',x).group(1)) for x in links]
   for page,label in zip(['index.html','plan.html','indices.html','compare.html','coverage.html','corrections.html'],HUB[lang]):
    found=any(x.split('#')[0].split('?')[0].split('/')[-1]==page for x in existing)
    if page=='index.html':
     found=found or any(x in ('./','/',prefix+'/') for x in existing)
    if not found:add(prefix+'/'+('' if page=='index.html' else page),label)
  plan_labels=set(v[1] for v in HUB.values()) | {'Plan my move','Plan','Taşınmamı planla','خطّط لانتقالك'}
  position=min(1,len(links))
  for i,x in enumerate(links):
   m=A.search(x)
   href=attr(m.group(1),'href')
   label=html.unescape(re.sub('<[^>]+>','',m.group(2))).strip()
   target=href.split('#')[0].split('?')[0].split('/')[-1]
   if target=='plan.html' or label in plan_labels:
    position=i+1
    break
  pin='<svg class="inf-mobile-map-icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>'
  links.insert(position,'<a class="inf-mobile-map" href="'+E(map_url)+'">'+pin+'<span>'+E(t['map'])+'</span></a>')

  langs=[]
  lm=re.search(r'<(div|nav)\b[^>]*class="(?:lang-switch|langs)"[^>]*>(.*?)</\1>',header,re.S|re.I)
  if not lm:
   lm=re.search(r'<(div|nav)\b[^>]*class="(?:lang-switch|langs)"[^>]*>(.*?)</\1>',h,re.S|re.I)
  names={'en':'EN','ar':'عربي','fr':'FR','tr':'TR','ckb':'کوردی'}
  if lm:
   for m in A.finditer(lm.group(2)):
    code=attr(m.group(1),'hreflang') or attr(m.group(1),'lang')
    href=attr(m.group(1),'href')
    if not code:
     for lc,n in names.items():
      if n==html.unescape(re.sub('<[^>]+>','',m.group(2))).strip():code=lc
    langs.append('<a href="'+E(href)+'"'+(' hreflang="'+E(code)+'" lang="'+E(code)+'"' if code else '')+'>'+E(names.get(code,re.sub('<[^>]+>','',m.group(2))))+'</a>')
  # Rebuild in canonical order, including the current language.
  by={}
  for x in langs:
   m=re.search(r'hreflang="([^"]+)"',x)
   if m:by[m.group(1)]=x
  ordered=[]
  for lc in L:
   if lc==lang:ordered.append('<span lang="'+lc+'" aria-current="true">'+names[lc]+'</span>')
   elif lc in by:ordered.append(by[lc])
  if not ordered:ordered=langs

  cta=re.search(r'<a\b([^>]*class="hdr-cta"[^>]*)>',header,re.S)
  cta_href=attr(cta.group(1),'href') if cta else ''
  if not cta_href:
   cta_href=(prefix+'/briefing.html') if domain=='infinitle.com' else 'https://infinitle.com'+prefix+'/briefing.html'

  button=('<button type="button" class="inf-mobile-toggle" aria-expanded="false" aria-controls="inf-mobile-panel" aria-label="'+E(t['open'])+
          '" data-open="'+E(t['open'])+'" data-close="'+E(t['close'])+'" translate="no">'
          '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false"><path d="M4 6h16M4 12h16M4 18h16"/></svg></button>')
  panel=('<div class="inf-mobile-panel" id="inf-mobile-panel" translate="no"><nav class="inf-mobile-links" aria-label="'+E(t['nav'])+'">'+''.join(links)+
         '</nav><div class="inf-mobile-lang-label">'+E(t['languages'])+'</div><div class="inf-mobile-langs">'+''.join(ordered)+
         '</div><a class="inf-mobile-cta" href="'+E(cta_href)+'">'+E(t['cta'])+'</a></div>')
  end=header.rfind('</div>')
  if end<0:raise SystemExit('BUILD CHECK FAILED: header container missing in '+domain+'/'+rel)
  new=header[:end]+button+panel+header[end:]
  def addclass(tag,cls):
   return re.sub(r'class="([^"]*)"',lambda m:'class="'+m.group(1)+' '+cls+'"',tag,count=1)
  new=new.replace(inner.group(1),addclass(inner.group(1),'inf-mobile-header'),1)
  pos=new.index(inner.group(3))
  new=new[:pos]+addclass(inner.group(3),'inf-mobile-bar')+new[pos+len(inner.group(3)):]
  h=h[:hm.start()]+new+h[hm.end():]

 if domain=='infinitle.com' and rel=='index.html':
  def hero(m):
   block=m.group(0)
   if 'data-inf-hero-map' in block:return block
   link='<a class="btn btn-g" href="'+E(prefix+'/map.html')+'" data-inf-hero-map="1" translate="no">'+E(t['map'])+'</a>'
   return block[:-6]+link+'</div>'
  h,n=re.subn(r'<div class="cta-row">.*?</div>',hero,h,count=1,flags=re.S)
  if not n:raise SystemExit('BUILD CHECK FAILED: homepage hero buttons missing ('+lang+')')

 def version_link(m):
  tag=m.group(0)
  if not re.search(r'rel=["\']stylesheet["\']',tag,re.I):return tag
  def href(a):
   u=a.group(2)
   if 'fonts.googleapis.com' in u or 'fonts.gstatic.com' in u:return a.group(0)
   if u.startswith(('http://','https://')) and not u.startswith('https://infinitle.com/') and not u.startswith('https://'+domain+'/'):return a.group(0)
   if 'mobile=' in u:return a.group(0)
   u+=('&' if '?' in u else '?')+'mobile=20261227-2'
   return 'href='+a.group(1)+u+a.group(1)
  return re.sub(r'href=(["\'])(.*?)\1',href,tag,count=1,flags=re.I)
 h=re.sub(r'<link\b[^>]*>',version_link,h,flags=re.I)

 if hm or (domain=='infinitle.com' and rel=='index.html'):
  style='<style id="inf-mobile-nav-css" data-inf-mobile="1" data-version="20261227-mobile2">'+CSS+'</style>'
  h=h.replace('</head>',style+'</head>',1)
  if hm:
   script='<script id="inf-mobile-nav-js">'+JS+'</script>'
   idx=h.rfind('</body>')
   h=h[:idx]+script+h[idx:] if idx>=0 else h+script
 return h

def apply_mobile_nav(root,domain):
 root=Path(root)
 for base,dirs,files in os.walk(root):
  dirs[:]=[d for d in dirs if d not in ('.git','.github','notrack','node_modules','assets','ghost')]
  for f in files:
   if not f.endswith('.html') or f.startswith('google'):continue
   p=Path(base)/f
   rel=p.relative_to(root).as_posix()
   lang='en'
   if rel.split('/')[0] in ('ar','fr','tr','ckb'):
    lang,rel=rel.split('/',1)
   h=p.read_text(encoding='utf-8')
   n=transform(h,domain,lang,rel)
   if n!=h:p.write_text(n,encoding='utf-8')
