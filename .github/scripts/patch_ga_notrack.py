#!/usr/bin/env python3
"""Upgrade GA4 snippets and write the private /notrack/ opt-out page.

Idempotent. Run from a built site root (GitHub Pages deploy does this
just before uploading). On the box, prefer seo.install_gtag / install_notrack;
this file is the self-contained copy used in .github/scripts/.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# Hub, then the eight network sites, then standalone PolyBeing.com.
CHAIN: list[tuple[str, str, str]] = [
    ("infinitle", "infinitle.com", "G-VZ3S67BTJV"),
    ("internationalschools", "internationalschools.ae", "G-4JY6XX2X5X"),
    ("gulfproperty", "gulfproperty.ae", "G-CV13WDLZB5"),
    ("finedining", "finedining.ae", "G-KKJ8621GNM"),
    ("uaefz", "uaefz.ae", "G-ESH6M9D043"),
    ("antiaging", "antiaging.ae", "G-RN12Q4JJ12"),
    ("surgeons", "surgeons.ae", "G-9YZKR4X1VP"),
    ("oldmoney", "oldmoney.ae", "G-QF619SSSG2"),
    ("elites", "elites.ae", "G-P8CGZLLN0H"),
    ("polybeing", "polybeing.com", "G-0CMFBC0167"),
]
HOST_TO_SITE = {host: (sid, mid) for sid, host, mid in CHAIN}
GA_TO_HOST = {mid: host for _, host, mid in CHAIN}
DONE_URL = "https://infinitle.com/notrack/?done=1"

_GTAG_BLOCK_RE = re.compile(
    r"<!--\s*Google tag \(gtag\.js\)\s*-->\s*"
    r"(?:<script\b[^>]*src=[^>]*gtag/js[^>]*>\s*</script>\s*)?"
    r"<script\b[^>]*>[\s\S]*?</script>\s*",
    re.I,
)


def gtag_snippet(measurement_id: str) -> str:
    mid = (
        measurement_id.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
    return (
        "<!-- Google tag (gtag.js) -->\n"
        "<script>\n"
        "(function(){\n"
        f"  var mid = '{mid}';\n"
        "  var k = 'infinitle_notrack';\n"
        "  try {\n"
        "    var q = new URLSearchParams(location.search).get('notrack');\n"
        "    if (q === '1') localStorage.setItem(k, '1');\n"
        "    if (q === '0') localStorage.removeItem(k);\n"
        "    if (localStorage.getItem(k) === '1') {\n"
        "      window['ga-disable-' + mid] = true;\n"
        "      return;\n"
        "    }\n"
        "  } catch (e) {}\n"
        "  var s = document.createElement('script');\n"
        "  s.async = true;\n"
        "  s.src = 'https://www.googletagmanager.com/gtag/js?id=' + mid;\n"
        "  document.head.appendChild(s);\n"
        "  window.dataLayer = window.dataLayer || [];\n"
        "  function gtag(){dataLayer.push(arguments);}\n"
        "  window.gtag = gtag;\n"
        "  gtag('js', new Date());\n"
        "  gtag('config', mid);\n"
        "})();\n"
        "</script>\n"
    )


def has_notrack_gtag(html: str, mid: str | None = None) -> bool:
    if "infinitle_notrack" not in html or "ga-disable-" not in html:
        return False
    if mid and mid not in html:
        return False
    return True


def inject_gtag(html: str, mid: str) -> str:
    if not mid or not html:
        return html
    if has_notrack_gtag(html, mid):
        return html
    snippet = gtag_snippet(mid)
    if _GTAG_BLOCK_RE.search(html):
        return _GTAG_BLOCK_RE.sub(snippet, html, count=1)
    new, n = re.subn(r"(<head\b[^>]*>)", r"\1\n" + snippet, html, count=1, flags=re.I)
    if n:
        return new
    if re.search(r"</head>", html, re.I):
        return re.sub(r"</head>", snippet + "</head>", html, count=1, flags=re.I)
    return html


def is_notrack_page(path: Path, root: Path) -> bool:
    try:
        parts = path.resolve().relative_to(root.resolve()).parts
    except ValueError:
        parts = path.parts
    # Ghost messaging app: no analytics/tracking injection, ever (privacy).
    return "notrack" in parts or (bool(parts) and parts[0] == "ghost")


def install_gtag(root: Path, mid: str) -> int:
    changed = 0
    for page in sorted(root.rglob("*.html")):
        if is_notrack_page(page, root):
            continue
        orig = page.read_text(encoding="utf-8")
        new = inject_gtag(orig, mid)
        if new != orig:
            page.write_text(new, encoding="utf-8")
            changed += 1
    return changed


def next_and_done(host: str) -> tuple[str | None, str, int]:
    hosts = [h for _, h, _ in CHAIN]
    n = len(hosts)
    if host not in hosts:
        return "https://internationalschools.ae/notrack/", DONE_URL, n
    i = hosts.index(host)
    if i < n - 1:
        return f"https://{hosts[i + 1]}/notrack/", DONE_URL, n
    return None, DONE_URL, n


def notrack_page_html(host: str, mid: str) -> str:
    host = host.strip().lower().removeprefix("www.")
    nxt, done, n = next_and_done(host)
    next_js = "null" if not nxt else "'" + nxt.replace("'", "\\'") + "'"
    done_js = "'" + done.replace("'", "\\'") + "'"
    host_js = "'" + host.replace("'", "\\'") + "'"
    mid_js = "'" + mid.replace("'", "\\'") + "'"
    is_hub = "true" if host == "infinitle.com" else "false"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Analytics preference — Infinitle</title>
<style>
  :root {{ color-scheme: dark; }}
  body {{
    margin: 0;
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    background: #050914;
    color: #E8EEFC;
  }}
  main {{ max-width: 36rem; padding: 2rem; line-height: 1.55; }}
  h1 {{ font-size: 1.35rem; font-weight: 600; margin: 0 0 0.8rem; letter-spacing: -0.02em; }}
  p {{ margin: 0 0 1rem; color: #9AA8C7; }}
  a {{ color: #38E1FF; }}
  .pending {{ opacity: .8; }}
</style>
<script>
(function(){{
  var FLAG = 'infinitle_notrack';
  var HOST = {host_js};
  var MID = {mid_js};
  var NEXT = {next_js};
  var DONE = {done_js};
  var isHub = {is_hub};
  var params;
  try {{ params = new URLSearchParams(location.search); }}
  catch (e) {{ params = {{ get: function(){{ return null; }} }}; }}
  var off = params.get('notrack') === '0';
  try {{
    if (off) localStorage.removeItem(FLAG);
    else localStorage.setItem(FLAG, '1');
    if (!off && MID) window['ga-disable-' + MID] = true;
  }} catch (e) {{}}
  var host = (location.hostname || '').replace(/^www\\./, '');
  if (host && location.hostname !== host) {{
    location.replace('https://' + host + '/notrack/' + location.search);
    return;
  }}
  if (isHub && params.get('done') === '1') {{
    document.documentElement.setAttribute('data-done', off ? 'off' : 'on');
    return;
  }}
  var dest;
  if (NEXT) dest = NEXT + (off ? '?notrack=0' : '?notrack=1');
  else dest = DONE + (off ? '&notrack=0' : '');
  location.replace(dest);
}})();
</script>
</head>
<body>
<main>
  <p class="pending" id="pending">Saving this device’s analytics preference…</p>
  <div id="done" hidden>
    <h1 id="done-title"></h1>
    <p id="done-body"></p>
    <p id="done-link"></p>
  </div>
</main>
<script>
(function(){{
  var state = document.documentElement.getAttribute('data-done');
  if (!state) return;
  var n = {n};
  document.getElementById('pending').hidden = true;
  document.getElementById('done').hidden = false;
  if (state === 'off') {{
    document.getElementById('done-title').textContent = 'Analytics is on again for this device';
    document.getElementById('done-body').textContent = 'Google Analytics will be collected as usual when you visit Infinitle sites from this browser.';
    document.getElementById('done-link').innerHTML = '<a href="/notrack/">Exclude this device again</a>';
  }} else {{
    document.getElementById('done-title').textContent = 'This device is now excluded from Infinitle analytics on all ' + n + ' sites';
    document.getElementById('done-body').textContent = 'Your visits from this browser will not be sent to Google Analytics on Infinitle sites. This preference is stored on this device only.';
    document.getElementById('done-link').innerHTML = '<a href="/notrack/?notrack=0">Undo and include this device again</a>';
  }}
}})();
</script>
</body>
</html>
"""


def ensure_notrack_robots(text: str) -> str:
    if re.search(r"(?im)^Disallow:\s*/notrack/?", text):
        return text
    if re.search(r"(?im)^Allow:\s*/\s*$", text):
        return re.sub(r"(?im)^Allow:\s*/\s*$", "Allow: /\nDisallow: /notrack/", text, count=1)
    if re.search(r"(?im)^User-agent:\s*\*\s*$", text):
        return re.sub(
            r"(?im)^User-agent:\s*\*\s*$",
            "User-agent: *\nDisallow: /notrack/",
            text,
            count=1,
        )
    prefix = "User-agent: *\nAllow: /\nDisallow: /notrack/\n\n"
    return prefix + text.lstrip()


def detect_host(root: Path) -> tuple[str, str, str]:
    """Return (site_id, host, measurement_id) from CNAME or an existing gtag ID."""
    cname = root / "CNAME"
    if cname.exists():
        host = cname.read_text(encoding="utf-8").strip().splitlines()[0].strip()
        host = host.lower().removeprefix("www.")
        if host in HOST_TO_SITE:
            sid, mid = HOST_TO_SITE[host]
            return sid, host, mid
    # Fall back to a measurement ID already present in HTML.
    for page in sorted(root.rglob("*.html")):
        txt = page.read_text(encoding="utf-8", errors="ignore")
        for mid, host in GA_TO_HOST.items():
            if mid in txt:
                sid, _ = HOST_TO_SITE[host]
                return sid, host, mid
    raise SystemExit(f"could not detect Infinitle host in {root}")


def install_notrack(root: Path, host: str, mid: str) -> Path:
    dest = root / "notrack" / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(notrack_page_html(host, mid), encoding="utf-8")
    robots = root / "robots.txt"
    if robots.exists():
        orig = robots.read_text(encoding="utf-8")
        new = ensure_notrack_robots(orig)
        if new != orig:
            robots.write_text(new, encoding="utf-8")
    else:
        robots.write_text(
            f"User-agent: *\nAllow: /\nDisallow: /notrack/\n\nSitemap: https://{host}/sitemap.xml\n",
            encoding="utf-8",
        )
    return dest



INF_STATS_DIV = '<div class="f-stats" data-inf-stats="1" hidden></div>\n'
INF_STATS_JS = r"""<script>
(function(){
  if(window.__infStatsBound)return;window.__infStatsBound=true;
  var els=document.querySelectorAll('[data-inf-stats]');
  if(!els.length||!window.fetch)return;
  var d=new Date().toISOString().slice(0,10);
  var lang=(document.documentElement.lang||'en').toLowerCase().split('-')[0];
  var M={
    en:['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],
    ar:['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'],
    fr:['janv.','févr.','mars','avr.','mai','juin','juil.','août','sept.','oct.','nov.','déc.'],
    tr:['Oca','Şub','Mar','Nis','May','Haz','Tem','Ağu','Eyl','Eki','Kas','Ara'],
    ckb:['کانوونی دووەم','شوبات','ئازار','نیسان','ئایار','حوزەیران','تەممووز','ئاب','ئەیلوول','تشرینی یەکەم','تشرینی دووەم','کانوونی یەکەم']
  };
  function fmtNum(n,l){
    var loc=(l==='fr')?'fr-FR':(l==='tr')?'tr-TR':'en-US';
    try{return new Intl.NumberFormat(loc).format(n);}catch(e){return String(n).replace(/\B(?=(\d{3})+(?!\d))/g,',');}
  }
  function fmtDate(iso,l){
    var p=(iso||'').split('-');
    if(p.length!==3)return iso||'';
    var y=p[0],m=parseInt(p[1],10)-1,day=parseInt(p[2],10);
    var ms=M[l]||M.en;
    if(m<0||m>11||isNaN(day))return iso;
    return day+' '+ms[m]+' '+y;
  }
  function buildText(pv,vs,upd,l,through){
    var p=fmtNum(pv,l),v=fmtNum(vs,l),dt=fmtDate(upd,l),th=(through&&through!==upd)?' · '+({ar:'البيانات حتى ',fr:"données jusqu'au ",tr:'veri bitişi ',ckb:'داتا تا '}[l]||'data through ')+fmtDate(through,l):'';
    if(l==='ar')return 'شبكة Infinitle · <strong>'+p+'</strong> مشاهدة صفحة · <strong>'+v+'</strong> زيارة · تحديث '+dt+th;
    if(l==='fr')return 'Réseau Infinitle · <strong>'+p+'</strong> pages vues · <strong>'+v+'</strong> visites · mis à jour le '+dt+th;
    if(l==='tr')return 'Infinitle ağı · <strong>'+p+'</strong> sayfa görüntüleme · <strong>'+v+'</strong> ziyaret · güncelleme '+dt+th;
    if(l==='ckb')return 'تۆڕی Infinitle · <strong>'+p+'</strong> بینینی پەڕە · <strong>'+v+'</strong> سەردان · نوێکراوە '+dt+th;
    return 'Infinitle network · <strong>'+p+'</strong> page views · <strong>'+v+'</strong> visits · updated '+dt+th;
  }
  fetch('https://infinitle.com/assets/network-stats.json?d='+encodeURIComponent(d))
    .then(function(r){if(!r.ok)throw 0;return r.json();})
    .then(function(data){
      if(!data||!data.total||typeof data.total.pageviews!=='number'||typeof data.total.visits!=='number')return;
      var h='<span class="f-stats-dot" aria-hidden="true"></span><span>'+buildText(data.total.pageviews,data.total.visits,data.updated,lang,data.data_through)+'</span>';
      var rtl=(lang==='ar'||lang==='ckb');
      els.forEach(function(el){
        el.setAttribute('dir',rtl?'rtl':'ltr');
        el.innerHTML=h;
        el.hidden=false;
      });
    })
    .catch(function(){});
})();
</script>
"""


def install_network_counter(root: Path) -> int:
    """Inject the localized Infinitle network traffic counter into footer HTML pages."""
    updated = 0
    for path in sorted(root.rglob("*.html")):
        rel = path.relative_to(root).parts
        if any(part.startswith(".") for part in rel):
            continue
        if "notrack" in rel:
            continue
        src = path.read_text(encoding="utf-8", errors="replace")
        new_src = src
        if 'data-inf-stats="1"' not in new_src and '<div class="fbar">' in new_src:
            new_src = new_src.replace('<div class="fbar">', INF_STATS_DIV + '<div class="fbar">', 1)
        if "__infStatsBound" not in new_src and "</body>" in new_src:
            new_src = new_src.replace("</body>", INF_STATS_JS + "</body>", 1)
        if new_src != src:
            path.write_text(new_src, encoding="utf-8")
            updated += 1
    return updated



def install_founder_footer(root: Path) -> int:
    """Inject compact Founder & Team card into footer on pages without #founder."""
    updated = 0
    for path in sorted(root.rglob("*.html")):
        rel = path.relative_to(root).parts
        if any(part.startswith(".") for part in rel) or "notrack" in rel:
            continue
        src = path.read_text(encoding="utf-8", errors="replace")
        if 'id="founder"' in src or 'class="f-founder"' in src:
            continue
        if '<div class="f-stats"' not in src and '<div class="fbar">' not in src:
            continue
        ar = ("ar" in rel) or ('lang="ar"' in src[:400])
        if ar:
            block = (
                '<div class="f-founder" dir="rtl">'
                '<picture><source type="image/webp" srcset="https://infinitle.com/assets/team/charles-damien-320.webp 320w, https://infinitle.com/assets/team/charles-damien-640.webp 640w" sizes="64px">'
                '<img src="https://infinitle.com/assets/team/charles-damien-320.jpg" alt="Charles Damien — الرئيس التنفيذي والمؤسس، Infinitle" width="64" height="64" loading="lazy" decoding="async"></picture>'
                '<div class="f-founder-body"><strong>Charles Damien</strong> · <span class="f-fr-role">الرئيس التنفيذي والمؤسس · Infinitle</span><br>'
                'رائد أعمال متسلسل · خلفية في الفلسفة والمالية · 48 عاماً.'
                '<span class="f-fr-team">الفريق: سيتم الإعلان عنه بعد جولة التمويل التمهيدي (Pre-seed).</span></div></div>\n'
            )
        else:
            block = (
                '<div class="f-founder" dir="ltr">'
                '<picture><source type="image/webp" srcset="https://infinitle.com/assets/team/charles-damien-320.webp 320w, https://infinitle.com/assets/team/charles-damien-640.webp 640w" sizes="64px">'
                '<img src="https://infinitle.com/assets/team/charles-damien-320.jpg" alt="Charles Damien — CEO &amp; Founder, Infinitle" width="64" height="64" loading="lazy" decoding="async"></picture>'
                '<div class="f-founder-body"><strong>Charles Damien</strong> · <span class="f-fr-role">CEO &amp; Founder · Infinitle</span><br>'
                'Serial entrepreneur · Philosophy &amp; finance background · 48 years old.'
                '<span class="f-fr-team">Team: to be announced after the pre-seed round.</span></div></div>\n'
            )
        anchor = '<div class="f-stats"' if '<div class="f-stats"' in src else '<div class="fbar">'
        new_src = src.replace(anchor, block + anchor, 1)
        if new_src != src:
            path.write_text(new_src, encoding="utf-8")
            updated += 1
    return updated


def patch_site(root: Path) -> dict:
    sid, host, mid = detect_host(root)
    n_html = install_gtag(root, mid)
    install_notrack(root, host, mid)
    install_network_counter(root)
    install_founder_footer(root)
    return {"site_id": sid, "host": host, "measurement_id": mid, "html_updated": n_html}


def insert_pages_yml_step(yml: str) -> str:
    """Insert the patch step into a GitHub Pages workflow, idempotently."""
    marker = "Device-level GA opt-out"
    if marker in yml:
        return yml
    step = (
        "      - name: Device-level GA opt-out (gtag + /notrack/)\n"
        "        run: python3 .github/scripts/patch_ga_notrack.py\n"
    )
    needle = "      - name: Remove non-site files\n"
    if needle not in yml:
        raise ValueError("pages.yml is missing the 'Remove non-site files' step")
    return yml.replace(needle, step + needle, 1)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    root = Path(args[0] if args else ".")
    info = patch_site(root)
    print(
        f"patched {info['host']} ({info['measurement_id']}): "
        f"updated {info['html_updated']} HTML pages, wrote notrack/index.html"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
