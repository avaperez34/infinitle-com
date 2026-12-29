/* Infinitle Agent — static client-side network search engine (EN + AR, zero external deps) */
(function () {
  'use strict';

  (function () {
    var st = document.createElement('style');
    st.textContent = '#agent-app [hidden]{display:none!important}';
    document.head.appendChild(st);
  })();
  var root = document.getElementById('agent-app');
  if (!root) return;

  var rawLang = (root.getAttribute('data-lang') || document.documentElement.lang || 'en').toLowerCase().split('-')[0];
  var lang = (rawLang === 'ar' || rawLang === 'fr' || rawLang === 'tr' || rawLang === 'ckb') ? rawLang : 'en';
  var basePath = root.getAttribute('data-search-base') || (lang !== 'en' ? '../assets/search' : 'assets/search');

  var I18N_MAP = {
    en: {
      loading: 'Loading network index…',
      error: 'Could not load the search index. Please refresh and try again.',
      allSites: 'All sites',
      resultsCount: function (n, s) { return n + (n === 1 ? ' result' : ' results') + ' across ' + s + (s === 1 ? ' site' : ' sites'); },
      resultsInSite: function (n, name) { return n + (n === 1 ? ' result' : ' results') + ' in ' + name; },
      noResults: 'No strong matches in the Infinitle network for this query. Infinitle covers the UAE, Gulf, and 21 West Asia and Middle East countries — try one of the suggested queries above.',
      showMore: 'Show more results',
      openPage: 'Open page ↗',
      deepLoaded: 'Full page snippets loaded for this site',
      readyMeta: function (docs, sites, totalAll) { return totalAll ? ('Indexed: ' + totalAll.toLocaleString('en-US') + ' pages across ' + sites + ' domains (5 languages; ' + docs.toLocaleString('en-US') + ' in English) · Live search, not AI') : ('Indexed: ' + docs.toLocaleString('en-US') + ' pages across ' + sites + ' domains · Live search, not AI'); },
      groupBySite: 'Group by site',
      rankAll: 'Best match'
    },
    ar: {
      loading: 'جارٍ تحميل فهرس الشبكة…',
      error: 'تعذّر تحميل فهرس البحث. حاول تحديث الصفحة.',
      allSites: 'كل المواقع',
      resultsCount: function (n, s) { return n + ' نتيجة عبر ' + s + (s === 1 ? ' موقع' : ' مواقع'); },
      resultsInSite: function (n, name) { return n + ' نتيجة في ' + name; },
      noResults: 'لا توجد نتائج مطابقة قوية في شبكة إنفينيتل لهذا البحث. تغطي الشبكة الإمارات والخليج و12 دولة في الشرق الأوسط — جرّب أحد الاقتراحات أعلاه.',
      showMore: 'عرض المزيد من النتائج',
      openPage: 'فتح الصفحة ↗',
      deepLoaded: 'تم تحميل النصوص الكاملة لهذا الموقع',
      readyMeta: function (docs, sites, totalAll) { return totalAll ? ('مفهرس: ' + totalAll.toLocaleString('en-US') + ' صفحة عبر ' + sites + ' نطاقاً (5 لغات؛ ' + docs.toLocaleString('en-US') + ' بالعربية) · بحث مباشر بدون ذكاء اصطناعي') : ('مفهرس: ' + docs.toLocaleString('en-US') + ' صفحة عبر ' + sites + ' نطاقاً · بحث مباشر بدون ذكاء اصطناعي'); },
      groupBySite: 'تجميع حسب الموقع',
      rankAll: 'الأكثر صلة'
    },
    fr: {
      loading: 'Chargement de l’index du réseau…',
      error: 'Impossible de charger l’index de recherche. Veuillez actualiser la page.',
      allSites: 'Tous les sites',
      resultsCount: function (n, s) { return n + (n === 1 ? ' résultat' : ' résultats') + ' sur ' + s + (s === 1 ? ' site' : ' sites'); },
      resultsInSite: function (n, name) { return n + (n === 1 ? ' résultat' : ' résultats') + ' dans ' + name; },
      noResults: 'Aucune correspondance pertinente sur le réseau Infinitle. Le réseau couvre les EAU, le Golfe et 12 pays du Moyen-Orient — essayez une requête suggérée.',
      showMore: 'Afficher plus de résultats',
      openPage: 'Ouvrir la page ↗',
      deepLoaded: 'Extraits complets chargés pour ce site',
      readyMeta: function (docs, sites, totalAll) { return totalAll ? ('Indexé : ' + totalAll.toLocaleString('fr-FR') + ' pages sur ' + sites + ' domaines (5 langues ; ' + docs.toLocaleString('fr-FR') + ' en français) · Recherche directe, sans IA') : ('Indexé : ' + docs.toLocaleString('fr-FR') + ' pages sur ' + sites + ' domaines · Recherche directe, sans IA'); },
      groupBySite: 'Grouper par site',
      rankAll: 'Meilleure correspondance'
    },
    tr: {
      loading: 'Ağ dizini yükleniyor…',
      error: 'Arama dizini yüklenemedi. Lütfen sayfayı yenileyin.',
      allSites: 'Tüm siteler',
      resultsCount: function (n, s) { return s + ' sitede ' + n + ' sonuç'; },
      resultsInSite: function (n, name) { return name + ' içinde ' + n + ' sonuç'; },
      noResults: 'Eşleşen sayfa bulunamadı. Daha genel terimler deneyin.',
      showMore: 'Daha fazla sonuç göster',
      openPage: 'Sayfayı aç ↗',
      deepLoaded: 'Bu site için tam özetler yüklendi',
      readyMeta: function (docs, sites, totalAll) { return totalAll ? ('Dizinlenen: ' + sites + ' alan adında ' + totalAll.toLocaleString('tr-TR') + ' sayfa (5 dil; ' + docs.toLocaleString('tr-TR') + ' Türkçe) · Canlı arama, yapay zekâ değil') : ('Dizinlenen: ' + sites + ' alan adında ' + docs.toLocaleString('tr-TR') + ' sayfa · Canlı arama, yapay zekâ değil'); },
      groupBySite: 'Siteye göre grupla',
      rankAll: 'En iyi eşleşme'
    },
    ckb: {
      loading: 'بارکردنی پێڕستی تۆڕ…',
      error: 'پێڕستی گەڕان بارنەکرا. تکایە پەڕەکە نوێ بکەرەوە.',
      allSites: 'هەموو ماڵپەڕەکان',
      resultsCount: function (n, s) { return n + ' ئەنجام لە ' + s + ' ماڵپەڕدا'; },
      resultsInSite: function (n, name) { return n + ' ئەنجام لە ' + name; },
      noResults: 'هیچ پەڕەیەکی هاوتا نەدۆزرایەوە. وشەی فراوانتر تاقی بکەرەوە.',
      showMore: 'ئەنجامی زیاتر پیشان بدە',
      openPage: 'کردنەوەی پەڕە ↗',
      deepLoaded: 'پوختەی تەواو بۆ ئەم ماڵپەڕە بارکرا',
      readyMeta: function (docs, sites, totalAll) { return totalAll ? ('پێڕستکراو: ' + totalAll.toLocaleString('en-US') + ' پەڕە لە ' + sites + ' دۆمەیندا (5 زمان؛ ' + docs.toLocaleString('en-US') + ' بە کوردی) · گەڕانی ڕاستەوخۆ، نەک ژیریی دەستکرد') : ('پێڕستکراو: ' + docs.toLocaleString('en-US') + ' پەڕە لە ' + sites + ' دۆمەیندا · گەڕانی ڕاستەوخۆ، نەک ژیریی دەستکرد'); },
      groupBySite: 'پۆلێنکردن بەپێی ماڵپەڕ',
      rankAll: 'باشترین هاوتا'
    }
  };
  var I18N = I18N_MAP[lang] || I18N_MAP.en;

  var input = root.querySelector('.ag-input');
  var clearBtn = root.querySelector('.ag-clear');
  var form = root.querySelector('.ag-form');
  var statusEl = root.querySelector('.ag-status');
  var filtersEl = root.querySelector('.ag-filters');
  var resultsEl = root.querySelector('.ag-results');
  var moreBtn = root.querySelector('.ag-more');
  var modeToggle = root.querySelector('.ag-mode');
  var chips = root.querySelectorAll('.ag-chip');

  var state = {
    loaded: false,
    loading: null,
    sites: [],
    docs: [],
    tokenMap: Object.create(null),
    vocab: [],
    shards: Object.create(null),
    activeSite: 'all',
    grouped: false,
    query: '',
    lastMatches: [],
    shown: 18
  };

  var DIACRITICS_AR = /[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]/g;
  var NON_WORD = /[^\p{L}\p{N}]+/gu;

  function normText(s) {
    if (!s) return '';
    var out = String(s).toLowerCase();
    if (out.normalize) out = out.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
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
      var w = parts[i];
      if (w.length >= 2) out.push(w);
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

  var STOP_WORDS = Object.create(null);
  ('a an the in on of for to and or with at by from is are was were be been best top good how what where when why who which near me my list directory guide guides rated about into all more most find search show your our this that these ' +
   'في من على الي عن مع او و هل ما كيف اين افضل احسن دليل قائمه كل ' +
   'le la les de du des en dans pour par sur avec et ou un une au aux meilleur meilleurs ' +
   've veya ile icin da iyi bir bu rehber لە بۆ بە یان باشترین').split(' ').forEach(function (w) { if (w) STOP_WORDS[w] = 1; });

  var GEO_WORDS = Object.create(null);
  ('dubai uae emirates abu dhabi sharjah ajman ras khaimah fujairah umm quwain gulf gcc middle east mena khda adek spea dha doh israel iran palestine syria yemen cyprus armenia azerbaijan georgia lebanon jordan iraq turkey morocco egypt qatar kuwait oman bahrain saudi arabia tel aviv jaffa jerusalem haifa tehran ramallah beirut damascus baghdad amman cairo istanbul riyadh doha muscat manama sanaa nicosia yerevan baku tbilisi casablanca west asia ' +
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

  var indexCache = Object.create(null);
  var indexPromises = Object.create(null);

  function compileIndexData(data) {
    var sites = data.sites || [];
    var rawDocs = data.docs || [];
    var tokenMap = Object.create(null);
    var docs = new Array(rawDocs.length);
    for (var i = 0; i < rawDocs.length; i++) {
      var r = rawDocs[i];
      var site = sites[r[0]] || {};
      var nt = normText(r[2]);
      var nd = normText(r[3]);
      var nk = normText(r[4]);
      var ns = normText((site.name || '') + ' ' + (site.id || '') + ' ' + (site.short_ar || ''));
      docs[i] = { i: i, s: r[0], u: r[1], t: r[2], d: r[3], k: r[4], nt: nt, nd: nd, nk: nk, ns: ns, nb: '' };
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
    return { sites: sites, docs: docs, tokenMap: tokenMap, vocab: Object.keys(tokenMap) };
  }

  function applyIndexToState(targetLang, idx) {
    state.activeLang = targetLang;
    state.sites = idx.sites;
    state.docs = idx.docs;
    state.tokenMap = idx.tokenMap;
    state.vocab = idx.vocab;
    state.loaded = true;
  }

  function ensureIndex(targetLang) {
    var tl = targetLang || lang;
    if (indexCache[tl]) {
      applyIndexToState(tl, indexCache[tl]);
      return Promise.resolve(indexCache[tl]);
    }
    if (indexPromises[tl]) return indexPromises[tl];
    statusEl.textContent = I18N.loading;
    indexPromises[tl] = Promise.all([fetch(basePath + '/' + tl + '/index.json')
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      }), loadSchoolRanking(basePath)])
      .then(function (loaded) { return loaded[0]; })
      .then(function (data) {
        var compiled = compileIndexData(data);
        indexCache[tl] = compiled;
        applyIndexToState(tl, compiled);
        if (!state.query) statusEl.textContent = I18N.readyMeta(compiled.docs.length, compiled.sites.length);
        return compiled;
      })
      .catch(function () {
        delete indexPromises[tl];
        statusEl.textContent = I18N.error;
      });
    return indexPromises[tl];
  }

  function loadShard(siteId) {
    var tl = state.activeLang || lang;
    var shardKey = tl + ':' + siteId;
    if (!siteId || siteId === 'all' || state.shards[shardKey]) return Promise.resolve();
    state.shards[shardKey] = 'loading';
    return fetch(basePath + '/' + tl + '/sites/' + siteId + '.json')
      .then(function (r) { return r.ok ? r.json() : []; })
      .then(function (rows) {
        var map = Object.create(null);
        for (var i = 0; i < rows.length; i++) map[rows[i][0]] = [rows[i][1] || '', rows[i][2] || ''];
        state.shards[shardKey] = map;
        var siteObj = null;
        for (var s = 0; s < state.sites.length; s++) {
          if (state.sites[s].id === siteId) { siteObj = state.sites[s]; break; }
        }
        if (!siteObj) return;
        for (var d = 0; d < state.docs.length; d++) {
          var doc = state.docs[d];
          if (doc.s === siteObj.i && map[doc.u]) {
            doc.body = map[doc.u][1];
            doc.nb = normText(map[doc.u][0] + ' ' + map[doc.u][1]);
            var toks = tokenize(doc.nb);
            for (var k = 0; k < toks.length; k++) {
              var tk = toks[k];
              if (!state.tokenMap[tk]) {
                state.tokenMap[tk] = [doc.i];
                state.vocab.push(tk);
              } else if (state.tokenMap[tk].indexOf(doc.i) === -1) {
                state.tokenMap[tk].push(doc.i);
              }
            }
          }
        }
        if (state.query) runSearch(state.query, true);
      })
      .catch(function () { delete state.shards[shardKey]; });
  }


  var SYNONYMS = {
    'اسرائيل':['israel'],'إسرائيل':['israel'],'ايران':['iran'],'إيران':['iran'],'فلسطين':['palestine'],'لبنان':['lebanon'],'سوريا':['syria'],'اليمن':['yemen'],'قبرص':['cyprus'],'ارمينيا':['armenia'],'أرمينيا':['armenia'],'اذربيجان':['azerbaijan'],'أذربيجان':['azerbaijan'],'جورجيا':['georgia'],'القدس':['jerusalem'],'بيروت':['beirut'],'طهران':['tehran'],'دمشق':['damascus'],'بغداد':['baghdad'],'عمان':['amman'],'القاهره':['cairo'],'اسطنبول':['istanbul'],'الرياض':['riyadh'],'الدوحه':['doha'],'مسقط':['muscat'],'المنامه':['manama'],'صنعاء':['sanaa'],'نيقوسيا':['nicosia'],'يريفان':['yerevan'],'باكو':['baku'],'تبليسي':['tbilisi'],'طعام':['food','dining','restaurant'],'مطعم':['restaurant','dining'],'مطاعم':['restaurants','dining'],'مدرسه':['school','schools'],'مدارس':['schools'],'مستشفى':['hospital','health'],'عقار':['property'],'عقارات':['property'],'منطقه':['zone','zones'],'مناطق':['zones'],
    food:['dining','restaurant','restaurants','cuisine'], eat:['dining','restaurant','restaurants'], eating:['dining','restaurant'],
    restaurant:['dining','restaurants','food'], restaurants:['dining','restaurant','food'],
    school:['schools','education'], schools:['school','education'], hospital:['hospitals','health','clinic'], hospitals:['hospital','health'],
    clinic:['clinics','health','aesthetics'], doctor:['doctors','health','surgeons'],
    property:['properties','real','estate','apartments','villas'], house:['property','villa','apartment'], home:['property','neighbourhoods'],
    zone:['zones','free','neighbourhoods','districts'], zones:['zone','free','neighbourhoods'],
    shopping:['boutiques','shops','retail'], shop:['boutiques','shopping'], hotel:['hotels','luxury'], hotels:['hotel','luxury'],
    museum:['heritage','culture','museums'], beach:['neighbourhoods','heritage'], visa:['guidelines','residency'],
    business:['free','zones','setup','company'], company:['free','zones','business'], job:['guidelines','business'],
    diamond:['diamonds','lab'], robot:['robots','robotics','humanoid'], camel:['camels','racing'],
    tel:['aviv'], jaffa:['tel','aviv'], tehran:['iran'], jerusalem:['israel','palestine'], ramallah:['palestine'],
    beirut:['lebanon'], damascus:['syria'], baghdad:['iraq'], amman:['jordan'], cairo:['egypt'], istanbul:['turkey'],
    riyadh:['saudi','arabia'], doha:['qatar'], muscat:['oman'], manama:['bahrain'], sanaa:['yemen'],
    nicosia:['cyprus'], yerevan:['armenia'], baku:['azerbaijan'], tbilisi:['georgia'], casablanca:['morocco']
  };

  function expandToken(qTok) {
    var hits = [];
    if (state.tokenMap[qTok]) hits.push({ tok: qTok, w: 1.0 });
    var syns = SYNONYMS[qTok] || [];
    for (var si2 = 0; si2 < syns.length; si2++) if (state.tokenMap[syns[si2]]) hits.push({ tok: syns[si2], w: 0.85 });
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
    { site: 'finedining', terms: ['food','eat','eating','cuisine','restaurant','restaurants','fine dining','michelin','مطعم','مطاعم','المطاعم','restoran','restoranlar','چێشتخانە','ڕیستۆرانت'] },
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
    var dedup = [];
    var seenT = Object.create(null);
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

    var scores = Object.create(null);
    var coreHit = Object.create(null);
    var geoHit = Object.create(null);
    var coreDocPresence = [];

    function scoreList(toks, mult, hitMap, recordPresence) {
      for (var t = 0; t < toks.length; t++) {
        var expanded = expandToken(toks[t]);
        if (recordPresence) coreDocPresence.push(expanded.length > 0);
        var bestForDoc = Object.create(null);
        for (var e = 0; e < expanded.length; e++) {
          var term = expanded[e].tok;
          var tw = expanded[e].w;
          var postings = state.tokenMap[term];
          if (!postings) continue;
          var idf = Math.log(1 + state.docs.length / (postings.length + 1));
          for (var p = 0; p < postings.length; p++) {
            var docIdx = postings[p];
            var doc = state.docs[docIdx];
            var fieldW = 1.0;
            if (doc.nt.indexOf(term) !== -1) fieldW = 8.0;
            else if (doc.nk.indexOf(term) !== -1) fieldW = 3.2;
            else if (doc.nd.indexOf(term) !== -1) fieldW = 1.8;
            else if (doc.nb && doc.nb.indexOf(term) !== -1) fieldW = 1.2;
            var siteBonus = (doc.ns && (doc.ns.indexOf(term) !== -1 || (term.indexOf('robot') === 0 && doc.ns.indexOf('robos') !== -1))) ? 5.0 : 0;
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
      var res = [];
      var phrase = core.join(' ');
      for (var idxStr in scores) {
        var ch = coreHit[idxStr] || 0;
        var docIdx2 = Number(idxStr);
        var doc2 = state.docs[docIdx2];
        var sObj2 = (state.siteByIdx ? state.siteByIdx[doc2.s] : state.sites[doc2.s]) || {};
        var sNorm2 = normText((sObj2.name || '') + ' ' + (sObj2.id || ''));
        var isSpecHome = (doc2.u === '/' || doc2.u === '/ar/') && ch >= 1 && (doc2.nt.indexOf(core[0]) !== -1 || (core[1] && doc2.nt.indexOf(core[1]) !== -1) || sNorm2.indexOf(core[0]) !== -1 || (core[1] && sNorm2.indexOf(core[1]) !== -1) || (core.join(' ').indexOf('robot') !== -1 && sNorm2.indexOf('robos') !== -1));
        if (ch < minCore && !isSpecHome) continue;
        if (requireTitleOnSingle) {
          var inTitle = false;
          for (var ct = 0; ct < core.length; ct++) {
            if (doc2.nt.indexOf(core[ct]) !== -1) { inTitle = true; break; }
          }
          if (!inTitle) continue;
        }
        var cov = ch / core.length;
        var score = scores[idxStr] * (0.35 + 0.65 * cov * cov);
        if (core.length > 1) {
          if (doc2.nt.indexOf(phrase) !== -1) score *= 2.0;
          else if (doc2.nk.indexOf(phrase) !== -1 || doc2.nd.indexOf(phrase) !== -1) score *= 1.4;
        }
        score = applyGeoRank(doc2, score, specificPlace, sObj2.base || '');
        if ((doc2.u.indexOf('privacy') !== -1 || doc2.u.indexOf('sitemap') !== -1 || doc2.u.indexOf('disclaimer') !== -1 || doc2.u.indexOf('404') !== -1) && nq.indexOf('privacy') === -1 && nq.indexOf('خصوصي') === -1) {
          score *= 0.25;
        }
        if (score < minScore) continue;
        res.push({ doc: doc2, score: score, cov: cov });
      }
      res.sort(function (a, b) { return b.score !== a.score ? b.score - a.score : a.doc.i - b.doc.i; });
      if (!res.length) return [];
      var cutoff = Math.max(minScore, res[0].score * 0.22);
      var out = [];
      for (var r2 = 0; r2 < res.length; r2++) {
        if (res[r2].score >= cutoff) out.push(res[r2]);
      }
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
      if (qTokens[i].length >= 2) {
        pats.push(qTokens[i].replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
      }
    }
    if (!pats.length) return safe;
    try {
      var re = new RegExp('(' + pats.join('|') + ')', 'gi');
      return safe.replace(re, '<mark>$1</mark>');
    } catch (e) {
      return safe;
    }
  }

  function renderFilters(allMatches) {
    if (!allMatches.length) {
      filtersEl.innerHTML = '';
      filtersEl.hidden = true;
      return;
    }
    var counts = Object.create(null);
    for (var i = 0; i < allMatches.length; i++) {
      var sIdx = allMatches[i].doc.s;
      counts[sIdx] = (counts[sIdx] || 0) + 1;
    }
    var html = '<button type="button" class="ag-pill' + (state.activeSite === 'all' ? ' is-on' : '') + '" data-site="all">' +
      esc(I18N.allSites) + ' <span>' + allMatches.length + '</span></button>';

    for (var s = 0; s < state.sites.length; s++) {
      var st = state.sites[s];
      var c = counts[st.i] || 0;
      if (!c) continue;
      var label = lang === 'ar' ? (st.short_ar || st.name) : st.name;
      html += '<button type="button" class="ag-pill' + (state.activeSite === st.id ? ' is-on' : '') +
        '" data-site="' + esc(st.id) + '" style="--sc:' + esc(st.color) + '">' +
        '<i></i>' + esc(label) + ' <span>' + c + '</span></button>';
    }
    filtersEl.innerHTML = html;
    filtersEl.hidden = false;
  }

  function renderCard(item, qTokens) {
    var doc = item.doc;
    var site = state.sites[doc.s];
    var href = site.base + doc.u;
    var isExternal = site.id !== 'infinitle';
    var snippet = doc.body && state.activeSite !== 'all' ? doc.body : doc.d;
    var siteLabel = lang === 'ar' ? (site.short_ar + ' · ' + site.name) : site.name;

    return '<a class="ag-res" href="' + esc(href) + '"' +
      (isExternal ? ' target="_blank" rel="noopener"' : '') +
      ' style="--sc:' + esc(site.color) + '">' +
      '<div class="ag-res-top">' +
        '<span class="ag-res-site"><i></i>' + esc(siteLabel) + '</span>' +
        '<span class="ag-res-open">' + esc(I18N.openPage) + '</span>' +
      '</div>' +
      '<h3 class="ag-res-title">' + highlight(doc.t, qTokens) + '</h3>' +
      (snippet ? '<p class="ag-res-desc">' + highlight(snippet, qTokens) + '</p>' : '') +
      '<span class="ag-res-url ltr">' + esc(site.base.replace(/^https?:\/\//, '') + doc.u) + '</span>' +
    '</a>';
  }

  function renderResults() {
    var all = state.lastMatches;
    var qTokens = tokenize(state.query);
    if (!state.query.trim()) {
      resultsEl.innerHTML = '';
      filtersEl.hidden = true;
      moreBtn.hidden = true;
      if (modeToggle) modeToggle.hidden = true;
      if (state.loaded) statusEl.textContent = I18N.readyMeta(state.docs.length, state.sites.length);
      return;
    }

    renderFilters(all);

    var filtered = all;
    var activeSiteObj = null;
    if (state.activeSite !== 'all') {
      filtered = [];
      for (var i = 0; i < all.length; i++) {
        var st = state.sites[all[i].doc.s];
        if (st && st.id === state.activeSite) {
          filtered.push(all[i]);
          activeSiteObj = st;
        }
      }
      if (!activeSiteObj) {
        for (var j = 0; j < state.sites.length; j++) {
          if (state.sites[j].id === state.activeSite) { activeSiteObj = state.sites[j]; break; }
        }
      }
    }

    var siteSet = Object.create(null);
    var siteCount = 0;
    for (var m = 0; m < filtered.length; m++) {
      var sid = filtered[m].doc.s;
      if (!siteSet[sid]) { siteSet[sid] = 1; siteCount++; }
    }

    if (!filtered.length) {
      statusEl.textContent = I18N.noResults;
      resultsEl.innerHTML = '<div class="ag-empty">' + esc(I18N.noResults) + '</div>';
      moreBtn.hidden = true;
      if (modeToggle) modeToggle.hidden = true;
      return;
    }

    if (activeSiteObj) {
      var shardReady = state.shards[activeSiteObj.id] && state.shards[activeSiteObj.id] !== 'loading';
      statusEl.textContent = I18N.resultsInSite(filtered.length, activeSiteObj.name) + (shardReady ? ' · ' + I18N.deepLoaded : '');
    } else {
      statusEl.textContent = I18N.resultsCount(filtered.length, siteCount);
    }

    if (modeToggle) {
      modeToggle.hidden = state.activeSite !== 'all' || siteCount < 2;
      modeToggle.textContent = state.grouped ? I18N.rankAll : I18N.groupBySite;
    }

    var slice = filtered.slice(0, state.shown);
    if (state.grouped && state.activeSite === 'all') {
      var groups = Object.create(null);
      var order = [];
      for (var g = 0; g < slice.length; g++) {
        var si = slice[g].doc.s;
        if (!groups[si]) { groups[si] = []; order.push(si); }
        groups[si].push(slice[g]);
      }
      var gHtml = '';
      for (var o = 0; o < order.length; o++) {
        var sObj = state.sites[order[o]];
        gHtml += '<div class="ag-group"><div class="ag-group-h" style="--sc:' + esc(sObj.color) + '"><i></i>' +
          esc(lang === 'ar' ? (sObj.short_ar + ' — ' + sObj.name) : sObj.name) +
          '<span>' + groups[order[o]].length + '</span></div><div class="ag-grid">' +
          groups[order[o]].map(function (it) { return renderCard(it, qTokens); }).join('') +
          '</div></div>';
      }
      resultsEl.innerHTML = gHtml;
    } else {
      resultsEl.innerHTML = '<div class="ag-grid">' +
        slice.map(function (it) { return renderCard(it, qTokens); }).join('') +
        '</div>';
    }

    moreBtn.hidden = filtered.length <= state.shown;
    if (!moreBtn.hidden) {
      moreBtn.textContent = I18N.showMore + ' (' + (filtered.length - state.shown) + ')';
    }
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

  function runSearch(q, keepShown) {
    state.query = q;
    if (!keepShown) state.shown = 18;
    clearBtn.hidden = !q.length;
    if (!q.trim()) {
      queueQuery('hub', '', 0, lang);
      state.activeSite = 'all';
      state.lastMatches = [];
      renderResults();
      return;
    }
    var targetLang = detectQueryLang(state.query, lang);
    ensureIndex(targetLang).then(function () {
      if (!state.loaded) return;
      state.lastMatches = searchDocs(state.query);
      renderResults();
      if (state.query.trim()) queueQuery('hub', state.query, state.lastMatches.length, detectQueryLang(state.query, lang));
    });
  }

  var debounceTimer = null;
  input.addEventListener('focus', function () { ensureIndex(); });
  input.addEventListener('input', function () {
    cancelPendingQuery('hub');
    clearTimeout(debounceTimer);
    var v = input.value;
    debounceTimer = setTimeout(function () { runSearch(v, false); }, 110);
  });

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    clearTimeout(debounceTimer);
    runSearch(input.value, false);
  });

  clearBtn.addEventListener('click', function () {
    input.value = '';
    state.activeSite = 'all';
    runSearch('', false);
    input.focus();
  });

  filtersEl.addEventListener('click', function (e) {
    var btn = e.target.closest('.ag-pill');
    if (!btn) return;
    var sid = btn.getAttribute('data-site') || 'all';
    state.activeSite = sid;
    state.shown = 18;
    if (sid !== 'all') loadShard(sid);
    renderResults();
  });

  moreBtn.addEventListener('click', function () {
    state.shown += 24;
    renderResults();
  });

  if (modeToggle) {
    modeToggle.addEventListener('click', function () {
      state.grouped = !state.grouped;
      renderResults();
    });
  }

  for (var c = 0; c < chips.length; c++) {
    chips[c].addEventListener('click', function () {
      var q = this.getAttribute('data-q') || this.textContent.trim();
      input.value = q;
      state.activeSite = 'all';
      runSearch(q, false);
      input.focus();
    });
  }

  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && !e.metaKey && !e.ctrlKey && !e.altKey) {
      var tag = (document.activeElement && document.activeElement.tagName || '').toLowerCase();
      if (tag !== 'input' && tag !== 'textarea' && tag !== 'select') {
        e.preventDefault();
        input.focus();
        input.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    } else if (e.key === 'Escape' && document.activeElement === input && input.value) {
      input.value = '';
      state.activeSite = 'all';
      runSearch('', false);
    }
  });

  var initialQ = new URLSearchParams(location.search).get('q');
  if (initialQ) {
    input.value = initialQ;
    runSearch(initialQ, false);
  } else {
    fetch(basePath + '/meta.json')
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (m) {
        if (!m || state.query) return;
        var siteCount = Array.isArray(m.sites) ? m.sites.length : (m.site_count || 19);
        var docCount = (m.languages && m.languages[lang]) || (m.counts && m.counts[lang]) || (m.docs && m.docs[lang]) || m[lang + '_docs'] || m.total_docs;
        if (typeof docCount === 'object' && docCount) docCount = docCount.docs || docCount.pages || docCount.count;
        var totalAll = m.total || 0;
        if (docCount) statusEl.textContent = I18N.readyMeta(docCount, siteCount, totalAll);
      })
      .catch(function () {});
  }
})();
