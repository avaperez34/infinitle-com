/* Infinitle Agent — Shared Cross-Network Search Widget (static, non-AI, EN + AR + FR + TR + CKB) */
(function () {
  'use strict';

  if (window.__INFINITLE_AGENT_WIDGET__) return;
  window.__INFINITLE_AGENT_WIDGET__ = true;

  var HUB_ORIGIN = 'https://infinitle.com';
  var CSS_URL = HUB_ORIGIN + '/assets/css/infinitle-agent-widget.css';
  var SEARCH_BASE = HUB_ORIGIN + '/assets/search';

  var scriptEl = document.currentScript || (function () {
    var list = document.getElementsByTagName('script');
    for (var i = list.length - 1; i >= 0; i--) {
      if ((list[i].src || '').indexOf('infinitle-agent-widget.js') !== -1) return list[i];
    }
    return null;
  })();

  var SUPPORTED_LANGS = ['en', 'ar', 'fr', 'tr', 'ckb'];

  function normalizeLang(value) {
    var code = String(value || '').toLowerCase().replace(/_/g, '-').split('-')[0];
    return SUPPORTED_LANGS.indexOf(code) !== -1 ? code : 'en';
  }

  function detectLang() {
    var docLang = (document.documentElement.lang || '').trim();
    if (docLang) return normalizeLang(docLang);
    var attr = scriptEl && scriptEl.getAttribute('data-lang');
    if (attr) return normalizeLang(attr);
    var p = (location.pathname || '').toLowerCase();
    var first = p.split('/')[1] || '';
    if (SUPPORTED_LANGS.indexOf(first) !== -1) return first;
    if ((document.documentElement.dir || '').toLowerCase() === 'rtl') return 'ar';
    return 'en';
  }

  function detectSiteId() {
    var attr = scriptEl && scriptEl.getAttribute('data-site');
    if (attr) return attr.trim().toLowerCase();
    var h = (location.hostname || '').toLowerCase().replace(/^www\./, '');
    if (!h) return '';
    return h.split('.')[0];
  }

  function isHomepage() {
    var p = (location.pathname || '/').toLowerCase().replace(/\/+$/, '') || '/';
    return p === '/' || p === '/index.html' || /^\/(ar|fr|tr|ckb)(\/index\.html)?$/.test(p);
  }

  function langHubUrl(query) {
    var base = HUB_ORIGIN + (LANG === 'en' ? '/' : '/' + LANG + '/');
    return query ? (base + '?q=' + encodeURIComponent(query) + '#agent') : (base + '#agent');
  }

  // Analytics: send only language and result count, never the query text.
  var queryTrackers = Object.create(null);
  function flushQuery(ch) {
    try {
      var t = queryTrackers[ch];
      if (!t) return;
      clearTimeout(t.timer);
      t.timer = null;
      var p = t.pending;
      t.pending = null;
      if (!p || t.last === p.q) return;
      t.last = p.q;
      try { if (localStorage.getItem('infinitle_notrack') === '1') return; } catch (e) {}
      if (typeof window.gtag === 'function') {
        window.gtag('event', 'agent_query', { query_lang: p.lang, results_count: p.count });
      }
    } catch (e) {}
  }
  function queueQuery(ch, q, count, language) {
    try {
      var t = queryTrackers[ch] || (queryTrackers[ch] = { timer: null, pending: null, last: null });
      clearTimeout(t.timer);
      q = String(q || '').trim();
      if (!q) { t.pending = null; t.last = null; return; }
      t.pending = { q: q, count: count, lang: language };
      t.timer = setTimeout(function () { flushQuery(ch); }, 1200);
    } catch (e) {}
  }
  function cancelPendingQuery(ch) {
    try {
      var t = queryTrackers[ch];
      if (t) { clearTimeout(t.timer); t.pending = null; }
    } catch (e) {}
  }
  function flushAllQueries() {
    Object.keys(queryTrackers).forEach(flushQuery);
  }
  window.addEventListener('pagehide', flushAllQueries);
  document.addEventListener('click', function (e) {
    try {
      if (e.target && e.target.closest && e.target.closest('a[href]')) flushAllQueries();
    } catch (err) {}
  }, true);

  var LANG = detectLang();
  var IS_RTL = LANG === 'ar' || LANG === 'ckb';
  var INDEX_LANG = LANG;
  var SITE_ID = detectSiteId();
  var IS_HOME = isHomepage();

  var I18N = LANG === 'ar' ? {
    brandName: 'Infinitle Agent',
    brandSub: 'بحث مباشر اليوم؛ وكيل ذكاء اصطناعي قيد التطوير · 20 نطاقاً',
    placeholder: 'ابحث في جميع مواقع شبكة إنفينيتل (المدارس، الألماس، اليخوت، العقارات، الروبوتات…)',
    placeholderCompact: 'ابحث في شبكة إنفينيتل…',
    searchBtn: 'بحث',
    clearLabel: 'مسح البحث',
    closeBtn: 'إغلاق',
    tryLbl: 'جرّب:',
    chips: ['ألماس', 'مدارس دولية', 'يخوت', 'المناطق الحرة', 'مطاعم فاخرة', 'روبوتات', 'G42'],
    loading: 'جارٍ تحميل فهرس شبكة إنفينيتل…',
    error: 'تعذّر تحميل فهرس الشبكة. حاول مجدداً.',
    allSites: 'كل المواقع',
    thisSite: 'هذا الموقع',
    resultsCount: function (n, s) { return n + ' نتيجة عبر ' + s + (s === 1 ? ' موقع' : ' مواقع'); },
    resultsInSite: function (n, name) { return n + ' نتيجة في ' + name; },
    noResults: 'لا توجد نتائج مطابقة في الشبكة. جرّب كلمات أخرى.',
    showMore: 'عرض المزيد',
    openHub: 'فتح Infinitle Agent ↗',
    bridgeTitle: 'نتائج شبكة Infinitle Agent',
    readyMeta: function (docs, sites) { return 'مفهرس: ' + docs.toLocaleString('ar-EG') + ' صفحة عبر ' + sites + ' موقعاً'; }
  } : {
    brandName: 'Infinitle Agent',
    brandSub: 'Live network search today; AI agent in development · 20 domains',
    placeholder: 'Search the Infinitle network (schools, diamonds, superyachts, free zones, clinics, Middle East…)',
    placeholderCompact: 'Search the Infinitle network…',
    searchBtn: 'Search',
    clearLabel: 'Clear search',
    closeBtn: 'Close',
    tryLbl: 'Try:',
    chips: ['diamonds', 'international schools', 'superyachts', 'free zones', 'fine dining', 'robots', 'G42'],
    loading: 'Loading Infinitle network index…',
    error: 'Could not load the network index. Please try again.',
    allSites: 'All sites',
    thisSite: 'This site',
    resultsCount: function (n, s) { return n + (n === 1 ? ' result' : ' results') + ' across ' + s + (s === 1 ? ' site' : ' sites'); },
    resultsInSite: function (n, name) { return n + (n === 1 ? ' result' : ' results') + ' in ' + name; },
    noResults: 'No strong matches in the Infinitle network for this query. Infinitle covers the UAE, Gulf, and 12 Middle East countries — try one of the suggested topics.',
    showMore: 'Show more results',
    openHub: 'Open Infinitle Agent ↗',
    bridgeTitle: 'Infinitle Agent · Network results',
    readyMeta: function (docs, sites) { return 'Indexed: ' + docs.toLocaleString('en-US') + ' pages across ' + sites + ' sites'; }
  };

  var EXTRA_I18N = {
    fr: {
      brandName: 'Infinitle Agent',
      brandSub: 'Recherche directe aujourd’hui ; agent IA en développement · 20 domaines',
      placeholder: 'Rechercher dans le réseau Infinitle (écoles, restaurants, hôpitaux, immobilier…)',
      placeholderCompact: 'Rechercher dans le réseau Infinitle…',
      searchBtn: 'Rechercher',
      clearLabel: 'Effacer la recherche',
      closeBtn: 'Fermer',
      tryLbl: 'Essayez :',
      chips: ['écoles internationales', 'restaurants', 'hôpitaux', 'zones franches', 'immobilier', 'robots'],
      loading: 'Chargement de l’index du réseau Infinitle…',
      error: 'Impossible de charger l’index du réseau. Veuillez réessayer.',
      allSites: 'Tous les sites',
      thisSite: 'Ce site',
      resultsCount: function (n, s) { return n + (n === 1 ? ' résultat' : ' résultats') + ' sur ' + s + (s === 1 ? ' site' : ' sites'); },
      resultsInSite: function (n, name) { return n + (n === 1 ? ' résultat' : ' résultats') + ' sur ' + name; },
      noResults: 'Aucune page correspondante sur le réseau Infinitle. Essayez des termes plus généraux.',
      showMore: 'Afficher plus de résultats',
      openHub: 'Ouvrir Infinitle Agent ↗',
      bridgeTitle: 'Infinitle Agent · Résultats du réseau',
      readyMeta: function (docs, sites) { return 'Indexé : ' + docs.toLocaleString('fr-FR') + ' pages sur ' + sites + ' sites'; },
      englishResults: 'résultats en anglais inclus',
      badge: 'Infinitle — Membre du réseau Infinitle'
    },
    tr: {
      brandName: 'Infinitle Agent',
      brandSub: 'Bugün canlı ağ araması; yapay zekâ ajanı geliştiriliyor · 20 alan adı',
      placeholder: 'Infinitle ağında arayın (okullar, restoranlar, hastaneler, emlak…)',
      placeholderCompact: 'Infinitle ağında arayın…',
      searchBtn: 'Ara',
      clearLabel: 'Aramayı temizle',
      closeBtn: 'Kapat',
      tryLbl: 'Deneyin:',
      chips: ['uluslararası okullar', 'restoranlar', 'hastaneler', 'serbest bölgeler', 'emlak', 'robotlar'],
      loading: 'Infinitle ağ dizini yükleniyor…',
      error: 'Ağ dizini yüklenemedi. Lütfen tekrar deneyin.',
      allSites: 'Tüm siteler',
      thisSite: 'Bu site',
      resultsCount: function (n, s) { return s + ' sitede ' + n + ' sonuç'; },
      resultsInSite: function (n, name) { return name + ' sitesinde ' + n + ' sonuç'; },
      noResults: 'Infinitle ağında eşleşen sayfa bulunamadı. Daha genel terimler deneyin.',
      showMore: 'Daha fazla sonuç göster',
      openHub: 'Infinitle Agent’ı aç ↗',
      bridgeTitle: 'Infinitle Agent · Ağ sonuçları',
      readyMeta: function (docs, sites) { return 'Dizinde: ' + sites + ' sitede ' + docs.toLocaleString('tr-TR') + ' sayfa'; },
      englishResults: 'İngilizce sonuçlar dahil',
      badge: 'Infinitle — Infinitle ağının bir parçası'
    },
    ckb: {
      brandName: 'Infinitle Agent',
      brandSub: 'گەڕانی ڕاستەوخۆ ئەمڕۆ؛ بریکاری ژیریی دەستکرد لە پەرەپێداندایە · 20 دۆمەین',
      placeholder: 'لە هەموو ماڵپەڕەکانی Infinitle بگەڕێ (قوتابخانە، چێشتخانە، نەخۆشخانە، خانووبەرە…)',
      placeholderCompact: 'لە تۆڕی Infinitle بگەڕێ…',
      searchBtn: 'گەڕان',
      clearLabel: 'سڕینەوەی گەڕان',
      closeBtn: 'داخستن',
      tryLbl: 'تاقیکردنەوە:',
      chips: ['قوتابخانە', 'چێشتخانە', 'نەخۆشخانە', 'ناوچەی ئازاد', 'خانووبەرە', 'ڕۆبۆت'],
      loading: 'پێڕستی تۆڕی Infinitle بار دەکرێت…',
      error: 'نەتوانرا پێڕستی تۆڕ بار بکرێت. تکایە دووبارە هەوڵ بدەرەوە.',
      allSites: 'هەموو ماڵپەڕەکان',
      thisSite: 'ئەم ماڵپەڕە',
      resultsCount: function (n, s) { return n + ' ئەنجام لە ' + s + ' ماڵپەڕ'; },
      resultsInSite: function (n, name) { return n + ' ئەنجام لە ' + name; },
      noResults: 'هیچ پەڕەیەکی گونجاو لە تۆڕی Infinitle نەدۆزرایەوە. وشەی گشتگیرتر تاقی بکەرەوە.',
      showMore: 'پیشاندانی ئەنجامی زیاتر',
      openHub: 'کردنەوەی Infinitle Agent ↗',
      bridgeTitle: 'Infinitle Agent · ئەنجامەکانی تۆڕ',
      readyMeta: function (docs, sites) { return 'پێڕستکراو: ' + docs.toLocaleString('ckb') + ' پەڕە لە ' + sites + ' ماڵپەڕ'; },
      englishResults: 'ئەنجامی ئینگلیزیش لەخۆدەگرێت',
      badge: 'Infinitle — بەشێک لە تۆڕی Infinitle'
    }
  };
  if (EXTRA_I18N[LANG]) I18N = EXTRA_I18N[LANG];

  // Exact Infinitle infinity-loop mark from infinitle.com/assets/img/logo.svg
  var LOGO_SVG =
    '<svg class="iaw-logo-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 48" aria-hidden="true">' +
    '<defs><linearGradient id="iawG" x1="0" y1="0" x2="1" y2="0">' +
    '<stop offset="0" stop-color="#38E1FF"/><stop offset=".55" stop-color="#7FA8FF"/><stop offset="1" stop-color="#E8C26A"/>' +
    '</linearGradient></defs>' +
    '<path d="M56 24L55.83 25.69 55.35 27.31 54.57 28.79 53.54 30.09 52.31 31.17 50.95 32.02 49.5 32.63 48.01 33.01 46.52 33.18 45.05 33.16 43.62 32.98 42.26 32.67 40.95 32.23 39.71 31.71 38.54 31.1 37.43 30.43 36.37 29.72 35.37 28.96 34.41 28.17 33.48 27.36 32.59 26.54 31.71 25.7 30.85 24.85 30 24 29.15 23.15 28.29 22.3 27.41 21.46 26.52 20.64 25.59 19.83 24.63 19.04 23.63 18.28 22.57 17.57 21.46 16.9 20.29 16.29 19.05 15.77 17.74 15.33 16.38 15.02 14.95 14.84 13.48 14.82 11.99 14.99 10.5 15.37 9.05 15.98 7.69 16.83 6.46 17.91 5.43 19.21 4.65 20.69 4.17 22.31 4 24 4.17 25.69 4.65 27.31 5.43 28.79 6.46 30.09 7.69 31.17 9.05 32.02 10.5 32.63 11.99 33.01 13.48 33.18 14.95 33.16 16.38 32.98 17.74 32.67 19.05 32.23 20.29 31.71 21.46 31.1 22.57 30.43 23.63 29.72 24.63 28.96 25.59 28.17 26.52 27.36 27.41 26.54 28.29 25.7 29.15 24.85 30 24 30.85 23.15 31.71 22.3 32.59 21.46 33.48 20.64 34.41 19.83 35.37 19.04 36.37 18.28 37.43 17.57 38.54 16.9 39.71 16.29 40.95 15.77 42.26 15.33 43.62 15.02 45.05 14.84 46.52 14.82 48.01 14.99 49.5 15.37 50.95 15.98 52.31 16.83 53.54 17.91 54.57 19.21 55.35 20.69 55.83 22.31 56 24Z" fill="none" stroke="url(#iawG)" stroke-width="3.6" stroke-linejoin="round"/>' +
    '<rect x="27.4" y="21.4" width="5.2" height="5.2" rx="0.94" transform="rotate(45 30 24)" fill="#F2F6FF"/>' +
    '<rect x="53.79" y="21.79" width="4.42" height="4.42" rx="0.8" transform="rotate(45 56 24)" fill="#38E1FF"/>' +
    '<rect x="1.79" y="21.79" width="4.42" height="4.42" rx="0.8" transform="rotate(45 4 24)" fill="#E8C26A"/>' +
    '</svg>';

  function ensureCss() {
    var links = document.querySelectorAll('link[rel="stylesheet"]');
    for (var i = 0; i < links.length; i++) {
      if ((links[i].href || '').indexOf('infinitle-agent-widget.css') !== -1) return;
    }
    var l = document.createElement('link');
    l.rel = 'stylesheet';
    l.href = CSS_URL;
    document.head.appendChild(l);
  }

  var state = {
    loaded: false,
    loading: null,
    sites: [],
    siteByIdx: Object.create(null),
    currentSiteIdx: -1,
    docs: [],
    tokenMap: Object.create(null),
    vocab: [],
    activeSite: 'all',
    query: '',
    lastMatches: [],
    shown: 12
  };

  var DIACRITICS_AR = /[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]/g;
  var NON_WORD = /[^\p{L}\p{N}]+/gu;

  function normText(s) {
    if (!s) return '';
    var out = String(s).toLowerCase();
    if (out.normalize) out = out.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    if (LANG === 'tr') out = out.replace(/ı/g, 'i');
    if (LANG === 'fr') out = out.replace(/œ/g, 'oe').replace(/æ/g, 'ae');
    if (LANG === 'ckb') out = out.replace(/ي/g, 'ی').replace(/ك/g, 'ک');
    out = out.replace(DIACRITICS_AR, '')
      .replace(/[أإآٱ]/g, 'ا')
      .replace(/ة/g, 'ه')
      .replace(/ى/g, 'ي')
      .replace(/ؤ/g, 'و')
      .replace(/ئ/g, 'ي');
    return out;
  }

  function tokenize(s) {
    var n = normText(s);
    if (!n) return [];
    var parts = n.split(NON_WORD);
    var out = [];
    for (var i = 0; i < parts.length; i++) {
      if (parts[i].length >= 2) out.push(parts[i]);
    }
    return out;
  }

  function editDist(a, b, maxDist) {
    var la = a.length, lb = b.length;
    if (Math.abs(la - lb) > maxDist) return maxDist + 1;
    if (a === b) return 0;
    var prev = new Array(lb + 1);
    var curr = new Array(lb + 1);
    for (var j = 0; j <= lb; j++) prev[j] = j;
    for (var i = 1; i <= la; i++) {
      curr[0] = i;
      var rowMin = i;
      var ca = a.charCodeAt(i - 1);
      for (var j2 = 1; j2 <= lb; j2++) {
        var cost = ca === b.charCodeAt(j2 - 1) ? 0 : 1;
        var v = prev[j2] + 1;
        var ins = curr[j2 - 1] + 1;
        var sub = prev[j2 - 1] + cost;
        if (ins < v) v = ins;
        if (sub < v) v = sub;
        curr[j2] = v;
        if (v < rowMin) rowMin = v;
      }
      if (rowMin > maxDist) return maxDist + 1;
      var tmp = prev; prev = curr; curr = tmp;
    }
    return prev[lb];
  }

  function fetchIndex(lang) {
    return Promise.all([fetch(SEARCH_BASE + '/' + lang + '/index.json', { mode: 'cors' })
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      }), loadSchoolRanking(SEARCH_BASE)])
      .then(function (loaded) { return loaded[0]; });
  }

  function compileIndex(data) {
    var sites = data.sites || [];
    var siteByIdx = Object.create(null);
    var currentSiteIdx = -1;
    for (var s = 0; s < sites.length; s++) {
      var so = sites[s];
      siteByIdx[so.i] = so;
      if (SITE_ID && so.id === SITE_ID) currentSiteIdx = so.i;
    }
    var rawDocs = data.docs || [];
    var tokenMap = Object.create(null);
    var docs = new Array(rawDocs.length);
    for (var i = 0; i < rawDocs.length; i++) {
      var r = rawDocs[i];
      var nt = normText(r[2]);
      var nd = normText(r[3]);
      var nk = normText(r[4]);
      docs[i] = { i: i, s: r[0], u: r[1], t: r[2], d: r[3], k: r[4], nt: nt, nd: nd, nk: nk };
      var seen = Object.create(null);
      var toks = tokenize(nt + ' ' + nk + ' ' + nd);
      for (var j = 0; j < toks.length; j++) {
        var tk = toks[j];
        if (!seen[tk]) {
          seen[tk] = 1;
          if (!tokenMap[tk]) tokenMap[tk] = [];
          tokenMap[tk].push(i);
        }
      }
    }
    return { sites: sites, siteByIdx: siteByIdx, currentSiteIdx: currentSiteIdx, docs: docs, tokenMap: tokenMap, vocab: Object.keys(tokenMap) };
  }

  function ensureIndex() {
    if (state.loaded) return Promise.resolve();
    if (state.loading) return state.loading;
    var primary = fetchIndex(LANG);
    if (LANG !== 'en') {
      primary = primary.catch(function () {
        INDEX_LANG = 'en';
        return fetchIndex('en');
      });
    }
    state.loading = primary
      .then(function (data) {
        var compiled = compileIndex(data);
        for (var key in compiled) state[key] = compiled[key];
        state.loaded = true;
      })
      .catch(function (err) {
        state.loading = null;
        INDEX_LANG = LANG;
        throw err;
      });
    return state.loading;
  }

  var STOP_WORDS = Object.create(null);
  ('a an the in on of for to and or with at by from is are was were be been best top good how what where when why who which near me my list directory guide guides rated about into all more most find search show your our this that these ' +
   'في من على الي عن مع او و هل ما كيف اين افضل احسن دليل قائمه كل ' +
   'le la les de du des en dans pour par sur avec et ou un une au aux meilleur meilleurs ' +
   've veya ile icin da iyi bir bu rehber لە بۆ بە یان باشترین').split(' ').forEach(function (w) { if (w) STOP_WORDS[w] = 1; });
  var GEO_WORDS = Object.create(null);
  ('dubai uae emirates abu dhabi sharjah ajman ras khaimah fujairah umm quwain gulf gcc middle east mena khda adek spea dha doh ' +
   'دبي الامارات ابوظبي الشارقه الخليج الشرق الاوسط').split(' ').forEach(function (w) { if (w) GEO_WORDS[w] = 1; });
  var OUT_OF_SCOPE_CITIES = Object.create(null);
  ('paris london tokyo york berlin madrid rome sydney toronto chicago miami angeles singapore bangkok seoul moscow amsterdam barcelona milan lisbon zurich geneva vienna prague dublin munich frankfurt').split(' ').forEach(function (w) { if (w) OUT_OF_SCOPE_CITIES[w] = 1; });

  var PLACES = {
    dubai: { q: ['dubai','دبي','khda','dha'], urlGood: ['-dxb','/dubai','dxb-','dubai'], urlBad: ['-auh','-shj','-ajm','-fuj','-rak','-uaq','auh-','shj-','ajm-','fuj-','rak-','uaq-','/abu-dhabi','/sharjah','/ajman','/turkey/','/morocco/','/egypt/','/saudi-arabia/','/qatar/','/oman/','/kuwait/','/bahrain/','/jordan/','/lebanon/','/iraq/'], txtBad: ['abu dhabi','sharjah','ajman','fujairah','ras al khaimah','umm al quwain','turkey','morocco','riyadh','doha','jeddah'] },
    abudhabi: { q: ['abudhabi','dhabi','ابوظبي','adek','doh'], urlGood: ['-auh','auh-','abu-dhabi'], urlBad: ['-dxb','-shj','-ajm','-fuj','-rak','dxb-','shj-'], txtBad: ['dubai','sharjah','ajman','fujairah'] },
    sharjah: { q: ['sharjah','الشارقه','spea','sha'], urlGood: ['-shj','shj-','sharjah'], urlBad: ['-dxb','-auh','-ajm','-fuj','dxb-','auh-'], txtBad: ['dubai','abu dhabi','ajman','fujairah'] },
    uae: { q: ['uae','emirates','الامارات'], urlGood: ['.ae','/uae/','dubai','abu-dhabi','sharjah'], urlBad: ['/turkey/','/morocco/','/egypt/','/saudi-arabia/','/qatar/','/oman/','/kuwait/','/bahrain/','/jordan/','/lebanon/','/iraq/'], txtBad: ['turkey','morocco','egypt','saudi arabia','qatar','oman','kuwait','bahrain','jordan','lebanon','iraq'] }
  };

  function detectSpecificPlace(toks) {
    var keys = ['dubai', 'abudhabi', 'sharjah', 'uae'];
    var found = [];
    for (var i = 0; i < keys.length; i++) {
      var p = PLACES[keys[i]];
      for (var j = 0; j < toks.length; j++) {
        if (p.q.indexOf(toks[j]) !== -1) { found.push(p); break; }
      }
    }
    for (var k = 0; k < found.length; k++) if (found[k] !== PLACES.uae) return found[k];
    return found[0] || null;
  }

  function applyGeoRank(doc, sc, place, siteBase) {
    if (!place) return sc;
    var uLow = normText((siteBase || '') + (doc.u || ''));
    var tLow = doc.nt || '';
    var i;
    var isGoodUrl = false, isGoodTitle = false, isBadUrl = false, isBadTitle = false;
    for (i = 0; i < place.urlGood.length; i++) if (uLow.indexOf(place.urlGood[i]) !== -1) { isGoodUrl = true; break; }
    for (i = 0; i < place.q.length; i++) if (tLow.indexOf(place.q[i]) !== -1) { isGoodTitle = true; break; }
    for (i = 0; i < place.urlBad.length; i++) if (uLow.indexOf(place.urlBad[i]) !== -1) { isBadUrl = true; break; }
    if (!isGoodTitle) {
      for (i = 0; i < place.txtBad.length; i++) if (tLow.indexOf(place.txtBad[i]) !== -1) { isBadTitle = true; break; }
    }
    if (isBadUrl || isBadTitle) return sc * 0.08;
    if (isGoodUrl || isGoodTitle) return sc * 2.4;
    for (i = 0; i < place.q.length; i++) if ((doc.nd && doc.nd.indexOf(place.q[i]) !== -1) || (doc.nk && doc.nk.indexOf(place.q[i]) !== -1)) return sc * 1.35;
    return sc * 0.7;
  }

  function detectQueryLang(q, fallbackLang) {
    if (/[\u0600-\u06FF]/.test(q)) {
      if (/[پچژڤگکەۆێڵڕ]/.test(q)) return 'ckb';
      return 'ar';
    }
    return fallbackLang;
  }

  function expandToken(qTok) {
    var hits = [];
    if (state.tokenMap[qTok]) hits.push({ tok: qTok, w: 1.0 });
    var vocab = state.vocab;
    var qLen = qTok.length;
    var isAr = /[\u0600-\u06FF]/.test(qTok);
    for (var i = 0; i < vocab.length; i++) {
      var v = vocab[i];
      if (v === qTok) continue;
      if (isAr && qLen >= 3 && (v === 'ال' + qTok || v === 'وال' + qTok || v === 'لل' + qTok)) {
        hits.push({ tok: v, w: 0.92 });
      } else if (isAr && qLen >= 5 && qTok.indexOf('ال') === 0 && v === qTok.slice(2)) {
        hits.push({ tok: v, w: 0.90 });
      } else if ((qLen >= 4 || (isAr && qLen >= 3)) && v.indexOf(qTok) === 0 && v.length <= qLen + 4) {
        hits.push({ tok: v, w: 0.80 });
      } else if (qLen >= 5 && qTok.slice(-1) === 's' && v === qTok.slice(0, -1)) {
        hits.push({ tok: v, w: 0.92 });
      } else if (qLen >= 4 && v === qTok + 's') {
        hits.push({ tok: v, w: 0.92 });
      }
    }
    var docCount = 0;
    for (var h = 0; h < hits.length; h++) docCount += (state.tokenMap[hits[h].tok] || []).length;
    if (docCount < 5 && qLen >= 6) {
      for (var i2 = 0; i2 < vocab.length; i2++) {
        var v2 = vocab[i2];
        if (v2 === qTok || Math.abs(v2.length - qLen) > 1 || v2.charCodeAt(0) !== qTok.charCodeAt(0)) continue;
        if (editDist(qTok, v2, 1) === 1) hits.push({ tok: v2, w: 0.55 });
      }
    }
    return hits;
  }

  // Intent-to-site ranking: prefer the specialist site for clear topical queries.
  var INTENT_SITES = [
    { site: 'internationalschools', terms: [
      "khda","adek","spea","k h d a","هيئة المعرفة","هيئة المعرفة والتنمية البشرية","المعرفة والتنمية البشرية","دائرة التعليم والمعرفة","هيئة الشارقة للتعليم الخاص","المعرفة","education","educational","تعليم","التعليم","تعليمي","تعليمية","مدارس دبي","مدارس","المدرسة","مدرسه","مدارسها","للمدارس","بالمدارس","مدارسكم","مدارسنا","قوتابخانه","مدارس","lycee","lycees","college","colleges","enseignement","ecoles","okullarda","okullara","okulun","okullarin","egitim","egitimi","anaokullari","ilkokul","lise","قوتابخانەکان","قوتابخانەی","خوێندنگە","پەروەردە","فێرگە","هەیئەتی مەعریفە",
      'school','schools','schooling','curriculum','curricula','ib','british','kindergarten','kindergartens','nursery','nurseries','preschool','tuition',
      'مدرسه','مدارس','المدرسه','المدارس','منهج','مناهج','المنهج','المناهج','بريطاني','بريطانيه','البريطاني','البريطانيه','روضه','رياض اطفال','حضانه','حضانات','الروضه','الحضانه',
      'ecole','ecoles','scolaire','scolaires','scolarite','britannique','britanniques','maternelle','maternelles','creche','creches','jardin d enfants','garderie',
      'okul','okullar','okulu','okullari','okullarin','okulda','mufredat','mufredati','ingiliz','ingilizce egitim','anaokulu','anaokullari','ana okulu','kres','kresler',
      'قوتابخانە','قوتابخانەکان','قوتابخانەی','قوتابخانەکانی','مەنهەج','بەرنامەی خوێندن','بەریتانی','بەریتانیا','باخچەی ساوایان','باخچەی منداڵان','شیرەخۆرەخانە','باخچە'
    ] },
    { site: 'uaefz', terms: ['free zone','free zones','freezone','business license','trade license','منطقه حره','مناطق حره','المنطقه الحره','zone franche','zones franches','serbest bolge','ناوچەی ئازاد'] },
    { site: 'gulfproperty', terms: ['property','properties','off plan','real estate','apartment','apartments','villa','villas','عقار','عقارات','العقارات','immobilier','appartement','emlak','gayrimenkul','خانووبەرە'] },
    { site: 'finedining', terms: ['restaurant','restaurants','fine dining','michelin','مطعم','مطاعم','المطاعم','restoran','restoranlar','چێشتخانە','ڕیستۆرانت'] },
    { site: 'surgeons', terms: ['surgeon','surgeons','hospital','hospitals','جراح','جراحين','مستشفى','مستشفيات','chirurgien','hopital','cerrah','hastane','نەخۆشخانە','نەشتەرگەر'] },
    { site: 'antiaging', terms: ['botox','anti aging','aesthetic clinic','aesthetic clinics','تجميل','التجميل','medecine esthetique','estetik klinik','جوانکاری'] },
    { site: 'robos', terms: ['robot','robots','robotics','humanoid','روبوت','روبوتات','robotique','robotik','ڕۆبۆت'] },
    { site: 'dubaiboutiques', terms: ['boutique','boutiques','بوتيك','بوتيكات','butik','بوتیک'] },
    { site: 'synth', terms: ['lab grown diamond','lab grown diamonds','diamond','diamonds','الماس','diamant','diamants','elmas','ئەڵماس'] }
  ];
  var FEE_TERMS = ['fee','fees','رسوم','الرسوم','اقساط','frais','frais de scolarite','ucret','ucretler','ucretleri','harc','harclar','کرێ','کرێی','تێچووی خوێندن'];

  function intentNorm(s) {
    var out = String(s || '').toLowerCase();
    if (out.normalize) out = out.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    out = out.replace(/[\u0610-\u061a\u064b-\u065f\u0670\u0640]/g, '')
      .replace(/[أإآٱ]/g, 'ا').replace(/ة/g, 'ه').replace(/[ىيیئؤ]/g, function (c) { return c === 'ؤ' ? 'و' : 'ي'; })
      .replace(/ک/g, 'ك').replace(/ه/g, 'ه').replace(/ە/g, 'ه')
      .replace(/ı/g, 'i').replace(/œ/g, 'oe');
    return ' ' + out.split(/[^\p{L}\p{N}]+/u).filter(Boolean).join(' ') + ' ';
  }

  function detectIntent(query) {
    var q = intentNorm(query);
    var best = null, bestScore = 0;
    for (var i = 0; i < INTENT_SITES.length; i++) {
      var entry = INTENT_SITES[i], hits = 0;
      for (var j = 0; j < entry.terms.length; j++) {
        var term = intentNorm(entry.terms[j]);
        if (q.indexOf(term) !== -1) hits += term.trim().split(' ').length;
      }
      if (hits > bestScore) { best = entry.site; bestScore = hits; }
    }
    if (!best) {
      for (var f = 0; f < FEE_TERMS.length; f++) {
        if (q.indexOf(intentNorm(FEE_TERMS[f])) !== -1) { best = 'internationalschools'; break; }
      }
    }
    // Respect an explicit request for another network domain.
    var sites = state.sites || [];
    for (var k = 0; k < sites.length; k++) {
      var domain = String((sites[k] || {}).base || '').replace(/^https?:\/\//, '').split('/')[0];
      if (domain && String(query || '').toLowerCase().indexOf(domain.toLowerCase()) !== -1 && sites[k].id !== best) return null;
    }
    return best;
  }

  // School-specific ranking uses the same inspection order as the planner.
  var SCHOOL_RANKING = null, SCHOOL_RANKING_PROMISE = null;
  function loadSchoolRanking(searchBase) {
    if (SCHOOL_RANKING_PROMISE) return SCHOOL_RANKING_PROMISE;
    SCHOOL_RANKING_PROMISE = fetch(searchBase + '/school-ranking.json?v=20261227-r6', { mode: 'cors' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (d) { SCHOOL_RANKING = d.schools || null; })
      .catch(function () { SCHOOL_RANKING_PROMISE = null; });
    return SCHOOL_RANKING_PROMISE;
  }

  function schoolHas(q, terms) {
    for (var i = 0; i < terms.length; i++) {
      if (q.indexOf(intentNorm(terms[i])) !== -1) return true;
    }
    return false;
  }

  var SCHOOL_PLACES = {
    Dubai: ['dubai','دبي','دوبای','دوبەی','khda','هيئة المعرفة','هيئة المعرفة والتنمية البشرية','هەیئەتی مەعریفە'],
    'Abu Dhabi': ['abu dhabi','abudhabi','abou dabi','ابوظبي','ابو ظبي','أبوظبي','ئەبو زەبی','ئەبوزەبی','adek','دائرة التعليم والمعرفة'],
    Sharjah: ['sharjah','charjah','sarika','الشارقة','شارقة','شارقە','spea','هيئة الشارقة للتعليم الخاص'],
    Ajman: ['ajman','عجمان','عەجمان'],
    'Ras Al Khaimah': ['ras al khaimah','رأس الخيمة','راكدوك','rakdok'],
    Fujairah: ['fujairah','الفجيرة'],
    'Umm Al Quwain': ['umm al quwain','أم القيوين']
  };
  var SCHOOL_CURRICULA = {
    IB: ['ib','international baccalaureate','البكالوريا الدولية','البكالوريا','بكالوريا دولية','baccalaureat international','uluslararasi bakalorya','بەکالۆریای نێودەوڵەتی'],
    British: ['british','uk','britannique','britanniques','بريطاني','بريطانية','البريطاني','البريطانية','ingiliz','ingilizce','بەریتانی'],
    American: ['american','americain','americaine','amerikain','amerikan','امريكي','امريكية','الامريكي','الامريكية','ئەمریکی'],
    Indian: ['indian','cbse','indien','indienne','hint','هندي','هندية','الهندي','الهندية','هیندی'],
    French: ['french','francais','francaise','fransiz','فرنسي','فرنسية','الفرنسي','الفرنسية','فەرەنسی'],
    German: ['german','allemand','allemande','alman','الماني','المانية','الالماني','ئەڵمانی']
  };

  function rankSchools(query, results) {
    if (!SCHOOL_RANKING) return null;
    var q = intentNorm(query);
    var places = [], curricula = [];
    Object.keys(SCHOOL_PLACES).forEach(function (p) { if (schoolHas(q, SCHOOL_PLACES[p])) places.push(p); });
    Object.keys(SCHOOL_CURRICULA).forEach(function (c) { if (schoolHas(q, SCHOOL_CURRICULA[c])) curricula.push(c); });

    var generic = Object.create(null);
    function addGeneric(list) {
      list.forEach(function (t) { intentNorm(t).trim().split(' ').forEach(function (w) { if (w) generic[w] = 1; }); });
    }
    addGeneric(INTENT_SITES[0].terms);
    addGeneric(FEE_TERMS);
    Object.keys(SCHOOL_PLACES).forEach(function (p) { addGeneric(SCHOOL_PLACES[p]); });
    Object.keys(SCHOOL_CURRICULA).forEach(function (c) { addGeneric(SCHOOL_CURRICULA[c]); });
    addGeneric(Object.keys(STOP_WORDS));
    addGeneric(['international','internationaux','internationale','internationales','private','prive','privees','privee','education','rating','ratings','rated','inspection','uae','emirates','الامارات','دولية','الدولية','دولي','الدولي','خاصة','الخاصة','تعليم','التعليم','تقييم','تقييمات','تصنيف','مدارس','مدرسه','مدارسها','بمدرسة','بالمدارس','مدارسها','في','بدبي','للمدارس','مدرسه','الدولية','تعليمية','meilleurs','meilleures','meilleure','fiyat','fiyatlari','uluslararasi','ozel','egitim','egitimi','puan','puanlari','en','نێودەوڵەتی','تایبەت','هەڵسەنگاندن','پەروەردە','outstanding','very','good','acceptable','weak','ممتاز','متميز','جيد','جدا','مقبول','excellent','tres','bon','mukemmel','cok','iyi','نایاب','زۆر','باش','annual','cost','costs','cheap','children','kids']);

    var extra = q.trim().split(' ').filter(function (w) { return w && !generic[w]; });
    var ratingTerms = [
      ['Very Good',['very good','جيد جدا','جيدة جدا','tres bien','tres bon','cok iyi','زۆر باش']],
      ['Outstanding',['outstanding','ممتاز','ممتازة','متميز','متميزة','exceptionnel','exceptionnels','mukemmel','ustun','نایاب']],
      ['Acceptable',['acceptable','مقبول','مقبولة','acceptable','kabul edilebilir','قبوڵکراو']]
    ];
    var requestedRating = null;
    for (var ri = 0; ri < ratingTerms.length; ri++) {
      if (schoolHas(q, ratingTerms[ri][1])) { requestedRating = ratingTerms[ri][0]; break; }
    }

    var existing = Object.create(null);
    results.forEach(function (r) { existing[r.doc.i] = r; });
    var schools = [], otherSchoolPages = [], rest = [];
    for (var i = 0; i < state.docs.length; i++) {
      var doc = state.docs[i];
      var site = (state.siteByIdx ? state.siteByIdx[doc.s] : state.sites[doc.s]) || {};
      if (site.id !== 'internationalschools') continue;
      var m = String(doc.u || '').match(/(?:^|\/)school\/([^/?#]+)\.html(?:[?#].*)?$/);
      var info = m ? SCHOOL_RANKING[m[1]] : null;
      if (!info) {
        if (existing[doc.i]) otherSchoolPages.push(existing[doc.i]);
        continue;
      }
      // [emirate, rating, minimum fee, curricula, English name, Arabic name]
      var name = intentNorm(info[4] + ' ' + info[5] + ' ' + doc.t);
      var named = extra.length > 0 && extra.every(function (w) { return name.indexOf(' ' + w) !== -1; });
      var placeOK = !places.length || places.indexOf(info[0]) !== -1;
      var currOK = !curricula.length || curricula.some(function (c) { return info[3].indexOf(c) !== -1; });
      var ratingOK = !requestedRating || info[1] === requestedRating;
      if (!placeOK || !currOK || !ratingOK) continue;
      if (extra.length && !named) continue;
      var item = existing[doc.i] || { doc: doc, score: 8.0, cov: 0, isLocal: state.currentSiteIdx === doc.s };
      schools.push({ item: item, info: info, order: i });
    }

    // A specific query that does not name a school keeps the ordinary relevance ranking,
    // while still placing specialist results before other sites.
    if (!schools.length && extra.length) {
      for (var j = 0; j < results.length; j++) {
        var rr = results[j];
        var ss = (state.siteByIdx ? state.siteByIdx[rr.doc.s] : state.sites[rr.doc.s]) || {};
        if (ss.id !== 'internationalschools') continue;
        var mm = String(rr.doc.u || '').match(/(?:^|\/)school\/([^/?#]+)\.html(?:[?#].*)?$/);
        var inf = mm ? SCHOOL_RANKING[mm[1]] : null;
        if (inf && (!places.length || places.indexOf(inf[0]) !== -1) &&
            (!curricula.length || curricula.some(function (c) { return inf[3].indexOf(c) !== -1; }))) {
          schools.push({ item: rr, info: inf, order: rr.doc.i });
        }
      }
    }

    var ranks = { 'Outstanding': 1, 'Very Good': 2, 'Good': 3, 'Acceptable': 4 };
    schools.sort(function (a, b) {
      var ra = ranks[a.info[1]] || 9, rb = ranks[b.info[1]] || 9;
      if (ra !== rb) return ra - rb;
      var fa = a.info[2] || 999999, fb = b.info[2] || 999999;
      if (fa !== fb) return fa - fb;
      return a.order - b.order;
    });

    var used = Object.create(null), out = [];
    function add(r) { if (!used[r.doc.i]) { used[r.doc.i] = 1; out.push(r); } }
    schools.forEach(function (x) { add(x.item); });
    otherSchoolPages.forEach(function (r) {
      if (!/(?:^|\/)(?:about|contact|privacy|terms|disclaimer|sitemap)(?:\.html)?$/.test(r.doc.u)) add(r);
    });
    if (!out.length) return null;
    results.forEach(function (r) {
      var s = (state.siteByIdx ? state.siteByIdx[r.doc.s] : state.sites[r.doc.s]) || {};
      if (s.id !== 'internationalschools') rest.push(r);
    });
    rest.forEach(add);
    return out;
  }

  function rankByIntent(query, results) {
    var target = detectIntent(query);
    if (!target) return results;
    if (target === 'internationalschools') {
      var schoolResults = rankSchools(query, results);
      if (schoolResults) return schoolResults;
    }
    function siteId(r) {
      var s = (state.siteByIdx ? state.siteByIdx[r.doc.s] : state.sites[r.doc.s]) || {};
      return s.id;
    }
    var preferred = [], rest = [];
    for (var i = 0; i < results.length; i++) {
      if (siteId(results[i]) === target) preferred.push(results[i]);
      else rest.push(results[i]);
    }
    if (!preferred.length) {
      // If the translated term is absent from the index, offer the specialist site's homepage.
      for (var d = 0; d < state.docs.length; d++) {
        var doc = state.docs[d];
        var candidate = { doc: doc, score: 8.0, cov: 0, isLocal: state.currentSiteIdx === doc.s };
        if (siteId(candidate) === target && /^(?:\/(?:ar|fr|tr|ckb))?\/(?:index\.html)?$/.test(doc.u)) {
          return [candidate].concat(results);
        }
      }
      return results;
    }
    function utility(r) {
      return /(?:^|\/)(?:about|contact|privacy|terms|disclaimer|sitemap)(?:\.html)?$/.test(r.doc.u) ? 1 : 0;
    }
    preferred = preferred.filter(function (r) { return !utility(r); }).concat(preferred.filter(utility));
    // Keep all specialist matches first for school queries.
    var lead = target === 'internationalschools' ? preferred.slice() : preferred.slice(0, 3);
    if (target === 'internationalschools') return lead.concat(rest);
    var restAll = preferred.slice(3).concat(rest);
    restAll.sort(function (a, b) { return results.indexOf(a) - results.indexOf(b); });
    return lead.concat(restAll);
  }

  function searchDocs(rawQuery) {
    var nq = normText(rawQuery).trim();
    var rawToks = tokenize(nq);
    var dedup = [], seenT = Object.create(null);
    for (var i = 0; i < rawToks.length; i++) {
      var w = rawToks[i];
      if (!STOP_WORDS[w] && !seenT[w]) { seenT[w] = 1; dedup.push(w); }
    }
    if (!dedup.length) return [];
    var core = [], geo = [], hasOutOfScope = false;
    for (var j = 0; j < dedup.length; j++) {
      if (OUT_OF_SCOPE_CITIES[dedup[j]]) hasOutOfScope = true;
      if (GEO_WORDS[dedup[j]]) geo.push(dedup[j]);
      else core.push(dedup[j]);
    }
    if (!core.length) core = geo.slice();

    var scores = Object.create(null), coreHit = Object.create(null), geoHit = Object.create(null), coreDocPresence = [];
    function scoreList(toks, mult, hitMap, recordPresence) {
      for (var t = 0; t < toks.length; t++) {
        var expanded = expandToken(toks[t]);
        if (recordPresence) coreDocPresence.push(expanded.length > 0);
        var bestForDoc = Object.create(null);
        for (var e = 0; e < expanded.length; e++) {
          var term = expanded[e].tok, tw = expanded[e].w, postings = state.tokenMap[term];
          if (!postings) continue;
          var idf = Math.log(1 + state.docs.length / (postings.length + 1));
          for (var p = 0; p < postings.length; p++) {
            var docIdx = postings[p], doc = state.docs[docIdx];
            var fieldW = 1.0;
            if (doc.nt.indexOf(term) !== -1) fieldW = 8.0;
            else if (doc.nk.indexOf(term) !== -1) fieldW = 3.2;
            else if (doc.nd.indexOf(term) !== -1) fieldW = 1.8;
            var sObj = state.siteByIdx && state.siteByIdx[doc.s];
            var sName = sObj ? normText((sObj.name || '') + ' ' + (sObj.id || '')) : '';
            var siteBonus = (sName.indexOf(term) !== -1 || (term.indexOf('robot') === 0 && sName.indexOf('robos') !== -1)) ? 5.0 : 0;
            var s = (tw * fieldW * idf + siteBonus) * mult;
            if (!bestForDoc[docIdx] || s > bestForDoc[docIdx]) bestForDoc[docIdx] = s;
          }
        }
        for (var k in bestForDoc) {
          scores[k] = (scores[k] || 0) + bestForDoc[k];
          hitMap[k] = (hitMap[k] || 0) + 1;
        }
      }
    }
    scoreList(core, 1.0, coreHit, true);
    var specificPlace = detectSpecificPlace(dedup);
    scoreList(geo, 0.55, geoHit, false);

    function collect(minCore, minScore, requireTitleOnSingle) {
      var res = [], phrase = core.join(' ');
      for (var idxStr in scores) {
        var ch = coreHit[idxStr] || 0;
        var docIdx2 = Number(idxStr), doc2 = state.docs[docIdx2];
        var sObj2 = (state.siteByIdx ? state.siteByIdx[doc2.s] : state.sites[doc2.s]) || {};
        var sNorm2 = normText((sObj2.name || '') + ' ' + (sObj2.id || ''));
        var isSpecHome = (doc2.u === '/' || doc2.u === '/ar/') && ch >= 1 && (doc2.nt.indexOf(core[0]) !== -1 || (core[1] && doc2.nt.indexOf(core[1]) !== -1) || sNorm2.indexOf(core[0]) !== -1 || (core[1] && sNorm2.indexOf(core[1]) !== -1) || (core.join(' ').indexOf('robot') !== -1 && sNorm2.indexOf('robos') !== -1));
        if (ch < minCore && !isSpecHome) continue;
        if (requireTitleOnSingle) {
          var inTitle = false;
          for (var ct = 0; ct < core.length; ct++) if (doc2.nt.indexOf(core[ct]) !== -1) { inTitle = true; break; }
          if (!inTitle) continue;
        }
        var cov = ch / core.length;
        var score = scores[idxStr] * (0.35 + 0.65 * cov * cov);
        if (core.length > 1) {
          if (doc2.nt.indexOf(phrase) !== -1) score *= 2.0;
          else if (doc2.nk.indexOf(phrase) !== -1 || doc2.nd.indexOf(phrase) !== -1) score *= 1.4;
        }
        score = applyGeoRank(doc2, score, specificPlace, sObj2.base || '');
        if ((doc2.u.indexOf('privacy') !== -1 || doc2.u.indexOf('sitemap') !== -1 || doc2.u.indexOf('disclaimer') !== -1 || doc2.u.indexOf('404') !== -1) && nq.indexOf('privacy') === -1 && nq.indexOf('خصوصي') === -1) score *= 0.25;
        if (score < minScore) continue;
        var isLocal = (state.currentSiteIdx !== -1 && doc2.s === state.currentSiteIdx);
        res.push({ doc: doc2, score: score, isLocal: isLocal });
      }
      res.sort(function (a, b) {
        if (b.score !== a.score) return b.score - a.score;
        if (a.isLocal !== b.isLocal) return a.isLocal ? -1 : 1;
        return a.doc.i - b.doc.i;
      });
      if (!res.length) return [];
      var cutoff = Math.max(minScore, res[0].score * 0.22);
      var out = [];
      for (var r2 = 0; r2 < res.length; r2++) if (res[r2].score >= cutoff) out.push(res[r2]);
      return out;
    }

    var minCore = core.length === 1 ? 1 : (core.length === 2 ? 2 : Math.ceil(core.length * 0.65));
    var results = collect(minCore, 8.0, false);
    if (!results.length && core.length === 2 && !hasOutOfScope && coreDocPresence[0] && coreDocPresence[1]) {
      results = collect(1, 35.0, true);
    }
    var intentSite = detectIntent(rawQuery);
    if (intentSite) {
      // Recover matching specialist pages removed by the relative score cutoff.
      var relaxed = collect(1, 8.0, false);
      var present = Object.create(null);
      results.forEach(function (r) { present[r.doc.i] = 1; });
      var recovered = 0;
      var existing = results.filter(function (r) {
        var site = (state.siteByIdx ? state.siteByIdx[r.doc.s] : state.sites[r.doc.s]) || {};
        return site.id === intentSite;
      }).length;
      for (var ri = 0; ri < relaxed.length && existing + recovered < 3; ri++) {
        var candidate = relaxed[ri];
        var candidateSite = (state.siteByIdx ? state.siteByIdx[candidate.doc.s] : state.sites[candidate.doc.s]) || {};
        if (candidateSite.id === intentSite && !present[candidate.doc.i] && (coreHit[candidate.doc.i] || 0) > 0) {
          results.push(candidate);
          present[candidate.doc.i] = 1;
          recovered++;
        }
      }
    }
    return rankByIntent(rawQuery, results);
  }

  var englishIndex = null;
  var englishLoading = null;

  function loadEnglishIndex() {
    if (englishIndex) return Promise.resolve(englishIndex);
    if (!englishLoading) {
      englishLoading = fetchIndex('en').then(function (data) {
        englishIndex = compileIndex(data);
        return englishIndex;
      }).catch(function (err) {
        englishLoading = null;
        throw err;
      });
    }
    return englishLoading;
  }

  // Additional languages: when there are few local-language results, append English results.
  var scriptIndexCache = Object.create(null);
  function searchWithFallback(rawQuery) {
    var targetLang = detectQueryLang(rawQuery, INDEX_LANG);
    if (targetLang !== INDEX_LANG) {
      var loadP = scriptIndexCache[targetLang]
        ? Promise.resolve(scriptIndexCache[targetLang])
        : fetchIndex(targetLang).then(function (data) {
            scriptIndexCache[targetLang] = compileIndex(data);
            return scriptIndexCache[targetLang];
          });
      return loadP.then(function (alt) {
        var keys = ['sites', 'siteByIdx', 'currentSiteIdx', 'docs', 'tokenMap', 'vocab'];
        var saved = {};
        for (var k = 0; k < keys.length; k++) { saved[keys[k]] = state[keys[k]]; state[keys[k]] = alt[keys[k]]; }
        try { return searchDocs(rawQuery); }
        finally { for (var k2 = 0; k2 < keys.length; k2++) state[keys[k2]] = saved[keys[k2]]; }
      }).catch(function () { return searchDocs(rawQuery); });
    }
    var matches = searchDocs(rawQuery);
    if (LANG === 'en' || LANG === 'ar' || INDEX_LANG === 'en' || matches.length >= 3 || !tokenize(rawQuery).length) {
      return Promise.resolve(matches);
    }
    return loadEnglishIndex().then(function (en) {
      var keys = ['sites', 'siteByIdx', 'currentSiteIdx', 'docs', 'tokenMap', 'vocab'];
      var saved = {};
      var english = [];
      for (var k = 0; k < keys.length; k++) {
        saved[keys[k]] = state[keys[k]];
        state[keys[k]] = en[keys[k]];
      }
      try {
        english = searchDocs(rawQuery);
      } finally {
        for (var k2 = 0; k2 < keys.length; k2++) state[keys[k2]] = saved[keys[k2]];
      }

      // Map English site numbers onto the primary index by site id.
      var merged = matches.slice();
      var seen = Object.create(null);
      for (var m = 0; m < matches.length; m++) seen[docUrl(matches[m].doc)] = 1;
      for (var e = 0; e < english.length && merged.length < matches.length + 12; e++) {
        var source = english[e];
        var enSite = en.siteByIdx[source.doc.s];
        if (!enSite) continue;
        var target = null;
        for (var t = 0; t < state.sites.length; t++) {
          if (state.sites[t].id === enSite.id) { target = state.sites[t]; break; }
        }
        if (!target) {
          target = Object.assign({}, enSite);
          var max = -1;
          for (var z = 0; z < state.sites.length; z++) max = Math.max(max, state.sites[z].i);
          target.i = max + 1;
          state.sites.push(target);
          state.siteByIdx[target.i] = target;
        }
        var doc = Object.assign({}, source.doc, { s: target.i, fallback: true });
        var url = docUrl(doc);
        if (seen[url]) continue;
        seen[url] = 1;
        merged.push({ doc: doc, score: source.score, isLocal: source.isLocal });
      }
      return merged;
    }).catch(function () {
      return matches;
    });
  }

  function statusWithFallback(text, matches) {
    if (I18N.englishResults) {
      for (var i = 0; i < matches.length; i++) {
        if (matches[i].doc.fallback) return text + ' · ' + I18N.englishResults;
      }
    }
    return text;
  }

  function esc(s) {
    return String(s || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function highlight(text, qTokens) {
    var safe = esc(text);
    if (!qTokens.length) return safe;
    var pats = [];
    for (var i = 0; i < qTokens.length; i++) {
      if (qTokens[i].length >= 2) pats.push(qTokens[i].replace(/[.*+?^$()|[\]\\]/g, '\\$&'));
    }
    if (!pats.length) return safe;
    try {
      return safe.replace(new RegExp('(' + pats.join('|') + ')', 'gi'), '<mark>$1</mark>');
    } catch (e) {
      return safe;
    }
  }

  function docUrl(doc) {
    var site = state.siteByIdx[doc.s];
    if (!site) return doc.u;
    return site.base.replace(/\/$/, '') + (doc.u.charAt(0) === '/' ? doc.u : '/' + doc.u);
  }

  function renderCardsHtml(matches, qTokens, limit) {
    if (!matches.length) {
      return '<div class="iaw-empty">' + esc(I18N.noResults) + '</div>';
    }
    var n = Math.min(matches.length, limit);
    var out = '';
    for (var i = 0; i < n; i++) {
      var m = matches[i];
      var d = m.doc;
      var site = state.siteByIdx[d.s] || { name: 'Infinitle', color: '#38E1FF' };
      var url = docUrl(d);
      var extAttr = m.isLocal ? '' : ' target="_blank" rel="noopener"';
      out += '<a class="iaw-card' + (m.isLocal ? ' iaw-local' : '') + '" href="' + esc(url) + '"' + extAttr + '>' +
        '<div class="iaw-card-meta">' +
        '<span class="iaw-site-pill"><span class="iaw-flt-dot" style="background:' + esc(site.color || '#38E1FF') + '"></span>' + esc(site.name) + '</span>' +
        (m.isLocal ? '<span class="iaw-local-tag">' + esc(I18N.thisSite) + '</span>' : '') +
        '</div>' +
        '<div class="iaw-card-title">' + highlight(d.t, qTokens) + '</div>' +
        (d.d ? '<div class="iaw-card-desc">' + highlight(d.d, qTokens) + '</div>' : '') +
        '</a>';
    }
    return out;
  }

  function buildBar() {
    var bar = document.createElement('section');
    bar.className = 'iaw-bar' + (IS_HOME ? ' iaw-home' : ' iaw-inner-page');
    bar.setAttribute('aria-label', 'Infinitle Agent Network Search');
    if (IS_RTL) bar.setAttribute('dir', 'rtl');
    if (EXTRA_I18N[LANG]) bar.setAttribute('lang', LANG);

    var hubUrl = langHubUrl('');
    var chipsHtml = '';
    if (IS_HOME) {
      chipsHtml = '<div class="iaw-chips"><span class="iaw-chips-lbl">' + esc(I18N.tryLbl) + '</span>';
      for (var i = 0; i < I18N.chips.length; i++) {
        chipsHtml += '<button type="button" class="iaw-chip" data-q="' + esc(I18N.chips[i]) + '">' + esc(I18N.chips[i]) + '</button>';
      }
      chipsHtml += '</div>';
    }

    bar.innerHTML =
      '<div class="iaw-inner">' +
        '<div class="iaw-row">' +
          '<a class="iaw-brand" href="' + esc(hubUrl) + '" target="_blank" rel="noopener" aria-label="Infinitle Agent">' +
            LOGO_SVG +
            '<span class="iaw-brand-text">' +
              '<span class="iaw-brand-name"><span class="iaw-dot"></span>' + esc(I18N.brandName) + '</span>' +
              '<span class="iaw-brand-sub">' + esc(I18N.brandSub) + '</span>' +
            '</span>' +
          '</a>' +
          '<form class="iaw-form" role="search" aria-label="' + esc(I18N.brandName) + '">' +
            '<svg class="iaw-ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.8-3.8"/></svg>' +
            '<input class="iaw-input" type="search" name="q" autocomplete="off" spellcheck="false" placeholder="' + esc(IS_HOME ? I18N.placeholder : I18N.placeholderCompact) + '" aria-label="' + esc(I18N.placeholder) + '">' +
            '<button type="button" class="iaw-clear" aria-label="' + esc(I18N.clearLabel) + '" hidden>&times;</button>' +
            '<button type="submit" class="iaw-submit">' + esc(I18N.searchBtn) + '</button>' +
          '</form>' +
        '</div>' +
        chipsHtml +
        '<div class="iaw-panel" hidden>' +
          '<div class="iaw-panel-head">' +
            '<div class="iaw-status" role="status" aria-live="polite"></div>' +
            '<div class="iaw-panel-actions">' +
              '<a class="iaw-hub-link" href="' + esc(hubUrl) + '" target="_blank" rel="noopener">' + esc(I18N.openHub) + '</a>' +
              '<button type="button" class="iaw-close">' + esc(I18N.closeBtn) + '</button>' +
            '</div>' +
          '</div>' +
          '<div class="iaw-filters" hidden></div>' +
          '<div class="iaw-results"></div>' +
          '<button type="button" class="iaw-more" hidden>' + esc(I18N.showMore) + '</button>' +
        '</div>' +
      '</div>';

    var header = document.querySelector('header.site-header') || document.querySelector('header');
    if (header && header.parentNode) {
      header.parentNode.insertBefore(bar, header.nextSibling);
    } else if (document.body.firstChild) {
      document.body.insertBefore(bar, document.body.firstChild);
    } else {
      document.body.appendChild(bar);
    }

    var form = bar.querySelector('.iaw-form');
    var input = bar.querySelector('.iaw-input');
    var clearBtn = bar.querySelector('.iaw-clear');
    var panel = bar.querySelector('.iaw-panel');
    var statusEl = bar.querySelector('.iaw-status');
    var filtersEl = bar.querySelector('.iaw-filters');
    var resultsEl = bar.querySelector('.iaw-results');
    var moreBtn = bar.querySelector('.iaw-more');
    var closeBtn = bar.querySelector('.iaw-close');
    var hubLink = bar.querySelector('.iaw-hub-link');

    function renderMainResults() {
      var qTokens = tokenize(state.query);
      var all = state.lastMatches;
      var filtered = state.activeSite === 'all' ? all : all.filter(function (m) {
        var so = state.siteByIdx[m.doc.s];
        return so && so.id === state.activeSite;
      });

      // Site filter pills
      var counts = Object.create(null);
      var siteSet = 0;
      for (var i = 0; i < all.length; i++) {
        var sIdx = all[i].doc.s;
        if (!counts[sIdx]) siteSet++;
        counts[sIdx] = (counts[sIdx] || 0) + 1;
      }

      if (all.length && siteSet > 1) {
        var fltHtml = '<button type="button" class="iaw-flt' + (state.activeSite === 'all' ? ' is-active' : '') + '" data-site="all">' +
          esc(I18N.allSites) + ' (' + all.length + ')</button>';
        // Put current site pill first if present, then sorted by count desc
        var sKeys = Object.keys(counts).map(Number).sort(function (a, b) {
          if (a === state.currentSiteIdx) return -1;
          if (b === state.currentSiteIdx) return 1;
          return counts[b] - counts[a];
        });
        for (var j = 0; j < sKeys.length; j++) {
          var so = state.siteByIdx[sKeys[j]];
          if (!so) continue;
          var lbl = so.base ? so.base.replace(/^https?:\/\//, '').replace(/\/$/, '') : so.name;
          fltHtml += '<button type="button" class="iaw-flt' + (state.activeSite === so.id ? ' is-active' : '') + '" data-site="' + esc(so.id) + '">' +
            '<span class="iaw-flt-dot" style="background:' + esc(so.color || '#38E1FF') + '"></span>' +
            esc(lbl) + ' (' + counts[sKeys[j]] + ')</button>';
        }
        filtersEl.innerHTML = fltHtml;
        filtersEl.hidden = false;
      } else {
        filtersEl.innerHTML = '';
        filtersEl.hidden = true;
      }

      if (state.activeSite === 'all') {
        statusEl.textContent = statusWithFallback(I18N.resultsCount(all.length, siteSet), all);
      } else {
        var activeObj = null;
        for (var s = 0; s < state.sites.length; s++) {
          if (state.sites[s].id === state.activeSite) { activeObj = state.sites[s]; break; }
        }
        statusEl.textContent = statusWithFallback(I18N.resultsInSite(filtered.length, activeObj ? activeObj.name : state.activeSite), filtered);
      }

      hubLink.href = langHubUrl(state.query);
      resultsEl.innerHTML = renderCardsHtml(filtered, qTokens, state.shown);
      moreBtn.hidden = filtered.length <= state.shown;
    }

    function runQuery(raw) {
      var q = String(raw || '').trim();
      state.query = q;
      clearBtn.hidden = !q;
      if (!q) {
        queueQuery('bar', '', 0, LANG);
        panel.hidden = true;
        return;
      }
      panel.hidden = false;
      state.activeSite = 'all';
      state.shown = 12;
      if (!state.loaded) {
        statusEl.textContent = I18N.loading;
        resultsEl.innerHTML = '';
        filtersEl.hidden = true;
        moreBtn.hidden = true;
      }
      ensureIndex().then(function () {
        return searchWithFallback(q);
      }).then(function (matches) {
        if (LANG !== 'en' && LANG !== 'ar' && state.query !== q) return;
        state.lastMatches = matches;
        renderMainResults();
        if (state.query === q) queueQuery('bar', q, matches.length, detectQueryLang(q, LANG));
      }).catch(function () {
        statusEl.textContent = I18N.error;
      });
    }

    var timer = null;
    input.addEventListener('focus', function () {
      ensureIndex().catch(function () {});
    });
    input.addEventListener('input', function () {
      cancelPendingQuery('bar');
      clearBtn.hidden = !input.value.trim();
      clearTimeout(timer);
      timer = setTimeout(function () {
        runQuery(input.value);
      }, 150);
    });
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      clearTimeout(timer);
      runQuery(input.value);
    });
    clearBtn.addEventListener('click', function () {
      input.value = '';
      clearBtn.hidden = true;
      panel.hidden = true;
      input.focus();
    });
    closeBtn.addEventListener('click', function () {
      panel.hidden = true;
    });
    moreBtn.addEventListener('click', function () {
      state.shown += 12;
      renderMainResults();
    });
    filtersEl.addEventListener('click', function (e) {
      var btn = e.target.closest ? e.target.closest('.iaw-flt') : null;
      if (!btn) return;
      state.activeSite = btn.getAttribute('data-site') || 'all';
      state.shown = 12;
      renderMainResults();
    });
    bar.addEventListener('click', function (e) {
      var chip = e.target.closest ? e.target.closest('.iaw-chip') : null;
      if (!chip) return;
      var q = chip.getAttribute('data-q') || '';
      input.value = q;
      runQuery(q);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !panel.hidden) panel.hidden = true;
    });

    // Expose for local search bridge & programmatic verification
    window.InfinitleAgentWidget = {
      language: LANG,
      search: function (q) {
        return ensureIndex().then(function () { return searchWithFallback(q); });
      },
      openQuery: function (q) {
        input.value = q;
        runQuery(q);
      }
    };

    // Hook existing local site search inputs so typing "diamonds" on internationalschools.ae
    // shows Synth.ae & full-network results right below that search box too!
    hookLocalSearchInputs();
  }

  var bridgeCounter = 0;
  function hookLocalSearchInputs() {
    var localInputs = document.querySelectorAll('input[type="search"]');
    for (var i = 0; i < localInputs.length; i++) {
      var inp = localInputs[i];
      if (inp.closest && inp.closest('.iaw-bar')) continue;
      attachBridge(inp);
    }
  }

  function attachBridge(inp) {
    var anchor = (inp.closest && (inp.closest('form') || inp.closest('.hero-search') || inp.closest('.search-bar') || inp.closest('.filter-bar'))) || inp.parentElement;
    if (!anchor || !anchor.parentNode) return;

    var bridge = document.createElement('div');
    bridge.className = 'iaw-bridge';
    bridge.hidden = true;
    if (IS_RTL) bridge.setAttribute('dir', 'rtl');
    if (EXTRA_I18N[LANG]) bridge.setAttribute('lang', LANG);
    bridge.innerHTML =
      '<div class="iaw-bridge-head">' +
        '<span class="iaw-bridge-title">' + LOGO_SVG + '<span>' + esc(I18N.bridgeTitle) + '</span></span>' +
        '<span class="iaw-status"></span>' +
      '</div>' +
      '<div class="iaw-results"></div>';

    anchor.parentNode.insertBefore(bridge, anchor.nextSibling);

    var bStatus = bridge.querySelector('.iaw-status');
    var bResults = bridge.querySelector('.iaw-results');
    var bTimer = null;
    var bridgeChannel = 'bridge-' + (++bridgeCounter);

    function syncBridge(val) {
      var q = String(val || '').trim();
      if (q.length < 2) {
        queueQuery(bridgeChannel, '', 0, LANG);
        bridge.hidden = true;
        return;
      }
      ensureIndex().then(function () {
        return searchWithFallback(q);
      }).then(function (matches) {
        if (LANG !== 'en' && LANG !== 'ar' && String(inp.value || '').trim() !== q) return;
        if (String(inp.value || '').trim() === q) queueQuery(bridgeChannel, q, matches.length, detectQueryLang(q, LANG));
        // Prefer cross-network matches if local site has 0, or show top network matches
        if (!matches.length) {
          bridge.hidden = true;
          return;
        }
        var crossMatches = matches.filter(function (m) { return !m.isLocal; });
        var hasLocal = matches.length > crossMatches.length;
        // If local site has no matches (e.g. "diamonds" on internationalschools.ae), show up to 6 cross-network matches prominently!
        // If local site has matches AND other sites also match, show up to 4 cross-network matches so local directory stays clean.
        var toShow = hasLocal ? crossMatches.slice(0, 4) : matches.slice(0, 6);
        if (!toShow.length) {
          bridge.hidden = true;
          return;
        }
        var sitesHit = Object.create(null);
        for (var k = 0; k < matches.length; k++) sitesHit[matches[k].doc.s] = 1;
        bStatus.textContent = I18N.resultsCount(matches.length, Object.keys(sitesHit).length);
        bResults.innerHTML = renderCardsHtml(toShow, tokenize(q), toShow.length);
        bridge.hidden = false;
      }).catch(function () {
        bridge.hidden = true;
      });
    }

    inp.addEventListener('focus', function () {
      ensureIndex().catch(function () {});
    });
    inp.addEventListener('input', function () {
      cancelPendingQuery(bridgeChannel);
      clearTimeout(bTimer);
      bTimer = setTimeout(function () { syncBridge(inp.value); }, 200);
    });
    var frm = inp.closest && inp.closest('form');
    if (frm) {
      frm.addEventListener('submit', function () {
        clearTimeout(bTimer);
        syncBridge(inp.value);
      });
    }
    if (inp.value && inp.value.trim().length >= 2) {
      syncBridge(inp.value);
    }
  }


  var MASK_IMG_URL = HUB_ORIGIN + '/assets/img/infinitle-mask.svg';

  function mountMaskBadge() {
    if (!document.body) return;
    if (document.querySelector('.iaw-mask-fab')) return;
    function removeLegacyInf() {
      var legacy = document.querySelectorAll('.inf-btn, #inf-panel');
      for (var k = 0; k < legacy.length; k++) {
        if (legacy[k].parentNode) legacy[k].parentNode.removeChild(legacy[k]);
      }
    }
    removeLegacyInf();

    var openLabel = LANG === 'ar' ? 'فتح بحث شبكة Infinitle Agent' :
      LANG === 'fr' ? 'Ouvrir la recherche Infinitle Agent' :
      LANG === 'tr' ? 'Infinitle Agent ağ aramasını aç' :
      LANG === 'ckb' ? 'کردنەوەی گەڕانی تۆڕی Infinitle Agent' :
      'Open Infinitle Agent network search';

    var fab = document.createElement('button');
    fab.type = 'button';
    fab.className = 'iaw-mask-fab';
    fab.setAttribute('aria-label', openLabel);
    fab.setAttribute('title', I18N.brandName + ' — ' + I18N.brandSub);
    fab.setAttribute('aria-expanded', 'false');
    fab.setAttribute('aria-controls', 'iaw-drawer');
    fab.innerHTML =
      '<span class="iaw-mask-spin"><img src="' + MASK_IMG_URL + '" alt="" width="46" height="32"></span>' +
      '<span class="iaw-mask-lbl">Infinitle</span>';
    document.body.appendChild(fab);

    var drawer = document.createElement('aside');
    drawer.id = 'iaw-drawer';
    drawer.className = 'iaw-drawer';
    drawer.setAttribute('role', 'dialog');
    drawer.setAttribute('aria-modal', 'false');
    drawer.setAttribute('aria-label', I18N.brandName);
    if (IS_RTL) drawer.setAttribute('dir', 'rtl');
    drawer.setAttribute('lang', LANG);
    drawer.hidden = true;

    var chipsHtml = '<div class="iaw-chips"><span class="iaw-chips-lbl">' + esc(I18N.tryLbl) + '</span>';
    for (var i = 0; i < I18N.chips.length; i++) {
      chipsHtml += '<button type="button" class="iaw-chip" data-q="' + esc(I18N.chips[i]) + '">' + esc(I18N.chips[i]) + '</button>';
    }
    chipsHtml += '</div>';

    drawer.innerHTML =
      '<div class="iaw-drawer-head">' +
        '<div class="iaw-drawer-brand">' +
          LOGO_SVG +
          '<span class="iaw-brand-text">' +
            '<span class="iaw-brand-name"><span class="iaw-dot"></span>' + esc(I18N.brandName) + '</span>' +
            '<span class="iaw-brand-sub">' + esc(I18N.brandSub) + '</span>' +
          '</span>' +
        '</div>' +
        '<button type="button" class="iaw-drawer-close" aria-label="' + esc(I18N.closeBtn) + '">&times; <span>' + esc(I18N.closeBtn) + '</span></button>' +
      '</div>' +
      '<form class="iaw-drawer-form" role="search" aria-label="' + esc(I18N.brandName) + '">' +
        '<svg class="iaw-ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.8-3.8"/></svg>' +
        '<input class="iaw-input iaw-drawer-input" type="search" name="q" autocomplete="off" spellcheck="false" placeholder="' + esc(I18N.placeholderCompact) + '" aria-label="' + esc(I18N.placeholder) + '">' +
        '<button type="button" class="iaw-clear iaw-drawer-clear" aria-label="' + esc(I18N.clearLabel) + '" hidden>&times;</button>' +
        '<button type="submit" class="iaw-submit">' + esc(I18N.searchBtn) + '</button>' +
      '</form>' +
      chipsHtml +
      '<div class="iaw-drawer-body">' +
        '<div class="iaw-status iaw-drawer-status" role="status" aria-live="polite"></div>' +
        '<div class="iaw-filters iaw-drawer-filters" hidden></div>' +
        '<div class="iaw-results iaw-drawer-results"></div>' +
        '<button type="button" class="iaw-more iaw-drawer-more" hidden>' + esc(I18N.showMore) + '</button>' +
      '</div>' +
      '<div class="iaw-drawer-foot">' +
        '<a class="iaw-hub-link iaw-drawer-hub" href="' + esc(langHubUrl('plan.html')) + '" target="_blank" rel="noopener" style="margin-inline-end:12px">' + (LANG === 'ar' ? 'خطّط لانتقالك ←' : 'Plan my move →') + '</a><a class="iaw-hub-link iaw-drawer-hub" href="' + esc(langHubUrl('')) + '" target="_blank" rel="noopener">' + esc(I18N.openHub) + '</a>' +
      '</div>';
    document.body.appendChild(drawer);

    var dForm = drawer.querySelector('.iaw-drawer-form');
    var dInput = drawer.querySelector('.iaw-drawer-input');
    var dClear = drawer.querySelector('.iaw-drawer-clear');
    var dClose = drawer.querySelector('.iaw-drawer-close');
    var dStatus = drawer.querySelector('.iaw-drawer-status');
    var dFilters = drawer.querySelector('.iaw-drawer-filters');
    var dResults = drawer.querySelector('.iaw-drawer-results');
    var dMore = drawer.querySelector('.iaw-drawer-more');
    var dHub = drawer.querySelector('.iaw-drawer-hub');

    var dState = { query: '', activeSite: 'all', shown: 8, matches: [] };
    var dTimer = null;

    function renderDrawer() {
      var qTokens = tokenize(dState.query);
      var all = dState.matches;
      var filtered = dState.activeSite === 'all' ? all : all.filter(function (m) {
        var so = state.siteByIdx[m.doc.s];
        return so && so.id === dState.activeSite;
      });

      var counts = Object.create(null);
      var siteSet = 0;
      for (var i = 0; i < all.length; i++) {
        var sIdx = all[i].doc.s;
        if (!counts[sIdx]) siteSet++;
        counts[sIdx] = (counts[sIdx] || 0) + 1;
      }

      if (all.length && siteSet > 1) {
        var fltHtml = '<button type="button" class="iaw-flt' + (dState.activeSite === 'all' ? ' is-active' : '') + '" data-site="all">' +
          esc(I18N.allSites) + ' (' + all.length + ')</button>';
        var sKeys = Object.keys(counts).map(Number).sort(function (a, b) {
          if (a === state.currentSiteIdx) return -1;
          if (b === state.currentSiteIdx) return 1;
          return counts[b] - counts[a];
        });
        for (var j = 0; j < sKeys.length; j++) {
          var so = state.siteByIdx[sKeys[j]];
          if (!so) continue;
          var lbl = so.base ? so.base.replace(/^https?:\/\//, '').replace(/\/$/, '') : so.name;
          fltHtml += '<button type="button" class="iaw-flt' + (dState.activeSite === so.id ? ' is-active' : '') + '" data-site="' + esc(so.id) + '">' +
            '<span class="iaw-flt-dot" style="background:' + esc(so.color || '#38E1FF') + '"></span>' +
            esc(lbl) + ' (' + counts[sKeys[j]] + ')</button>';
        }
        dFilters.innerHTML = fltHtml;
        dFilters.hidden = false;
      } else {
        dFilters.innerHTML = '';
        dFilters.hidden = true;
      }

      if (dState.activeSite === 'all') {
        dStatus.textContent = statusWithFallback(I18N.resultsCount(all.length, siteSet), all);
      } else {
        var activeObj = null;
        for (var s = 0; s < state.sites.length; s++) {
          if (state.sites[s].id === dState.activeSite) { activeObj = state.sites[s]; break; }
        }
        dStatus.textContent = statusWithFallback(I18N.resultsInSite(filtered.length, activeObj ? activeObj.name : dState.activeSite), filtered);
      }

      dHub.href = langHubUrl(dState.query);
      dResults.innerHTML = renderCardsHtml(filtered, qTokens, dState.shown);
      dMore.hidden = filtered.length <= dState.shown;
    }

    function runDrawerQuery(raw) {
      var q = String(raw || '').trim();
      dState.query = q;
      dClear.hidden = !q;
      if (!q) {
        queueQuery('drawer', '', 0, LANG);
        dFilters.hidden = true;
        dResults.innerHTML = '';
        dMore.hidden = true;
        dHub.href = langHubUrl('');
        if (state.loaded) {
          dStatus.textContent = I18N.readyMeta(state.docs.length, state.sites.length);
        } else {
          dStatus.textContent = '';
        }
        return;
      }
      dState.activeSite = 'all';
      dState.shown = 8;
      if (!state.loaded) {
        dStatus.textContent = I18N.loading;
        dResults.innerHTML = '';
        dFilters.hidden = true;
        dMore.hidden = true;
      }
      ensureIndex().then(function () {
        return searchWithFallback(q);
      }).then(function (matches) {
        if (dState.query !== q) return;
        dState.matches = matches;
        renderDrawer();
        queueQuery('drawer', q, matches.length, detectQueryLang(q, LANG));
      }).catch(function () {
        dStatus.textContent = I18N.error;
      });
    }

    function openDrawer() {
      drawer.hidden = false;
      fab.setAttribute('aria-expanded', 'true');
      fab.classList.add('is-open');
      if (!state.loaded && !dState.query) {
        dStatus.textContent = I18N.loading;
        ensureIndex().then(function () {
          if (!dState.query) {
            dStatus.textContent = I18N.readyMeta(state.docs.length, state.sites.length);
          }
        }).catch(function () {
          if (!dState.query) dStatus.textContent = I18N.error;
        });
      } else if (state.loaded && !dState.query) {
        dStatus.textContent = I18N.readyMeta(state.docs.length, state.sites.length);
      }
      setTimeout(function () { dInput.focus(); }, 20);
    }

    function closeDrawer(refocus) {
      if (drawer.hidden) return;
      drawer.hidden = true;
      fab.setAttribute('aria-expanded', 'false');
      fab.classList.remove('is-open');
      if (refocus) fab.focus();
    }

    fab.addEventListener('click', function () {
      if (drawer.hidden) openDrawer();
      else closeDrawer(false);
    });
    dClose.addEventListener('click', function () { closeDrawer(true); });
    dInput.addEventListener('input', function () {
      cancelPendingQuery('drawer');
      dClear.hidden = !dInput.value.trim();
      clearTimeout(dTimer);
      dTimer = setTimeout(function () { runDrawerQuery(dInput.value); }, 150);
    });
    dForm.addEventListener('submit', function (e) {
      e.preventDefault();
      clearTimeout(dTimer);
      runDrawerQuery(dInput.value);
    });
    dClear.addEventListener('click', function () {
      dInput.value = '';
      runDrawerQuery('');
      dInput.focus();
    });
    dMore.addEventListener('click', function () {
      dState.shown += 8;
      renderDrawer();
    });
    dFilters.addEventListener('click', function (e) {
      var btn = e.target.closest ? e.target.closest('.iaw-flt') : null;
      if (!btn) return;
      dState.activeSite = btn.getAttribute('data-site') || 'all';
      dState.shown = 8;
      renderDrawer();
    });
    drawer.addEventListener('click', function (e) {
      var chip = e.target.closest ? e.target.closest('.iaw-chip') : null;
      if (!chip) return;
      var q = chip.getAttribute('data-q') || '';
      dInput.value = q;
      runDrawerQuery(q);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !drawer.hidden) closeDrawer(true);
    });
    document.addEventListener('click', function (e) {
      if (!drawer.hidden && !drawer.contains(e.target) && !fab.contains(e.target)) {
        closeDrawer(false);
      }
    });

    // Supersede legacy English-only site-local infinitle.js (.inf-btn / #inf-panel) if it mounts asynchronously
    if (window.MutationObserver) {
      var dedupObs = new MutationObserver(function () {
        if (document.querySelector('.inf-btn, #inf-panel')) {
          removeLegacyInf();
        }
      });
      dedupObs.observe(document.body, { childList: true });
    }

    // Lift badge above fixed compare bar / tray on small screens
    var tray = document.querySelector('.compare-bar, .tray');
    if (tray && window.MutationObserver) {
      var syncTray = function () {
        var up = tray.classList.contains('show') && window.matchMedia('(max-width: 640px)').matches;
        fab.style.bottom = up ? (tray.offsetHeight + 28) + 'px' : '';
      };
      new MutationObserver(syncTray).observe(tray, { attributes: true, attributeFilter: ['class'] });
      window.addEventListener('resize', syncTray);
      syncTray();
    }
  }

  function init() {
    ensureCss();
    buildBar();
    mountMaskBadge();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();

/* Infinitle form guard loader: I'm not a robot + hCaptcha on Web3Forms */
(function(){if(window.__infFormGuard)return;function go(){if(document.querySelector('form[action*="api.web3forms.com"],form input[name="access_key"]')){var s=document.createElement('script');s.src='https://infinitle.com/assets/js/form-guard.js?v=20261231';s.defer=true;document.head.appendChild(s);}}if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go();})();
