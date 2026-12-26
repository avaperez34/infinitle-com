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
      noResults: 'No matching pages found across the network. Try broader terms or one of the suggested queries above.',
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
      noResults: 'لم نعثر على نتائج مطابقة. جرّب كلمات أعمّ أو اختر أحد الاقتراحات أعلاه.',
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
      noResults: 'Aucune page correspondante trouvée. Essayez des termes plus larges.',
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

  function ensureIndex() {
    if (state.loaded) return Promise.resolve();
    if (state.loading) return state.loading;
    statusEl.textContent = I18N.loading;
    state.loading = fetch(basePath + '/' + lang + '/index.json')
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (data) {
        state.sites = data.sites || [];
        var rawDocs = data.docs || [];
        var tokenMap = Object.create(null);
        var docs = new Array(rawDocs.length);

        for (var i = 0; i < rawDocs.length; i++) {
          var r = rawDocs[i];
          var nt = normText(r[2]);
          var nd = normText(r[3]);
          var nk = normText(r[4]);
          docs[i] = {
            i: i,
            s: r[0],
            u: r[1],
            t: r[2],
            d: r[3],
            k: r[4],
            nt: nt,
            nd: nd,
            nk: nk,
            nb: ''
          };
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
        state.docs = docs;
        state.tokenMap = tokenMap;
        state.vocab = Object.keys(tokenMap);
        state.loaded = true;
        statusEl.textContent = I18N.readyMeta(docs.length, state.sites.length);
      })
      .catch(function () {
        state.loading = null;
        statusEl.textContent = I18N.error;
      });
    return state.loading;
  }

  function loadShard(siteId) {
    if (!siteId || siteId === 'all' || state.shards[siteId]) return Promise.resolve();
    state.shards[siteId] = 'loading';
    return fetch(basePath + '/' + lang + '/sites/' + siteId + '.json')
      .then(function (r) { return r.ok ? r.json() : []; })
      .then(function (rows) {
        var map = Object.create(null);
        for (var i = 0; i < rows.length; i++) {
          map[rows[i][0]] = [rows[i][1] || '', rows[i][2] || ''];
        }
        state.shards[siteId] = map;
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
      .catch(function () {
        delete state.shards[siteId];
      });
  }

  function expandToken(qTok) {
    var hits = [];
    if (state.tokenMap[qTok]) hits.push({ tok: qTok, w: 1.0 });
    var vocab = state.vocab;
    var qLen = qTok.length;
    var maxEd = qLen >= 7 ? 2 : (qLen >= 4 ? 1 : 0);

    for (var i = 0; i < vocab.length; i++) {
      var v = vocab[i];
      if (v === qTok) continue;
      if (qLen >= 3 && v.indexOf(qTok) === 0) {
        hits.push({ tok: v, w: 0.78 });
      } else if (maxEd > 0 && Math.abs(v.length - qLen) <= maxEd && v.charCodeAt(0) === qTok.charCodeAt(0)) {
        var dist = editDist(qTok, v, maxEd);
        if (dist <= maxEd) {
          hits.push({ tok: v, w: dist === 1 ? 0.58 : 0.36 });
        }
      }
    }
    return hits;
  }

  function searchDocs(rawQuery) {
    var nq = normText(rawQuery).trim();
    var qTokens = tokenize(nq);
    if (!qTokens.length) return [];

    var scores = Object.create(null);
    var matchedTermCount = Object.create(null);

    for (var t = 0; t < qTokens.length; t++) {
      var qt = qTokens[t];
      var expanded = expandToken(qt);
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
          if (doc.nt.indexOf(term) !== -1) fieldW = 6.0;
          else if (doc.nk.indexOf(term) !== -1) fieldW = 3.2;
          else if (doc.nd.indexOf(term) !== -1) fieldW = 2.0;
          else if (doc.nb && doc.nb.indexOf(term) !== -1) fieldW = 1.4;

          var s = tw * fieldW * idf;
          if (!bestForDoc[docIdx] || s > bestForDoc[docIdx]) {
            bestForDoc[docIdx] = s;
          }
        }
      }

      for (var k in bestForDoc) {
        scores[k] = (scores[k] || 0) + bestForDoc[k];
        matchedTermCount[k] = (matchedTermCount[k] || 0) + 1;
      }
    }

    var results = [];
    var totalTerms = qTokens.length;
    for (var idxStr in scores) {
      var docIdx2 = Number(idxStr);
      var doc2 = state.docs[docIdx2];
      var cov = matchedTermCount[idxStr] / totalTerms;
      var score = scores[idxStr] * (0.4 + 0.6 * cov * cov);
      if (totalTerms > 1) {
        if (doc2.nt.indexOf(nq) !== -1) score *= 2.1;
        else if (doc2.nk.indexOf(nq) !== -1 || doc2.nd.indexOf(nq) !== -1) score *= 1.45;
      }
      if ((doc2.u.indexOf('privacy') !== -1 || doc2.u.indexOf('sitemap') !== -1) && nq.indexOf('privacy') === -1 && nq.indexOf('خصوصي') === -1) {
        score *= 0.35;
      }
      results.push({ doc: doc2, score: score, cov: cov });
    }

    results.sort(function (a, b) {
      if (b.score !== a.score) return b.score - a.score;
      return a.doc.i - b.doc.i;
    });
    return results;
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

  function runSearch(q, keepShown) {
    state.query = q;
    if (!keepShown) state.shown = 18;
    clearBtn.hidden = !q.length;
    if (!q.trim()) {
      state.activeSite = 'all';
      state.lastMatches = [];
      renderResults();
      return;
    }
    ensureIndex().then(function () {
      if (!state.loaded) return;
      state.lastMatches = searchDocs(state.query);
      renderResults();
    });
  }

  var debounceTimer = null;
  input.addEventListener('focus', function () { ensureIndex(); });
  input.addEventListener('input', function () {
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
