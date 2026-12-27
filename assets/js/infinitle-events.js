/* Infinitle — privacy-conscious GA4 events, media kit data and partner forms. */
(function () {
  'use strict';
  if (window.__INFINITLE_EVENTS__) return;
  window.__INFINITLE_EVENTS__ = true;

  var lang = (document.documentElement.lang || 'en').toLowerCase().split('-')[0];

  function track(name, params) {
    try {
      try { if (localStorage.getItem('infinitle_notrack') === '1') return; } catch (e) {}
      if (typeof window.gtag === 'function') window.gtag('event', name, params || {});
    } catch (e) {}
  }
  window.InfinitleTrack = track;

  function slug(s) {
    return String(s || '').toLowerCase().replace(/&/g, ' and ').replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
  }
  function val(f, name) {
    var els = f.elements[name];
    if (!els) return '';
    if (typeof els.value === 'string') return els.value;
    return '';
  }
  function isNum(n) { return typeof n === 'number' && isFinite(n); }
  function fmt(n) { return n.toLocaleString('en-US'); }
  function getJSON(url) {
    return fetch(url, { cache: 'no-cache' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
  }

  var MSG = {
    en: ['Thank you — your submission has been received. We will reply to you directly.', 'Unable to submit right now. Please try again.'],
    ar: ['شكراً لك — تم استلام طلبك وسنرد عليك مباشرة.', 'تعذّر إرسال الطلب الآن. يرجى المحاولة مرة أخرى.'],
    fr: ['Merci — votre demande a bien été reçue. Nous vous répondrons directement.', 'Impossible d’envoyer votre demande pour le moment. Veuillez réessayer.'],
    tr: ['Teşekkürler — talebiniz alındı. Size doğrudan yanıt vereceğiz.', 'Şu anda gönderilemiyor. Lütfen tekrar deneyin.'],
    ckb: ['سوپاس — داواکارییەکەت وەرگیرا. ڕاستەوخۆ وەڵامت دەدەینەوە.', 'لە ئێستادا ناردن مومکین نییە. تکایە دووبارە هەوڵ بدەرەوە.']
  };

  var BRIEFING = {
    'Data & research': 'data_research',
    'Partnership': 'partnership',
    'Placements': 'placements',
    'Investor': 'investor',
    'General enquiry': 'general',
    'البيانات والأبحاث': 'data_research',
    'الشراكات': 'partnership',
    'المساحات الإعلانية': 'placements',
    'المستثمرون': 'investor',
    'استفسار عام': 'general'
  };

  function briefingCategory(f) {
    var s = f.elements.purpose;
    if (!s) return 'general';
    if (Object.prototype.hasOwnProperty.call(BRIEFING, s.value)) return BRIEFING[s.value];
    var ids = ['data_research', 'partnership', 'placements', 'investor', 'general'];
    return ids[s.selectedIndex] || 'general';
  }

  window.InfinitleBriefingSubmitted = function (f) {
    try {
      var c = briefingCategory(f);
      track('lead_submit', { purpose: c, category: c, form_id: 'briefing' });
    } catch (e) {}
  };

  function showStatus(f, ok) {
    var box = f.querySelector(ok ? '[data-form-ok]' : '[data-form-err]');
    var other = f.querySelector(ok ? '[data-form-err]' : '[data-form-ok]');
    if (!box) {
      box = document.createElement('div');
      box.setAttribute(ok ? 'data-form-ok' : 'data-form-err', '');
      box.setAttribute('role', ok ? 'status' : 'alert');
      box.style.cssText = 'margin-top:12px;padding:10px 12px;border-radius:8px;font-size:14px;' + (ok ? 'background:#e6f4f1;color:#0f766e' : 'background:#fef2f2;color:#991b1b');
      box.textContent = (MSG[lang] || MSG.en)[ok ? 0 : 1];
      f.appendChild(box);
    }
    if (other) other.hidden = true;
    box.hidden = false;
  }

  function bindForm(f, before, after) {
    var busy = false;
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      if (busy) return;
      if (!f.checkValidity()) { f.reportValidity(); return; }
      if (before) before(f);
      var data = new FormData(f);
      var snapshot = {};
      data.forEach(function (v, k) { snapshot[k] = v; });
      var btn = f.querySelector('button[type="submit"],button[type=submit]');
      busy = true;
      if (btn) btn.disabled = true;
      f.querySelectorAll('[data-form-ok],[data-form-err]').forEach(function (el) { el.hidden = true; });
      fetch('https://api.web3forms.com/submit', { method: 'POST', body: data, headers: { Accept: 'application/json' } })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          if (d && d.success) {
            if (!snapshot.botcheck) {
              try { after(snapshot); } catch (err) {}
            }
            var hidden = Array.prototype.map.call(f.querySelectorAll('input[type="hidden"]'), function (el) { return [el, el.value]; });
            f.reset();
            hidden.forEach(function (pair) { pair[0].value = pair[1]; });
            if (f.id === 'partner-form') updatePartnerMode(f);
            showStatus(f, true);
          } else {
            showStatus(f, false);
          }
        })
        .catch(function () { showStatus(f, false); })
        .then(function () {
          busy = false;
          if (btn) btn.disabled = false;
        });
    });
  }

  function partnerPurpose(f) {
    var c = f.querySelector('input[name="purpose"]:checked');
    return c ? c.value : 'loi';
  }

  function updatePartnerMode(f) {
    var p = partnerPurpose(f);
    var tier = f.elements.tier;
    var listing = f.elements.listing_url;
    var optional = document.getElementById('pt-tier-optional');
    var listingField = document.getElementById('pt-listing-field');
    if (tier) tier.required = p === 'loi';
    if (optional) optional.hidden = p === 'loi';
    if (listing && listingField) {
      listingField.hidden = p !== 'profile_claim';
      listing.disabled = p !== 'profile_claim';
    }
    setPartnerSubject(f);
  }

  function setPartnerSubject(f) {
    var p = partnerPurpose(f);
    var c = val(f, 'category');
    var prefix = p === 'loi' ? 'Founding Partner LOI' : p === 'profile_claim' ? 'Profile Claim Waitlist' : 'Data / API Waitlist';
    f.elements.subject.value = c ? prefix + ' — ' + c : prefix;
  }

  function initForms() {
    document.querySelectorAll('form[data-mk-form]').forEach(function (f) {
      if (f.elements.language) f.elements.language.value = lang;
      if (f.getAttribute('data-mk-form') === 'media_kit') {
        bindForm(f, null, function (d) {
          track('lead_submit', { purpose: slug(d.interest), category: slug(d.category), form_id: 'media_kit' });
        });
      } else if (f.getAttribute('data-mk-form') === 'partners') {
        try {
          var qs = new URLSearchParams(location.search);
          var p = qs.get('purpose');
          if (p) {
            f.querySelectorAll('input[name="purpose"]').forEach(function (r) { if (r.value === p) r.checked = true; });
          }
          var t = qs.get('tier');
          if (t) {
            Array.prototype.forEach.call(f.elements.tier.options, function (o) {
              if (o.value && slug(o.value) === slug(t)) f.elements.tier.value = o.value;
            });
          }
        } catch (e) {}
        f.addEventListener('change', function (e) {
          if (e.target && (e.target.name === 'purpose' || e.target.name === 'category')) updatePartnerMode(f);
        });
        updatePartnerMode(f);
        bindForm(f, setPartnerSubject, function (d) {
          if (d.purpose === 'loi') {
            track('loi_submit', { category: slug(d.category), tier: slug(d.tier), geography: slug(d.geography) });
          } else {
            track('lead_submit', { purpose: slug(d.purpose), category: slug(d.category), form_id: 'partners' });
          }
        });
      }
    });

    var plan = document.getElementById('plan-lead-form');
    if (plan) {
      bindForm(plan, null, function (d) {
        var c = slug(d.purpose);
        track('lead_submit', { purpose: c, category: c, form_id: 'plan' });
      });
    }
    var cmp = document.querySelector('form[data-lead-form="compare"]');
    if (cmp) {
      bindForm(cmp, null, function () {
        track('lead_submit', { purpose: 'regional_briefing', category: 'market_comparison', form_id: 'compare' });
      });
    }
  }

  function initInteractions() {
    document.addEventListener('click', download);
    document.addEventListener('auxclick', function (e) { if (e.button === 1) download(e); });
    function download(e) {
      try {
        var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
        if (!a) return;
        var href = a.getAttribute('href') || '';
        var ids = {
          'school-fees-index.csv': 'school_fees',
          'property-entry-index.csv': 'property_entry',
          'free-zone-setup-index.csv': 'free_zone_setup'
        };
        var file = href.split('?')[0].split('/').pop();
        var id = a.getAttribute('data-index-id') || (Object.prototype.hasOwnProperty.call(ids, file) ? ids[file] : '');
        if (id) track('index_download', { index_id: id });
      } catch (err) {}
    }

    ['cmp-c1', 'cmp-c2', 'cmp-c3'].forEach(function (id) {
      var el = document.getElementById(id);
      if (!el) return;
      el.addEventListener('change', function () {
        var get = function (x) { var n = document.getElementById(x); return n ? n.value : ''; };
        track('compare_used', { country_1: get('cmp-c1'), country_2: get('cmp-c2'), country_3: get('cmp-c3') });
      });
    });
  }

  function initMediaKit() {
    var stats = document.querySelectorAll('[data-mk-stat]');
    if (stats.length) {
      getJSON('/assets/data/network-stats.json').then(function (d) {
        var c = d.counts;
        var m = {
          network_sites: c.network_sites,
          specialist_guides: c.specialist_guides,
          total_domains: c.total_domains,
          countries: c.middleeast_countries,
          topics: c.middleeast_topics_per_country,
          languages: c.languages,
          sitemap_pages: d.sitemap_pages.network_18.total,
          indexed_pages: d.search_index.total_pages_all_languages,
          measured_date: d.measured_date
        };
        (d.sites || []).forEach(function (s) {
          if (s && s.sitemap_pages) m['site_' + s.id] = s.sitemap_pages.total;
        });
        stats.forEach(function (el) {
          var k = el.getAttribute('data-mk-stat');
          if (Object.prototype.hasOwnProperty.call(m, k) && m[k] !== null && m[k] !== undefined) {
            el.textContent = isNum(m[k]) ? fmt(m[k]) : String(m[k]);
          }
        });
      }).catch(function () {});
    }

    var proof = document.getElementById('measured-proof');
    if (!proof) return;
    getJSON('/assets/data/agent-metrics.json').then(function (d) {
      if (!d || typeof d !== 'object') return;
      if (d.since !== null && d.since !== undefined && d.since !== '') {
        var s = proof.querySelector('[data-since-value]');
        s.querySelector('time').textContent = String(d.since);
        s.hidden = false;
        proof.querySelector('[data-since-pending]').hidden = true;
      }
      if (d.updated !== null && d.updated !== undefined && d.updated !== '') {
        var u = proof.querySelector('[data-updated]');
        u.querySelector('time').textContent = String(d.updated);
        u.hidden = false;
      }
      proof.querySelectorAll('[data-metric]').forEach(function (card) {
        var k = card.getAttribute('data-metric');
        var v = d[k];
        var n = null;
        if (k === 'leads_by_category') {
          if (v && typeof v === 'object' && !Array.isArray(v)) {
            var list = document.getElementById('metrics-leads');
            list.textContent = '';
            var total = 0;
            Object.keys(v).forEach(function (cat) {
              if (!isNum(v[cat])) return;
              total += v[cat];
              var li = document.createElement('li');
              var label = document.createElement('span');
              var opt = null;
              document.querySelectorAll('#mk-category option').forEach(function (o) {
                if (o.value && slug(o.value) === slug(cat)) opt = o;
              });
              label.textContent = opt ? opt.textContent : cat;
              var num = document.createElement('strong');
              num.textContent = fmt(v[cat]);
              li.appendChild(label);
              li.appendChild(document.createTextNode(': '));
              li.appendChild(num);
              list.appendChild(li);
            });
            list.hidden = !list.children.length;
            n = total;
          } else if (isNum(v)) {
            n = v;
          }
        } else if (isNum(v)) {
          n = v;
        }
        if (n !== null) {
          var b = card.querySelector('b');
          var out = card.querySelector('[data-value]');
          out.textContent = fmt(n);
          out.hidden = false;
          card.querySelector('[data-pending]').hidden = true;
          b.classList.remove('pending');
        }
      });
    }).catch(function () {});
  }

  function init() {
    [initForms, initInteractions, initMediaKit].forEach(function (fn) {
      try { fn(); } catch (e) { if (window.console) console.error(e); }
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
