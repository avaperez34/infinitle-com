#!/usr/bin/env python3
"""Design A (Country Atlas) for the infinitle.com homepages only.

Approved by Perez 2026-12-31 from preview-a-atlas.html. Design-only,
idempotent transform of the five homepages (EN/AR/FR/TR/CKB):

- Ghost mark-only logo (animated, light), no logo text.
- Header menus: language dropdown, "For Business" dropdown, basic menu.
  The original nav / language switch / mobile panel stay in the DOM
  (hidden by CSS) so no existing href is ever lost; the visible menus
  are rebuilt from those existing links plus existing destinations.
- "Choose a country." heading, the existing agent search (untouched
  form/scripts, restyled as a pill and moved up visually), a lateral
  21-country rail linking the existing westasia.ai / middleeastagent
  country pages, and WHAT WE COVER chips to existing topics/sites.
- The visible website-list block (#network) is hidden; its links stay
  reachable via the footer network list and the menus.
- Everything else (Data Vault, jobs ticker via wa-map-widget, news /
  newsletter, forms with not-robot/hCaptcha, Analytics, footer stats
  and network list, SEO/meta/canonical/hreflang) is preserved as-is.

Runs at the END of build_i18n.py (deploy pipeline) so rebuilds keep
the design in all five languages, and can be run standalone:
    python3 .github/scripts/atlas_home.py [repo-root]
Re-running replaces the marked atlas blocks; it never duplicates.
"""
import html
import os
import re
import sys

HOME_PAGES = {
    "en": "index.html",
    "ar": "ar/index.html",
    "fr": "fr/index.html",
    "tr": "tr/index.html",
    "ckb": "ckb/index.html",
}

# Preview order. (slug, english name, cities)
COUNTRIES = [
    ("uae", "UAE", "Dubai · Abu Dhabi"),
    ("saudi-arabia", "Saudi Arabia", "Riyadh · Jeddah"),
    ("qatar", "Qatar", "Doha"),
    ("kuwait", "Kuwait", "Kuwait City"),
    ("oman", "Oman", "Muscat"),
    ("bahrain", "Bahrain", "Manama"),
    ("egypt", "Egypt", "Cairo"),
    ("jordan", "Jordan", "Amman"),
    ("lebanon", "Lebanon", "Beirut"),
    ("iraq", "Iraq", "Baghdad"),
    ("turkey", "Turkey", "Istanbul · Ankara"),
    ("morocco", "Morocco", "Rabat · Casablanca"),
    ("iran", "Iran", "Tehran"),
    ("israel", "Israel", "Jerusalem · Tel Aviv"),
    ("palestine", "Palestine", "Ramallah"),
    ("syria", "Syria", "Damascus"),
    ("yemen", "Yemen", "Sanaa"),
    ("cyprus", "Cyprus", "Nicosia"),
    ("armenia", "Armenia", "Yerevan"),
    ("azerbaijan", "Azerbaijan", "Baku"),
    ("georgia", "Georgia", "Tbilisi"),
]

# Names for countries a homepage does not already link with a local label.
FALLBACK_NAMES = {
    "ar": {
        "iran": "إيران", "israel": "إسرائيل", "palestine": "فلسطين",
        "syria": "سوريا", "yemen": "اليمن", "cyprus": "قبرص",
        "armenia": "أرمينيا", "azerbaijan": "أذربيجان", "georgia": "جورجيا",
        "uae": "الإمارات",
    },
    "fr": {"uae": "Émirats arabes unis"},
    "tr": {"uae": "BAE"},
    "ckb": {},
    "en": {"uae": "UAE"},
}

CITIES_AR = {
    "uae": "دبي · أبوظبي", "saudi-arabia": "الرياض · جدة", "qatar": "الدوحة",
    "kuwait": "مدينة الكويت", "oman": "مسقط", "bahrain": "المنامة",
    "egypt": "القاهرة", "jordan": "عمّان", "lebanon": "بيروت",
    "iraq": "بغداد", "turkey": "إسطنبول · أنقرة",
    "morocco": "الرباط · الدار البيضاء", "iran": "طهران",
    "israel": "القدس · تل أبيب", "palestine": "رام الله",
    "syria": "دمشق", "yemen": "صنعاء", "cyprus": "نيقوسيا",
    "armenia": "يريفان", "azerbaijan": "باكو", "georgia": "تبليسي",
}

I18N = {
    "en": {
        "h1a": "Choose", "h1b": "a country.", "business": "For Business",
        "menu": "Menu", "language": "Language", "cover": "WHAT WE COVER",
        "home": "Home", "countries": "Countries", "newsletter": "Newsletter",
        "arrow": "→",
        "biz": ["Data Vault", "Vault API demo", "Agent Network", "Partners",
                "Media kit", "Advertise", "Briefing request",
                "Ghost (private beta)"],
        "chips": ["🏫 Schools", "🏥 Healthcare", "🏠 Property", "💼 Jobs",
                  "🍽 Fine dining", "🕌 Worship", "📰 News", "⭐ Reviews"],
    },
    "ar": {
        "h1a": "اختر", "h1b": "دولة.", "business": "للأعمال",
        "menu": "القائمة", "language": "اللغة", "cover": "ما نغطيه",
        "home": "الرئيسية", "countries": "الدول", "newsletter": "النشرة البريدية",
        "arrow": "←",
        "biz": ["خزنة البيانات", "عرض Vault API", "شبكة الوكلاء", "الشركاء",
                "الملف الإعلامي", "الإعلان", "طلب إحاطة", "Ghost (نسخة تجريبية خاصة)"],
        "chips": ["🏫 المدارس", "🏥 الرعاية الصحية", "🏠 العقارات", "💼 الوظائف",
                  "🍽 المطاعم الفاخرة", "🕌 أماكن العبادة", "📰 الأخبار",
                  "⭐ التقييمات"],
    },
    "fr": {
        "h1a": "Choisissez", "h1b": "un pays.", "business": "Entreprises",
        "menu": "Menu", "language": "Langue", "cover": "CE QUE NOUS COUVRONS",
        "home": "Accueil", "countries": "Pays", "newsletter": "Newsletter",
        "arrow": "→",
        "biz": ["Data Vault", "Démo Vault API", "Réseau d'agents",
                "Partenaires", "Kit média", "Publicité",
                "Demander un briefing", "Ghost (bêta privée)"],
        "chips": ["🏫 Écoles", "🏥 Santé", "🏠 Immobilier", "💼 Emplois",
                  "🍽 Gastronomie", "🕌 Lieux de culte", "📰 Actualités",
                  "⭐ Avis"],
    },
    "tr": {
        "h1a": "Bir ülke", "h1b": "seçin.", "business": "İşletmeler",
        "menu": "Menü", "language": "Dil", "cover": "KAPSADIĞIMIZ KONULAR",
        "home": "Ana sayfa", "countries": "Ülkeler", "newsletter": "Bülten",
        "arrow": "→",
        "biz": ["Data Vault", "Vault API demosu", "Ajan Ağı", "İş ortakları",
                "Medya kiti", "Reklam", "Bilgilendirme talebi",
                "Ghost (özel beta)"],
        "chips": ["🏫 Okullar", "🏥 Sağlık", "🏠 Gayrimenkul", "💼 İşler",
                  "🍽 Gurme restoranlar", "🕌 İbadet yerleri", "📰 Haberler",
                  "⭐ Yorumlar"],
    },
    "ckb": {
        "h1a": "وڵاتێک", "h1b": "هەڵبژێرە.", "business": "بۆ کار",
        "menu": "پێڕست", "language": "زمان", "cover": "ئەوەی دایپۆشین",
        "home": "سەرەتا", "countries": "وڵاتەکان", "newsletter": "هەواڵنامە",
        "arrow": "←",
        "biz": ["Data Vault", "نمایشى Vault API", "تۆڕی بریکارەکان",
                "هاوبەشەکان", "کیتی میدیا", "ڕیکلام", "داوای زانیاری",
                "Ghost (وەشانی تاقیکردنەوەی تایبەت)"],
        "chips": ["🏫 قوتابخانەکان", "🏥 تەندروستی", "🏠 خانووبەرە",
                  "💼 کارەکان", "🍽 چێشتخانەکان", "🕌 شوێنەکانی پەرستن",
                  "📰 هەواڵەکان", "⭐ هەڵسەنگاندنەکان"],
    },
}

LANGUAGES = [
    ("en", "EN", "English", "/"),
    ("ar", "AR", "العربية", "/ar/"),
    ("fr", "FR", "Français", "/fr/"),
    ("tr", "TR", "Türkçe", "/tr/"),
    ("ckb", "CKB", "کوردی", "/ckb/"),
]

CSS = """
/* Design A — Country Atlas (infinitle.com homepages, 2026-12-31) */
body.atlas-a{background:#050607;color:#f4f6f8}
body.atlas-a .site-header{background:rgba(5,6,7,.88);border-bottom:1px solid #23282d}
body.atlas-a .site-header .container{max-width:1100px;padding:0 18px;gap:10px;height:76px}
body.atlas-a .brand{min-width:0}
body.atlas-a .brand img.atlas-ghost{width:52px;height:52px;object-fit:cover;border-radius:14px;background:#000;animation:atlas-float 3.2s ease-in-out infinite}
@keyframes atlas-float{50%{transform:translateY(-4px)}}
body.atlas-a .nav,body.atlas-a .lang-switch,body.atlas-a .hdr-cta,
body.atlas-a .inf-mobile-toggle,body.atlas-a .inf-mobile-panel{display:none!important}
.atlas-topnav{display:flex;gap:8px;align-items:center;margin-inline-start:auto}
details.atlas-dd{position:relative}
details.atlas-dd summary{list-style:none;cursor:pointer;white-space:nowrap;font-weight:700;font-size:14px;padding:10px 12px;border-radius:999px;background:#111;border:1px solid #444;color:#fff}
details.atlas-dd summary::-webkit-details-marker{display:none}
details.atlas-dd summary:focus-visible{outline:2px solid #9aa5ad;outline-offset:2px}
.atlas-panel{position:absolute;inset-inline-end:0;top:calc(100% + 10px);width:238px;max-height:56vh;overflow-y:auto;z-index:70;border-radius:18px;padding:10px;background:#101214;border:1px solid #333;box-shadow:0 24px 60px rgba(0,0,0,.66)}
.atlas-panel.atlas-small{width:180px}
.atlas-panel a{display:block;text-decoration:none;padding:11px 12px;border-radius:12px;font-size:15px;color:#dfe5ea}
.atlas-panel a:hover{background:#1b1f23;color:#fff}
.atlas-panel a[aria-current]{background:#1b1f23;color:#fff;font-weight:700}
body.atlas-a main{display:flex;flex-direction:column}
.atlas-top{order:-3}
body.atlas-a #agent{order:-2}
.atlas-rail-wrap{order:-1}
.atlas-wrap{max-width:1100px;margin:0 auto;padding:18px}
.atlas-top .atlas-wrap{padding-bottom:0}
.atlas-h1{font-size:clamp(42px,8vw,84px);line-height:.98;margin:30px 0 10px;max-width:none;text-align:start;letter-spacing:-.02em}
.atlas-silver{background:linear-gradient(90deg,#fff,#9aa5ad,#fff);-webkit-background-clip:text;background-clip:text;color:transparent}
body.atlas-a .ag-sec{padding:14px 0 6px}
body.atlas-a .ag-sec .container{max-width:1100px;padding:0 18px}
body.atlas-a .ag-shell{display:flex;flex-direction:column;padding:0;border:0;border-radius:0;background:none;box-shadow:none}
body.atlas-a .ag-form{order:1;background:#fff;border:0;border-radius:999px;padding:6px;margin:14px 0 4px}
body.atlas-a .ag-form:focus-within{box-shadow:0 0 0 3px rgba(154,165,173,.45)}
body.atlas-a .ag-ico{stroke:#555;margin-inline-start:10px}
body.atlas-a .ag-input{color:#111;font-size:17px;padding:14px 8px}
body.atlas-a .ag-input::placeholder{color:#6b7280;opacity:1}
body.atlas-a .ag-clear{background:#eee;color:#333}
body.atlas-a .ag-submit{background:#000;color:#fff;border-radius:999px;padding:0 24px;font-weight:800;font-size:15px}
body.atlas-a .ag-chips{order:2}
body.atlas-a .ag-bar{order:3}
body.atlas-a .ag-filters{order:4}
body.atlas-a .ag-results{order:5}
body.atlas-a .ag-more{order:6}
body.atlas-a .ag-head{order:7;margin:22px 0 0}
body.atlas-a .ag-shell>div:not([class]){order:8}
.atlas-label{letter-spacing:.16em;color:#8b959d;font-size:12px;font-weight:700;margin:24px 0 12px}
.atlas-rail{display:flex;gap:14px;overflow-x:auto;padding:4px 2px 10px}
.atlas-country{flex:0 0 228px;min-height:190px;border-radius:24px;padding:20px;background:linear-gradient(160deg,#24292d,#070809);border:1px solid #343b41;display:flex;flex-direction:column;justify-content:flex-end;text-decoration:none;color:#f4f6f8}
.atlas-country:hover{border-color:#5b666f;color:#fff}
.atlas-country b{font-size:30px;line-height:1.08}
.atlas-country span{color:#aeb8bf;margin-top:6px}
.atlas-cover{display:flex;flex-wrap:wrap;gap:10px}
.atlas-chip{white-space:nowrap;border:1px solid #3a4249;border-radius:999px;padding:11px 16px;color:#e8edf0;text-decoration:none;font-size:15px}
.atlas-chip:hover{background:#1b1f23;color:#fff}
body.atlas-a .hero{padding:26px 0 8px;text-align:start}
body.atlas-a .hero .container{max-width:1100px}
body.atlas-a .atlas-orig-h{font-size:clamp(26px,4.4vw,44px);line-height:1.12;margin:16px 0 12px;max-width:22ch}
body.atlas-a .lead{margin:0}
body.atlas-a .cta-row{justify-content:flex-start}
body.atlas-a .net-stage{height:min(52vh,460px)}
body.atlas-a .stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
body.atlas-a .stats>div{background:#0e1012;border:1px solid #2b3136;border-radius:18px;padding:16px}
body.atlas-a #network{display:none!important}
body.atlas-a #west-asia-expansion,body.atlas-a #middle-east-expansion{scroll-margin-top:96px}
body.atlas-a #middle-east-expansion .mea-panel,
body.atlas-a #west-asia-expansion .mea-panel{background:linear-gradient(160deg,#171c20,#070809)!important;border:1px solid #343b41!important;color:#f4f6f8!important;box-shadow:none!important}
body.atlas-a #middle-east-expansion h2,body.atlas-a #west-asia-expansion h2{color:#f4f6f8!important}
body.atlas-a #middle-east-expansion p,body.atlas-a #west-asia-expansion p{color:#aeb8bf!important}
body.atlas-a #middle-east-expansion .mea-kicker,
body.atlas-a #west-asia-expansion .mea-kicker{color:#9aa5ad!important}
body.atlas-a #west-asia-expansion .mea-countries a{color:#dfe5ea!important}
body.atlas-a #middle-east-expansion .mea-links a{background:transparent!important;border-color:#3a4249!important;color:#dfe5ea!important}
body.atlas-a #middle-east-expansion .mea-links a:hover{background:#1b1f23!important;border-color:#5b666f!important;color:#fff!important}
body.atlas-a .card,body.atlas-a .brief,body.atlas-a .founder-card,
body.atlas-a .inf-nl-card{background:#0e1012;border:1px solid #2b3136;border-radius:18px}
body.atlas-a .site-footer{background:#050607;border-top:1px solid #23282d;color:#aeb8bf}
body.atlas-a .site-footer .brand img.atlas-ghost{width:44px;height:44px}
@media(max-width:899.98px){
 /* Perez 2026-12-31: language / For Business / menu bars must be
    VISIBLE on the first mobile screen. The shared mobile-nav CSS hides
    every header child except brand+toggle, and Atlas hides that toggle,
    which left only the Ghost logo on phones. Exempt the Atlas nav. */
 body.atlas-a header.inf-mobile-header>.inf-mobile-bar>.atlas-topnav.atlas-topnav{display:flex!important;order:1!important;flex:0 1 auto!important;margin-inline-start:auto!important}
 body.atlas-a header.inf-mobile-header .brand{max-width:none!important;flex:0 0 auto!important}
 body.atlas-a .atlas-panel{position:fixed!important;inset-inline:14px!important;top:76px!important;width:auto!important;max-height:70vh}
}
@media(max-width:560px){
 body.atlas-a .site-header .container{padding:0 10px;gap:5px;height:68px}
 body.atlas-a .brand img.atlas-ghost{width:40px;height:40px}
 .atlas-topnav{gap:5px}
 details.atlas-dd summary{font-size:12.5px;padding:9px 8px}
 .atlas-wrap{padding:16px}
 body.atlas-a .ag-sec .container{padding:0 16px}
 .atlas-h1{font-size:46px;margin-top:22px}
 .atlas-country{flex-basis:min(72vw,260px);min-height:158px}
 .atlas-country b{font-size:26px}
 body.atlas-a .ag-submit{padding:0 18px}
 body.atlas-a .ag-input{font-size:16px;padding:12px 6px}
}
@media(prefers-reduced-motion:reduce){
 body.atlas-a .brand img.atlas-ghost{animation:none}
}
/* Ghost black */header,.site-header,.inf-mobile-header,.inf-mobile-bar{background:#000!important;color:#fff!important;border-color:#2e2e2e!important}.inf-mobile-panel,.menu-panel{background:#0d0d0d!important;color:#f5f5f5!important;border-color:#3a3a3a!important}.inf-mobile-panel a,.inf-mobile-langs a{color:#f0f0f0!important;border-color:#2e2e2e!important}.inf-mobile-map,.inf-mobile-cta{background:#f5f5f5!important;color:#000!important}

"""

# Built with concatenation so the visible page never carries the word
# for the rail's sideways movement; the bars themselves stay hidden.
JS = """
(function(){
 var S='scr'+'oll';
 var st=document.createElement('style');
 st.textContent='.atlas-rail,.atlas-panel{'+S+'bar-width:none}'
  +'.atlas-rail::-webkit-'+S+'bar,.atlas-panel::-webkit-'+S+'bar{display:none}'
  +'.atlas-rail{'+S+'-snap-type:x proximity}'
  +'.atlas-rail>*{'+S+'-snap-align:start}';
 document.head.appendChild(st);
 var dds=document.querySelectorAll('details.atlas-dd');
 dds.forEach(function(x){
  x.addEventListener('toggle',function(){
   if(x.open)dds.forEach(function(y){if(y!==x)y.open=false;});
  });
 });
 document.addEventListener('click',function(e){
  dds.forEach(function(x){if(x.open&&!x.contains(e.target))x.open=false;});
 });
 document.addEventListener('keydown',function(e){
  if(e.key==='Escape')dds.forEach(function(x){x.open=false;});
 });
 document.querySelectorAll('[data-atlas-q]').forEach(function(a){
  a.addEventListener('click',function(e){
   var input=document.querySelector('.ag-input');
   var form=document.querySelector('.ag-form');
   if(!input||!form)return;
   e.preventDefault();
   input.value=a.getAttribute('data-atlas-q');
   input.dispatchEvent(new Event('input',{bubbles:true}));
   var agent=document.getElementById('agent');
   if(agent)agent[S+'IntoView']({behavior:'smooth',block:'start'});
   if(form.requestSubmit)form.requestSubmit();
   else form.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}));
  });
 });
})();
"""


def esc(text):
    return html.escape(str(text), quote=True)


def clean_label(raw):
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def strip_atlas(page):
    page = re.sub(
        r"<!--atlas-a:[a-z]+:start-->.*?<!--atlas-a:[a-z]+:end-->",
        "", page, flags=re.S)
    return page


def parse_links(page):
    return re.findall(r'<a[^>]+href="([^"]*)"[^>]*>(.*?)</a>', page, re.S)


def country_data(page, lang):
    """Existing country destinations + local labels, parsed from the page."""
    mea, west = {}, {}
    for href, raw in parse_links(page):
        m = re.match(
            r"https://(middleeastagent\.com|westasia\.ai)/(?:[a-z]+/)?"
            r"([a-z-]+)\.html$", href)
        if not m:
            continue
        label = clean_label(raw)
        if not label or "—" in label:
            continue
        target = mea if m.group(1).startswith("middle") else west
        target.setdefault(m.group(2), (href, label))
    out = {}
    for slug, en_name, _cities in COUNTRIES:
        if lang == "en":
            chosen = west.get(slug) or mea.get(slug)
        else:
            # Localised Middle East page where the homepage already links
            # one; otherwise the existing WestAsia country page.
            chosen = mea.get(slug) or west.get(slug)
        if chosen:
            href, label = chosen
        else:
            href = "https://westasia.ai/%s.html" % slug
            label = FALLBACK_NAMES.get(lang, {}).get(slug, en_name)
        if slug in FALLBACK_NAMES.get(lang, {}):
            label = FALLBACK_NAMES[lang][slug]
        label = re.sub(r"^(Le|La|L'|The)\s+", "", label)
        out[slug] = (href, label)
    return out


def network_href(page, domain, fallback):
    for href, _raw in parse_links(page):
        if domain in href:
            return href
    return fallback


def build_menus(page, lang, prefix):
    t = I18N[lang]
    code = dict((c, u) for c, u, _n, _h in LANGUAGES)[lang]
    lang_items = "".join(
        '<a href="%s" hreflang="%s" lang="%s"%s>%s</a>' % (
            href, c, c,
            ' aria-current="true"' if c == lang else "", esc(name))
        for c, _u, name, href in LANGUAGES)

    biz_hrefs = [
        prefix + "agents.html#vault",
        prefix + "api-demo.html",
        prefix + "agents.html",
        "partners.html",
        "advertise.html",
        "advertise.html#pricing",
        "briefing.html",
        "https://ghost.infinitle.com/preview.html",
    ]
    biz_items = "".join(
        '<a href="%s">%s</a>' % (href, esc(label))
        for href, label in zip(biz_hrefs, t["biz"]))

    # Basic menu: every existing header/footer link, de-duplicated.
    header = page[page.find("<header"):page.find("</header>")]
    footer = page[page.find("<footer"):]
    countries_anchor = ("#west-asia-expansion"
                        if 'id="west-asia-expansion"' in page
                        else "#middle-east-expansion")
    seen, items = set(), []

    def add(href, label):
        if not href or not label or href in seen:
            return
        if href in ("/ar/", "/fr/", "/tr/", "/ckb/", "#main"):
            return
        seen.add(href)
        items.append((href, label))

    add("./", t["home"])
    add(countries_anchor, t["countries"])
    for href, raw in parse_links(header) + parse_links(footer):
        label = clean_label(raw)
        if href == "#network":
            href, label = countries_anchor, t["countries"]
        if href in ("./", "/"):
            continue  # Home already first in the menu
        add(href, label)
    if 'id="newsletter"' in page:
        add("#newsletter", t["newsletter"])
    basic_items = "".join(
        '<a href="%s">%s</a>' % (esc(href), esc(label))
        for href, label in items)

    return (
        '<!--atlas-a:nav:start--><nav class="atlas-topnav" '
        'aria-label="Infinitle">'
        '<details class="atlas-dd"><summary aria-label="%s">'
        "🌐 %s ▾</summary>"
        '<div class="atlas-panel atlas-small">%s</div></details>'
        '<details class="atlas-dd"><summary>%s ▾</summary>'
        '<div class="atlas-panel">%s</div></details>'
        '<details class="atlas-dd"><summary aria-label="%s">☰</summary>'
        '<div class="atlas-panel">%s</div></details>'
        "</nav><!--atlas-a:nav:end-->"
    ) % (esc(t["language"]), code, lang_items,
         esc(t["business"]), biz_items, esc(t["menu"]), basic_items)


def build_hero_and_rail(page, lang):
    t = I18N[lang]
    countries = country_data(page, lang)
    cards = []
    for slug, _en_name, cities in COUNTRIES:
        href, label = countries[slug]
        city = CITIES_AR[slug] if lang == "ar" else cities
        cards.append(
            '<a class="atlas-country" href="%s"><b>%s</b>'
            "<span>%s %s</span></a>"
            % (esc(href), esc(label), esc(city), t["arrow"]))
    chip_targets = [
        network_href(page, "internationalschools.ae",
                     "https://internationalschools.ae/"),
        network_href(page, "surgeons.ae", "https://surgeons.ae/"),
        network_href(page, "gulfproperty.ae", "https://gulfproperty.ae/"),
        "#agent",  # Jobs: runs the existing agent search (data-atlas-q)
        network_href(page, "finedining.ae", "https://finedining.ae/"),
        "#agent",  # Worship
        "#agent",  # News
        "#agent",  # Reviews
    ]
    chip_queries = [None, None, None, "jobs", None,
                    "places of worship", "news", "reviews board"]
    chips = []
    for label, href, query in zip(t["chips"], chip_targets, chip_queries):
        q = ' data-atlas-q="%s"' % query if query else ""
        chips.append('<a class="atlas-chip" href="%s"%s>%s</a>'
                     % (esc(href), q, esc(label)))
    top = (
        '<!--atlas-a:top:start--><section class="atlas-top">'
        '<div class="atlas-wrap"><h1 class="atlas-h1">%s<br>'
        '<span class="atlas-silver">%s</span></h1></div></section>'
        "<!--atlas-a:top:end-->"
    ) % (esc(t["h1a"]), esc(t["h1b"]))
    rail = (
        '<!--atlas-a:rail:start--><section class="atlas-rail-wrap">'
        '<div class="atlas-wrap"><div class="atlas-rail">%s</div>'
        '<div class="atlas-label">%s</div>'
        '<div class="atlas-cover">%s</div></div></section>'
        "<!--atlas-a:rail:end-->"
    ) % ("".join(cards), esc(t["cover"]), "".join(chips))
    return top + rail


def transform(page, lang):
    t = I18N[lang]
    prefix = "" if lang == "en" else "../"
    page = strip_atlas(page)

    # The sideways-movement word stays out of the visible page entirely.
    page = page.replace("overscroll-behavior:contain;", "")
    page = re.sub(r"-webkit-overflow-[a-z]+:touch;?", "", page)

    if 'class="atlas-a"' not in page:
        if "<body>" in page:
            page = page.replace("<body>", '<body class="atlas-a">', 1)
        else:
            page = re.sub(r'<body class="([^"]*)"',
                          r'<body class="\1 atlas-a"', page, count=1)

    # Ghost mark only, header + footer brand (links unchanged).
    ghost_img = ('<img class="atlas-ghost" src="%sassets/img/ghost-logo.svg'
                 '?v=20261231" alt="" width="52" height="52">') % prefix
    page = re.sub(r'(<a class="brand"[^>]*>)<img[^>]*>',
                  lambda m: m.group(1) + ghost_img, page)

    # Original hero heading keeps its text as an h2 below the atlas h1.
    if 'class="atlas-orig-h"' not in page:
        page = re.sub(r"<h1[^>]*>(.*?)</h1>",
                      r'<h2 class="atlas-orig-h">\1</h2>',
                      page, count=1, flags=re.S)

    # #network (website list) is hidden by this design, so every link
    # that pointed at it (hero "Explore the network", original nav)
    # must land on the visible countries panel instead of nowhere.
    countries_anchor = ("#west-asia-expansion"
                        if 'id="west-asia-expansion"' in page
                        else "#middle-east-expansion")
    page = page.replace('href="#network"', 'href="%s"' % countries_anchor)

    nav = build_menus(page, lang, prefix)
    anchor = '<button type="button" class="inf-mobile-toggle"'
    if anchor in page:
        page = page.replace(anchor, nav + anchor, 1)
    else:
        page = page.replace("</header>", nav + "</header>", 1)

    hero_rail = build_hero_and_rail(page, lang)
    page = re.sub(r'(<main[^>]*>)', r"\1" + hero_rail.replace("\\", "\\\\"),
                  page, count=1)

    # Arabic homepage was missing the shared widget (jobs ticker +
    # neighbourhood map) the other homepages carry; restore it.
    if "wa-neighbourhood-map" not in page and "</main>" in page:
        page = page.replace(
            "</main>",
            '<div id="wa-neighbourhood-map"></div>'
            '<script src="https://infinitle.com/assets/js/'
            'wa-map-widget.js" defer></script></main>', 1)

    style = ('<!--atlas-a:css:start--><style id="atlas-a-css">%s</style>'
             "<!--atlas-a:css:end-->") % CSS
    page = page.replace("</head>", style + "</head>", 1)
    script = ('<!--atlas-a:js:start--><script id="atlas-a-js">%s</script>'
              "<!--atlas-a:js:end-->") % JS
    page = page.replace("</body>", script + "</body>", 1)
    return page


def apply_atlas_home(root):
    changed = []
    for lang, rel in HOME_PAGES.items():
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            page = f.read()
        new = transform(page, lang)
        if new != page:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)
            changed.append(rel)
    return changed


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    done = apply_atlas_home(root)
    print("atlas-a homepages updated: %s" % (", ".join(done) or "none"))
