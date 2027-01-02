#!/usr/bin/env python3
"""Build-time 5-language generator (EN/AR/FR/TR/CKB) for infinitle.com.
Runs during GitHub Actions Pages deploy:
1. Generates /fr/, /tr/, /ckb/ mirrors of EN pages from committed .github/scripts/i18n/{lang}.json.
2. Upgrades .lang-switch to all 5 languages (EN | عربي | FR | TR | کوردی) on all EN/AR/FR/TR/CKB pages.
3. Injects hreflang alternates (en, ar, fr, tr, ckb, x-default), canonical/og:url, and Noto Sans Arabic on ar/ckb.
4. Rewrites network & Middle East map links in /fr/, /tr/, /ckb/ to point to /{lang}/.
5. Updates sitemap.xml with all 5 languages.
"""
import hashlib, html, json, os, re
from html.parser import HTMLParser

ROOT = os.getcwd()


def apply_ghost_icons_sweep(root):
    """Perez 2026-12-31: Google icons = Ghost everywhere — favicon,
    apple-touch-icon, og:image/twitter:image and schema logo point to the
    central Ghost assets (versioned URL so Google/browsers drop the old
    infinity icon on recrawl). Generator-surviving, runs at deploy."""
    import os as _os, re as _re
    _fav = "https://infinitle.com/assets/img/ghost-logo-512.png?v=20261231"
    _og = "https://infinitle.com/assets/img/ghost-og.jpg?v=20261231"
    _apple = "https://infinitle.com/assets/img/apple-touch-icon.png?v=20261231"
    for _base, _dirs, _files in _os.walk(root):
        _dirs[:] = [d for d in _dirs if d not in (".git", ".github", "notrack", "node_modules")]
        for _name in _files:
            if not _name.endswith(".html"):
                continue
            _fp = _os.path.join(_base, _name)
            _h = open(_fp, encoding="utf-8", errors="replace").read()
            _nh = _h
            # Google favicon = square PNG first (SVG not accepted by Google Search), SVG second, apple-touch 180.
            _nh = _re.sub(r'<link[^>]+rel="(?:shortcut icon|icon|apple-touch-icon)"[^>]*>\n?', '', _nh, flags=_re.I)
            if "</head>" in _nh:
                _nh = _nh.replace("</head>", '<link rel="icon" type="image/png" sizes="512x512" href="/assets/img/ghost-logo-512.png">\n'
                                  '<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
                                  '<link rel="apple-touch-icon" sizes="180x180" href="/assets/img/apple-touch-icon.png">\n</head>', 1)
            _nh = _re.sub(r'(<meta[^>]+(?:property="og:image"|name="twitter:image")[^>]+content=")[^"]*(")',
                          lambda m: m.group(1) + _og + m.group(2), _nh, flags=_re.I)
            _nh = _re.sub(r'(<meta[^>]+content=")[^"]*("[^>]+(?:property="og:image"|name="twitter:image"))',
                          lambda m: m.group(1) + _og + m.group(2), _nh, flags=_re.I)
            _nh = _re.sub(r'(<meta[^>]+property="og:image:width"[^>]+content=")\d+(")', r'\g<1>1200\g<2>', _nh, flags=_re.I)
            _nh = _re.sub(r'(<meta[^>]+property="og:image:height"[^>]+content=")\d+(")', r'\g<1>630\g<2>', _nh, flags=_re.I)
            if 'property="og:image"' not in _nh and "</head>" in _nh:
                _nh = _nh.replace("</head>", '<meta property="og:image" content="' + _og + '">\n'
                                  '<meta property="og:image:width" content="1200">\n'
                                  '<meta property="og:image:height" content="630">\n</head>', 1)
            if 'name="twitter:image"' not in _nh and "</head>" in _nh:
                _card = '' if 'name="twitter:card"' in _nh else '<meta name="twitter:card" content="summary_large_image">\n'
                _nh = _nh.replace("</head>", _card + '<meta name="twitter:image" content="' + _og + '">\n</head>', 1)
            _nh = _re.sub(r'("logo"\s*:\s*")[^"]+(")', lambda m: m.group(1) + _fav + m.group(2), _nh)
            if '"logo"' not in _nh and "</head>" in _nh:
                _nh = _nh.replace("</head>", '<script type="application/ld+json">{"@context":"https://schema.org",'
                                  '"@type":"Organization","name":"Infinitle","url":"https://infinitle.com/",'
                                  '"logo":"' + _fav + '"}</script>\n</head>', 1)
            if _nh != _h:
                open(_fp, "w", encoding="utf-8").write(_nh)


def apply_logo_removal_sweep(root):
    """Perez 2026-12-31: simply remove the old top-left header logo everywhere
    (text brand remains), strip badger srcset/source residuals from static
    pages the generator does not rebuild, Ghost in footer network heading,
    and bump the agent widget version so phones drop the cached infinity
    floating button. Runs last at deploy; Analytics untouched."""
    import os as _os, re as _re
    _ghost = ('<img class="ghost-logo" src="https://infinitle.com/assets/img/ghost-logo.svg?v=20261231" '
              'alt="" width="44" height="36" style="width:44px;height:36px;object-fit:cover;'
              'border-radius:10px;background:#000;vertical-align:middle">')
    for _base, _dirs, _files in _os.walk(root):
        _dirs[:] = [d for d in _dirs if d not in (".git", ".github", "notrack", "node_modules")]
        for _name in _files:
            if not _name.endswith(".html"):
                continue
            _fp = _os.path.join(_base, _name)
            _h = open(_fp, encoding="utf-8", errors="replace").read()
            _nh = _re.sub(r'<picture>(?:(?!</picture>).)*?(?:brand-logo|infinitle-badger)(?:(?!</picture>).)*?</picture>', '', _h, flags=_re.S | _re.I)
            _nh = _re.sub(r'<img[^>]*class="[^"]*brand-logo[^"]*"[^>]*>', '', _nh, flags=_re.I)
            _nh = _re.sub(r'<img[^>]*infinitle-badger[^>]*>', '', _nh, flags=_re.I)
            _nh = _re.sub(r'<source[^>]*infinitle-badger[^>]*>', '', _nh, flags=_re.I)
            _nh = _re.sub(r'(<div class="f-net-h">)<svg.*?</svg>', lambda m: m.group(1) + _ghost, _nh, flags=_re.S | _re.I)
            _nh = _nh.replace('infinitle-agent-widget.css?v=20261227-mobile1', 'infinitle-agent-widget.css?v=20261231-ghost2')
            _nh = _nh.replace('infinitle-agent-widget.css?v=20261231-ghost&', 'infinitle-agent-widget.css?v=20261231-ghost2&')
            _nh = _nh.replace('infinitle-agent-widget.js?v=20261227-r6', 'infinitle-agent-widget.js?v=20261231-ghost2')
            _nh = _nh.replace('infinitle-agent-widget.js?v=20261231-ghost"', 'infinitle-agent-widget.js?v=20261231-ghost2"')
            if _nh != _h:
                open(_fp, "w", encoding="utf-8").write(_nh)


GHOST_BLACK_CSS = r'''/* Ghost black design 2026-12-31: black/silver/white, design-only override.
   Perez: same black design all pages/websites, fast/light. No content/link changes. */
:root{--bg:#050505!important;--bg2:#0a0a0a!important;--bg-soft:#0d0d0d!important;--panel:#121212!important;--card:#121212!important;--ink:#f5f5f5!important;--tx:#f0f0f0!important;--muted:#b8bcc2!important;--mut:#b8bcc2!important;--line:#2e2e2e!important;--line-strong:#454545!important;--accent:#d7dbe0!important;--accent-ink:#ffffff!important;--accent-soft:#1a1a1a!important;--cy:#e8e8e8!important;--gold:#c0c6ce!important;--acc:#e8e8e8!important;--acc-soft:#1a1a1a!important;--ok:#d7dbe0!important;--ok-bg:#161616!important;--warn:#e8e8e8!important;--warn-bg:#1c1c1c!important;--hue-1:#c0c6ce!important;--hue-2:#9aa0a8!important;--hue-3:#d7dbe0!important;--hue-4:#7d838c!important;color-scheme:dark}
html{background:#050505!important}
html body{background:#050505!important;background-image:none!important;color:#f0f0f0!important}
body :where(p,li,td,th,dd,dt,figcaption,small,label,legend,summary){color:#e6e6e6}
body :where(h1,h2,h3,h4,h5,h6,strong,b){color:#ffffff}
body :where(.muted,.meta,.small,.lead,.lede,.sub,.hint,.desc,.description,.caption,.eyebrow,.kicker,.breadcrumb,.crumbs,.f-about,.f-founder-bio,.founder-role,.f-fr-role,.src-org,.data-meta,.ag-res-desc,.iaw-card-desc,.iaw-card-meta){color:#b8bcc2!important}
body a{color:#e8ecf1!important;text-decoration-color:#6b7280!important;text-underline-offset:3px}
body a:hover,body a:focus-visible{color:#ffffff!important;text-decoration-color:#ffffff!important}
body :where(header,footer,nav,.site-header,.site-footer,.top-hdr,.inf-mobile-header,.inf-mobile-bar,.foot,.f-top,.f-bottom){background:#000000!important;background-image:none!important;color:#f5f5f5!important;border-color:#2e2e2e!important}
body :where(.inf-mobile-panel,.menu-panel,.vb-panel,.iaw-panel,.iaw-drawer,.iaw-bar,.iaw-bridge){background:#0d0d0d!important;background-image:none!important;color:#f5f5f5!important;border-color:#3a3a3a!important}
body :where(.inf-visible-bar summary,.inf-mobile-toggle,.lang-switch a,.langs a,.lang a,.nav a,.menu a){background:#111111!important;color:#ffffff!important;border-color:#454545!important}
body :where(.inf-mobile-panel a,.menu-panel a,.vb-panel a,.inf-mobile-langs a,.inf-mobile-links a){color:#f0f0f0!important;background:transparent!important;border-color:#2e2e2e!important}
body :where(.inf-mobile-map,.inf-mobile-cta){background:#f5f5f5!important;color:#000000!important;border-color:#f5f5f5!important}
body :where(main,section,article,aside,.section,.section-alt,.p-sec,.wrap,.container,.layout,.hero,.page-hero,.mea-hero,.data-hero,.nw,.wp){background-color:#050505!important;background-image:none!important;color:#f0f0f0!important;border-color:#2e2e2e!important}
body :where(.hero,.page-hero,.mea-hero,.data-hero){background:linear-gradient(180deg,#000000,#141414)!important}
body :where([class*="card"]:not(.has-img),[class*="tile"]:not(.has-img),[class*="panel"],[class*="box"],.plate,.item,.result,.ag-res,.iaw-card,.nw-card,.stat,.kpi,.data-kpi,.slot,.rule-item,.notice,.notice-banner,.data-callout,.related-box,.sources-box,.compare-bar,.toolbar,.filter-bar,.controls,.search-row,.nl-sec,.nl-box,.founder-card,.model,.demo,.bubble,.step,.partner,.site,.topic,.agent){background:#121212!important;background-image:none!important;color:#f0f0f0!important;border-color:#333333!important;box-shadow:0 10px 30px rgba(0,0,0,.55)!important}
body :where([class*="card"] a,[class*="tile"] a,.nw-card a){color:#ffffff!important}
body :where(.pill,.chip,.tag,.badge,.cat,.meta-pill,.filter-pill,.chip-btn,.pill-btn,.ag-pill,.ag-chip,.iaw-chip,.iaw-site-pill,.tile-badge,.mea-badge-sq,.tab,.slot-row,.lang-group span){background:#1a1a1a!important;background-image:none!important;color:#e8ecf1!important;border:1px solid #454545!important}
body :where(.pill.active,.chip.active,.tag.active,.tab.active,.filter-pill.active,.chip-btn.active,.ag-pill.is-on,.iaw-chip.is-active,[aria-current="page"],[aria-selected="true"]){background:#f5f5f5!important;color:#000000!important;border-color:#f5f5f5!important}
body :where(.btn,.button,button,.mea-btn,.inf-btn,.ag-submit,.iaw-submit,.hdr-cta,.inf-contact-btn){background:#1c1c1c!important;background-image:none!important;color:#ffffff!important;border:1px solid #555555!important;box-shadow:none!important}
body :where(.btn-primary,.btn-p,.primary,.mea-btn.primary,button[type="submit"],input[type="submit"]){background:#f5f5f5!important;background-image:none!important;color:#000000!important;border-color:#f5f5f5!important}
body :where(.btn:hover,button:hover,.mea-btn:hover){background:#2a2a2a!important;color:#ffffff!important;border-color:#c0c6ce!important}
body :where(.btn-primary:hover,.btn-p:hover,button[type="submit"]:hover){background:#ffffff!important;color:#000000!important}
body :where(input,select,textarea,.ag-input,.iaw-input){background:#111111!important;color:#ffffff!important;border:1px solid #4a4a4a!important;caret-color:#ffffff!important}
body :where(input,textarea)::placeholder{color:#9aa0a8!important;opacity:1!important}
body :where(input[type="checkbox"],input[type="radio"]){accent-color:#c0c6ce!important}
body select option{background:#111111!important;color:#ffffff!important}
body :where(table,.data-table,.p-tbl){background:#0d0d0d!important;color:#f0f0f0!important;border-color:#333333!important}
body :where(th){background:#1c1c1c!important;color:#ffffff!important;border-color:#3a3a3a!important}
body :where(td){background:#0d0d0d!important;color:#e6e6e6!important;border-color:#2e2e2e!important}
body tr:nth-child(even) td{background:#141414!important}
body :where(hr,.divider,.model-divider){border-color:#333333!important;background:#333333!important}
body :where([class*="ticker"],[class*="news"],[class*="jobs"],[class*="review"],[class*="worship"],[class*="vault"],.nw,.wp){background:#0d0d0d!important;background-image:none!important;color:#f0f0f0!important;border-color:#333333!important}
body :where(.grad,.gradient-text){background:linear-gradient(180deg,#ffffff,#9aa0a8)!important;-webkit-background-clip:text!important;background-clip:text!important;color:transparent!important}
body :where(.brand,.brand-name,.iaw-brand,.iaw-brand-name,.f-brand){color:#ffffff!important}
body :where(.ghost-logo,.brand-logo){background:#000000!important}
body :where(img,video,canvas){filter:none!important}
body iframe{background:#ffffff!important;border-color:#333333!important}
body :where(.map,.mena-map-wrap,[class*="map-wrap"],[class*="map"]){background:#111111!important;border-color:#333333!important}
body :where(code,pre,kbd){background:#161616!important;color:#f0f0f0!important;border-color:#333333!important}
body :where(blockquote){background:#101010!important;color:#e6e6e6!important;border-inline-start:3px solid #c0c6ce!important}
body :focus-visible{outline:2px solid #ffffff!important;outline-offset:2px!important}
body ::selection{background:#c0c6ce!important;color:#000000!important}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto!important}body *,body *::before,body *::after{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important}}

/* Ghost contrast fix 2026-12-31 (Perez): no white/light pills with light text,
   no dark text on dark. Design-only; high specificity so it also beats older
   inline <style id="ghost-black"> copies and page-level light styles. */
html body .pill,html body .chip,html body .tag,html body .badge,html body .cat,
html body [class*="-pill"],html body [class*="pill-"],html body .lockpill,
html body [class*="-chip"],html body [class*="chip-"],html body [class*="badge"],
html body [class*="-tag"],html body [class*="tag-"],html body .meta-pill,
html body .data-meta>span,html body .data-meta>a,html body .meta>span,html body .meta>a,
html body .meta-pills>*,html body .f-net li a,html body .f-net li span,
html body .langs a,html body .langs span,html body .lang-switch a,html body .lang-switch span,
html body .inf-mobile-langs a,html body .inf-mobile-langs span,html body .lang-group span,
html body .atlas-chip,html body .site-tag,html body .ag-badge,html body .tab,
html body .slot-row,html body .slot-chip,html body .mea-badge-sq,html body .tile-badge,
html body .notice,html body .v-badge,html body .b-off,html body .b-site,html body .b-sec,html body .b-ind,
html body .c-live,html body .c-stub,html body .c-trk,html body .preset-btn{background:#161a1f!important;background-image:none!important;color:#e8edf2!important;border:1px solid #3a4249!important;box-shadow:none!important}
html body .pill *,html body .chip a,html body .tag *,html body .badge *,html body .cat *,
html body [class*="-pill"] *,html body [class*="badge"] *,html body .data-meta>span *,
html body .meta>span *,html body .notice *,html body .slot-chip *{color:#e8edf2!important}
html body a.pill:hover,html body a.chip:hover,html body button.chip:hover,html body .preset-btn:hover,
html body .langs a:hover,html body .lang-switch a:hover,html body .f-net li a:hover{background:#232a31!important;color:#ffffff!important;border-color:#5a6570!important}
html body .pill.active,html body .chip.active,html body .tag.active,html body .tab.active,
html body .filter-pill.active,html body .chip-btn.active,html body .ag-pill.is-on,
html body .iaw-chip.is-active,html body .lang-switch a.on,html body .langs a.on,
html body [aria-current="page"],html body [aria-selected="true"]{background:#f5f5f5!important;background-image:none!important;color:#000000!important;border-color:#f5f5f5!important}
html body .pill.active *,html body .chip.active *,html body .tab.active *,
html body [aria-current="page"] *,html body [aria-selected="true"] *{color:#000000!important}
html body table td a,html body table th a,html body .data-table a,html body .p-tbl a,html body .cov-tbl a{background:#161a1f!important;background-image:none!important;color:#e8edf2!important;border:1px solid #3a4249!important}
html body table td a:hover,html body table th a:hover,html body .data-table a:hover{background:#232a31!important;color:#ffffff!important;border-color:#5a6570!important}
html body button,html body .btn,html body .button,html body [class*="-btn"],html body .btn-g,html body .btn-ghost,
html body .mea-btn,html body .mea-btn.alt,html body .btn.sec,html body .sp-btn,html body .data-callout a,
html body .nl-row button,html body .f-nl button{background:#161a1f!important;background-image:none!important;color:#e8edf2!important;border:1px solid #3a4249!important;box-shadow:none!important}
html body button:hover,html body .btn:hover,html body [class*="-btn"]:hover,html body .mea-btn:hover{background:#232a31!important;color:#ffffff!important;border-color:#5a6570!important}
html body .btn-primary,html body .btn-p,html body .primary,html body .mea-btn.primary,
html body button[type="submit"],html body input[type="submit"]{background:#f5f5f5!important;background-image:none!important;color:#000000!important;border-color:#f5f5f5!important}
html body .btn-primary:hover,html body .btn-p:hover,html body button[type="submit"]:hover{background:#ffffff!important;color:#000000!important}
/* Plan my move: never a white button/section on the black design */
html body a.btn[href*="plan.html"],html body a[href*="plan.html"].btn-p{background:#161a1f!important;background-image:none!important;color:#e8edf2!important;border:1px solid #3a4249!important}
html body a.btn[href*="plan.html"]:hover{background:#232a31!important;color:#ffffff!important;border-color:#5a6570!important}
html body .plan-box,html body .plan-form,html body .lead-card,html body .p-card,html body .cov-wrap,
html body .about,html body .net-tile,html body .search,html body .ag-form,html body .data-table-wrap,
html body .data-card,html body .f-founder,html body .founder-about,html body .f-stats,html body .tray,
html body .mea-credits li,html body .mea-facts li,html body .mea-sources li,html body .p-gap{background:#12161a!important;background-image:none!important;color:#e8edf2!important;border-color:#3a4249!important;box-shadow:none!important}
html body .p-tbl .p-tot td,html body .cov-tbl th,html body .cov-tbl td,html body .cov-tbl th:first-child,html body .cov-tbl td:first-child{background:#161a1f!important;color:#e8edf2!important;border-color:#3a4249!important}
html body .muted,html body .meta,html body .small,html body .lead,html body .lede,html body .sub,
html body .hint,html body .desc,html body .description,html body .caption,html body .eyebrow,
html body .kicker,html body .breadcrumb,html body .crumbs,html body .crumbs a,html body .data-meta,
html body .data-count,html body .data-kpi span,html body .data-card p,html body .data-card li,
html body .data-callout span,html body .nl-box p,html body .f-nl-copy,html body .nl-consent,
html body .p-sub,html body .p-note,html body .slot-bar,html body .v-ledger,html body .ag-chips-lbl,
html body .iaw-card-desc,html body .iaw-card-meta,html body .nw small,html body .nw-card small,
html body small,html body figcaption,html body .f-about,html body .src-org{color:#aeb8c2!important}
html body .data-kpi b,html body .data-callout strong,html body .nl-box h2,html body .f-nl-copy strong,
html body .nw-card h3,html body .nw-card a,html body .p-kpi{color:#ffffff!important}
html body input,html body select,html body textarea,html body .ag-input,html body .iaw-input,
html body .plan-form input,html body .lead-grid input,html body .lead-grid select,html body .lead-grid textarea,
html body .data-tools input,html body .nl-row input,html body .f-nl input{background:#161a1f!important;background-image:none!important;color:#e8edf2!important;border:1px solid #3a4249!important;caret-color:#e8edf2!important}
html body input::placeholder,html body textarea::placeholder{color:#aeb8c2!important;opacity:1!important}
html body select option{background:#161a1f!important;color:#e8edf2!important}
/* Golden Vault: gold button keeps gold bg + dark text; vault text stays light on dark */
html body a.btn[href*="#vault"],html body a[href="#vault"]{background:linear-gradient(135deg,#f6d365,#d4af37 55%,#b8860b)!important;color:#231a00!important;border:2px solid #8a6508!important}
html body .fbar a[href*="#vault"],html body footer a[href*="#vault"]{background:transparent!important;background-image:none!important;color:#e8c766!important;border:0!important}
html body .vault,html body [class*="vault"] .vault-card{background:#171106!important;background-image:none!important;color:#f5e6b8!important;border-color:#c9a227!important}
html body .vault h2,html body .vault h3,html body .vault-card b,html body .vault strong,html body .vault b{color:#ffd95e!important}
html body .vault p,html body .vault li,html body .vault td,html body .vault-card,html body .vault-card p{color:#f0dfae!important}
html body .vault .p-sub{color:#e8c766!important}
html body .vault a,html body .vault code{color:#ffe9a3!important;background:rgba(0,0,0,.35)!important}
/* Briefing CTA: dark pill, light text (never white / white-on-white) */
html body a.btn[href*="briefing"],html body .hdr-cta,html body .inf-mobile-cta,html body .inf-contact-btn{background:#161a1f!important;background-image:none!important;color:#e8edf2!important;border:1px solid #3a4249!important;box-shadow:none!important}
html body a.btn[href*="briefing"]:hover,html body .hdr-cta:hover,html body .inf-mobile-cta:hover{background:#232a31!important;color:#ffffff!important;border-color:#5a6570!important}

/* Ghost white-card sweep 2026-12-31 (Perez): Agent Majlis white box + every
   remaining white/light card or container network-wide goes dark with light
   readable text. Design-only, appended after the contrast block. */
html body .majlis,html body [class*="majlis"],html body .turn,html body .consensus,
html body .challenge,html body .callout,html body [class*="callout"],html body .dir,
html body .empty,html body .band,html body .look,html body .note,html body .pc,
html body .place,html body .shop,html body .toc,html body .filters,
html body .disclaimer,html body .f-nl,html body .form,html body .contact-form,
html body .mk-form,html body form.mk-form,html body .sp-layer,html body .msg,
html body .facts>div,html body .kv>div,html body .combos>div,html body .value>div,
html body .svc-list a,html body .retail a,
html body [class*="white-card"],html body [class*="light-card"],html body [class*="cream"],
html body div[style*="background:#fff"],html body div[style*="background: #fff"],
html body div[style*="background:white"],html body div[style*="background: white"],
html body div[style*="background-color:#fff"],html body div[style*="background-color: #fff"],
html body section[style*="background:#fff"],html body section[style*="background: #fff"],
html body section[style*="background:white"],html body article[style*="background:#fff"],
html body article[style*="background: #fff"],html body article[style*="background:white"],
html body aside[style*="background:#fff"],html body aside[style*="background:white"],
html body li[style*="background:#fff"],html body li[style*="background:white"]{background:#12161a!important;background-image:none!important;color:#e8edf2!important;border-color:#3a4249!important;box-shadow:none!important}
html body .majlis .q,html body .majlis h2,html body .majlis h3,html body .turn b,
html body .consensus b,html body .challenge b,html body .callout h2,html body .callout h3,
html body .band h2,html body .band h3,html body .place h3,html body .shop h3,
html body .look h3,html body .note h3,html body .toc h2,html body .toc h3{color:#ffffff!important}
html body .majlis p,html body .majlis li,html body .turn p,html body .callout p,
html body .callout li,html body .band p,html body .band li,html body .place p,
html body .shop p,html body .look p,html body .note p,html body .empty,
html body .disclaimer,html body .dir p,html body .dir li,html body .f-nl p,
html body .form p,html body .contact-form p,html body .msg{color:#dfe5ea!important}
html body .majlis .p-sub,html body .turn .cite,html body .majlis small,
html body .turn small,html body .callout small,html body .place small,
html body .shop small{color:#aeb8c2!important}
html body .majlis a,html body .turn a,html body .callout a,html body .band a,
html body .place a,html body .shop a,html body .toc a,html body .dir a{color:#ffffff!important}
html body .af,html body .bd,html body .ei,html body .nb-count,
html body .r-Good,html body .r-Outstanding,html body .r-VeryGood,html body .r-Weak,
html body .r-VeryWeak,html body .r-none,html body .s-mixed,html body .s-np,html body .s-offplan,
html body .s-planned,html body .key i{background:#161a1f!important;background-image:none!important;color:#e8edf2!important;border:1px solid #3a4249!important}
html body .skip,html body .skip:focus{background:#161a1f!important;color:#ffffff!important}
html body .eyebrow::before{background:#c0c6ce!important}

/* Ghost pill/inline sweep 2026-12-31 (Perez): advertise white pills (.tags li,
   .lead-cats li) + every remaining tag/chip/pill list and inline white/light
   background network-wide goes dark with light readable text. Design-only,
   appended after the white-card sweep. */
html body .tags li,html body .tags a,html body ul.tags>*,html body [class*="tags"] li,
html body [class*="tags"] a,html body .lead-cats li,html body .lead-cats a,
html body [class*="lead-cat"] li,html body .segments li,html body [class*="segment"] li,
html body .choices label,html body .mk .tags li,html body .mk .lead-cats li,
html body .mk .choices label,html body .chips>*,html body [class*="chips"]>*,
html body .pills>*,html body [class*="pills"]>*,html body .badges>*,
html body [class*="badges"]>*,html body .mk .kpi,html body .mk .status,html body .mk .label,
html body .mk form.mk-form,html body .mk .msg.err{background:#161a1f!important;background-image:none!important;color:#e8edf2!important;border:1px solid #3a4249!important;box-shadow:none!important}
html body .tags li *,html body .lead-cats li *,html body .choices label *,
html body .chips>* *,html body .pills>* *,html body .mk .kpi *,
html body .mk .status *{color:#e8edf2!important}
html body .mk .kpi b,html body .mk .status h2{color:#ffffff!important}
html body .mk .kpi>span,html body .mk .kpi b.pending{color:#aeb8c2!important}
html body .tags a:hover,html body .lead-cats a:hover,html body .chips a:hover,
html body .pills a:hover{background:#232a31!important;color:#ffffff!important;border-color:#5a6570!important}
/* Inline white/light backgrounds on any element (span/a/li/p/td/button/pre/code
   included, not only div/section): dark bg + light text. Images, iframes,
   canvas, svg and the gold vault CTA keep their own colours. */
html body [style*="background:#fff"]:not(img):not(iframe):not(canvas):not(svg):not([href*="#vault"]),
html body [style*="background: #fff"]:not(img):not(iframe):not(canvas):not(svg):not([href*="#vault"]),
html body [style*="background:#ffffff"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background: #ffffff"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background:white"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background: white"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background-color:#fff"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background-color: #fff"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background-color:white"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background-color: white"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background:#f8fafc"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background: #f8fafc"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background:#f1f5f9"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background:#f5f5f5"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background:#fafafa"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background:#fef"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background-color:#f8fafc"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background-color:#f1f5f9"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background-color:#f5f5f5"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background:rgb(255"]:not(img):not(iframe):not(canvas):not(svg),
html body [style*="background-color:rgb(255"]:not(img):not(iframe):not(canvas):not(svg){background:#161a1f!important;background-image:none!important;color:#e8edf2!important;border-color:#3a4249!important;box-shadow:none!important}
html body [style*="background:#fff"] *,html body [style*="background:white"] *,
html body [style*="background:#f8fafc"] *{color:#e8edf2!important}
'''

def apply_ghost_black_sweep(root):
    """Perez 2026-12-31: black Ghost design (black/silver/white) on ALL pages.
    Design-only: injects one shared <style id="ghost-black"> before </head>,
    idempotent, runs last at deploy so it overrides atlas/mobile/inline styles.
    No content, href, SEO/meta, Analytics or form changes."""
    import os as _os, re as _re
    _style = '<style id="ghost-black">' + GHOST_BLACK_CSS + '</style>'
    for _base, _dirs, _files in _os.walk(root):
        _dirs[:] = [d for d in _dirs if d not in (".git", ".github", "notrack", "node_modules", "ghost")]
        for _name in _files:
            if not _name.endswith(".html") or _name.startswith("google"):
                continue
            _fp = _os.path.join(_base, _name)
            _h = open(_fp, encoding="utf-8", errors="replace").read()
            if "</head>" not in _h:
                continue
            _nh = _re.sub(r'<style id="ghost-black">.*?</style>', "", _h, flags=_re.S)
            _nh = _nh.replace("</head>", _style + "</head>", 1)
            if _nh != _h:
                open(_fp, "w", encoding="utf-8").write(_nh)


DOMAIN = "infinitle.com"
LANGS = [
    ("en", "EN", "English"),
    ("ar", "عربي", "العربية"),
    ("fr", "FR", "Français"),
    ("tr", "TR", "Türkçe"),
    ("ckb", "کوردی", "کوردی (سۆرانی)"),
]
NETWORK_DOMAINS = (
    "dubaiite.com", "elites.ae", "internationalschools.ae", "gulfproperty.ae",
    "finedining.ae", "uaefz.ae", "antiaging.ae", "surgeons.ae", "oldmoney.ae",
    "dubaimesh.com", "dubaiboutiques.com", "dubaiguidelines.com", "robos.ae",
    "embodied.ae", "synth.ae", "ai1.ae", "arabcamelracing.com", "middleeastagent.com",
)
SKIP_TAGS = {"script", "style", "svg", "noscript", "code", "pre"}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
TRANS_ATTRS = {"title", "alt", "placeholder", "aria-label"}
ASSET_PREFIXES = ("assets/", "favicon", "network.json", "ghost/", "vault/")

FOUNDER_COPY = {
    "fr": {
        "eyebrow": "Fondateur et équipe",
        "role": "PDG et Fondateur · Infinitle",
        "bio": "Entrepreneur en série · Parcours en philosophie et finance · 48 ans.",
        "team": "Équipe : à annoncer après la levée de fonds pré-amorçage (pre-seed).",
    },
    "tr": {
        "eyebrow": "Kurucu ve Ekip",
        "role": "CEO ve Kurucu · Infinitle",
        "bio": "Seri girişimci · Felsefe ve finans geçmişi · 48 yaşında.",
        "team": "Ekip: pre-seed yatırım turunun ardından açıklanacaktır.",
    },
    "ckb": {
        "eyebrow": "دامەزرێنەر و تیم",
        "role": "بەڕێوەبەری جێبەجێکار و دامەزرێنەر · Infinitle",
        "bio": "کارسازێکی بەردەوام · پاشخانی فەلسەفە و دارایی · ٤٨ ساڵ.",
        "team": "تیم: دوای قۆناغی وەبەرهێنانی پێش-سەرەتایی (Pre-seed) ڕادەگەیەنرێت.",
    },
}

def _key(s):
    return hashlib.md5(re.sub(r"\s+", " ", s).strip().encode("utf-8")).hexdigest()[:12]

def _tr(s, tr_map):
    if not s or not s.strip():
        return s
    m = re.match(r"^(\s*)(.*?)(\s*)$", s, re.S)
    lead, core, trail = m.group(1), m.group(2), m.group(3)
    k = _key(core)
    return (lead + tr_map[k] + trail) if k in tr_map else s

def _rewrite_url(val, lang):
    if not val:
        return val
    v = val.strip()
    if v.startswith(("mailto:", "tel:", "javascript:", "data:", "#")):
        return val
    if v.startswith(("http://", "https://")):
        for d in NETWORK_DOMAINS:
            pref = f"https://{d}/"
            if v == pref:
                return f"https://{d}/{lang}/"
            if d == "middleeastagent.com" and v.startswith(pref) and not any(v.startswith(pref + lp + "/") for lp in ("ar", "fr", "tr", "ckb", "assets")):
                return pref + lang + "/" + v[len(pref):]
        return val
    if v.startswith(ASSET_PREFIXES):
        return "../" + v
    if v.startswith("/") and not v.startswith(("//", "/assets/", "/ar/", "/fr/", "/tr/", "/ckb/", "/favicon", "/notrack/", "/network.json")):
        return f"/{lang}" + v
    return val

class _InfTranslator(HTMLParser):
    def __init__(self, tr_map, lang):
        super().__init__(convert_charrefs=True)
        self.tr_map = tr_map
        self.lang = lang
        self.skip_depth = 0
        self.out = []

    def _fmt_attrs(self, tag, attrs):
        t = tag.lower()
        d = {k.lower(): (v if v is not None else "") for k, v in attrs}
        is_meta = t == "meta" and (
            d.get("name", "").lower() in ("description", "keywords")
            or d.get("property", "").lower() in ("og:title", "og:description", "twitter:title", "twitter:description")
        )
        parts = []
        for k, v in attrs:
            kl = k.lower()
            if v is None:
                parts.append(k)
                continue
            val = html.unescape(v)
            if t == "html" and kl == "lang":
                val = self.lang
            elif t == "html" and kl == "dir":
                val = "rtl" if self.lang in ("ar", "ckb") else "ltr"
            elif is_meta and kl == "content":
                val = _tr(val, self.tr_map)
            elif kl in TRANS_ATTRS:
                val = _tr(val, self.tr_map)
            elif kl in ("href", "src", "srcset", "poster"):
                if kl == "srcset":
                    val = ", ".join((("../" + p.strip()) if p.strip().startswith("assets/") else p.strip()) for p in val.split(","))
                else:
                    val = _rewrite_url(val, self.lang)
            parts.append(f'{k}="{html.escape(val, quote=True)}"')
        return (" " + " ".join(parts)) if parts else ""

    def handle_starttag(self, tag, attrs):
        if tag.lower() in SKIP_TAGS:
            self.skip_depth += 1
        self.out.append(f"<{tag}{self._fmt_attrs(tag, attrs)}>")

    def handle_startendtag(self, tag, attrs):
        self.out.append(f"<{tag}{self._fmt_attrs(tag, attrs)}/>")

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in SKIP_TAGS and self.skip_depth > 0:
            self.skip_depth -= 1
        if t not in VOID_TAGS:
            self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if self.skip_depth > 0:
            self.out.append(data)
        else:
            self.out.append(html.escape(_tr(data, self.tr_map), quote=False))

    def handle_comment(self, data):
        self.out.append(f"<!--{data}-->")

    def handle_decl(self, decl):
        self.out.append(f"<!{decl}>")

def build_lang_switch(page, cur_lang):
    sub_url = "" if page == "index.html" else page
    parts = []
    for lc, label, title in LANGS:
        if lc == cur_lang:
            parts.append(f'<span lang="{lc}" aria-current="true">{label}</span>')
        else:
            href = ("/" + sub_url) if lc == "en" else (f"/{lc}/" + sub_url)
            if lc != "en" and not os.path.exists(os.path.join(ROOT, lc, page)):
                href = f"/{lc}/"
            parts.append(f'<a href="{href}" hreflang="{lc}" lang="{lc}" title="{title}">{label}</a>')
    return '<div class="lang-switch" translate="no">' + '<span class="sep">|</span>'.join(parts) + '</div>'

def build_hreflangs(page):
    sub_url = "" if page == "index.html" else page
    tags = []
    for lc, _, _ in LANGS:
        if lc == "en" or os.path.exists(os.path.join(ROOT, lc, page)):
            href = f"https://{DOMAIN}/" + ("" if lc == "en" else f"{lc}/") + sub_url
            tags.append(f'<link rel="alternate" hreflang="{lc}" href="{href}">')
    tags.append(f'<link rel="alternate" hreflang="x-default" href="https://{DOMAIN}/{sub_url}">')
    return "".join(tags)

def patch_page(path, page, lang):
    h = open(path, encoding="utf-8", errors="replace").read()
    sub_url = "" if page == "index.html" else page
    canon = f"https://{DOMAIN}/" + ("" if lang == "en" else f"{lang}/") + sub_url
    h = re.sub(r'<link[^>]+rel=["\']alternate["\'][^>]+hreflang=[^>]*>', "", h, flags=re.I)
    h = re.sub(r'<link[^>]+rel=["\']canonical["\'][^>]*>', f'<link rel="canonical" href="{canon}">' + build_hreflangs(page), h, count=1, flags=re.I)
    h = re.sub(r'<meta[^>]+property=["\']og:url["\'][^>]*>', f'<meta property="og:url" content="{canon}">', h, flags=re.I)
    h = re.sub(r'<div class="lang-switch"[^>]*>.*?</div>', build_lang_switch(page, lang), h, flags=re.S | re.I)
    if lang in ("ar", "ckb") and "Noto+Sans+Arabic" not in h:
        font = '<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Arabic:wght@400;500;600;700&display=swap" rel="stylesheet"><style>body{font-family:"Noto Sans Arabic",Sora,system-ui,sans-serif}</style>'
        h = h.replace("</head>", font + "\n</head>", 1)
    if lang in ("fr", "tr", "ckb"):
        h = h.replace('id="agent-app"', f'id="agent-app" data-lang="{lang}" data-search-base="../assets/search"', 1)
        h = re.sub(r'(<input[^>]+name="language"[^>]+value=")[^"]*(")', rf'\g<1>{lang}\g<2>', h)
    open(path, "w", encoding="utf-8").write(h)

def apply_dataset_licenses(root):
    """Apply the approved CC BY-NC 4.0 license to Dataset markup and add a visible notice."""
    import hashlib as _hashlib, html as _html, json as _json, os as _os, re as _re, sys as _sys

    license_url = "https://creativecommons.org/licenses/by-nc/4.0/"
    en_notice = "Data compilation licensed {license}: free to reuse with credit and a link for non-commercial use; commercial use requires permission. Third-party sources cited remain under their own terms."
    en_business = "For commercial use, contact us through our {partners}."
    en_partners = "partners page"
    ar_values = {
        en_notice: "مجموعة البيانات مرخّصة بموجب {license}: يمكن إعادة استخدامها مجاناً لأغراض غير تجارية مع ذكر المصدر وإضافة رابط؛ ويتطلب الاستخدام التجاري الحصول على إذن. تبقى مصادر الأطراف الثالثة المذكورة خاضعة لشروطها الخاصة.",
        en_business: "للاستخدام التجاري، تواصلوا معنا عبر {partners}.",
        en_partners: "صفحة الشركاء",
    }
    cache = {}

    def translated(text, lang):
        if lang == "en":
            return text
        if lang == "ar":
            return ar_values[text]
        if lang not in cache:
            script_dir = _os.path.join(root, ".github", "scripts")
            path = _os.path.join(script_dir, "i18n", lang + ".json")
            if _os.path.isfile(path):
                with open(path, encoding="utf-8") as f:
                    cache[lang] = _json.load(f)
            elif _os.path.isfile(_os.path.join(script_dir, "mea_i18n.py")):
                if script_dir not in _sys.path:
                    _sys.path.insert(0, script_dir)
                from mea_i18n import DATA_LICENSE_I18N
                cache[lang] = DATA_LICENSE_I18N[lang]
            else:
                raise SystemExit("BUILD CHECK FAILED: missing dataset license translations for " + lang)
        key = _hashlib.md5(_re.sub(r"\s+", " ", text).strip().encode("utf-8")).hexdigest()[:12]
        if key not in cache[lang]:
            raise SystemExit("BUILD CHECK FAILED: missing dataset license translation for " + lang + ": " + text)
        return cache[lang][key]

    def reject_constant(value):
        raise ValueError("nonstandard JSON constant " + value)

    def add_license(obj):
        changed = False
        found = False
        if isinstance(obj, dict):
            kind = obj.get("@type")
            if kind == "Dataset" or (isinstance(kind, list) and "Dataset" in kind):
                found = True
                if obj.get("license") != license_url:
                    obj["license"] = license_url
                    changed = True
            children = obj.values()
        elif isinstance(obj, list):
            children = obj
        else:
            children = []
        for child in children:
            c, f = add_license(child)
            changed = changed or c
            found = found or f
        return changed, found

    script_re = _re.compile(r'(<script\b[^>]*\bld\+json[^>]*>)(.*?)(<\/script\s*>)', _re.I | _re.S)
    notice_re = _re.compile(r'<p class="inf-data-license"[^>]*>.*?</p>\n?', _re.S)

    for base, dirs, files in _os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", ".github", "node_modules", "notrack")]
        for name in files:
            if not name.endswith(".html"):
                continue
            path = _os.path.join(base, name)
            rel = _os.path.relpath(path, root).replace(_os.sep, "/")
            with open(path, encoding="utf-8") as f:
                original = f.read()
            has_dataset = [False]

            def replace_script(m):
                try:
                    data = _json.loads(m.group(2), parse_constant=reject_constant)
                except ValueError as exc:
                    raise SystemExit("BUILD CHECK FAILED: invalid JSON-LD in " + rel + ": " + str(exc))
                changed, found = add_license(data)
                has_dataset[0] = has_dataset[0] or found
                if not changed:
                    return m.group(0)
                encoded = _json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
                _json.loads(encoded, parse_constant=reject_constant)
                return m.group(1) + encoded + m.group(3)

            h = script_re.sub(replace_script, original)
            sub = rel
            for lc in ("ar", "fr", "tr", "ckb"):
                if rel.startswith(lc + "/"):
                    sub = rel[len(lc) + 1:]
                    break
            cname = _os.path.join(root, "CNAME")
            domain = ""
            if _os.path.isfile(cname):
                with open(cname, encoding="utf-8") as f:
                    domain = f.read().strip()
            extra = (
                (domain == "middleeastagent.com" and sub == "data.html")
                or (domain == "infinitle.com" and sub in ("editorial-policy.html", "indices.html"))
            )
            if has_dataset[0] or extra:
                lm = _re.search(r'<html\b[^>]*\blang=["\']([^"\']+)', h, _re.I)
                lang = lm.group(1).lower().split("-")[0] if lm else "en"
                if lang not in ("en", "ar", "fr", "tr", "ckb"):
                    raise SystemExit("BUILD CHECK FAILED: unsupported language in " + rel)
                lic = '<a href="' + license_url + '" rel="license noopener" target="_blank" dir="ltr">CC BY-NC 4.0</a>'
                partner_url = "https://infinitle.com/" + ("" if lang == "en" else lang + "/") + "partners.html"
                partner = '<a href="' + partner_url + '">' + _html.escape(translated(en_partners, lang), quote=False) + "</a>"
                text = _html.escape(translated(en_notice, lang), quote=False).replace("{license}", lic)
                business = _html.escape(translated(en_business, lang), quote=False).replace("{partners}", partner)
                notice = '<p class="inf-data-license" style="margin:16px 0;font-size:14px;line-height:1.6">' + text + " " + business + "</p>\n"
                h = notice_re.sub("", h)
                if '<div class="data-grid2">' in h:
                    h = h.replace('<div class="data-grid2">', notice + '<div class="data-grid2">', 1)
                elif domain == "middleeastagent.com" and "</table></div>" in h:
                    h = h.replace("</table></div>", "</table></div>" + notice, 1)
                elif domain == "infinitle.com" and sub == "editorial-policy.html" and "</div>\n</div></main>" in h:
                    h = h.replace("</div>\n</div></main>", notice + "</div>\n</div></main>", 1)
                elif "</main>" in h:
                    if domain == "infinitle.com" and "</div></main>" in h:
                        h = h.replace("</div></main>", notice + "</div></main>", 1)
                    else:
                        h = h.replace("</main>", notice + "</main>", 1)
                else:
                    raise SystemExit("BUILD CHECK FAILED: no place for dataset license notice in " + rel)
            if h != original:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(h)


def sync_translated_index_figures(root):
    import sys
    tools = os.path.join(root, "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from sync_network_stats import render_all_index_figures
    render_all_index_figures(root)


def ensure_hub_chrome(root):
    """Ensure every hub page has the network footer, agent logo, languages and search."""
    import json as _json
    import re as _re
    from pathlib import Path as _Path
    root = _Path(root)
    stats = _json.loads((root / "assets/data/network-stats.json").read_text(encoding="utf-8"))
    domains = ["infinitle.com"] + [x["domain"] for x in stats["sites"]]
    labels = {"en": "EN", "ar": "عربي", "fr": "FR", "tr": "TR", "ckb": "کوردی"}
    network_labels = {"en": "Infinitle network", "ar": "شبكة إنفينيتل", "fr": "Réseau Infinitle", "tr": "Infinitle ağı", "ckb": "تۆڕی Infinitle"}
    language_labels = {"en": "Languages", "ar": "اللغات", "fr": "Langues", "tr": "Diller", "ckb": "زمانەکان"}

    for lang in labels:
        base = root if lang == "en" else root / lang
        for path in sorted(base.glob("*.html")):
            if path.name.startswith("google"):
                continue
            h = path.read_text(encoding="utf-8")
            original = h
            prefix = "" if lang == "en" else "/" + lang
            home = prefix + "/"

            if not _re.search(r'class="(?:langs|lang-switch)"', h):
                links = []
                for lc, label in labels.items():
                    page = "" if path.name in ("index.html", "404.html") else path.name
                    target = root / ("" if lc == "en" else lc) / (page or "index.html")
                    if not target.exists():
                        page = ""
                    href = ("" if lc == "en" else "/" + lc) + "/" + page
                    current = ' aria-current="page"' if lc == lang else ""
                    links.append('<a href="' + href + '" hreflang="' + lc + '" lang="' + lc + '"' + current + '>' + label + '</a>')
                switch = ('<nav class="langs" aria-label="' + language_labels[lang] +
                          '" translate="no" style="display:flex;flex-wrap:wrap;gap:12px;padding:12px 20px">' +
                          "".join(links) + "</nav>")
                h = _re.sub(r'(<body\b[^>]*>)', lambda m: m.group(1) + switch, h, count=1, flags=_re.I)

            logo = ('<a class="inf-agent-footer-logo" href="' + home + '#agent" translate="no" '
                    'style="display:inline-flex;align-items:center;gap:8px;margin:0 0 12px;color:inherit;text-decoration:none;font-weight:600">'
                    '<img src="/assets/img/mark.svg" alt="Infinitle Agent" width="36" height="29">'
                    '<span>Infinitle Agent</span></a>')

            # Languages each network domain actually publishes (from sitemap counts); westasia.ai is English-only.
            domain_langs = {}
            for x in stats["sites"]:
                by_lang = x.get("sitemap_pages") if isinstance(x.get("sitemap_pages"), dict) else {}
                domain_langs[x["domain"]] = {lc for lc in labels if lc == "en" or by_lang.get(lc, 0)}

            def network():
                items = []
                for domain in domains:
                    if domain == "infinitle.com":
                        items.append('<li><span class="inf-net-current" aria-current="page">infinitle.com</span></li>')
                    else:
                        has_lang = lang == "en" or lang in domain_langs.get(domain, set(labels))
                        href = "https://" + domain + "/" + ("" if not has_lang or lang == "en" else lang + "/")
                        items.append('<li><a href="' + href + '" dir="ltr">' + domain + '</a></li>')
                items.append('<li><a href="https://ghost.infinitle.com/preview.html" dir="ltr"><img src="/assets/img/ghost-logo.svg?v=20261231" alt="" width="20" height="20" style="vertical-align:-4px;border-radius:5px;background:#000"> ghost.infinitle.com</a></li>')
                return ('<nav class="inf-net" aria-label="' + network_labels[lang] + '"><ul class="inf-net-list" '
                        'style="display:flex;flex-wrap:wrap;gap:8px 16px;list-style:none;padding:0">' +
                        "".join(items) + "</ul></nav>")

            if '<ul class="inf-net-list">' in h:
                h = _re.sub(r'<ul class="inf-net-list">.*?</ul>', _re.search(r'<ul class="inf-net-list".*?</ul>', network(), _re.S).group(0), h, count=1, flags=_re.S)
            if '<ul class="inf-net-list">' not in h:
                footer = ('<footer class="inf-added-footer" style="padding:24px 20px;border-top:1px solid rgba(127,127,127,.35)">'
                          + logo + network() + "</footer>")
                h = h.replace("</body>", footer + "</body>", 1)
            else:
                fm = _re.search(r'<footer\b[^>]*>.*?</footer>', h, _re.S | _re.I)
                footer_text = fm.group(0) if fm else ""
                if "inf-agent-footer-logo" not in h and "assets/img/logo.svg" not in footer_text and "assets/img/mark.svg" not in footer_text:
                    h = h.replace('<ul class="inf-net-list">', logo + '<ul class="inf-net-list">', 1)

            # Published-pages footer line, refreshed from canonical stats
            # (sync_network_stats.py ran before this script at deploy time).
            _cov_templates = {
                "en": "Published sitemap pages: {hub} \u00b7 Network: {network} sitemap pages \u00b7 {indexed} pages in agent search \u00b7 Measured {date}",
                "ar": "\u0635\u0641\u062d\u0627\u062a \u062e\u0631\u064a\u0637\u0629 \u0627\u0644\u0645\u0648\u0642\u0639 \u0627\u0644\u0645\u0646\u0634\u0648\u0631\u0629: {hub} \u00b7 \u0627\u0644\u0634\u0628\u0643\u0629: {network} \u0635\u0641\u062d\u0629 \u0641\u064a \u062e\u0631\u0627\u0626\u0637 \u0627\u0644\u0645\u0648\u0627\u0642\u0639 \u00b7 {indexed} \u0635\u0641\u062d\u0629 \u0641\u064a \u0628\u062d\u062b \u0627\u0644\u0648\u0643\u064a\u0644 \u00b7 \u0642\u064a\u0627\u0633 {date}",
                "fr": "Pages de sitemap publi\u00e9es : {hub} \u00b7 R\u00e9seau : {network} pages de sitemap \u00b7 {indexed} pages dans la recherche agent \u00b7 Mesur\u00e9 le {date}",
                "tr": "Yay\u0131nlanan site haritas\u0131 sayfalar\u0131: {hub} \u00b7 A\u011f: {network} site haritas\u0131 sayfas\u0131 \u00b7 arac\u0131 aramas\u0131nda {indexed} sayfa \u00b7 \u00d6l\u00e7\u00fcm {date}",
                "ckb": "\u067e\u06d5\u0695\u06d5 \u0628\u06b5\u0627\u0648\u06a9\u0631\u0627\u0648\u06d5\u06a9\u0627\u0646\u06cc \u0646\u06d5\u062e\u0634\u06d5\u06cc \u0633\u0627\u06cc\u062a: {hub} \u00b7 \u062a\u06c6\u0695: {network} \u067e\u06d5\u0695\u06d5\u06cc \u0646\u06d5\u062e\u0634\u06d5\u06cc \u0633\u0627\u06cc\u062a \u00b7 {indexed} \u067e\u06d5\u0695\u06d5 \u0644\u06d5 \u06af\u06d5\u0695\u0627\u0646\u06cc \u0628\u0631\u06cc\u06a9\u0627\u0631\u062f\u0627 \u00b7 \u067e\u06ce\u0648\u0627\u0646\u06d5 {date}",
            }
            _cov_text = _cov_templates.get(lang, _cov_templates["en"]).format(
                hub="{:,}".format(stats["sitemap_pages"]["hub_infinitle"]["total"]),
                network="{:,}".format(stats["sitemap_pages"]["all_20_domains"]["total"]),
                indexed="{:,}".format(stats["search_index"]["total_pages_all_languages"]),
                date=stats["measured_date"],
            )
            _cov = ('<div class="f-coverage" style="font-size:12px;color:var(--muted,#64748b);margin-top:8px">'
                    + _cov_text + '</div>')
            if "f-coverage" in h:
                h = _re.sub(r'<div class="f-coverage"[^>]*>.*?</div>', _cov, h, count=1, flags=_re.S)
            elif "</footer>" in h:
                h = h.replace("</footer>", _cov + "</footer>", 1)

            # Ghost preview: generator-surviving hero (homepage) + footer link (every hub page)
            _ghost_labels = {"en": "Ghost (private beta)", "ar": "Ghost (\u0646\u0633\u062e\u0629 \u062a\u062c\u0631\u064a\u0628\u064a\u0629 \u062e\u0627\u0635\u0629)", "fr": "Ghost (b\u00eata priv\u00e9e)", "tr": "Ghost (\u00f6zel beta)", "ckb": "Ghost (\u0648\u06d5\u0634\u0627\u0646\u06cc \u062a\u0627\u0642\u06cc\u06a9\u0631\u062f\u0646\u06d5\u0648\u06d5\u06cc \u062a\u0627\u06cc\u0628\u06d5\u062a)"}
            _gl = _ghost_labels.get(lang, _ghost_labels["en"])
            if "ghost.infinitle.com/preview.html" not in h and "ghost/preview.html" not in h.split("</footer>")[0].split("<footer")[-1]:
                _glink = '<p style="padding:0 20px 12px"><a href="https://ghost.infinitle.com/preview.html" style="font-weight:800"><img src="/assets/img/ghost-logo.svg?v=20261231" alt="" width="20" height="20" style="vertical-align:-4px;border-radius:5px;background:#000"> ' + _gl + '</a></p>'
                if "</footer>" in h:
                    h = h.replace("</footer>", _glink + "</footer>", 1)
            if path.name == "index.html" and "Ghost (private beta)" not in h and "Ghost" not in h.split('class="cta-row"')[1].split("</div>")[0] if 'class="cta-row"' in h else False:
                _gbtn = '<a class="btn" style="background:#05070d;color:#e8eefc!important;border:2px solid #7dd3fc;font-weight:800" href="https://ghost.infinitle.com/preview.html"><img src="/assets/img/ghost-logo.svg?v=20261231" alt="" width="20" height="20" style="vertical-align:-4px;border-radius:5px;background:#000"> Ghost (private beta)</a>'
                h = h.replace('<div class="cta-row">', '<div class="cta-row">' + _gbtn, 1)
            if path.name in ("plan.html", "compare.html"):
                h = h.replace('/assets/js/plan-engine.js?v=20261227-mk1', '/assets/js/plan-engine.js?v=20261227-r6')
                if lang != "en" and "assets/js/tools-i18n.js" not in h:
                    h = h.replace("</body>", '<script src="/assets/js/tools-i18n.js?v=20261227-r5" defer></script></body>', 1)
            if "infinitle-agent-widget.js" not in h and "agent-search.js" not in h:
                tag = ('<script defer src="https://infinitle.com/assets/js/infinitle-agent-widget.js?v=20261231-ghost2" '
                       'data-site="infinitle" data-lang="' + lang + '"></script>')
                h = h.replace("</body>", tag + "</body>", 1)
            h = h.replace('18 Infinitle sites glowing', '19 Infinitle sites glowing').replace('مواقع شبكة Infinitle الـ 18', 'مواقع شبكة Infinitle الـ 19').replace(' (فهرسة westasia.ai قيد الانتظار)', '').replace('مواقع إنفينيتل الـ 18', 'مواقع إنفينيتل الـ 19')
            h = h.replace('\U0001f47b ', '<img src="/assets/img/ghost-logo.svg?v=20261231" alt="" width="20" height="20" style="vertical-align:-4px;border-radius:5px;background:#000"> ').replace('\U0001f47b', '<img src="/assets/img/ghost-logo.svg?v=20261231" alt="" width="20" height="20" style="vertical-align:-4px;border-radius:5px;background:#000">')
            if h != original:
                path.write_text(h, encoding="utf-8")


def fix_root_only_paths(root):
    # Pages in a language folder that link to root-only folders (ghost/, vault/)
    # with a relative path resolve to /<lang>/ghost/... which does not exist.
    # Point them one level up instead. Runs last so later sweeps cannot undo it.
    import os as _os
    changed = []
    for lang in ("ar", "fr", "tr", "ckb"):
        d = _os.path.join(root, lang)
        if not _os.path.isdir(d):
            continue
        for name in sorted(_os.listdir(d)):
            if not name.endswith(".html"):
                continue
            fp = _os.path.join(d, name)
            h = open(fp, encoding="utf-8", errors="replace").read()
            nh = h
            for folder in ("ghost/", "vault/"):
                nh = nh.replace('href="' + folder, 'href="../' + folder)
                nh = nh.replace("fetch('" + folder, "fetch('../" + folder)
                nh = nh.replace('fetch("' + folder, 'fetch("../' + folder)
            if nh != h:
                open(fp, "w", encoding="utf-8").write(nh)
                changed.append(lang + "/" + name)
    if changed:
        print("infinitle.com: root-only relative paths fixed in", ", ".join(changed))
    return changed


def main():
    i18n_dir = os.path.join(ROOT, ".github", "scripts", "i18n")
    # EN-only pages (no machine-faked translations): excluded from FR/TR/CKB mirroring,
    # hreflang patching and sitemap auto-add. They carry their own honest hreflang.
    EN_ONLY_PAGES = {"agents.html"}
    en_pages = sorted(f for f in os.listdir(ROOT) if f.endswith(".html") and f != "404.html" and not f.startswith("google") and f not in EN_ONLY_PAGES)
    gen_langs = []
    for lang in ("fr", "tr", "ckb"):
        jp = os.path.join(i18n_dir, f"{lang}.json")
        if not os.path.exists(jp):
            continue
        tr_map = json.load(open(jp, encoding="utf-8"))
        os.makedirs(os.path.join(ROOT, lang), exist_ok=True)
        for page in en_pages:
            raw = open(os.path.join(ROOT, page), encoding="utf-8", errors="replace").read()
            tr = _InfTranslator(tr_map, lang)
            tr.feed(raw)
            tr.close()
            out_p = os.path.join(ROOT, lang, page)
            open(out_p, "w", encoding="utf-8").write("".join(tr.out))
        gen_langs.append(lang)

    # Patch all 5 languages (lang-switch, hreflang, canonical, fonts)
    total = 0
    for page in en_pages:
        patch_page(os.path.join(ROOT, page), page, "en")
        total += 1
        for lc in ("ar", "fr", "tr", "ckb"):
            p = os.path.join(ROOT, lc, page)
            if os.path.exists(p):
                patch_page(p, page, lc)
                total += 1

    import sys as _review_sys
    _review_dir = os.path.join(str(ROOT), ".github", "scripts")
    if _review_dir not in _review_sys.path:
        _review_sys.path.insert(0, _review_dir)
    from reviewed_translations import apply_reviewed_translations
    apply_reviewed_translations(ROOT)
    apply_dataset_licenses(ROOT)
    import sys as _proof_sys
    _proof_dir = os.path.join(str(ROOT), ".github", "scripts")
    if _proof_dir not in _proof_sys.path:
        _proof_sys.path.insert(0, _proof_dir)
    from dataset_proof import apply_dataset_proof
    apply_dataset_proof(ROOT)
    sync_translated_index_figures(ROOT)
    from spatial_build import apply_spatial
    apply_spatial(ROOT)
    ensure_hub_chrome(ROOT)

    from mobile_nav import apply_mobile_nav
    apply_mobile_nav(ROOT, "infinitle.com")

    # Update sitemap.xml (preserve measured_date lastmod from assets/data/network-stats.json)
    sm_p = os.path.join(ROOT, "sitemap.xml")
    _lm = "2026-12-27"
    _sp = os.path.join(ROOT, "assets", "data", "network-stats.json")
    if os.path.exists(_sp):
        try:
            _lm = json.load(open(_sp, encoding="utf-8")).get("measured_date", _lm)
        except Exception:
            pass
    if os.path.exists(sm_p):
        sm = open(sm_p, encoding="utf-8", errors="replace").read()
        existing = set(re.findall(r"<loc>(.*?)</loc>", sm))
        extra = []
        for lc in gen_langs:
            for page in en_pages:
                if os.path.exists(os.path.join(ROOT, lc, page)):
                    u = f"https://{DOMAIN}/{lc}/" + ("" if page == "index.html" else page)
                    if u not in existing:
                        existing.add(u)
                        extra.append(f"  <url><loc>{u}</loc></url>")
        if extra and "</urlset>" in sm:
            sm = sm.replace("</urlset>", "\n".join(extra) + "\n</urlset>", 1)
            open(sm_p, "w", encoding="utf-8").write(sm)
    import sys as _seo_sys
    _seo_dir = os.path.join(str(ROOT), ".github", "scripts")
    if _seo_dir not in _seo_sys.path:
        _seo_sys.path.insert(0, _seo_dir)
    from seo_indexing import apply_seo_indexing
    apply_seo_indexing(ROOT, "infinitle.com")

    apply_logo_removal_sweep(ROOT)
    apply_ghost_icons_sweep(ROOT)
    # Design A (Country Atlas) homepages, Perez-approved 2026-12-31.
    # Runs last so FR/TR/CKB mirrors generated above get the design in
    # their own language; idempotent, design-only, no href removed.
    import sys as _atlas_sys
    _atlas_dir = os.path.join(str(ROOT), ".github", "scripts")
    if _atlas_dir not in _atlas_sys.path:
        _atlas_sys.path.insert(0, _atlas_dir)
    from atlas_home import apply_atlas_home
    apply_atlas_home(ROOT)
    # Normalize Ghost labels to the private beta wording.
    _ghost_old_labels = {'Ghost preview — coming soon (Phase 2, up to 2 years)': 'Ghost (private beta)', 'Ghost — معاينة قريباً (المرحلة 2، حتى سنتين)': 'Ghost (نسخة تجريبية خاصة)', 'Ghost — aperçu, bientôt (Phase 2, jusqu’à 2 ans)': 'Ghost (bêta privée)', 'Ghost önizleme — yakında (Faz 2, 2 yıla kadar)': 'Ghost (özel beta)', 'Ghost — پێشبینین، بەم زووانە (قۆناغی 2، تا 2 ساڵ)': 'Ghost (وەشانی تاقیکردنەوەی تایبەت)', 'Ghost — coming soon': 'Ghost (private beta)', 'Ghost — قريباً': 'Ghost (نسخة تجريبية خاصة)', 'Ghost — bientôt': 'Ghost (bêta privée)', 'Ghost — yakında': 'Ghost (özel beta)', 'Ghost — بەم زووانە': 'Ghost (وەشانی تاقیکردنەوەی تایبەت)'}
    _ghost_kickers = {'en': 'Private friends beta', 'ar': 'نسخة تجريبية خاصة للأصدقاء', 'fr': 'Bêta privée pour les amis', 'tr': 'Arkadaşlara özel beta', 'ckb': 'وەشانی تاقیکردنەوەی تایبەت بۆ هاوڕێیان'}
    for _gb, _gd, _gf in os.walk(str(ROOT)):
        _gd[:] = [d for d in _gd if d not in (".git", ".github", "notrack", "node_modules", "ghost")]
        for _gn in _gf:
            if not _gn.endswith(".html") or _gn.startswith("google"):
                continue
            _gp = os.path.join(_gb, _gn)
            with open(_gp, encoding="utf-8", errors="replace") as _gfh:
                _gh = _gfh.read()
            _gn2 = _gh
            for _go, _gnew in _ghost_old_labels.items():
                _gn2 = _gn2.replace(_go, _gnew)
            _glm = re.search(r'<html[^>]*lang="([a-z]+)"', _gn2)
            _glang = _glm.group(1) if _glm else "en"
            _gn2 = _gn2.replace(">Coming soon · Phase 2 · up to 2 years<", ">" + _ghost_kickers.get(_glang, _ghost_kickers["en"]) + "<")
            if _gn2 != _gh:
                with open(_gp, "w", encoding="utf-8") as _gfh:
                    _gfh.write(_gn2)
    apply_ghost_black_sweep(ROOT)
    fix_root_only_paths(ROOT)
    print(f"infinitle.com: processed {total} pages across 5 languages.")

if __name__ == "__main__":
    main()
