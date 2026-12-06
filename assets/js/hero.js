/* Infinitle hero: "bricks in motion". Canvas 2D, no libraries.
   Bricks fly in and assemble an infinity (lemniscate) ring of up to 15 Infinitle-owned slots; live sites are lit nodes,
   the rest are "coming" outlines. A core brick sits at the crossing; data packets run along the ring and spokes. */
(function () {
  'use strict';
  var box = document.querySelector('.net-stage'); if (!box) return;
  var cv = box.querySelector('canvas'); var ctx = cv && cv.getContext && cv.getContext('2d'); if (!ctx) return;
  var D = JSON.parse(document.getElementById('net-data').textContent);
  var tip = box.querySelector('.net-tip');
  var RTL = document.documentElement.dir === 'rtl';
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var FONT = RTL ? "'IBM Plex Sans Arabic',system-ui,sans-serif" : "Sora,system-ui,sans-serif";
  var SLOTS = D.slots || 15, nodes = D.nodes, TAU = Math.PI * 2;
  var W = 0, H = 0, dpr = 1, R = 1, SZ = 1, small = false, cx = 0, cy = 0;

  // ---- geometry: lemniscate sampled by arc length ----
  function lem(t) { var s = Math.sin(t), c = Math.cos(t), d = 1 + s * s; return [c / d, s * c / d, 0.16 * Math.sin(2 * t)]; }
  var N = 1200, samp = [], acc = [0];
  for (var i = 0; i <= N; i++) { samp.push(lem(i / N * TAU)); if (i) { var a = samp[i - 1], b = samp[i]; acc.push(acc[i - 1] + Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2])); } }
  var LEN = acc[N];
  function at(u) { // u in [0,1) arc fraction -> point
    u = ((u % 1) + 1) % 1; var L = u * LEN, lo = 0, hi = N;
    while (hi - lo > 1) { var m = (lo + hi) >> 1; if (acc[m] < L) lo = m; else hi = m; }
    var f = (L - acc[lo]) / ((acc[hi] - acc[lo]) || 1), p = samp[lo], q = samp[hi];
    return [p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f, p[2] + (q[2] - p[2]) * f];
  }
  var OFF = 0.0125; // start just off the crossing so no slot sits on the core
  // live nodes spread over the ring
  var liveSlot = {}; nodes.forEach(function (n, k) { var s = Math.round((k + 0.5) * SLOTS / nodes.length) % SLOTS; liveSlot[s] = k; n.slot = s; });

  // ---- colours ----
  function hex(h) { h = h.replace('#', ''); return [parseInt(h.substr(0, 2), 16), parseInt(h.substr(2, 2), 16), parseInt(h.substr(4, 2), 16)]; }
  function shade(c, f) { return 'rgb(' + c.map(function (v) { return Math.max(0, Math.min(255, Math.round(f > 1 ? v + (255 - v) * (f - 1) : v * f))); }).join(',') + ')'; }
  function faces(h) { var c = hex(h); return [shade(c, 1.35), shade(c, 0.78), shade(c, 0.52)]; }
  var BASE = faces('#2A4A8C'), DIM = faces('#1A2B52');
  nodes.forEach(function (n) { n.f = faces(n.color); n.rgb = hex(n.color); });
  var glowCache = {};
  function glow(h) {
    if (glowCache[h]) return glowCache[h];
    var g = document.createElement('canvas'); g.width = g.height = 128; var x = g.getContext('2d'), c = hex(h);
    var gr = x.createRadialGradient(64, 64, 0, 64, 64, 64);
    gr.addColorStop(0, 'rgba(' + c + ',.55)'); gr.addColorStop(.35, 'rgba(' + c + ',.18)'); gr.addColorStop(1, 'rgba(' + c + ',0)');
    x.fillStyle = gr; x.fillRect(0, 0, 128, 128); return (glowCache[h] = g);
  }

  // ---- bricks ----
  var bricks = [];
  function rnd(a, b) { return a + Math.random() * (b - a); }
  function build() {
    bricks = [];
    var per = small ? 2 : 4;
    for (var s = 0; s < SLOTS; s++) {
      var u = OFF + s / SLOTS, live = liveSlot[s];
      bricks.push({ u: u, kind: live === undefined ? 'slot' : 'live', node: live === undefined ? null : nodes[live], size: live === undefined ? 0.052 : 0.074, ord: s });
      for (var j = 1; j <= per; j++) {
        var uu = u + j / (per + 1) / SLOTS;
        bricks.push({ u: uu, kind: 'fill', size: rnd(0.022, 0.032), lift: rnd(-0.035, 0.035), ord: s + j / (per + 1) });
      }
    }
    bricks.forEach(function (b) {
      var p = at(b.u); if (b.lift) { p = [p[0], p[1] + b.lift, p[2] + b.lift * 0.6]; }
      b.t = p;
      var ang = rnd(0, TAU), rr = rnd(1.6, 2.6);
      b.s = [Math.cos(ang) * rr, Math.sin(ang) * rr * 0.8 + 0.6, rnd(-1.5, 2.5)];
      b.delay = (b.kind === 'live' ? 1.5 + nodes.indexOf(b.node) * 0.16 : 0.1 + (b.ord / SLOTS) * 1.1 + rnd(0, 0.35));
      b.ph = rnd(0, TAU);
    });
    bricks.push({ kind: 'core', t: [0, 0, 0], s: [0, -1.6, 2], size: 0.1, delay: 1.2, ph: 0 });
  }

  // ---- packets ----
  var packets = [], lastSpawn = 0;
  function spawn(T) {
    if (packets.length > (small ? 10 : 18)) return;
    if (Math.random() < 0.45) { var n = nodes[(Math.random() * nodes.length) | 0]; packets.push({ type: 'spoke', n: n, out: Math.random() < 0.5, t0: T, dur: rnd(1.1, 1.8), col: n.color }); }
    else { var u = Math.random(); packets.push({ type: 'ring', u: u, dir: Math.random() < 0.5 ? 1 : -1, t0: T, dur: rnd(2.2, 3.4), span: rnd(0.12, 0.22), col: Math.random() < 0.5 ? '#38E1FF' : '#E8C26A' }); }
  }

  // ---- view ----
  var rotY = 0, rotX = 0, tgtY = 0, tgtX = 0, hover = null, active = null, autoK = -1, autoT = 0;
  function proj(p) {
    var cy_ = Math.cos(rotY), sy = Math.sin(rotY), cxr = Math.cos(rotX), sx = Math.sin(rotX);
    var x = p[0] * cy_ + p[2] * sy, z = -p[0] * sy + p[2] * cy_;
    var y = p[1] * cxr - z * sx; z = p[1] * sx + z * cxr;
    var f = 3.2 / (3.2 + z);
    return [cx + x * R * f, cy + y * R * f, z, f];
  }
  function cube(x, y, s, F, a, outline) {
    var h = s * 0.58;
    ctx.globalAlpha = a;
    if (outline) {
      ctx.strokeStyle = F[0]; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x, y - h); ctx.lineTo(x + s, y - h * .5 + 0); ctx.lineTo(x + s, y + h * .5); ctx.lineTo(x, y + h); ctx.lineTo(x - s, y + h * .5); ctx.lineTo(x - s, y - h * .5); ctx.closePath(); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(x - s, y - h * .5); ctx.lineTo(x, y); ctx.lineTo(x + s, y - h * .5); ctx.moveTo(x, y); ctx.lineTo(x, y + h); ctx.stroke();
      ctx.globalAlpha = 1; return;
    }
    ctx.fillStyle = F[0]; ctx.beginPath(); ctx.moveTo(x, y - h); ctx.lineTo(x + s, y - h * .5); ctx.lineTo(x, y); ctx.lineTo(x - s, y - h * .5); ctx.closePath(); ctx.fill();
    ctx.fillStyle = F[1]; ctx.beginPath(); ctx.moveTo(x - s, y - h * .5); ctx.lineTo(x, y); ctx.lineTo(x, y + h); ctx.lineTo(x - s, y + h * .5); ctx.closePath(); ctx.fill();
    ctx.fillStyle = F[2]; ctx.beginPath(); ctx.moveTo(x + s, y - h * .5); ctx.lineTo(x, y); ctx.lineTo(x, y + h); ctx.lineTo(x + s, y + h * .5); ctx.closePath(); ctx.fill();
    ctx.globalAlpha = 1;
  }
  function ease(p) { p = Math.max(0, Math.min(1, p)); return 1 - Math.pow(1 - p, 3); }

  function resize() {
    var r = box.getBoundingClientRect(); W = r.width; H = r.height; small = W < 640;
    dpr = Math.min(window.devicePixelRatio || 1, small ? 1.75 : 2);
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    R = Math.min(W * (small ? 0.43 : 0.42), H * 1.05); SZ = Math.min(R, 330); cx = W / 2; cy = H * 0.5;
    var wasSmall = bricks.length && bricks.length < 120; if (!bricks.length || wasSmall !== small) build();
  }

  var t0 = performance.now(), running = false, visible = true, raf = 0;
  function frame(now) {
    var T = reduce ? 99 : (now - t0) / 1000;
    if (!reduce) { tgtY = tgtY * 0.98; rotY += ((Math.sin(T * 0.18) * 0.38 + tgtY) - rotY) * 0.05; rotX += ((0.32 + Math.sin(T * 0.11) * 0.06 + tgtX) - rotX) * 0.05; }
    else { rotY = -0.18; rotX = 0.34; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    var core = proj([0, 0, 0]), list = [];
    bricks.forEach(function (b) {
      var e = b.kind === 'core' || reduce ? ease((T - b.delay) / 1.2) : ease((T - b.delay) / 1.4);
      var p = [b.s[0] + (b.t[0] - b.s[0]) * e, b.s[1] + (b.t[1] - b.s[1]) * e, b.s[2] + (b.t[2] - b.s[2]) * e];
      if (e >= 1 && !reduce) p[2] += Math.sin(T * 1.3 + b.ph) * 0.012;
      var q = proj(p); b.q = q; b.e = e; list.push(b);
    });
    // spokes (behind)
    var settled = reduce ? 1 : ease((T - 2.4) / 1.2);
    if (settled > 0) nodes.forEach(function (n) {
      var b = bricksByNode[n.id]; if (!b || !b.q) return; var on = (n === hover || n === active);
      ctx.strokeStyle = 'rgba(' + n.rgb + ',' + (on ? 0.75 : 0.18) * settled + ')'; ctx.lineWidth = on ? 1.6 : 1;
      ctx.beginPath(); ctx.moveTo(core[0], core[1]); ctx.quadraticCurveTo((core[0] + b.q[0]) / 2, core[1] - (b.q[1] - core[1]) * 0.15 - 18, b.q[0], b.q[1]); ctx.stroke();
    });
    // ring guide line
    ctx.strokeStyle = 'rgba(120,170,255,' + 0.13 * settled + ')'; ctx.lineWidth = 1; ctx.beginPath();
    for (var k = 0; k <= 160; k++) { var g = proj(at(k / 160)); if (k) ctx.lineTo(g[0], g[1]); else ctx.moveTo(g[0], g[1]); } ctx.stroke();
    list.sort(function (a, b) { return b.q[2] - a.q[2]; });
    list.forEach(function (b) {
      var q = b.q, s = b.size * SZ * q[3] * (b.kind === 'live' && (b.node === hover || b.node === active) ? 1.25 : 1), a = Math.min(1, b.e * 1.6);
      if (a <= 0) return;
      if (b.kind === 'live') {
        var gl = glow(b.node.color), gs = s * (6 + Math.sin(T * 2 + b.ph) * 0.6);
        ctx.globalAlpha = a; ctx.drawImage(gl, q[0] - gs / 2, q[1] - gs / 2, gs, gs); ctx.globalAlpha = 1;
        cube(q[0], q[1], s, b.node.f, a);
        if (b.e >= 1 && T - b.delay < 2.6 && !reduce) { var rp = (T - b.delay - 1.4) / 1.2; if (rp > 0 && rp < 1) { ctx.strokeStyle = 'rgba(' + b.node.rgb + ',' + (1 - rp) + ')'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(q[0], q[1], s * (1.2 + rp * 4), 0, TAU); ctx.stroke(); } }
      } else if (b.kind === 'slot') {
        cube(q[0], q[1], s, DIM, a * (0.55 + 0.25 * Math.sin(T * 1.5 + b.ph)), true);
      } else if (b.kind === 'core') {
        var gc = glow('#E8C26A'), cs = s * 7; ctx.globalAlpha = a; ctx.drawImage(gc, q[0] - cs / 2, q[1] - cs / 2, cs, cs); ctx.globalAlpha = 1;
        cube(q[0], q[1], s, faces('#F2E3B3'), a);
      } else cube(q[0], q[1], s, BASE, a * 0.9);
    });
    // packets
    if (!reduce && T > 2.8) {
      if (now - lastSpawn > 260) { spawn(T); lastSpawn = now; }
      packets = packets.filter(function (p) {
        var f = (T - p.t0) / p.dur; if (f >= 1) return false;
        var pts = [];
        for (var j = 0; j < 6; j++) {
          var ff = Math.max(0, f - j * 0.03), pos;
          if (p.type === 'spoke') { var b = bricksByNode[p.n.id]; var k2 = p.out ? ff : 1 - ff; pos = [b.t[0] * k2, b.t[1] * k2, b.t[2] * k2]; }
          else pos = at(p.u + p.dir * p.span * ff);
          pts.push(proj(pos));
        }
        var c = hex(p.col);
        pts.forEach(function (q, j) { ctx.fillStyle = 'rgba(' + c + ',' + (1 - j / 6) * 0.9 + ')'; ctx.beginPath(); ctx.arc(q[0], q[1], (j ? 1.6 : 2.4) * q[3], 0, TAU); ctx.fill(); });
        return true;
      });
    }
    // labels
    if (settled > 0) {
      ctx.textBaseline = 'middle'; ctx.direction = RTL ? 'rtl' : 'ltr';
      nodes.forEach(function (n) {
        var b = bricksByNode[n.id], q = b.q, on = (n === hover || n === active);
        if (small && !on) return;
        var dx = q[0] - cx, dy = q[1] - cy, L = Math.hypot(dx, dy) || 1, off = (small ? 18 : 26);
        var lx = q[0] + dx / L * off, ly = q[1] + dy / L * off * 0.9 - (dy < 0 ? 6 : -6);
        ctx.textAlign = dx < -4 ? 'right' : dx > 4 ? 'left' : 'center';
        ctx.globalAlpha = settled * (on ? 1 : 0.72);
        ctx.font = (on ? '600 ' : '500 ') + (small ? 12 : 13) + 'px ' + FONT; ctx.fillStyle = on ? '#fff' : '#B9C7E6';
        var tw = ctx.measureText(n.short).width, al = ctx.textAlign;
        var left = al === 'left' ? lx : al === 'right' ? lx - tw : lx - tw / 2;
        if (left < 6) lx += 6 - left; else if (left + tw > W - 6) lx -= left + tw - (W - 6);
        ctx.fillText(n.short, lx, ly);
        if (on) { ctx.font = '500 11px ' + FONT; ctx.fillStyle = 'rgba(' + n.rgb + ',1)'; ctx.fillText(n.pagesLabel, lx, ly + 15); }
        ctx.globalAlpha = 1;
      });
    }
    positionTip();
    if (!reduce && T > 4.2) { autoT += 1; if (!hover && !userTouched && autoT > 150) { autoT = 0; autoK = (autoK + 1) % nodes.length; active = nodes[autoK]; showTip(active, false); } }
    if (running) raf = requestAnimationFrame(frame);
  }
  var bricksByNode = {};
  function index() { bricksByNode = {}; bricks.forEach(function (b) { if (b.kind === 'live') bricksByNode[b.node.id] = b; }); }

  // ---- tooltip ----
  var userTouched = false, tipNode = null;
  function showTip(n, focus) {
    tipNode = n; if (!n) { tip.hidden = true; return; }
    tip.querySelector('.tip-name').textContent = n.name;
    tip.querySelector('.tip-meta').textContent = n.countLabel + ' · ' + n.pagesLabel;
    var a = tip.querySelector('a'); a.href = n.url; a.style.setProperty('--c', n.color);
    tip.style.setProperty('--c', n.color); tip.hidden = false; positionTip();
  }
  function positionTip() {
    if (!tipNode || tip.hidden) return; var b = bricksByNode[tipNode.id]; if (!b || !b.q) return;
    var tw = tip.offsetWidth, th = tip.offsetHeight, x = b.q[0] - tw / 2, y = b.q[1] + (b.q[1] < cy ? 26 : -th - 26);
    x = Math.max(8, Math.min(W - tw - 8, x)); y = Math.max(8, Math.min(H - th - 8, y));
    tip.style.transform = 'translate(' + Math.round(x) + 'px,' + Math.round(y) + 'px)';
  }
  function pick(ev) {
    var r = cv.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top, best = null, bd = small ? 34 : 28;
    nodes.forEach(function (n) { var b = bricksByNode[n.id]; if (!b || !b.q) return; var d = Math.hypot(b.q[0] - x, b.q[1] - y); if (d < bd) { bd = d; best = n; } });
    return { n: best, x: x, y: y };
  }
  cv.addEventListener('pointermove', function (ev) {
    if (ev.pointerType !== 'mouse') return;
    var p = pick(ev); hover = p.n; cv.style.cursor = hover ? 'pointer' : 'default';
    if (hover) { active = hover; showTip(hover); }
    if (!reduce) { tgtY = (p.x / W - 0.5) * 0.5; tgtX = (p.y / H - 0.5) * 0.18; }
    if (reduce) requestAnimationFrame(frame);
  });
  cv.addEventListener('pointerleave', function () { hover = null; if (reduce) requestAnimationFrame(frame); });
  cv.addEventListener('click', function (ev) {
    userTouched = true; var p = pick(ev);
    if (!p.n) { active = null; showTip(null); if (reduce) requestAnimationFrame(frame); return; }
    if (ev.pointerType === 'mouse' || (active === p.n && tipNode === p.n && userTapped === p.n)) { window.open(p.n.url, '_blank', 'noopener'); return; }
    active = p.n; userTapped = p.n; showTip(p.n); if (reduce) requestAnimationFrame(frame);
  });
  var userTapped = null;

  // ---- lifecycle ----
  function start() { if (running || reduce) return; running = true; raf = requestAnimationFrame(frame); }
  function stop() { running = false; cancelAnimationFrame(raf); }
  resize(); index();
  window.addEventListener('resize', function () { resize(); index(); if (!running) requestAnimationFrame(frame); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { if (!running) requestAnimationFrame(frame); });
  if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { visible = es[0].isIntersecting; if (visible && !document.hidden) start(); else stop(); }).observe(box);
  else start();
  document.addEventListener('visibilitychange', function () { if (document.hidden) stop(); else if (visible) start(); });
  requestAnimationFrame(function (n) { frame(n); box.classList.add('is-live'); });
})();
