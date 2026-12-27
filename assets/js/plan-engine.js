/* Infinitle Agent — Deterministic Move / Setup Plan Engine (Zero LLM runtime cost; rules + verified datasets) */
(function () {
  'use strict';
  var app = document.getElementById('plan-app');
  if (!app) return;

  var rawLang = (app.getAttribute('data-lang') || document.documentElement.lang || 'en').toLowerCase().split('-')[0];
  var isAr = rawLang === 'ar';
  var dataUrl = app.getAttribute('data-json') || (rawLang === 'en' ? 'assets/data/plan-data.json' : '../assets/data/plan-data.json');
  var DATA = null;

  var T = isAr ? {
    loading: 'جارٍ تحميل البيانات الموثّقة…',
    err: 'تعذّر تحميل ملف البيانات. يرجى تحديث الصفحة.',
    slotsTitle: 'المعايير المستخلَصة (تحليل قواعدي فوري بدون ذكاء اصطناعي)',
    schoolsH: '1. المدارس المطابقة (internationalschools.ae)',
    neighH: '2. الأحياء القريبة في دبي (dubaimesh.com)',
    propH: '3. المشاريع السكنية وأسعار الدخول (gulfproperty.ae)',
    fzH: '4. المناطق الحرة لتأسيس الشركة (uaefz.ae)',
    lifeH: '5. نمط الحياة والخدمات والإرشادات (الشبكة)',
    costH: '6. ملخّص التكلفة التقديرية للسنة الأولى (من السجلات المعروضة فقط)',
    compareH: 'مقارنة تأسيس الشركات في الخليج: الإمارات مقابل السعودية مقابل قطر',
    luxH: 'عطلة نهاية أسبوع فاخرة في دبي — بدون كحول',
    noMatch: 'لا توجد سجلات مطابقة ضمن هذا النطاق في البيانات الحالية — نعرض هذا الفراغ بشفافية بدلاً من تخمين أرقام.',
    withinBudget: 'ضمن الميزانية',
    overBudget: 'أعلى من الميزانية',
    checked: 'مراجعة',
    source: 'المصدر',
    copyOk: 'تم نسخ رابط الخطة القابل للمشاركة!',
    limitNote: 'الاستخدام المجاني اليومي:',
    perYear: 'درهم/سنة',
    twoKids: 'لطفلين',
    alcGap: 'إفصاح شفاف: في قاعدة بيانات finedining.ae الحالية، لا توجد مطاعم في دبي موسومة صراحةً بأنها خالية من الكحول (licensed: false)؛ جميع السجلات الثمانية الخالية من الكحول تقع في الشارقة، بينما مطاعم دبي إما مرخّصة أو غير مسجّلة الحالة. يرجى التحقق مباشرة مع المطعم.',
  } : {
    loading: 'Loading verified network datasets…',
    err: 'Could not load verified datasets. Please refresh.',
    slotsTitle: 'Extracted slots (deterministic rules · zero LLM calls)',
    schoolsH: '1. Matching Schools (internationalschools.ae)',
    neighH: '2. Neighbourhoods Near Those Schools (dubaimesh.com)',
    propH: '3. Residential Developments & Entry Prices (gulfproperty.ae)',
    fzH: '4. Free Zones for Solo / Family Founders (uaefz.ae)',
    lifeH: '5. Life Layer: Dining, Clinics, Boutiques & Guidelines',
    costH: '6. First-Year Cost Summary (computed strictly from shown records)',
    compareH: 'Gulf Company Setup Comparison: UAE vs Saudi Arabia vs Qatar',
    luxH: 'Luxury Weekend in Dubai — Alcohol-Free Edition',
    noMatch: 'No matching verified records for this exact filter — shown as an honest data gap rather than invented figures.',
    withinBudget: 'Within budget',
    overBudget: 'Above budget',
    checked: 'Checked',
    source: 'Source',
    copyOk: 'Shareable plan URL copied!',
    limitNote: 'Free plans today:',
    perYear: 'AED/yr',
    twoKids: 'for 2 kids',
    alcGap: 'Honest data disclosure: in the current finedining.ae dataset, 0 Dubai venues are explicitly tagged non-licensed (licensed: false) — all 8 explicitly alcohol-free rows are in Sharjah, while Dubai venues are either licensed (53) or have unrecorded licensing status (227). Verify alcohol-free dining directly with each venue; alcohol-free luxury experiences, boutiques, heritage style and Dubai alcohol rules are listed below.',
  };

  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function fmtAed(n) {
    if (n == null || isNaN(n)) return '—';
    return 'AED ' + Math.round(Number(n)).toLocaleString('en-US');
  }
  function proofDate(key) {
    return DATA && DATA.dataset_proof && DATA.dataset_proof[key] ? DATA.dataset_proof[key].date : '';
  }
  function badge(tier) {
    var cls = tier === 'Official' ? 'b-off' : (tier === 'Official site' ? 'b-site' : (tier === 'Secondary' ? 'b-sec' : 'b-ind'));
    return '<span class="v-badge ' + cls + '">' + esc(tier || 'Official site') + '</span>';
  }
  function dateLabel(site) {
    var keys = {'internationalschools.ae':'schools','dubaimesh.com':'neighborhoods','gulfproperty.ae':'developments','uaefz.ae':'free_zones','finedining.ae':'dining','antiaging.ae':'clinics','elites.ae':'elites','dubaiguidelines.com':'guidelines','oldmoney.ae':'oldmoney','dubaiboutiques.com':'boutiques'};
    var key = keys[site];
    var recorded = key && DATA && DATA.dataset_proof && DATA.dataset_proof[key] && DATA.dataset_proof[key].basis === 'recorded';
    var labels = {
      en:['Last checked','Data as of'], ar:['آخر تحقق','البيانات بتاريخ'],
      fr:['Dernière vérification','Données au'], tr:['Son kontrol','Veri tarihi'],
      ckb:['دوایین پشکنین','زانیارییەکان بەرواری']
    };
    var l = (document.documentElement.lang || 'en').toLowerCase().split('-')[0];
    return (labels[l] || labels.en)[recorded ? 0 : 1];
  }
  function ledger(site, url, checked, tier) {
    return '<div class="v-ledger"><span>' + esc(T.source) + ': <a href="' + esc(url) + '" target="_blank" rel="noopener">' + esc(site) + '</a></span> · <span translate="no">' + esc(dateLabel(site)) + ' ' + esc(checked || '—') + '</span> · ' + badge(tier) + '</div>';
  }

  // Deterministic slot extraction (EN + AR regex rules — zero LLM calls)
  function parsePrompt(text) {
    var q = String(text || '').trim();
    var presetButtons = document.querySelectorAll('[data-canonical-q]');
    for (var pi = 0; pi < presetButtons.length; pi++) {
      if (presetButtons[pi].getAttribute('data-q') === q) {
        var canonicalSlots = parsePrompt(presetButtons[pi].getAttribute('data-canonical-q'));
        canonicalSlots.raw = q;
        return canonicalSlots;
      }
    }
    var low = q.toLowerCase().replace(/̇/g, '');
    var slots = {
      preset: 'custom',
      city: 'Dubai',
      kids: 2,
      curriculum: 'French',
      budget: 80000,
      goal: 'move',
      noAlcohol: false,
      raw: q
    };

    if (/saudi|qatar|arabie saoudite|suudi|سعودیە|السعودية|قطر|vs\s+saudi|مقارنة/.test(low)) {
      slots.preset = 'gulf-setup';
      slots.goal = 'compare_setup';
      return slots;
    }
    if (/weekend|week-end|hafta sonu|کۆتایی هەفتە|alcohol|alcool|alkol|کحول|بدون كحول|عطلة نهاية|luxury weekend/.test(low)) {
      slots.preset = 'dubai-luxury';
      slots.goal = 'luxury_weekend';
      slots.noAlcohol = /no alcohol|alcohol-free|sans alcool|alkolsüz|بەبێ کحول|بدون كحول|halal/.test(low);
      slots.city = 'Dubai';
      return slots;
    }

    // Hard geography extraction
    if (/abu dhabi|abou dabi|أبوظبي|ئەبو زەبی/.test(low)) slots.city = 'Abu Dhabi';
    else if (/sharjah|charjah|şarika|الشارقة|شارقە/.test(low)) slots.city = 'Sharjah';
    else slots.city = 'Dubai';

    // Kids count
    var km = low.match(/(\d+)\s*(?:kids?|children|enfants?|çocuk|cocuk|منداڵ|أطفال|طفل)/);
    if (km) slots.kids = Math.max(1, Math.min(6, parseInt(km[1], 10)));
    else if (/(?:two|deux|iki|دوو)\s+(?:kids?|children|enfants?|çocuk|منداڵ)|طفلين|طفلان/.test(low)) slots.kids = 2;
    else if (/(?:three|trois|üç|سێ)\s+(?:kids?|children|enfants?|çocuk|منداڵ)|ثلاثة/.test(low)) slots.kids = 3;
    else if (/(?:one|un|bir|یەک)\s+(?:kid|child|enfant|çocuk|منداڵ)|طفل واحد/.test(low)) slots.kids = 1;

    // Curriculum
    if (/french|français|francaise|française|fransız|فەرەنسی|فرنسي|الفرنسي/.test(low)) slots.curriculum = 'French';
    else if (/british|\buk\b|britannique|ingiliz|ingilizce|İngiliz|بەریتانی|بريطاني/.test(low)) slots.curriculum = 'British';
    else if (/american|américain|américaine|\bus\b|amerikan|ئەمریکی|أمريكي/.test(low)) slots.curriculum = 'American';
    else if (/\bib\b|international baccalaureate|البكالوريا/.test(low)) slots.curriculum = 'IB';
    else if (/indian|indien|hint|هیندی|هندي/.test(low)) slots.curriculum = 'Indian';
    else if (/german|allemand|alman|ئەڵمانی|ألماني/.test(low)) slots.curriculum = 'German';
    else slots.curriculum = 'Any';

    // Budget (AED)
    var bm = low.match(/(?:aed|درهم)?\s*(\d{2,3}[,\s]?\d{3}|\d{2,3}k)/i);
    if (bm) {
      var rawB = bm[1].replace(/[,\s]/g, '').toLowerCase();
      slots.budget = rawB.endsWith('k') ? parseInt(rawB, 10) * 1000 : parseInt(rawB, 10);
    }

    if (/company|business|free zone|entreprise|société|şirket|کۆمپانیا|تأسيس|شركة/.test(low)) slots.goal = 'move_and_company';
    else slots.goal = 'move';
    return slots;
  }

  function mapAreasToNeighs(areas, neighs) {
    var out = [], seen = {};
    var areaMap = {
      'oud metha': ['deira', 'downtown-dubai', 'al-wasl'],
      'meydan': ['downtown-dubai', 'business-bay', 'dubai-hills'],
      'al qouz': ['al-wasl', 'jumeirah', 'al-barsha'],
      'meadows': ['dubai-marina', 'jlt', 'al-barsha'],
      'rowaiyah': ['dubai-silicon-oasis', 'dubailand', 'mirdif'],
      'barsha': ['al-barsha', 'dubai-hills', 'umm-suqeim'],
      'jumeirah': ['jumeirah', 'al-wasl', 'umm-suqeim'],
      'marina': ['dubai-marina', 'jlt', 'palm-jumeirah'],
    };
    var wanted = [];
    for (var i = 0; i < areas.length; i++) {
      var a = String(areas[i] || '').toLowerCase();
      for (var k in areaMap) {
        if (a.indexOf(k) !== -1) wanted = wanted.concat(areaMap[k]);
      }
    }
    if (!wanted.length) wanted = ['downtown-dubai', 'dubai-hills', 'al-barsha', 'jumeirah', 'dubai-marina'];
    for (var w = 0; w < wanted.length; w++) {
      for (var n = 0; n < neighs.length; n++) {
        if (neighs[n].slug === wanted[w] && !seen[neighs[n].slug]) {
          seen[neighs[n].slug] = 1;
          out.push(neighs[n]);
        }
      }
    }
    return out.slice(0, 6);
  }

  function checkDailyCap() {
    try {
      var key = 'inf_plan_cap_' + new Date().toISOString().slice(0, 10);
      var used = parseInt(localStorage.getItem(key) || '0', 10) + 1;
      localStorage.setItem(key, String(used));
      return used;
    } catch (e) { return 1; }
  }

  function syncUrl(slots) {
    try {
      var u = new URL(location.href);
      u.searchParams.set('preset', slots.preset);
      u.searchParams.set('city', slots.city);
      u.searchParams.set('kids', String(slots.kids));
      u.searchParams.set('curriculum', slots.curriculum);
      u.searchParams.set('budget', String(slots.budget));
      u.searchParams.set('q', slots.raw);
      history.replaceState(null, '', u.toString());
    } catch (e) {}
  }

  function updateLeadHidden(slots) {
    var f = document.getElementById('plan-lead-form');
    if (!f) return;
    var setVal = function (name, val) {
      var el = f.querySelector('input[name="' + name + '"]');
      if (el) el.value = val;
    };
    setVal('plan_preset', slots.preset);
    setVal('plan_city', slots.city);
    setVal('plan_curriculum', slots.curriculum);
    setVal('plan_budget_aed', String(slots.budget));
    setVal('plan_url', location.href);
    var sp = new URLSearchParams(location.search);
    setVal('utm_source', sp.get('utm_source') || 'infinitle_plan');
    setVal('utm_campaign', sp.get('utm_campaign') || slots.preset);
  }

  function renderGulfSetup(slots) {
    var cs = DATA.country_setup || {};
    var order = ['uae', 'saudi-arabia', 'qatar'];
    var html = '<section class="p-sec"><h2>' + esc(T.compareH) + '</h2><div class="p-grid-3">';
    for (var i = 0; i < order.length; i++) {
      var k = order[i], c = cs[k];
      if (!c) continue;
      var fz = c.free_zones || {}, sc = c.schools || {}, pr = c.property || {};
      html += '<article class="p-card"><h3>' + esc(isAr ? c.name_ar : c.name_en) + '</h3>' +
        '<p><strong>' + (isAr ? 'المناطق الحرة وتأسيس الشركات:' : 'Free zones &amp; setup:') + '</strong> ' + esc(isAr ? fz.summary_ar : fz.summary_en) + '</p>' +
        '<p><strong>' + (isAr ? 'المدارس الدولية:' : 'International schools:') + '</strong> ' + esc(isAr ? sc.summary_ar : sc.summary_en) + '</p>' +
        '<p><strong>' + (isAr ? 'العقارات:' : 'Property:') + '</strong> ' + esc(isAr ? pr.summary_ar : pr.summary_en) + '</p>' +
        ledger(k === 'uae' ? 'uaefz.ae' : 'middleeastagent.com', fz.url || 'https://middleeastagent.com/', k === 'uae' ? proofDate('free_zones') : (DATA.country_setup[k].checked || ''), 'Official site') +
        '</article>';
    }
    html += '</div></section>';

    // Add lowest published UAE free zones from uaefz.ae
    var pricedFz = DATA.free_zones.filter(function (z) { return typeof z.aed === 'number' && z.aed > 0; }).sort(function (a, b) { return a.aed - b.aed; }).slice(0, 6);
    html += '<section class="p-sec"><h2>' + (isAr ? 'أقل باقات التأسيس المعلنة في الإمارات (uaefz.ae)' : 'Lowest Published UAE Free Zone Entry Packages (uaefz.ae)') + '</h2><div class="p-grid-3">';
    for (var j = 0; j < pricedFz.length; j++) {
      var z = pricedFz[j];
      html += '<article class="p-card"><h3><a href="' + esc(z.url) + '" target="_blank" rel="noopener">' + esc(z.name) + '</a></h3>' +
        '<div class="p-kpi">' + fmtAed(z.aed) + '</div><p class="p-sub">' + esc(z.emirate) + ' · ' + esc(z.authority) + '</p>' +
        '<p>' + esc(z.price_text) + '</p>' +
        ledger('uaefz.ae', z.source_url || z.url, z.checked, z.confidence) + '</article>';
    }
    html += '</div><p class="p-note">' + (isAr ? 'لمقارنة تفصيلية بين جميع الدول الـ 12 عبر 17 قطاعاً، افتح <a href="compare.html">محرّك المقارنة الكامل ←</a>.' : 'For side-by-side comparison across all 12 countries and 17 topics, open the <a href="compare.html">Full Compare Engine →</a>.') + '</p></section>';
    return html;
  }

  function renderLuxuryWeekend(slots) {
    var html = '<section class="p-sec"><h2>' + esc(T.luxH) + '</h2>';
    if (slots.noAlcohol) {
      html += '<div class="p-gap">' + esc(T.alcGap) + '</div>';
    }
    html += '<h3>' + (isAr ? 'خدمات خاصة وفاخرة في دبي (elites.ae)' : 'Private &amp; Luxury Services in Dubai (elites.ae)') + '</h3><div class="p-grid-3">';
    var dxbElites = DATA.elites.filter(function (e) { return /dubai|uae/i.test(e.where || 'Dubai'); }).slice(0, 6);
    for (var i = 0; i < dxbElites.length; i++) {
      var e = dxbElites[i];
      html += '<article class="p-card"><h4><a href="' + esc(e.url) + '" target="_blank" rel="noopener">' + esc(e.name) + '</a></h4>' +
        '<p class="p-sub">' + esc(e.cat) + ' · ' + esc(e.where) + '</p><p>' + esc(e.note) + '</p>' +
        ledger('elites.ae', e.source_url || e.url, e.checked, e.confidence) + '</article>';
    }
    html += '</div><h3>' + (isAr ? 'المطاعم الفاخرة في دبي (finedining.ae)' : 'Top Dubai Fine Dining Venues (finedining.ae)') + '</h3><div class="p-grid-3">';
    var topD = DATA.dining.slice(0, 6);
    for (var j = 0; j < topD.length; j++) {
      var v = topD[j];
      var licLbl = v.licensed === true ? (isAr ? 'مرخّص (يقدّم كحولاً)' : 'Licensed (serves alcohol)') : (v.licensed === false ? (isAr ? 'بدون كحول' : 'Alcohol-free') : (isAr ? 'حالة الترخيص غير مسجّلة' : 'Licensing status unrecorded'));
      html += '<article class="p-card"><h4><a href="' + esc(v.url) + '" target="_blank" rel="noopener">' + esc(v.name) + '</a></h4>' +
        '<p class="p-sub">' + esc(v.area) + ' · ' + esc(v.cuisine) + ' · <strong>' + esc(licLbl) + '</strong></p>' +
        ledger('finedining.ae', v.source_url || v.url, v.checked, v.confidence) + '</article>';
    }
    html += '</div><h3>' + (isAr ? 'أناقة الخليج والمتاجر وقواعد دبي' : 'Quiet Luxury Style, Boutiques &amp; Dubai Rules') + '</h3><div class="p-grid-3">' +
      '<article class="p-card"><h4><a href="https://oldmoney.ae/" target="_blank" rel="noopener">oldmoney.ae</a></h4><p>' + (isAr ? '11 دليل أناقة لأجواء الخليج والفخامة الهادئة.' : '11 editorial style guides for Gulf climate &amp; quiet luxury.') + '</p>' + ledger('oldmoney.ae', 'https://oldmoney.ae/', proofDate('oldmoney'), 'Official site') + '</article>' +
      '<article class="p-card"><h4><a href="https://dubaiboutiques.com/" target="_blank" rel="noopener">dubaiboutiques.com</a></h4><p>' + (isAr ? '139 متجراً منتقى عبر 5 فئات في دبي.' : '139 curated Dubai boutiques across 5 categories.') + '</p>' + ledger('dubaiboutiques.com', 'https://dubaiboutiques.com/', proofDate('boutiques'), 'Official site') + '</article>' +
      '<article class="p-card"><h4><a href="https://dubaiguidelines.com/guide/alcohol-rules.html" target="_blank" rel="noopener">' + (isAr ? 'قوانين الكحول والآداب العامة في دبي' : 'Dubai Alcohol &amp; Public Conduct Rules') + '</a></h4><p>' + (isAr ? 'دليل عملي لقواعد الضيافة والآداب العامة في دبي.' : 'Practical overview of hospitality and public conduct rules in Dubai.') + '</p>' + ledger('dubaiguidelines.com', 'https://dubaiguidelines.com/guide/alcohol-rules.html', proofDate('guidelines'), 'Official') + '</article>' +
      '</div></section>';
    return html;
  }

  function renderMovePlan(slots) {
    // 1. HARD GEOGRAPHY FILTER: city === Dubai strictly excludes other emirates!
    var matchedSchools = DATA.schools.filter(function (s) {
      if (s.emirate.toLowerCase() !== slots.city.toLowerCase()) return false;
      if (slots.curriculum !== 'Any') {
        var cstr = (s.curricula || []).join(' ').toLowerCase();
        if (cstr.indexOf(slots.curriculum.toLowerCase()) === -1) return false;
      }
      return true;
    });
    // Sort by rating quality then fee_min
    var rRank = { 'Outstanding': 1, 'Very Good': 2, 'Good': 3, 'Acceptable': 4 };
    matchedSchools.sort(function (a, b) {
      var ra = rRank[a.rating] || 9, rb = rRank[b.rating] || 9;
      if (ra !== rb) return ra - rb;
      return (a.fee_min || 999999) - (b.fee_min || 999999);
    });

    var html = '<section class="p-sec"><h2>' + esc(T.schoolsH) + '</h2>';
    var lowestSchoolMin = null, lowestSchoolMax = null, lowestSchoolObj = null;
    if (!matchedSchools.length) {
      html += '<div class="p-gap">' + esc(T.noMatch) + '</div>';
    } else {
      html += '<p class="p-note">' + (isAr
        ? 'تم تطبيق تصفية جغرافية صارمة على <strong>' + esc(slots.city) + '</strong> فقط (' + matchedSchools.length + ' مدرسة مطابقة).'
        : 'Hard geography filter applied: <strong>' + esc(slots.city) + '</strong> only (' + matchedSchools.length + ' matching schools; other emirates excluded).') + '</p><div class="p-grid-3">';
      var shownSchools = matchedSchools.slice(0, 9);
      for (var i = 0; i < shownSchools.length; i++) {
        var sc = shownSchools[i];
        var perKidMin = sc.fee_min, perKidMax = sc.fee_max;
        var totalMin = perKidMin ? perKidMin * slots.kids : null;
        var totalMax = perKidMax ? perKidMax * slots.kids : null;
        if (perKidMin && (lowestSchoolMin === null || perKidMin < lowestSchoolMin)) {
          lowestSchoolMin = perKidMin; lowestSchoolMax = perKidMax; lowestSchoolObj = sc;
        }
        var budgetBadge = '';
        if (totalMin != null) {
          var ok = totalMin <= slots.budget;
          budgetBadge = '<span class="v-badge ' + (ok ? 'b-off' : 'b-sec') + '">' + esc(ok ? T.withinBudget : T.overBudget) + ' (' + fmtAed(totalMin) + ' ' + (isAr ? 'لـ ' + slots.kids + ' أطفال' : 'for ' + slots.kids + ' kids') + ')</span>';
        }
        html += '<article class="p-card"><h3><a href="' + esc(isAr ? sc.url_ar : sc.url) + '" target="_blank" rel="noopener">' + esc(isAr ? sc.name_ar : sc.name) + '</a></h3>' +
          '<p class="p-sub">' + esc(sc.emirate) + (sc.area ? ' · ' + esc(sc.area) : '') + ' · <strong>' + esc(sc.rating) + '</strong> (' + esc(sc.authority || 'KHDA') + ')</p>' +
          '<p>' + (perKidMin ? (fmtAed(perKidMin) + ' – ' + fmtAed(perKidMax) + ' / ' + (isAr ? 'طفل سنوياً (' + sc.fee_year + ')' : 'child/yr (' + sc.fee_year + ')')) : (isAr ? 'الرسوم غير منشورة في السجل المفتوح' : 'Tuition not published in open dataset')) + '</p>' +
          budgetBadge +
          ledger('internationalschools.ae', sc.source_url || sc.url, sc.checked, sc.confidence) +
          '</article>';
      }
      html += '</div>';
    }
    html += '</section>';

    // 2. Neighbourhoods near those schools (Dubai only)
    var schoolAreas = matchedSchools.map(function (s) { return s.area; }).filter(Boolean);
    var neighs = slots.city === 'Dubai' ? mapAreasToNeighs(schoolAreas, DATA.neighborhoods) : [];
    html += '<section class="p-sec"><h2>' + esc(T.neighH) + '</h2>';
    if (!neighs.length) {
      html += '<div class="p-gap">' + (isAr ? 'يغطي dubaimesh.com 18 حياً في دبي فقط حالياً.' : 'dubaimesh.com currently maps 18 Dubai neighbourhoods only; neighbourhood cards for ' + esc(slots.city) + ' are not yet in the dataset.') + '</div>';
    } else {
      html += '<div class="p-grid-3">';
      for (var n = 0; n < neighs.length; n++) {
        var nb = neighs[n];
        html += '<article class="p-card"><h3><a href="' + esc(isAr ? nb.url_ar : nb.url) + '" target="_blank" rel="noopener">' + esc(nb.name) + '</a></h3>' +
          '<p>' + esc(nb.desc) + '</p>' +
          ledger('dubaimesh.com', nb.url, nb.checked, nb.confidence) + '</article>';
      }
      html += '</div>';
    }
    html += '</section>';

    // 3. Developments in city (hard geo filter)
    var devs = DATA.developments.filter(function (d) {
      return (d.city || '').toLowerCase() === slots.city.toLowerCase();
    });
    var pricedDevs = devs.filter(function (d) { return d.price_usd > 0; }).sort(function (a, b) { return a.price_usd - b.price_usd; });
    var shownDevs = (pricedDevs.length ? pricedDevs : devs).slice(0, 6);
    html += '<section class="p-sec"><h2>' + esc(T.propH) + '</h2>';
    if (!shownDevs.length) {
      html += '<div class="p-gap">' + esc(T.noMatch) + '</div>';
    } else {
      html += '<p class="p-note">' + (isAr
        ? 'تم عرض المشاريع في ' + esc(slots.city) + ' فقط (' + devs.length + ' مشروعاً مسجّلاً، منها ' + pricedDevs.length + ' بأسعار دخول معلنة).'
        : 'Filtered strictly to ' + esc(slots.city) + ' (' + devs.length + ' tracked developments; ' + pricedDevs.length + ' with published starting prices).') + '</p><div class="p-grid-3">';
      for (var p = 0; p < shownDevs.length; p++) {
        var dv = shownDevs[p];
        var priceTxt = dv.price_usd ? (fmtAed(dv.price_usd * 3.6725) + ' (~USD ' + Math.round(dv.price_usd).toLocaleString('en-US') + ')') : (isAr ? 'السعر غير معلن في السجل' : 'Starting price not published');
        html += '<article class="p-card"><h3><a href="' + esc(dv.url) + '" target="_blank" rel="noopener">' + esc(dv.name) + '</a></h3>' +
          '<p class="p-sub">' + esc(dv.area || dv.city) + ' · ' + esc(dv.developer) + ' · ' + esc(dv.status) + '</p>' +
          '<div class="p-kpi">' + esc(priceTxt) + '</div>' +
          ledger('gulfproperty.ae', dv.source_url || dv.url, dv.checked, dv.confidence) + '</article>';
      }
      html += '</div>';
    }
    html += '</section>';

    // 4. Free zones in city (hard geo filter)
    var fzs = DATA.free_zones.filter(function (z) {
      return (z.emirate || '').toLowerCase() === slots.city.toLowerCase();
    });
    var pricedFzs = fzs.filter(function (z) { return typeof z.aed === 'number' && z.aed > 0; }).sort(function (a, b) { return a.aed - b.aed; });
    var shownFzs = (pricedFzs.length ? pricedFzs : fzs).slice(0, 6);
    var lowestFz = pricedFzs[0] || null;
    html += '<section class="p-sec"><h2>' + esc(T.fzH) + '</h2><div class="p-grid-3">';
    for (var z = 0; z < shownFzs.length; z++) {
      var fz = shownFzs[z];
      html += '<article class="p-card"><h3><a href="' + esc(fz.url) + '" target="_blank" rel="noopener">' + esc(fz.name) + '</a></h3>' +
        '<p class="p-sub">' + esc(fz.emirate) + ' · ' + esc(fz.authority) + '</p>' +
        '<div class="p-kpi">' + (typeof fz.aed === 'number' ? fmtAed(fz.aed) : (isAr ? 'حسب الباقة' : 'See authority schedule')) + '</div>' +
        '<p>' + esc(fz.price_text || fz.focus) + '</p>' +
        (fz.visas ? '<p class="p-sub">' + (isAr ? 'التأشيرات: ' : 'Visas: ') + esc(fz.visas) + '</p>' : '') +
        ledger('uaefz.ae', fz.source_url || fz.url, fz.checked, fz.confidence) + '</article>';
    }
    html += '</div></section>';

    // 5. Life layer
    html += '<section class="p-sec"><h2>' + esc(T.lifeH) + '</h2><div class="p-grid-3">';
    if (DATA.dining.length) {
      var dn = DATA.dining[0];
      html += '<article class="p-card"><h4>' + (isAr ? 'المطاعم الفاخرة (finedining.ae)' : 'Fine Dining (finedining.ae)') + '</h4><p><a href="' + esc(dn.url) + '" target="_blank" rel="noopener">' + esc(dn.name) + '</a> (' + esc(dn.area) + ') + 288 UAE venues.</p>' + ledger('finedining.ae', dn.url, dn.checked, dn.confidence) + '</article>';
    }
    if (DATA.clinics.length) {
      var cl = DATA.clinics[0];
      html += '<article class="p-card"><h4>' + (isAr ? 'العيادات والجرّاحون (antiaging.ae / surgeons.ae)' : 'Clinics &amp; Healthcare (antiaging.ae / surgeons.ae)') + '</h4><p><a href="' + esc(cl.url) + '" target="_blank" rel="noopener">' + esc(cl.name) + '</a> (DHA-licensed) · 194 aesthetic &amp; 182 healthcare facilities.</p>' + ledger('antiaging.ae', cl.url, cl.checked, cl.confidence) + '</article>';
    }
    html += '<article class="p-card"><h4>' + (isAr ? 'المتاجر والإرشادات العملية' : 'Boutiques &amp; Practical Dubai Rules') + '</h4><p>' +
      DATA.guidelines.slice(0, 4).map(function (g) { return '<a href="' + esc(isAr ? g.url_ar : g.url) + '" target="_blank" rel="noopener">' + esc(isAr ? g.title_ar : g.title) + '</a>'; }).join(' · ') +
      ' · <a href="https://dubaiboutiques.com/" target="_blank" rel="noopener">dubaiboutiques.com (139)</a></p>' +
      ledger('dubaiguidelines.com', 'https://dubaiguidelines.com/', proofDate('guidelines'), 'Official') + '</article>';
    html += '</div></section>';

    // 6. First-year cost summary (strictly from shown records!)
    var rows = [];
    var totalLow = 0;
    if (lowestSchoolObj && lowestSchoolMin) {
      var schYr = lowestSchoolMin * slots.kids;
      totalLow += schYr;
      rows.push([
        (isAr ? 'الرسوم المدرسية (' + slots.kids + ' أطفال · أقل خيار مطابق: ' + lowestSchoolObj.name + ')' : 'School tuition (' + slots.kids + ' kids · lowest matching: ' + lowestSchoolObj.name + ')'),
        fmtAed(schYr) + ' / yr',
        lowestSchoolObj.url,
        'internationalschools.ae (KHDA 2024–25)'
      ]);
    }
    if (lowestFz) {
      totalLow += lowestFz.aed;
      rows.push([
        (isAr ? 'تأسيس شركة في منطقة حرة (' + lowestFz.name + ')' : 'Free zone licence entry (' + lowestFz.name + ')'),
        fmtAed(lowestFz.aed),
        lowestFz.url,
        'uaefz.ae (' + dateLabel('uaefz.ae') + ' ' + proofDate('free_zones') + ')'
      ]);
    }
    if (pricedDevs.length) {
      var dp0 = pricedDevs[0];
      rows.push([
        (isAr ? 'سعر شراء عقار (للمرجعية فقط · ' + dp0.name + ')' : 'Property purchase reference (capital cost, not rent · ' + dp0.name + ')'),
        fmtAed(dp0.price_usd * 3.6725),
        dp0.url,
        'gulfproperty.ae (' + dateLabel('gulfproperty.ae') + ' ' + proofDate('developments') + ')'
      ]);
    }

    html += '<section class="p-sec p-summary"><h2>' + esc(T.costH) + '</h2><table class="p-tbl"><thead><tr><th>' + (isAr ? 'البند' : 'Line item') + '</th><th>' + (isAr ? 'التكلفة المعلنة' : 'Published figure') + '</th><th>' + (isAr ? 'المصدر' : 'Source record') + '</th></tr></thead><tbody>';
    for (var r = 0; r < rows.length; r++) {
      html += '<tr><td>' + esc(rows[r][0]) + '</td><td><strong>' + esc(rows[r][1]) + '</strong></td><td><a href="' + esc(rows[r][2]) + '" target="_blank" rel="noopener">' + esc(rows[r][3]) + '</a></td></tr>';
    }
    html += '<tr class="p-tot"><td>' + (isAr ? 'إجمالي السنة الأولى المباشر (الدراسة + تأسيس الشركة فقط؛ لا يشمل الإيجار السكني)' : 'Direct Year-1 Subtotal (Tuition + Free Zone Entry only; excludes annual residential rent)') + '</td><td><strong>' + fmtAed(totalLow) + '</strong></td><td>' + (isAr ? 'محسوب من السجلات أعلاه فقط · 2026-12-27' : 'Computed strictly from records above · 2026-12-27') + '</td></tr>';
    html += '</tbody></table><p class="p-note">' + (isAr
      ? 'ملاحظة شفافة: لم يتم تضمين الإيجار السنوي في المجموع لأن gulfproperty.ae يتتبع أسعار الشراء لا الإيجار؛ استخدم dubaiguidelines.com/guide/renting-tenancy.html لإرشادات إيجاري.'
      : 'Honest gap note: annual residential rent is intentionally excluded from the subtotal because gulfproperty.ae tracks purchase entry prices rather than rental yields; see dubaiguidelines.com/guide/renting-tenancy.html for Ejari rules.') + '</p></section>';

    return html;
  }

  function run(promptText) {
    var outEl = document.getElementById('plan-output');
    var slotBar = document.getElementById('plan-slots');
    if (!DATA) { outEl.innerHTML = '<p>' + esc(T.loading) + '</p>'; return; }
    var slots = parsePrompt(promptText);
    var used = checkDailyCap();
    syncUrl(slots);
    updateLeadHidden(slots);

    slotBar.innerHTML = '<strong>' + esc(T.slotsTitle) + ':</strong> ' +
      '<span class="slot-chip">' + (isAr ? 'المدينة: ' : 'City: ') + esc(slots.city) + '</span> ' +
      (slots.preset === 'custom' || slots.preset === 'dubai-family' ? (
        '<span class="slot-chip">' + (isAr ? 'الأطفال: ' : 'Kids: ') + slots.kids + '</span> ' +
        '<span class="slot-chip">' + (isAr ? 'المنهج: ' : 'Curriculum: ') + esc(slots.curriculum) + '</span> ' +
        '<span class="slot-chip">' + (isAr ? 'الميزانية: ' : 'Budget: ') + fmtAed(slots.budget) + '/yr</span> '
      ) : '') +
      '<span class="slot-chip">' + esc(T.limitNote) + ' ' + used + '/20</span>';

    if (slots.preset === 'gulf-setup') outEl.innerHTML = renderGulfSetup(slots);
    else if (slots.preset === 'dubai-luxury') outEl.innerHTML = renderLuxuryWeekend(slots);
    else outEl.innerHTML = renderMovePlan(slots);

    try {
      var scenario = slots.preset;
      var text = String(promptText || '').trim();
      var buttons = app.querySelectorAll('[data-preset]');
      for (var j = 0; j < buttons.length; j++) {
        if ((buttons[j].getAttribute('data-q') || '').trim() === text) scenario = buttons[j].getAttribute('data-preset');
      }
      if (text === 'Moving to Dubai with two kids, French curriculum, school budget AED 80,000/year, want to set up a company, live near the school.' ||
          text === 'الانتقال إلى دبي مع طفلين، منهج فرنسي، ميزانية مدارس 80,000 درهم سنوياً، تأسيس شركة والسكن قرب المدرسة.') {
        scenario = 'dubai-family';
      }
      if (['dubai-family', 'gulf-setup', 'dubai-luxury', 'custom'].indexOf(scenario) === -1) scenario = 'custom';
      var optedOut = false;
      try { optedOut = localStorage.getItem('infinitle_notrack') === '1'; } catch (e) {}
      if (!optedOut && typeof window.gtag === 'function') {
        window.gtag('event', 'plan_generated', { scenario: scenario });
      }
    } catch (e) {}
  }

  var form = document.getElementById('plan-form');
  var input = document.getElementById('plan-input');
  var presets = app.querySelectorAll('[data-preset]');
  var shareBtn = document.getElementById('plan-share-btn');
  var printBtn = document.getElementById('plan-print-btn');

  if (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      run(input.value);
    });
  }
  for (var i = 0; i < presets.length; i++) {
    presets[i].addEventListener('click', function () {
      var q = this.getAttribute('data-q') || '';
      if (input) input.value = q;
      run(q);
    });
  }
  if (shareBtn) {
    shareBtn.addEventListener('click', function () {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(location.href).then(function () {
          shareBtn.textContent = T.copyOk;
          setTimeout(function () { shareBtn.textContent = isAr ? 'نسخ رابط الخطة' : 'Copy shareable link'; }, 2500);
        });
      }
    });
  }
  if (printBtn) {
    printBtn.addEventListener('click', function () { window.print(); });
  }

  fetch(dataUrl)
    .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(function (d) {
      // Source data may contain encoded entities; renderers escape text again.
      function decodeEntities(v) {
        if (typeof v === 'string') return v.replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#0?39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>');
        if (Array.isArray(v)) return v.map(decodeEntities);
        if (v && typeof v === 'object') {
          Object.keys(v).forEach(function (k) { v[k] = decodeEntities(v[k]); });
        }
        return v;
      }
      DATA = decodeEntities(d);
      var sp = new URLSearchParams(location.search);
      var initQ = sp.get('q') || (input ? input.value : '');
      if (initQ && input) input.value = initQ;
      run(initQ || (isAr
        ? 'الانتقال إلى دبي مع طفلين، منهج فرنسي، ميزانية مدارس 80,000 درهم سنوياً، تأسيس شركة والسكن قرب المدرسة.'
        : 'Moving to Dubai with two kids, French curriculum, school budget AED 80,000/year, want to set up a company, live near the school.'));
    })
    .catch(function () {
      var outEl = document.getElementById('plan-output');
      if (outEl) outEl.innerHTML = '<div class="p-gap">' + esc(T.err) + '</div>';
    });
})();
