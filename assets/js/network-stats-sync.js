/* Hydrate [data-stat] elements from canonical assets/data/network-stats.json */
(function(){
  var isSub = /^\/(ar|fr|tr|ckb)(\/|$)/.test(location.pathname);
  var url = (isSub ? '../' : '') + 'assets/data/network-stats.json';
  var fmt = function(n){ return typeof n === 'number' ? n.toLocaleString('en-US') : String(n); };
  fetch(url).then(function(r){ return r.ok ? r.json() : null; }).then(function(d){
    if (!d || !d.counts || !d.sitemap_pages || !d.search_index) return;
    var map = {
      'network_sites': fmt(d.counts.network_sites),
      'specialist_guides': fmt(d.counts.specialist_guides),
      'total_domains': fmt(d.counts.total_domains),
      'languages': fmt(d.counts.languages),
      'middleeast_countries': fmt(d.counts.middleeast_countries),
      'middleeast_topics': fmt(d.counts.middleeast_topics_per_country),
      'sitemap_pages_18': fmt(d.sitemap_pages.network_18.total),
      'sitemap_pages_19': fmt(d.sitemap_pages.all_19_domains.total),
      'indexed_pages_total': fmt(d.search_index.total_pages_all_languages),
      'indexed_pages_en': fmt(d.search_index.en),
      'indexed_pages_ar': fmt(d.search_index.ar),
      'indexed_sites': fmt(d.search_index.sites_indexed),
      'measured_date_human': d.measured_date_human,
      'measured_date': d.measured_date
    };
    if (Array.isArray(d.sites)) {
      d.sites.forEach(function(s){
        if (s && s.id && s.sitemap_pages) {
          map['site_pages_' + s.id] = fmt(s.sitemap_pages.total);
        }
      });
    }
    document.querySelectorAll('[data-stat]').forEach(function(el){
      var k = el.getAttribute('data-stat');
      if (k && Object.prototype.hasOwnProperty.call(map, k)) {
        el.textContent = map[k];
      }
    });
  }).catch(function(){});
})();
