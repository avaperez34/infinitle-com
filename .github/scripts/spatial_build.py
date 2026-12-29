"""Build the multilingual spatial map, policy section and navigation links."""
import html, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANGS = ("en", "ar", "fr", "tr", "ckb")
E = lambda s: html.escape(str(s), quote=True)

CSS = """
#spatial-app{padding:24px 0 40px}
#spatial-app [hidden]{display:none!important}
.sp-bar{display:flex;flex-wrap:wrap;gap:12px;align-items:end;justify-content:space-between;margin-bottom:14px}
.sp-bar label{display:block;font-weight:600;font-size:14px;margin-bottom:4px}
#spatial-app input[type=search]{font:inherit;padding:9px 11px;border:1px solid #cbd5e1;border-radius:8px;background:#fff;color:#111827;max-width:100%}/* Infinitle selector colours — purple/orange infinity logo on navy text */
select{appearance:none!important;-webkit-appearance:none!important;background-color:#fff!important;background-image:linear-gradient(90deg,rgba(124,58,237,.12),rgba(249,115,22,.12)),url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='9' viewBox='0 0 14 9'%3E%3Cpath d='M1 1l6 6 6-6' fill='none' stroke='%237c3aed' stroke-width='2.5' stroke-linecap='round'/%3E%3C/svg%3E")!important;background-repeat:no-repeat!important;background-position:right 12px center!important;background-size:100% 100%,14px 9px!important;border:2px solid #7c3aed!important;border-radius:12px!important;color:#0b1f4b!important;font-weight:600!important;min-height:48px;padding:10px 38px 10px 14px!important;box-shadow:inset 0 -3px 0 #f97316!important;cursor:pointer}
select:focus{outline:3px solid rgba(249,115,22,.5)!important;outline-offset:1px;border-color:#f97316!important}
select option{color:#0b1f4b;background:#fff;font-weight:500}
[dir="rtl"] select{background-position:left 12px center!important;padding:10px 14px 10px 38px!important}
#spatial-app button{font:inherit;cursor:pointer}
.sp-form{display:flex;gap:6px;flex-wrap:wrap}
.sp-btn,#sp-card .sp-primary{display:inline-block;border:1px solid #cbd5e1;background:#fff;color:#111827;border-radius:8px;padding:8px 12px;text-decoration:none;font-size:14px}
.sp-layers{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 14px;padding:0;border:0}
.sp-layers legend{font-weight:600;margin-bottom:6px}
.sp-layer{display:inline-flex;align-items:center;gap:6px;border:1px solid #e2e8f0;border-radius:999px;padding:6px 10px;font-size:14px;background:#fff;cursor:pointer}
.sp-dot{display:inline-block;width:10px;height:10px;border-radius:50%;flex:none}
.sp-grid{display:grid;grid-template-columns:minmax(0,2fr) minmax(260px,1fr);gap:16px;align-items:start}
.sp-mapwrap{border:1px solid #cbd5e1;border-radius:12px;overflow:hidden;background:#fff}
#sp-canvas{display:block;width:100%;height:580px;touch-action:none;direction:ltr}
.sp-controls{display:flex;flex-wrap:wrap;gap:6px;padding:8px}
.sp-attr{font-size:12px;color:#475569;padding:0 10px 8px;margin:0}
#sp-card,.sp-listbox{border:1px solid #e2e8f0;border-radius:12px;padding:16px;background:#fff;color:#111827}
#sp-card h2{font-size:21px;margin:10px 0;line-height:1.3}
#sp-card dl{display:grid;grid-template-columns:1fr;gap:2px;font-size:14px}
#sp-card dt{font-weight:600;margin-top:8px;color:#475569}
#sp-card dd{margin:0;overflow-wrap:anywhere}
#sp-card .sp-primary{background:#0f6e8c;border-color:#0f6e8c;color:#fff;margin:8px 0}
#sp-card .sp-secondary{display:block;margin-top:10px;font-size:14px}
.sp-badge{display:inline-block;color:#fff;border-radius:999px;padding:3px 10px;font-size:12px;font-weight:600}
.sp-coverage{font-size:16px;font-weight:600;margin:0 0 6px}
.sp-small{font-size:13px;color:#475569;margin:4px 0 12px}
.sp-listbox{margin-top:16px}
#sp-list{list-style:none;padding:0;margin:0 0 10px;display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:6px}
.sp-item{width:100%;display:flex;align-items:center;gap:8px;text-align:start;background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:9px;color:#111827}
.sp-item[aria-current=true]{border-color:#0f6e8c;background:#ecf7fa}
@media(max-width:760px){.sp-grid{grid-template-columns:1fr}#sp-canvas{height:420px}.sp-bar>*{width:100%}.sp-form input{flex:1;min-width:0}}
"""


def wa_section():
    data=json.loads((HERE/"westasia-pins.json").read_text(encoding="utf-8"))
    blocks=""
    for c,v in data.items():
        extra="UAE also has the detailed 544-pin verified entity view (All verified locations in the UAE above)." if c=="uae" else 'See full guide: <a href="https://westasia.ai/'+c+'-neighbourhoods.html#map">'+E(v["name"])+' on westasia.ai</a>.'
        blocks+=('<div class="wa-country" data-c="'+c+'" hidden>'
        '<section class="p-sec"><div class="wa-map"><h3>'+E(v["name"])+' neighbourhood map</h3>'
        '<p>'+str(len(v["pins"]))+' verified neighbourhood pins in '+E(v["name"])+'. Coordinates from the OpenStreetMap registry object for each named place, checked 2026-12-28. No guessed coordinates. '+extra+'</p>'
        '<div style="position:relative"><div class="wa-map-box" role="application" aria-label="'+E(v["name"])+' neighbourhood map" style="position:relative;height:380px;overflow:hidden;border-radius:16px;border:1px solid #d7e1ee;background:#e8eff8;touch-action:none"></div>'
        '<button type="button" class="wa-zin" aria-label="Zoom in" style="position:absolute;right:10px;top:10px;width:38px;height:38px;border-radius:10px;border:1px solid #ccc;background:#fff;font-size:20px;cursor:pointer">+</button>'
        '<button type="button" class="wa-zout" aria-label="Zoom out" style="position:absolute;right:10px;top:54px;width:38px;height:38px;border-radius:10px;border:1px solid #ccc;background:#fff;font-size:20px;cursor:pointer">-</button></div>'
        '<p class="wa-map-info">Select a pin or a neighbourhood below.</p><div class="wa-map-list"></div>'
        '<script type="application/json">'+json.dumps(v["pins"],ensure_ascii=False).replace("<",chr(92)+"u003c")+'</script>'
        '</div></section></div>')
    return ('<section class="p-sec" id="westasia-map" translate="no" hidden><h2>Neighbourhood maps - all 21 WestAsia countries</h2>'
      '<p>252 verified neighbourhood pins across 21 countries (12 per country), coordinates from OpenStreetMap registry objects, checked 2026-12-28. No guessed coordinates. Choose a country in the Area selector above.</p>'
      +blocks+'</section>'
      '<script src="/assets/js/wa-map.js" defer></script>'
      "<script>(function(){var sel=document.getElementById('sp-view'),sec=document.getElementById('westasia-map');function apply(){var v=sel.value,wa=v.indexOf('wa-')===0;sec.hidden=!wa;document.querySelectorAll('.wa-country').forEach(function(b){b.hidden=!(wa&&b.dataset.c===v.slice(3))});['sp-layers'].forEach(function(id){var e=document.getElementById(id);if(e&&e.closest('fieldset'))e.closest('fieldset').hidden=wa});document.querySelectorAll('.sp-grid,.sp-listbox,#sp-form').forEach(function(e){e.hidden=wa});var cov=document.getElementById('sp-coverage'),sc=document.getElementById('sp-scope');if(wa){var name=sel.options[sel.selectedIndex].textContent;cov.textContent=name+' — verified neighbourhood pins';sc.textContent='Neighbourhood pins only for this country (12 verified). Detailed entity layers are available in the UAE views.'}if(wa)window.dispatchEvent(new Event('resize'))}sel.addEventListener('change',apply);var q=new URLSearchParams(location.search).get('view');if(q&&sel.querySelector('option[value=\"'+q+'\"]')){sel.value=q}apply()})();</script>")
def wa_options():
    data=json.loads((HERE/"westasia-pins.json").read_text(encoding="utf-8"))
    return "".join('<option value="wa-'+c+'">'+E(v["name"])+" — "+str(len(v["pins"]))+' neighbourhood pins</option>' for c,v in data.items())

def build_page(root, lang, T, data):
    base = root if lang == "en" else root / lang
    template = (base / "corrections.html").read_text(encoding="utf-8")
    prefix = "" if lang == "en" else "/" + lang
    url = "https://infinitle.com" + prefix + "/map.html"
    head = template[:template.index("</head>")]
    head = re.sub(r"<title>.*?</title>", "<title>" + E(T["title"]) + "</title>", head, flags=re.S)
    head = re.sub(r'<meta\b[^>]*(?:name|property)=["\'](?:description|og:[^"\']+|twitter:[^"\']+)["\'][^>]*>', "", head, flags=re.I)
    head = re.sub(r'<link\b[^>]*rel=["\'](?:canonical|alternate)["\'][^>]*>', "", head, flags=re.I)
    head = re.sub(r'<script\b[^>]*application/ld\+json[^>]*>.*?</script>', "", head, flags=re.S | re.I)
    head += '<meta name="description" content="' + E(T["lead"]) + '">\n'
    head += '<link rel="canonical" href="' + url + '">\n'
    for lc in LANGS:
        alt = "https://infinitle.com/" + ("" if lc == "en" else lc + "/") + "map.html"
        head += '<link rel="alternate" hreflang="' + lc + '" href="' + alt + '">\n'
    head += '<link rel="alternate" hreflang="x-default" href="https://infinitle.com/map.html">\n'
    v = data["views"]["downtown"]
    ld = {"@context":"https://schema.org","@type":"Dataset","name":T["h1"],"description":T["lead"],
          "url":url,"inLanguage":lang,"license":data["license"],
          "dateModified":data["checked"],"isBasedOn":"https://www.openstreetmap.org/copyright",
          "distribution":{"@type":"DataDownload","encodingFormat":"application/json",
                          "contentUrl":"https://infinitle.com/assets/data/spatial.json"},
          "creator":{"@type":"Organization","name":"Infinitle","url":"https://infinitle.com/"}}
    head += '<script type="application/ld+json">' + json.dumps(ld,ensure_ascii=False).replace("<","\\u003c") + "</script>\n"
    head += "<style>" + CSS + "</style>\n</head>"
    hm = re.search(r"<header\b.*?</header>",template,re.S)
    header = hm.group(0) if hm else ""
    header = header.replace(' class="active"', ' class=""')
    header = re.sub(r'(<div class="lang-switch".*?</div>)',lambda m:m.group(1).replace("corrections.html","map.html"),header,flags=re.S)
    fm = re.search(r"<footer\b.*?</footer>",template,re.S)
    footer = fm.group(0) if fm else ""
    cov = T["coverage"].format(x=v["located"],y=v["total"],date=data["checked"])
    langpath = prefix[1:] + "/" if prefix else ""
    rows = ""
    for c in v["coverage"]:
        rows += '<tr><td><a href="https://'+c["site"]+'/'+langpath+'">'+c["site"]+'</a></td><td>'+E(T["categories"][c["category"]])+'</td><td>'+str(c["located"])+'</td><td>'+str(c["total"])+'</td><td>'+str(c["total"]-c["located"])+'</td></tr>'
    js = dict(T)
    js["english"] = json.loads((HERE/"spatial-i18n.json").read_text(encoding="utf-8"))["en"]["categories"]
    direction = "rtl" if lang in ("ar","ckb") else "ltr"
    parts = [
      '<body>', header,
      '<section class="hero" translate="no"><div class="wrap"><h1>'+E(T['h1'])+'</h1><p class="lead">'+E(T['lead'])+'</p><span class="notice">'+E(T['notice'])+'</span></div></section>',
      '<main><div class="wrap" id="spatial-app" translate="no">',
      '<p class="sp-coverage" id="sp-coverage"><a href="'+prefix+'/editorial-policy.html#location-method">'+E(cov)+'</a></p>',
      '<p class="sp-small"><span id="sp-excluded">'+E(T['excluded'].format(n=v['total']-v['located']))+'</span> '+E(T['sourceNote'])+'</p>',
      '<div class="sp-bar"><div><label for="sp-view">'+E(T['view'])+'</label><select id="sp-view"><option value="downtown">'+E(T['downtown'])+'</option><option value="uae">'+E(T['uae'])+'</option>'+wa_options()+'</select></div>',
      '<div><form id="sp-form"><label for="sp-search">'+E(T['search'])+'</label><div class="sp-form"><input type="search" id="sp-search" placeholder="'+E(T['placeholder'])+'"><button class="sp-btn" type="submit">'+E(T['go'])+'</button></div></form></div></div>',
      '<p class="sp-small" id="sp-scope">'+E(T['downtownScope'])+'</p>',
      '<fieldset class="sp-layers"><legend>'+E(T['layers'])+'</legend><div id="sp-layers" style="display:contents"></div></fieldset>',
      '<div class="sp-grid"><div class="sp-mapwrap"><canvas id="sp-canvas" tabindex="0" role="img" aria-label="'+E(T['maplabel'])+'"></canvas><div class="sp-controls">'
    ]
    for ident,key in [('in','zin'),('out','zout'),('reset','reset'),('left','left'),('right','right'),('mode','to2d')]:
        parts.append('<button type="button" class="sp-btn" id="sp-'+ident+'">'+E(T[key])+'</button>')
    parts += [
      '</div><p class="sp-attr">'+E(T['attribution'])+': © <a href="https://www.openstreetmap.org/copyright" dir="ltr">OpenStreetMap contributors</a></p></div>',
      '<aside id="sp-card" aria-live="polite"><p>'+E(T['select'])+'</p></aside></div>',
      '<section class="sp-listbox"><h2>'+E(T['list'])+'</h2><p id="sp-count" class="sp-small" aria-live="polite"></p><ul id="sp-list"></ul><button type="button" class="sp-btn" id="sp-more" hidden>'+E(T['more'])+'</button></section>',
      '<section class="p-sec">',
      '<p class="sp-small">'+E(T['license'])+' <a href="'+data['license']+'">CC BY-NC 4.0</a>. '+E(T['osm'])+' <a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a>.</p>',
      '<p><a href="'+prefix+'/plan.html">'+E(T['plan'])+'</a> · <a href="https://dubaimesh.com/'+langpath+'neighborhood/downtown-dubai.html">'+E(T['guide'])+'</a></p></section>',
      wa_section(),'</div></main>',footer,
      '<script type="application/json" id="spatial-i18n">'+json.dumps(js,ensure_ascii=False).replace('<',chr(92)+'u003c')+'</script>',
      '<script src="/assets/js/infinitle-events.js?v=20261227-mk1" defer></script>',
      '<script src="/assets/js/spatial-map.js?v=20261227-map1" defer></script>',
      '</body></html>'
    ]
    return '<!DOCTYPE html>\n<html lang="'+lang+'" dir="'+direction+'">\n'+head[head.index('<head>'):]+'\n'+'\n'.join(parts)

def apply_spatial(root):
    root = Path(root)
    translations = json.loads((HERE/"spatial-i18n.json").read_text(encoding="utf-8"))
    data = json.loads((root/"assets/data/spatial.json").read_text(encoding="utf-8"))
    for lang in LANGS:
        T = translations[lang]
        base = root if lang == "en" else root/lang
        prefix = "" if lang == "en" else "/"+lang
        (base/"map.html").write_text(build_page(root,lang,T,data),encoding="utf-8")
        policy = base/"editorial-policy.html"
        h = policy.read_text(encoding="utf-8")
        h = re.sub(r'<section\b[^>]*id="location-method".*?</section>',"",h,flags=re.S)
        section = ('<section class="p-sec" id="location-method" translate="no"><h2>'+E(T["methodTitle"])+
                   '</h2><p>'+E(T["methodText"])+'</p><p><a href="'+prefix+'/map.html">'+E(T["nav"])+
                   '</a></p></section>')
        if "</div>\n</div></main>" in h:
            h=h.replace("</div>\n</div></main>",section+"\n</div>\n</div></main>",1)
        else:
            h=h.replace("</main>",section+"</main>",1)
        policy.write_text(h,encoding="utf-8")
        for p in sorted(base.glob("*.html")):
            if p.name.startswith("google") or p.name=="404.html":continue
            h=p.read_text(encoding="utf-8")
            original=h
            href=prefix+"/map.html"
            nm=re.search(r'<nav\b[^>]*class="nav"[^>]*>.*?</nav>',h,re.S)
            if nm and "data-spatial-nav" not in nm.group(0):
                nav=nm.group(0)
                cls="active" if p.name=="map.html" else ""
                nav=nav[:-6]+'<a href="'+href+'" class="'+cls+'" data-spatial-nav="1" translate="no">'+E(T["nav"])+'</a></nav>'
                h=h[:nm.start()]+nav+h[nm.end():]
            fm=re.search(r"<footer\b.*?</footer>",h,re.S)
            if fm and "data-spatial-footer" not in fm.group(0):
                foot=fm.group(0)
                a='<a href="'+href+'" data-spatial-footer="1" translate="no">'+E(T["nav"])+'</a>'
                if '<nav class="inf-footer-links"' in foot:
                    foot=re.sub(r'(<nav class="inf-footer-links"[^>]*>)',lambda m:m.group(1)+a,foot,count=1)
                else:
                    foot=foot.replace("</footer>",'<p style="padding:0 20px 12px">'+a+'</p></footer>',1)
                h=h[:fm.start()]+foot+h[fm.end():]
            if h!=original:p.write_text(h,encoding="utf-8")
