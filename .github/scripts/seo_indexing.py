"""Final indexing and internal-link cleanup for Infinitle network builds."""
import html
import os
import posixpath
import re
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, urljoin, unquote, parse_qsl

LANGS = ("ar", "fr", "tr", "ckb")
LEGACY = {
    "antiaging.ae": "clinic",
    "surgeons.ae": "facility",
    "finedining.ae": "venue",
    "gulfproperty.ae": "project",
    "internationalschools.ae": "school",
    "uaefz.ae": "zone",
}
MEA_SLUGS = {
    "ai-ecosystem": "sovereign-ai",
    "anti-aging-clinics": "aesthetics-anti-aging",
    "city-neighborhoods": "cities-neighbourhoods",
    "old-money-style": "old-money-heritage",
    "surgeons-healthcare": "surgeons-hospitals",
}
TEXT = {
    "en": ("Browse the directory", "This address is no longer used for individual profiles. Open the directory on {d} to find a profile.", "Page not found", "The page you were looking for isn't here.", "Go to {d}"),
    "ar": ("تصفح الدليل", "لم يعد هذا العنوان مستخدماً لعرض الملفات الفردية. افتح الدليل على {d} للعثور على الملف المطلوب.", "الصفحة غير موجودة", "الصفحة التي تبحث عنها غير موجودة.", "الانتقال إلى {d}"),
    "fr": ("Parcourir l’annuaire", "Cette adresse n’affiche plus de profil individuel. Ouvrez l’annuaire de {d} pour trouver un profil.", "Page introuvable", "La page que vous recherchez n’existe pas.", "Aller sur {d}"),
    "tr": ("Dizine göz atın", "Bu adres artık tek tek profilleri göstermiyor. Bir profil bulmak için {d} dizinini açın.", "Sayfa bulunamadı", "Aradığınız sayfa burada değil.", "{d} sitesine git"),
    "ckb": ("گەڕان لە پێڕستەکە", "ئەم ناونیشانە چیتر پرۆفایلی تاکەکەسی پیشان نادات. پێڕستی {d} بکەرەوە بۆ دۆزینەوەی پرۆفایل.", "پەڕەکە نەدۆزرایەوە", "ئەو پەڕەیەی بەدوایدا دەگەڕێیت لێرە نییە.", "بڕۆ بۆ {d}"),
}

PROTECTED = re.compile(r"(<script\b[^>]*>.*?</script\s*>|<style\b[^>]*>.*?</style\s*>|<!--.*?-->)", re.I | re.S)
ANCHOR = re.compile(r"<a\b[^>]*>", re.I)
LINK = re.compile(r"<link\b[^>]*>", re.I)
META = re.compile(r"<meta\b[^>]*>", re.I)


def attr(tag, name):
    m = re.search(r"""(?<![\w:-])""" + re.escape(name) + r"""\s*=\s*(?:"([^"]*)"|'([^']*)')""", tag, re.I)
    if not m:
        return None
    return html.unescape(m.group(1) if m.group(1) is not None else m.group(2))


def set_attr(tag, name, value):
    pat = re.compile(r"""((?<![\w:-])""" + re.escape(name) + r"""\s*=\s*)(?:"[^"]*"|'[^']*')""", re.I)
    return pat.sub(lambda m: m.group(1) + '"' + html.escape(value, quote=True) + '"', tag, count=1)


def split_lang(rel):
    for lc in LANGS:
        if rel.startswith(lc + "/"):
            return lc, rel[len(lc) + 1:]
    return "en", rel


def clean_path(path):
    if path == "/index.html":
        return "/"
    if path.endswith("/index.html"):
        return path[:-10]
    return path


def page_url(domain, rel):
    return f"https://{domain}" + clean_path("/" + rel)


def apply_seo_indexing(root, domain=None):
    root = Path(root)
    if domain is None:
        domain = (root / "CNAME").read_text(encoding="utf-8").strip()

    pages = {}
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", ".github", "node_modules", "notrack")]
        for f in files:
            if not f.endswith(".html"):
                continue
            if f.startswith("google") and len(f) < 35:
                continue
            p = Path(base) / f
            pages[p.relative_to(root).as_posix()] = p.read_text(encoding="utf-8")

    def exists(path):
        path = unquote(path)
        if path.endswith("/"):
            path += "index.html"
        rel = path.lstrip("/")
        return rel in pages or (root / rel).is_file()

    def file_for(path):
        path = unquote(path)
        if path.endswith("/"):
            path += "index.html"
        return path.lstrip("/")

    kind = LEGACY.get(domain)
    legacy = set()
    if kind:
        for lc in ("en",) + LANGS:
            pre = "" if lc == "en" else lc + "/"
            for sub in (kind + ".html", kind + "/index.html"):
                if pre + sub in pages:
                    legacy.add(pre + sub)

    # Create a custom 404 page where the site has none.
    if "404.html" not in pages:
        t = TEXT["en"]
        pages["404.html"] = (
            '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{t[2]} | {domain}</title>"
            '<meta name="robots" content="noindex,follow">'
            '<link rel="icon" type="image/png" sizes="512x512" href="/assets/img/ghost-logo-512.png"><link rel="icon" href="/favicon.svg" type="image/svg+xml">'
            "<style>body{margin:0;background:#fff;color:#172033;font-family:system-ui,sans-serif}"
            "main{max-width:720px;margin:80px auto;padding:32px 20px}"
            "section{border:1px solid #e2e8f0;border-top:4px solid #1F4E8C;padding:32px}"
            "a{color:#1F4E8C}</style></head><body><main><section>"
            f"<p>{domain}</p><h1>{t[2]}</h1><p>{t[3]}</p>"
            f'<p><a href="/">{t[4].format(d=domain)}</a></p>'
            "</section></main></body></html>\n"
        )

    excluded = set(legacy)
    for rel, h in pages.items():
        if posixpath.basename(rel) == "404.html":
            excluded.add(rel)
        head = h.split("</head>", 1)[0]
        for m in META.findall(head):
            if (attr(m, "name") or "").lower() in ("robots", "googlebot") and "noindex" in (attr(m, "content") or "").lower():
                excluded.add(rel)
            if (attr(m, "http-equiv") or "").lower() == "refresh":
                excluded.add(rel)

    stats = {"pages": 0, "links": 0, "canonicals": 0, "sitemap_removed": 0}

    def rewrite(value, rel):
        if not value or value.startswith(("#", "mailto:", "tel:", "javascript:", "data:", "//")):
            return value
        absolute = value.startswith(("http://", "https://"))
        current = page_url(domain, rel)
        full = urljoin(current, value)
        u = urlsplit(full)
        host = u.netloc
        path = u.path or "/"
        query = u.query
        changed = False

        # Links to legacy query-based profiles go directly to the static profile.
        if host in LEGACY and query:
            lc, sub = split_lang(path.lstrip("/"))
            k = LEGACY[host]
            if sub == k + ".html":
                q = parse_qsl(query, keep_blank_values=True)
                if len(q) == 1 and q[0][0] == "id" and re.fullmatch(r"[A-Za-z0-9._-]+", q[0][1]):
                    pre = "" if lc == "en" else lc + "/"
                    target = f"/{pre}{k}/{q[0][1]}.html"
                    if host != domain or exists(target):
                        path, query, changed = target, "", True

        if host == "middleeastagent.com":
            m = re.fullmatch(r"(/?(?:(?:ar|fr|tr|ckb)/)?[a-z-]+/)([^/]+)\.html", path)
            if m and m.group(2) in MEA_SLUGS:
                path = m.group(1) + MEA_SLUGS[m.group(2)] + ".html"
                changed = True

        if host == domain:
            # Repair language prefixes accidentally added to already-localized links.
            m = re.match(r"^/(fr|tr|ckb)/((?:ar|en|fr|tr|ckb)/.*)$", path)
            if m and not exists(path):
                target = "/" + m.group(2)
                if target.startswith("/en/"):
                    target = target[3:]
                if exists(target):
                    path, changed = target, True

            m = re.match(r"^/(ar|fr|tr|ckb)/(sitemap\.xml|sitemap\.xsl)$", path)
            if m and not exists(path) and (root / m.group(2)).is_file():
                path, changed = "/" + m.group(2), True

            m = re.match(r"^/(ar|fr|tr|ckb)/notrack(?:/.*)?$", path)
            if m and not exists(path):
                path, changed = "/notrack/", True

            if domain == "infinitle.com":
                m = re.fullmatch(r"/(ar|fr|tr|ckb)/agents\.html", path)
                if m and not exists(path) and exists("/agents.html"):
                    path, changed = "/agents.html", True

            # Use the directory URL, which is the URL GitHub Pages serves without redirect.
            if path.endswith("/index.html") or path == "/index.html":
                if exists(path):
                    path, changed = clean_path(path), True
        elif host in NETWORK and (path == "/index.html" or path.endswith("/index.html")):
            path, changed = clean_path(path), True

        if not changed:
            return value
        if absolute:
            return urlunsplit((u.scheme, u.netloc, path, query, u.fragment))
        return urlunsplit(("", "", path, query, u.fragment))

    for rel in sorted(pages):
        h = pages[rel]
        original = h
        lc, sub = split_lang(rel)
        pre = "" if lc == "en" else lc + "/"
        canonical = page_url(domain, rel)

        def fix_anchor(m):
            tag = m.group(0)
            v = attr(tag, "href")
            if v is None:
                return tag
            n = rewrite(v, rel)
            if n != v:
                stats["links"] += 1
                return set_attr(tag, "href", n)
            return tag

        def fix_link(m):
            tag = m.group(0)
            relation = (attr(tag, "rel") or "").lower()
            v = attr(tag, "href")
            if v is None:
                return tag
            if relation == "canonical":
                if rel == "404.html":
                    return ""
                if v.startswith(f"https://{domain}/"):
                    u = urlsplit(v)
                    cp = clean_path(u.path)
                    if cp != u.path:
                        stats["canonicals"] += 1
                        return set_attr(tag, "href", urlunsplit((u.scheme, u.netloc, cp, u.query, u.fragment)))
            elif relation == "alternate" and attr(tag, "hreflang"):
                if rel in legacy or rel == "404.html":
                    return ""
                if v.startswith(f"https://{domain}/"):
                    u = urlsplit(v)
                    cp = clean_path(u.path)
                    if file_for(cp) in legacy:
                        return ""
                    if cp != u.path:
                        return set_attr(tag, "href", urlunsplit((u.scheme, u.netloc, cp, u.query, u.fragment)))
            return tag

        parts = PROTECTED.split(h)
        for i in range(0, len(parts), 2):
            part = ANCHOR.sub(fix_anchor, parts[i])
            part = LINK.sub(fix_link, part)

            def fix_og(m):
                tag = m.group(0)
                if (attr(tag, "property") or "").lower() == "og:url":
                    v = attr(tag, "content") or ""
                    if v.startswith(f"https://{domain}/"):
                        u = urlsplit(v)
                        cp = clean_path(u.path)
                        if cp != u.path:
                            return set_attr(tag, "content", urlunsplit((u.scheme, u.netloc, cp, u.query, u.fragment)))
                return tag

            parts[i] = META.sub(fix_og, part)
        h = "".join(parts)

        if rel in legacy or rel == "404.html":
            h = re.sub(r"""<meta\b[^>]*\bname\s*=\s*["']robots["'][^>]*>\s*""", "", h, flags=re.I)
            h = re.sub(r"</head>", '<meta name="robots" content="noindex,follow">\n</head>', h, count=1, flags=re.I)

        if rel in legacy:
            t = TEXT[lc]
            home = "/" + pre
            block = (
                '<section class="inf-legacy-directory" style="max-width:1120px;margin:18px auto;padding:0 20px">'
                f"<p>{html.escape(t[1].format(d=domain))}</p>"
                f'<p><a class="btn" href="{home}">{html.escape(t[0])} — {domain}</a></p></section>'
            )
            if "inf-legacy-directory" not in h:
                if sub == kind + ".html":
                    h = re.sub(r'<p class="muted">[^<]*</p>', "", h, count=1)
                m = re.search(r"<main\b[^>]*>", h, re.I)
                if m:
                    h = h[:m.end()] + "\n" + block + h[m.end():]
                elif "</main>" in h:
                    h = h.replace("</main>", block + "\n</main>", 1)
                elif "</body>" in h:
                    h = h.replace("</body>", block + "\n</body>", 1)
            if sub == kind + ".html":
                ids = sorted(
                    posixpath.basename(p)[:-5]
                    for p in pages
                    if p.startswith(f"/{pre}{kind}/".lstrip("/"))
                    and posixpath.dirname(p) == f"{pre}{kind}"
                    and posixpath.basename(p) != "index.html"
                )
                import json
                script = (
                    '<script data-id-redirect="1">(function(){'
                    'var id=new URLSearchParams(location.search).get("id");'
                    f"var known={json.dumps(ids, ensure_ascii=True, separators=(',', ':'))};"
                    f'if(id&&known.indexOf(id)!==-1)location.replace("/{pre}{kind}/"+encodeURIComponent(id)+".html");'
                    "})();</script>"
                )
                pat = re.compile(r"""<script\b[^>]*\bdata-id-redirect\s*=\s*["']1["'][^>]*>.*?</script>""", re.I | re.S)
                if pat.search(h):
                    h = pat.sub(lambda m: script, h, count=1)
                else:
                    h = re.sub(r"</head>", lambda m: script + "\n</head>", h, count=1, flags=re.I)

        if h != original or not (root / rel).exists():
            (root / rel).write_text(h, encoding="utf-8")
            stats["pages"] += 1
        pages[rel] = h

    sm_p = root / "sitemap.xml"
    if sm_p.exists():
        sm = sm_p.read_text(encoding="utf-8")
        seen = set()

        def keep(m):
            block = m.group(0)
            loc = re.search(r"<loc>\s*(.*?)\s*</loc>", block, re.S)
            if not loc:
                return block
            u = html.unescape(loc.group(1))
            p = urlsplit(u)
            drop = False
            if p.scheme != "https" or p.netloc != domain:
                drop = True
            else:
                f = file_for(p.path or "/")
                if f in excluded or not (root / f).is_file():
                    drop = True
                elif p.path.endswith("/index.html") or p.path == "/index.html":
                    drop = True
                elif f in pages:
                    cans = [attr(x, "href") for x in LINK.findall(pages[f].split("</head>", 1)[0]) if (attr(x, "rel") or "").lower() == "canonical"]
                    if cans and cans != [u]:
                        drop = True
            if u in seen:
                drop = True
            if drop:
                stats["sitemap_removed"] += 1
                return ""
            seen.add(u)
            return block

        new = re.sub(r"[ \t]*<url>.*?</url>[ \t]*\n?", keep, sm, flags=re.S)
        if new != sm:
            sm_p.write_text(new, encoding="utf-8")

    print(f"{domain}: indexing cleanup {stats}")
    return stats


NETWORK = {
    "dubaiite.com", "elites.ae", "internationalschools.ae", "gulfproperty.ae",
    "finedining.ae", "uaefz.ae", "antiaging.ae", "surgeons.ae", "oldmoney.ae",
    "dubaimesh.com", "dubaiboutiques.com", "dubaiguidelines.com", "robos.ae",
    "embodied.ae", "synth.ae", "ai1.ae", "arabcamelracing.com",
    "middleeastagent.com", "infinitle.com",
}
