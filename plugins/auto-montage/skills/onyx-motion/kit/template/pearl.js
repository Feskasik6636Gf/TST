/* Pearl Motion engine.
   One rule: every frame is a pure function of time. No CSS animations, no timers.
   P.seek(t) puts the whole film into the state for second t. */
(function () {
  'use strict';

  window.addEventListener('error', function (e) {
    window.__pearlError = (e.message || 'error') + ' @ ' + (e.filename || '').split('/').pop() + ':' + e.lineno;
    var b = document.createElement('pre');
    b.style.cssText = 'position:fixed;left:0;top:0;z-index:9999;margin:0;padding:16px;background:#b00020;color:#fff;font:16px monospace;white-space:pre-wrap';
    b.textContent = 'Pearl error: ' + window.__pearlError;
    document.body.appendChild(b);
  });

  var clamp = function (v, a, b) { a = a === undefined ? 0 : a; b = b === undefined ? 1 : b; return v < a ? a : v > b ? b : v; };
  var lerp = function (a, b, k) { return a + (b - a) * k; };
  var ease = {
    linear: function (t) { return t; },
    in: function (t) { return t * t * t; },
    out: function (t) { return 1 - Math.pow(1 - t, 3); },
    outQuart: function (t) { return 1 - Math.pow(1 - t, 4); },
    outExpo: function (t) { return t >= 1 ? 1 : 1 - Math.pow(2, -10 * t); },
    inOut: function (t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; },
    inOutQuart: function (t) { return t < 0.5 ? 8 * t * t * t * t : 1 - Math.pow(-2 * t + 2, 4) / 2; },
    back: function (t) { var c = 1.70158; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); },
    spring: function (t) { return t >= 1 ? 1 : 1 - Math.exp(-7 * t) * Math.cos(10 * t); }
  };
  function rnd(seed) {
    var a = seed >>> 0;
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  var DEF = { x: 0, y: 0, z: 0, xp: 0, yp: 0, scale: 1, sx: 1, sy: 1, rotX: 0, rotY: 0, rot: 0, opacity: 1, blur: 0 };
  var TF = { x: 1, y: 1, z: 1, xp: 1, yp: 1, scale: 1, sx: 1, sy: 1, rotX: 1, rotY: 1, rot: 1 };

  var P = window.P = { ease: ease, clamp: clamp, lerp: lerp, rnd: rnd, W: 1920, H: 1080, U: 1, DW: 1920, DH: 1080, fps: 30, duration: 0, time: 0, scenes: [], x: {} };
  var stage, tracks = new Map(), customs = [], trans = [], fxEls = [], BG = {};

  /* ---------- film ---------- */
  P.film = function (o) {
    o = o || {};
    P.W = o.width || 1920; P.H = o.height || 1080; P.fps = o.fps || 30;
    P.audio = o.audio || null; P._fixedDur = o.duration || 0;
    P.U = Math.min(P.W, P.H) / 1080; P.DW = P.W / P.U; P.DH = P.H / P.U;
    stage = P.stage = document.getElementById('stage');
    stage.style.width = P.W + 'px'; stage.style.height = P.H + 'px';
    stage.style.setProperty('--u', P.U + 'px');
    stage.style.setProperty('--W', P.W); stage.style.setProperty('--H', P.H);
    var svg = document.createElement('div');
    svg.innerHTML = '<svg width="0" height="0" style="position:absolute"><filter id="pm-fluff" x="-15%" y="-15%" width="130%" height="130%">' +
      '<feTurbulence type="fractalNoise" baseFrequency="' + (0.007 / P.U) + '" numOctaves="2" seed="7"/>' +
      '<feDisplacementMap in="SourceGraphic" scale="' + (40 * P.U) + '" xChannelSelector="R" yChannelSelector="G"/>' +
      '<feGaussianBlur stdDeviation="' + (1.6 * P.U) + '"/></filter></svg>';
    document.body.appendChild(svg.firstChild);
    if (window.VO_WORDS) P.loadVO(window.VO_WORDS);
    return P;
  };

  /* ---------- style application ---------- */
  function u(html) { return html.replace(/\[\[(-?[\d.]+)\]\]/g, 'calc($1*var(--u))'); }
  P.u = u;

  function applyV(el, v, setTF) {
    var U = P.U, st = el.style;
    if (setTF) {
      var tf = el.dataset.t0 || '';
      var x = v.x || 0, y = v.y || 0, z = v.z || 0;
      if (x || y || z) tf += ' translate3d(' + x * U + 'px,' + y * U + 'px,' + z * U + 'px)';
      if (v.xp || v.yp) tf += ' translate(' + (v.xp || 0) + '%,' + (v.yp || 0) + '%)';
      if (v.rotX) tf += ' rotateX(' + v.rotX + 'deg)';
      if (v.rotY) tf += ' rotateY(' + v.rotY + 'deg)';
      if (v.rot) tf += ' rotate(' + v.rot + 'deg)';
      var s = v.scale === undefined ? 1 : v.scale;
      var sx = s * (v.sx === undefined ? 1 : v.sx), sy = s * (v.sy === undefined ? 1 : v.sy);
      if (sx !== 1 || sy !== 1) tf += ' scale(' + sx + ',' + sy + ')';
      st.transform = tf.trim();
    }
    if (v.opacity !== undefined) st.opacity = v.opacity;
    if (v.blur !== undefined) st.filter = v.blur > 0.05 ? 'blur(' + v.blur * U + 'px)' : '';
    for (var k in v) if (k.charCodeAt(0) === 45) st.setProperty(k, v[k]);
  }
  P.apply = function (el, v) { applyV(el, v, true); };

  function rectOf(el) {
    var s = stage.getBoundingClientRect(), r = el.getBoundingClientRect(), k = P.W / s.width / P.U;
    return { x: (r.left - s.left) * k, y: (r.top - s.top) * k, w: r.width * k, h: r.height * k };
  }
  P.rectOf = rectOf;

  /* ---------- tracks ---------- */
  function addTween(scene, el, t0, o) {
    var d = o.dur === undefined ? 0.6 : o.dur, e = ease[o.ease || 'out'];
    if (!e) throw new Error('unknown ease "' + o.ease + '"');
    var from = o.from || {}, to = o.to || {}, m = tracks.get(el), seen = {};
    if (!m) { m = { scene: scene, props: {}, tf: false }; tracks.set(el, m); }
    function add(p) {
      if (seen[p]) return; seen[p] = 1;
      if (TF[p]) m.tf = true;
      (m.props[p] || (m.props[p] = [])).push({ t0: t0, t1: t0 + d, from: from[p], to: p in to ? to[p] : (p in DEF ? DEF[p] : 0), e: e });
    }
    Object.keys(from).forEach(add); Object.keys(to).forEach(add);
  }
  function finalize() {
    tracks.forEach(function (m) {
      for (var p in m.props) {
        var segs = m.props[p];
        segs.sort(function (a, b) { return a.t0 - b.t0; });
        /* a tween without "from" starts from wherever the property is at that moment (no jumps on overlap) */
        for (var i = 0; i < segs.length; i++) if (segs[i].from === undefined) segs[i].from = i ? valueAt(segs.slice(0, i), segs[i].t0) : (p in DEF ? DEF[p] : 0);
      }
    });
  }
  function valueAt(segs, t) {
    if (t < segs[0].t0) return segs[0].from;
    var s = segs[0];
    for (var i = 1; i < segs.length && segs[i].t0 <= t; i++) s = segs[i];
    if (t >= s.t1) return s.to;
    return lerp(s.from, s.to, s.e((t - s.t0) / (s.t1 - s.t0)));
  }

  /* ---------- scene ---------- */
  function Scene(id, o) {
    o = o || {};
    this.id = id; this.at = o.at || 0;
    this.end = o.end !== undefined ? o.end : this.at + (o.dur === undefined ? 3 : o.dur);
    if (!(this.end > this.at)) throw new Error('[' + id + '] scene end (' + this.end + ') must be after start (' + this.at + ')');
    this.dur = this.end - this.at; this.from = this.at; this.to = this.end;
    var el = this.el = document.createElement('div');
    el.className = 'scene'; el.id = id;
    el.innerHTML = '<div class="bg"></div><div class="world"></div><div class="hud"></div>';
    this.bgEl = el.children[0]; this.world = el.children[1]; this.hudEl = el.children[2];
    stage.appendChild(el); P.scenes.push(this);
    this.bg(o.bg || 'pearl', o);
  }
  var S = Scene.prototype;
  S.bg = function (name, o) { this.bgEl.className = 'bg ' + name; this.bgEl.innerHTML = ''; if (BG[name]) BG[name](this, o || {}); return this; };
  S.html = function (h) { this.world.insertAdjacentHTML('beforeend', u(h)); return this; };
  S.hud = function (h) { this.hudEl.insertAdjacentHTML('beforeend', u(h)); return this; };
  S.$ = function (sel) {
    if (typeof sel !== 'string') return sel;
    var el = this.el.querySelector(sel);
    if (!el) throw new Error('[' + this.id + '] element not found: ' + sel);
    return el;
  };
  S.$$ = function (sel) {
    var a = typeof sel === 'string' ? Array.prototype.slice.call(this.el.querySelectorAll(sel)) : (Array.isArray(sel) ? sel : [sel]);
    if (!a.length) throw new Error('[' + this.id + '] nothing matches: ' + sel);
    return a;
  };
  /* general tween: {at, dur, ease, from:{}, to:{}, stagger}. Times are scene-local seconds. */
  S.tween = function (sel, o) {
    var self = this;
    this.$$(sel).forEach(function (el, i) { addTween(self, el, self.at + (o.at || 0) + i * (o.stagger || 0), o); });
    return this;
  };
  /* reveal: from a soft offset state to rest */
  S.in = function (sel, o) {
    o = o || {};
    var f = { opacity: 0, y: 30, blur: 10 }; for (var k in (o.from || {})) f[k] = o.from[k];
    return this.tween(sel, { at: o.at, dur: o.dur === undefined ? 0.7 : o.dur, ease: o.ease || 'outExpo', stagger: o.stagger, from: f, to: o.to });
  };
  /* leave: from the current state to a soft offset state */
  S.out = function (sel, o) {
    o = o || {};
    var t = { opacity: 0, y: -20, blur: 10 }; for (var k in (o.to || {})) t[k] = o.to[k];
    return this.tween(sel, { at: o.at, dur: o.dur === undefined ? 0.35 : o.dur, ease: o.ease || 'in', stagger: o.stagger, to: t });
  };
  S.cam = function (o) { addTween(this, this.world, this.at + (o.at || 0), o); return this; };
  S.custom = function (fn) { customs.push({ scene: this, fn: fn }); return this; };

  /* ---------- text ---------- */
  function split(el) {
    if (el._words) return el._words;
    var out = [];
    (function walk(node) {
      Array.prototype.slice.call(node.childNodes).forEach(function (ch) {
        if (ch.nodeType === 3) {
          var frag = document.createDocumentFragment();
          ch.textContent.split(/(\s+)/).forEach(function (p) {
            if (!p) return;
            if (/^\s+$/.test(p)) { frag.appendChild(document.createTextNode(' ')); return; }
            var s = document.createElement('span'); s.className = 'w'; s.textContent = p; frag.appendChild(s); out.push(s);
          });
          node.replaceChild(frag, ch);
        } else if (ch.nodeType === 1) walk(ch);
      });
    })(el);
    el._words = out; return out;
  }
  /* word-by-word reveal. Timing source: {vo:'spoken phrase'} | {cues:[...]} | {at, step}.
     mode: 'blur' (default) | 'ghost' (pale words fill in as spoken) | 'rise' (masked slide up) | 'pop' */
  S.words = function (sel, o) {
    o = o || {};
    var self = this, el = this.$(sel), ws = split(el), n = ws.length, times, mode = o.mode || 'blur';
    if (o.vo) {
      var f = P.find(o.vo, o.after === undefined ? this.at - 1 : o.after), lead = o.lead === undefined ? -0.05 : o.lead;
      times = ws.map(function (_, i) {
        var t = f.n === n ? f.times[i] : lerp(f.times[0], f.times[f.n - 1], n > 1 ? i / (n - 1) : 0);
        return t - self.at + lead;
      });
    } else if (Array.isArray(o.cues)) {
      times = ws.map(function (_, i) { return o.cues[Math.min(i, o.cues.length - 1)]; });
    } else {
      times = ws.map(function (_, i) { return (o.at || 0) + i * (o.step === undefined ? 0.08 : o.step); });
    }
    if (mode === 'ghost' && o.line !== false) {
      addTween(this, el, this.at + times[0] - (o.lineLead === undefined ? 0.35 : o.lineLead), { dur: 0.45, ease: 'out', from: { opacity: 0, blur: 8 } });
    }
    ws.forEach(function (w, i) {
      var t0 = self.at + times[i];
      if (mode === 'ghost') addTween(self, w, t0, { dur: o.dur || 0.22, ease: 'out', from: { opacity: o.ghost === undefined ? 0.22 : o.ghost } });
      else if (mode === 'rise') {
        var inner = document.createElement('span'); inner.className = 'wi'; inner.textContent = w.textContent;
        w.textContent = ''; w.classList.add('mask'); w.appendChild(inner);
        addTween(self, inner, t0, { dur: o.dur || 0.6, ease: 'outExpo', from: { yp: 110 } });
      } else if (mode === 'pop') addTween(self, w, t0, { dur: o.dur || 0.4, ease: 'back', from: { opacity: 0, scale: 0.6 } });
      else addTween(self, w, t0, { dur: o.dur || 0.5, ease: 'outExpo', from: { opacity: 0, y: 14, blur: 10 } });
    });
    return times;
  };
  /* typewriter with caret: {at, dur, text, hold} */
  S.type = function (sel, o) {
    o = o || {};
    var el = this.$(sel), full = o.text === undefined ? el.textContent : o.text, at = o.at || 0;
    var d = o.dur === undefined ? full.length * 0.05 : o.dur, hold = o.hold === undefined ? 0.8 : o.hold;
    el.textContent = ''; el.classList.add('typed');
    return this.custom(function (t) {
      var n = Math.round(clamp((t - at) / d) * full.length);
      if (el._n !== n) { el.textContent = full.slice(0, n); el._n = n; }
      var on = t >= at - 0.25 && t <= at + d + hold;
      if (on && t > at + d) on = Math.floor((t - at - d) * 2.5) % 2 === 0;
      el.style.setProperty('--caret', on ? 1 : 0);
    });
  };
  /* number counter: {at, dur, from, to, fmt} */
  S.count = function (sel, o) {
    var el = this.$(sel), e = ease[o.ease || 'outExpo'], fmt = o.fmt || function (v) { return Math.round(v).toLocaleString('en-US'); };
    return this.custom(function (t) {
      var s = fmt(lerp(o.from || 0, o.to, e(clamp((t - (o.at || 0)) / (o.dur || 1)))));
      if (el._s !== s) { el.textContent = s; el._s = s; }
    });
  };
  /* slot label: children of .slot swap vertically at the given times */
  S.slot = function (sel, o) {
    var self = this, kids = Array.prototype.slice.call(this.$(sel).children), d = o.dur || 0.45;
    kids.forEach(function (k, i) {
      var tin = o.times[i]; if (tin === undefined) throw new Error('[' + self.id + '] slot needs a time per item');
      addTween(self, k, self.at + tin, { dur: d, ease: 'outExpo', from: { yp: 90, opacity: 0, blur: 6 } });
      if (i < kids.length - 1) addTween(self, k, self.at + o.times[i + 1] - 0.04, { dur: d * 0.7, ease: 'in', to: { yp: -90, opacity: 0, blur: 6 } });
    });
    return this;
  };

  /* ---------- lens, glitch, checklist ---------- */
  /* magnifier sweeps over .lens-box: under it and behind it .lens-a (old) turns into .lens-b (new).
     {at, dur, from:[x,y], to:[x,y] in design px inside the box, r, zoom, ease} */
  S.lens = function (sel, o) {
    var box = this.$(sel), a = box.querySelector('.lens-a'), b = box.querySelector('.lens-b');
    if (!a || !b) throw new Error('[' + this.id + '] lens box needs .lens-a (old) and .lens-b (new) inside ' + sel);
    if (!o || !o.from || !o.to) throw new Error('[' + this.id + '] lens needs from:[x,y] and to:[x,y]');
    var z = b.cloneNode(true); z.removeAttribute('id'); z.classList.add('lens-z'); box.appendChild(z);
    var g = document.createElement('i'); g.className = 'lens-glass'; box.appendChild(g);
    var at = o.at || 0, d = o.dur || 1, r = o.r || 100, zoom = o.zoom || 1.25, e = ease[o.ease || 'inOut'], U = P.U, pre = 0.35;
    return this.custom(function (t) {
      var k = e(clamp((t - at) / d)), cx = lerp(o.from[0], o.to[0], k) * U, cy = lerp(o.from[1], o.to[1], k) * U;
      if (t < at) { a.style.clipPath = ''; b.style.clipPath = 'inset(0 100% 0 0)'; }
      else if (t >= at + d) { a.style.clipPath = 'inset(0 0 0 100%)'; b.style.clipPath = ''; }
      else { a.style.clipPath = 'inset(0 0 0 ' + cx + 'px)'; b.style.clipPath = 'inset(0 calc(100% - ' + cx + 'px) 0 0)'; }
      var vis = t >= at - pre && t <= at + d + pre;
      z.style.display = vis ? 'grid' : 'none'; g.style.display = vis ? 'block' : 'none';
      if (!vis) return;
      var pop = t < at ? ease.back(clamp((t - at + pre) / pre)) : (t > at + d ? 1 - ease.in(clamp((t - at - d) / pre)) : 1), rr = r * U * pop;
      z.style.clipPath = 'circle(' + rr / zoom + 'px at ' + cx + 'px ' + cy + 'px)';
      z.style.transformOrigin = cx + 'px ' + cy + 'px'; z.style.transform = 'scale(' + zoom + ')';
      g.style.width = g.style.height = 2 * r * U + 'px'; g.style.left = cx - r * U + 'px'; g.style.top = cy - r * U + 'px';
      g.style.transform = 'scale(' + pop + ')';
    });
  };
  /* short digital break-up of an element: horizontal slices jump sideways, red and cyan ghosts split off.
     {at, dur, slices, amp, seed, swap: selector of an element stacked on the same place that replaces it at the middle}
     Animate the wrapper of the element, not the element itself, so the slices follow. */
  S.glitch = function (sel, o) {
    o = o || {};
    var el = this.$(sel), other = o.swap ? this.$(o.swap) : null, at = o.at || 0, d = o.dur || 0.45, n = o.slices || 8, amp = o.amp || 46, seed = o.seed || 9;
    var A = null, B = null, r = rnd(seed), cuts = [0, 100], U = P.U;
    for (var i = 1; i < n; i++) cuts.push(Math.round((i + (r() - 0.5) * 0.7) * 100 / n));
    cuts.sort(function (x, y) { return x - y; });
    function hash(x, y) { var v = Math.sin(seed * 12.9898 + x * 127.1 + y * 311.7) * 43758.5453; return v - Math.floor(v); }
    function build(src) {
      var par = src.parentNode, ov = document.createElement('div'), parts = [];
      if (getComputedStyle(par).position === 'static') par.style.position = 'relative';
      ov.className = 'glx';
      ov.style.left = src.offsetLeft + 'px'; ov.style.top = src.offsetTop + 'px'; ov.style.width = src.offsetWidth + 'px'; ov.style.height = src.offsetHeight + 'px';
      for (var i = 0; i < n + 2; i++) {
        var w = document.createElement('div'), c = src.cloneNode(true);
        w.className = i < n ? 'glx-s' : 'glx-g glx-g' + (i - n);
        if (i < n) w.style.clipPath = 'inset(' + cuts[i] + '% 0 ' + (100 - cuts[i + 1]) + '% 0)';
        c.removeAttribute('id'); Array.prototype.forEach.call(c.querySelectorAll('[id]'), function (x) { x.removeAttribute('id'); });
        c.style.cssText += ';position:absolute;left:0;top:0;margin:0;transform:none;opacity:1;filter:none;visibility:visible;width:' + src.offsetWidth + 'px;height:' + src.offsetHeight + 'px';
        w.appendChild(c); ov.appendChild(w); parts.push(w);
      }
      par.appendChild(ov); return { ov: ov, parts: parts };
    }
    return this.custom(function (t) {
      var on = t >= at && t < at + d, p = (t - at) / d, second = other && t >= at + d / 2;
      el.style.visibility = (on || second) ? 'hidden' : 'visible';
      if (other) other.style.visibility = (!on && second) ? 'visible' : 'hidden';
      if (!on) { if (A) A.ov.style.display = 'none'; if (B) B.ov.style.display = 'none'; return; }
      if (!A) A = build(el); if (other && !B) B = build(other);
      var cur = second ? B : A, env = Math.sin(Math.PI * p), step = Math.floor((t - at) * P.fps / 2);
      if (B) (second ? A : B).ov.style.display = 'none';
      cur.ov.style.display = 'block';
      for (var i = 0; i < n; i++) cur.parts[i].style.transform = 'translateX(' + (hash(step, i) < 0.35 ? 0 : (hash(i, step) - 0.5) * 2 * amp * env * U) + 'px)';
      cur.parts[n].style.transform = 'translateX(' + amp * 0.32 * env * U + 'px)'; cur.parts[n + 1].style.transform = 'translateX(' + -amp * 0.32 * env * U + 'px)';
      cur.parts[n].style.opacity = cur.parts[n + 1].style.opacity = 0.42 * env;
    });
  };
  /* process list: children of sel are steps. Each enters at times[i], spins, then gets a check mark at done[i]
     (default: 0.55 s after it appears; null = keeps spinning). {times:[], done:[], spin} */
  S.checklist = function (sel, o) {
    var self = this, rows = Array.prototype.slice.call(this.$(sel).children), spin = o.spin === undefined ? 0.55 : o.spin;
    rows.forEach(function (row, i) {
      var t0 = o.times[i]; if (t0 === undefined) throw new Error('[' + self.id + '] checklist needs a time per step');
      var m = document.createElement('i'); m.className = 'mk'; m.innerHTML = '<b>✓</b>'; row.insertBefore(m, row.firstChild);
      row._mk = m; row._done = o.done && i in o.done ? (o.done[i] === null ? Infinity : o.done[i]) : t0 + spin;
      addTween(self, row, self.at + t0, { dur: 0.45, ease: 'outExpo', from: { opacity: 0, x: 40, blur: 8 } });
    });
    return this.custom(function (t) {
      rows.forEach(function (row) {
        var k = clamp((t - row._done) / 0.3), m = row._mk;
        m.classList.toggle('done', t >= row._done);
        m.style.setProperty('--ck', t >= row._done ? 0.4 + 0.6 * ease.back(k) : 1);
        m.style.setProperty('--spin', (t * 420) % 360 + 'deg');
      });
    });
  };

  /* ---------- pixel text and sprites ---------- */
  var FONT = {
    '0': '01110100011000110001100011000101110', '1': '00100011000010000100001000010001110', '2': '01110100010000100010001000100011111',
    '3': '11110000010000101110000010000111110', '4': '00010001100101010010111110001000010', '5': '11111100001111000001000011000101110',
    '6': '00110010001000011110100011000101110', '7': '11111000010001000100010000100001000', '8': '01110100011000101110100011000101110',
    '9': '01110100011000101111000010001001100', '%': '11001110100001000100010000101110011', '$': '00100011111010001110001011111000100',
    '+': '00000001000010011111001000010000000', '.': '00000000000000000000000000110001100', 'x': '00000000001000101010001000101010001',
    'K': '10001100101010011000101001001010001', 'M': '10001110111010110101100011000110001', ' ': '00000000000000000000000000000000000'
  };
  function px(c, r, size, color) {
    return '<i style="left:calc(' + c * size + '*var(--u));top:calc(' + r * size + '*var(--u));width:calc(' + size + '*var(--u) + .6px);height:calc(' + size + '*var(--u) + .6px)' + (color ? ';background:' + color : '') + '"></i>';
  }
  /* returns HTML for text drawn with a 5x7 pixel font (digits and $ % + . x K M) */
  P.pixelText = function (text, size, id) {
    size = size || 16; var h = '', col = 0;
    String(text).split('').forEach(function (chr) {
      var g = FONT[chr]; if (!g) throw new Error('pixelText: no glyph for "' + chr + '"');
      for (var i = 0; i < 35; i++) if (g[i] === '1') h += px(col + i % 5, Math.floor(i / 5), size);
      col += 6;
    });
    return '<span class="pix pixtext"' + (id ? ' id="' + id + '"' : '') + ' style="width:calc(' + (col - 1) * size + '*var(--u));height:calc(' + 7 * size + '*var(--u))">' + h + '</span>';
  };
  /* returns HTML for a pixel sprite. rows: array of strings, palette: {char: color}, '.' is empty */
  P.sprite = function (rows, palette, size, id) {
    size = size || 12; var h = '';
    rows.forEach(function (row, r) { row.split('').forEach(function (ch, c) { if (ch !== '.') { if (!palette[ch]) throw new Error('sprite: no color for "' + ch + '"'); h += px(c, r, size, palette[ch]); } }); });
    return '<span class="pix"' + (id ? ' id="' + id + '"' : '') + ' style="width:calc(' + rows[0].length * size + '*var(--u));height:calc(' + rows.length * size + '*var(--u))">' + h + '</span>';
  };
  /* pixels fly in and assemble: {at, dur, spread, seed} */
  S.pixels = function (sel, o) {
    o = o || {};
    var self = this, r = rnd(o.seed || 3), d = o.dur || 0.9, sp = o.spread || 320;
    Array.prototype.slice.call(this.$(sel).children).forEach(function (p) {
      addTween(self, p, self.at + (o.at || 0) + r() * d * 0.55, { dur: d * 0.45, ease: 'outExpo', from: { x: (r() - 0.5) * sp * 2, y: (r() - 0.7) * sp, opacity: 0, scale: 0.2, rot: (r() - 0.5) * 200 } });
    });
    return this;
  };

  /* ---------- 3D ring of cards around a headline ---------- */
  /* children of sel orbit a vertical axis: {radius, spin:[deg0,deg1], at, dur, tilt, ease} */
  S.ring = function (sel, o) {
    o = o || {};
    var ring = this.$(sel), kids = Array.prototype.slice.call(ring.children), n = kids.length;
    var R = o.radius || 600, sp = o.spin || [0, 60], at = o.at || 0, d = o.dur || this.dur, e = ease[o.ease || 'linear'], U = P.U;
    var intro = o.intro === undefined ? 0.9 : o.intro;
    return this.custom(function (t) {
      var spin = lerp(sp[0], sp[1], e(clamp((t - at) / d)));
      var gi = intro ? ease.outExpo(clamp((t - at) / intro)) : 1, Rn = R * (1.6 - 0.6 * gi);
      ring.style.transform = 'rotateX(' + (o.tilt === undefined ? -7 : o.tilt) + 'deg)';
      for (var i = 0; i < n; i++) {
        var a = (i * 360 / n + spin) * Math.PI / 180, x = Math.sin(a) * Rn, z = Math.cos(a) * Rn, depth = (z / Rn + 1) / 2;
        kids[i].style.transform = 'translate(-50%,-50%) translate3d(' + x * U + 'px,0,' + z * U + 'px) rotateY(' + Math.sin(a) * 28 + 'deg)';
        kids[i].style.opacity = (0.35 + 0.65 * depth) * gi;
        kids[i].style.filter = depth < 0.5 ? 'blur(' + (0.5 - depth) * 9 * U + 'px)' : '';
      }
    });
  };

  /* ---------- ready-made parts ---------- */
  /* laptop whose screen has the film's aspect ratio: {id, w, screen: html} */
  P.laptop = function (o) {
    o = o || {};
    return '<div class="laptop"' + (o.id ? ' id="' + o.id + '"' : '') + ' style="--lw:' + (o.w || 700) + '">' +
      '<div class="lid"><div class="screen"' + (o.id ? ' id="' + o.id + '-screen"' : '') + '>' + (o.screen || '') + '</div></div>' +
      '<div class="deck"></div></div>';
  };

  /* ---------- backgrounds ---------- */
  BG.pearl = function (s) {
    s.bgEl.innerHTML = '<i class="blob b1"></i><i class="blob b2"></i><i class="blob b3"></i>';
    var b = s.bgEl.children, U = P.U;
    s.custom(function (t) {
      for (var i = 0; i < 3; i++) b[i].style.transform = 'translate(' + Math.sin(t * 0.35 + i * 2.1) * 46 * U + 'px,' + Math.cos(t * 0.28 + i * 1.3) * 34 * U + 'px)';
    });
  };
  BG.sky = function (s, o) {
    var r = rnd(o.seed || 11), layers = ['', '', ''];
    /* [left, top, width] as fractions of the frame, then layer 0 (far) .. 2 (near). Keep at least half of the sky blue. */
    var spots = o.clouds || [[-0.1, 0.3, 0.36, 1], [0.74, 0.2, 0.36, 1], [0.1, 0.05, 0.17, 0], [0.7, 0.01, 0.15, 0], [-0.07, 0.74, 0.5, 2], [0.56, 0.76, 0.52, 2]];
    spots.forEach(function (c) {
      var n = 9 + Math.floor(r() * 5), h = '';
      for (var i = 0; i < n; i++) {
        var a = i / (n - 1), rad = 15 + r() * 14 - Math.abs(a - 0.5) * 12, cx = 8 + a * 84, cy = 74 - Math.sin(a * Math.PI) * (20 + r() * 26);
        h += '<i style="left:' + (cx - rad) + '%;top:' + (cy - rad * 2) + '%;width:' + rad * 2 + '%"></i>';
      }
      h += '<i class="base"></i>';
      layers[c[3]] += '<div class="cloud" style="left:' + c[0] * 100 + '%;top:' + c[1] * 100 + '%;width:' + c[2] * 100 + '%">' + h + '</div>';
    });
    s.bgEl.innerHTML = layers.map(function (h) { return '<div class="clouds">' + h + '</div>'; }).join('');
    var L = s.bgEl.children, U = P.U;
    s.custom(function (t) { for (var i = 0; i < 3; i++) L[i].style.transform = 'translate3d(' + (t * (5 + i * 7) - 20) * U + 'px,' + Math.sin(t * 0.5 + i) * 4 * (i + 1) * U + 'px,0)'; });
  };
  BG.night = function (s) { s.bgEl.innerHTML = '<i class="haze"></i><i class="horizon"></i>'; };
  BG.solid = function (s, o) { if (o.color) s.bgEl.style.background = o.color; };

  /* ---------- transitions (A = outgoing scene, B = incoming). o.at defaults to B.at ---------- */
  function span(A, B, t0, t1) { A.to = Math.max(A.to, t1); B.from = Math.min(B.from, t0); }
  function mkfx(cls) { var f = document.createElement('div'); f.className = 'fx ' + cls; stage.appendChild(f); fxEls.push(f); return f; }

  /* soft blur dissolve */
  P.x.blur = function (A, B, o) {
    o = o || {}; var d = o.dur || 0.5, T = o.at === undefined ? B.at : o.at, t0 = T - d / 2, t1 = T + d / 2; span(A, B, t0, t1);
    trans.push(function (t) {
      if (t < t0 || t >= t1) return; var k = ease.inOut((t - t0) / d);
      applyV(A.el, { blur: k * 30, scale: 1 + k * 0.08 }, true);
      applyV(B.el, { opacity: k, blur: (1 - k) * 30, scale: 1.08 - 0.08 * k }, true); B.el.style.zIndex = 60;
    });
  };
  /* fast directional pan with blur: dir = left | right | up | down */
  P.x.whip = function (A, B, o) {
    o = o || {}; var d = o.dur || 0.5, T = o.at === undefined ? B.at : o.at, t0 = T - d / 2, t1 = T + d / 2; span(A, B, t0, t1);
    var dir = o.dir || 'left', ax = (dir === 'left' || dir === 'right') ? 'x' : 'y', sg = (dir === 'left' || dir === 'up') ? -1 : 1, L = ax === 'x' ? P.DW : P.DH;
    trans.push(function (t) {
      if (t < t0 || t >= t1) return; var k = ease.inOutQuart((t - t0) / d), b = Math.sin(Math.PI * k);
      var a = { blur: b * 34, scale: 1 + b * 0.07 }, c = { blur: b * 34, scale: 1 + b * 0.07 };
      a[ax] = sg * k * L; c[ax] = -sg * (1 - k) * L; a[ax === 'x' ? 'sx' : 'sy'] = c[ax === 'x' ? 'sx' : 'sy'] = 1 + b * 0.16;
      applyV(A.el, a, true); applyV(B.el, c, true);
    });
  };
  function zoom(Sc, C, target, k) { /* Sc holds the screen element, C is the content. k=0: see Sc, k=1: C fills the frame */
    var r = rectOf(target), cx = r.x + r.w / 2, cy = r.y + r.h / 2, Z = P.DW / r.w, s = Math.exp(k * Math.log(Z)), f = (s - 1) / (Z - 1);
    var tx = (P.DW / 2 - cx) * f, ty = (P.DH / 2 - cy) * f;
    Sc.el.style.transformOrigin = cx * P.U + 'px ' + cy * P.U + 'px';
    applyV(Sc.el, { x: tx, y: ty, scale: s }, true);
    C.el.style.zIndex = 60; C.el.style.borderRadius = (1 - k) * 8 * P.U + 'px';
    applyV(C.el, { x: cx - P.DW / 2 + tx, y: cy - P.DH / 2 + ty, scale: r.w * s / P.DW, opacity: clamp(k / 0.3) }, true);
  }
  /* camera flies into a screen inside A; B is what is on that screen. o.rect = selector in A */
  P.x.push = function (A, B, o) {
    var d = o.dur || 0.9, T = o.at === undefined ? B.at : o.at, t0 = T - d * (o.lead === undefined ? 0.85 : o.lead), t1 = t0 + d; span(A, B, t0, t1);
    var target = A.$(o.rect), e = ease[o.ease || 'inOut'];
    trans.push(function (t) { if (t < t0 || t >= t1) return; zoom(A, B, target, e((t - t0) / d)); });
  };
  /* camera pulls back: A shrinks into a screen inside B. o.rect = selector in B */
  P.x.pull = function (A, B, o) {
    var d = o.dur || 0.9, T = o.at === undefined ? B.at : o.at, t0 = T - d * (o.lead === undefined ? 0.15 : o.lead), t1 = t0 + d; span(A, B, t0, t1);
    var target = B.$(o.rect), e = ease[o.ease || 'inOut'];
    trans.push(function (t) { if (t < t0 || t >= t1) return; zoom(B, A, target, 1 - e((t - t0) / d)); });
  };
  /* circle of B grows from a click point with a halftone ring. o.from = selector in A, or o.x / o.y */
  P.x.ripple = function (A, B, o) {
    o = o || {}; var d = o.dur || 0.75, T = o.at === undefined ? B.at : o.at, t1 = T + d; A.to = Math.max(A.to, t1);
    var src = o.from ? A.$(o.from) : null, fx = mkfx('ripple'); if (o.color) fx.style.setProperty('--rc', o.color);
    trans.push(function (t) {
      if (t < T || t >= t1) return;
      var p = (t - T) / d, k = 1 - (1 - p) * (1 - p), U = P.U, cx = o.x === undefined ? P.DW / 2 : o.x, cy = o.y === undefined ? P.DH / 2 : o.y;
      if (src) { var r0 = rectOf(src); cx = r0.x + r0.w / 2; cy = r0.y + r0.h / 2; }
      var R = Math.hypot(Math.max(cx, P.DW - cx), Math.max(cy, P.DH - cy)) * 1.03, r = k * R * U, ring = (280 - 170 * k) * U;
      B.el.style.zIndex = 60; B.el.style.clipPath = 'circle(' + r + 'px at ' + cx * U + 'px ' + cy * U + 'px)';
      var m = 'radial-gradient(circle at ' + cx * U + 'px ' + cy * U + 'px, transparent ' + r + 'px, #000 ' + (r + 2) + 'px, #000 ' + (r + ring * 0.35) + 'px, transparent ' + (r + ring) + 'px)';
      fx.style.display = 'block'; fx.style.opacity = 1 - p * p; fx.style.webkitMaskImage = m; fx.style.maskImage = m;
    });
  };
  /* B appears tile by tile */
  P.x.pixel = function (A, B, o) {
    o = o || {}; var d = o.dur || 0.7, T = o.at === undefined ? B.at : o.at, t0 = T - d / 2, t1 = T + d / 2; span(A, B, t0, t1);
    var cols = o.cols || 32, rows = Math.round(cols * P.H / P.W), r = rnd(o.seed || 5), th = [], cw = P.W / cols, ch = P.H / rows;
    for (var j = 0; j < rows; j++) for (var i = 0; i < cols; i++) th.push(r() * 0.7 + 0.3 * (i / cols));
    trans.push(function (t) {
      if (t < t0 || t >= t1) return; var k = (t - t0) / d, p = '';
      for (var j = 0; j < rows; j++) {
        var run = -1;
        for (var i = 0; i <= cols; i++) {
          var on = i < cols && th[j * cols + i] < k;
          if (on && run < 0) run = i;
          if (!on && run >= 0) { var w = (i - run) * cw + 0.5; p += 'M' + run * cw + ' ' + j * ch + 'h' + w + 'v' + (ch + 0.5) + 'h' + (-w) + 'z'; run = -1; }
        }
      }
      B.el.style.zIndex = 60; B.el.style.clipPath = "path('" + (p || 'M0 0h0v0z') + "')";
    });
  };

  /* ---------- voiceover sync ---------- */
  function norm(s) { return String(s).toLowerCase().replace(/[^a-z0-9Ѐ-ӿ' ]+/g, ' ').trim().split(/\s+/).filter(Boolean); }
  P.loadVO = function (words) {
    P.voWords = words.map(function (w) { return { w: norm(w.w).join(''), s: w.s, e: w.e }; }).filter(function (w) { return w.w; });
  };
  /* finds a spoken phrase in the VO, returns {s, e, times[], n}. after = search from this film second */
  P.find = function (phrase, after) {
    var q = norm(phrase), W = P.voWords;
    if (!W || !W.length) throw new Error('VO words are not loaded: run tools/cues.py and include words.js before film.js');
    after = after === undefined ? -1 : after;
    for (var i = 0; i + q.length <= W.length; i++) {
      if (W[i].s < after) continue;
      var hit = 0; for (var j = 0; j < q.length; j++) if (W[i + j].w === q[j]) hit++;
      if (hit / q.length >= 0.75) {
        var times = []; for (j = 0; j < q.length; j++) times.push(W[i + j].s);
        /* speech recognition sometimes glues a short first word ("a", "the", "and") to the end of the previous
           sentence, a second too early. A short word cannot lead its own phrase by more than 0.6 s: snap it. */
        if (q.length > 1 && q[0].length <= 3 && times[1] - times[0] > 0.6) times[0] = times[1] - 0.18;
        return { s: times[0], e: W[i + q.length - 1].e, times: times, n: q.length };
      }
    }
    throw new Error('VO phrase not found: "' + phrase + '" (after ' + after.toFixed(2) + 's). Heard: ' + W.filter(function (w) { return w.s >= after; }).slice(0, 14).map(function (w) { return w.w; }).join(' '));
  };
  P.t = function (phrase, after) { return P.find(phrase, after).s; };
  P.tEnd = function (phrase, after) { return P.find(phrase, after).e; };

  P.scene = function (id, o) { return new Scene(id, o); };

  /* ---------- seek ---------- */
  P.seek = function (t) {
    t = clamp(t, 0, Math.max(0, P.duration - 1e-4)); P.time = t;
    var i, s, st;
    for (i = 0; i < P.scenes.length; i++) {
      s = P.scenes[i]; st = s.el.style; s.on = t >= s.from && t < s.to;
      st.display = s.on ? 'block' : 'none';
      if (s.on) { st.transform = ''; st.opacity = ''; st.filter = ''; st.clipPath = ''; st.zIndex = ''; st.transformOrigin = ''; st.borderRadius = ''; }
    }
    for (i = 0; i < fxEls.length; i++) fxEls[i].style.display = 'none';
    tracks.forEach(function (m, el) {
      if (!m.scene.on) return;
      var v = {}; for (var p in m.props) v[p] = valueAt(m.props[p], t);
      applyV(el, v, m.tf);
    });
    for (i = 0; i < customs.length; i++) if (customs[i].scene.on) customs[i].fn(t - customs[i].scene.at, customs[i].scene);
    for (i = 0; i < trans.length; i++) trans[i](t);
  };

  /* ---------- start: render mode (?render) or preview player ---------- */
  P.start = function () {
    finalize();
    P.duration = P._fixedDur || Math.max.apply(null, P.scenes.map(function (s) { return s.to; }));
    var q = new URLSearchParams(location.search);
    (document.fonts ? document.fonts.ready : Promise.resolve()).then(function () {
      P.seek(parseFloat(q.get('t')) || 0);
      if (q.has('render')) { window.__pearl = { duration: P.duration, fps: P.fps, W: P.W, H: P.H, audio: P.audio, seek: P.seek }; return; }
      player();
    });
  };
  function player() {
    var bar = document.createElement('div'); bar.id = 'pm-bar';
    bar.innerHTML = '<button id="pm-play">▶</button><input id="pm-range" type="range" min="0" max="' + P.duration + '" step="0.001" value="' + P.time + '"><span id="pm-time"></span>';
    document.body.appendChild(bar);
    var btn = bar.children[0], range = bar.children[1], lab = bar.children[2], playing = false, t0 = 0, c0 = 0, audio = null;
    if (P.audio) { audio = new Audio(P.audio); audio.preload = 'auto'; }
    function fit() { var k = Math.min(innerWidth / P.W, (innerHeight - 56) / P.H); stage.style.transform = 'translate(' + (innerWidth - P.W * k) / 2 + 'px,0) scale(' + k + ')'; }
    function show(t) { P.seek(t); range.value = t; lab.textContent = t.toFixed(2) + ' / ' + P.duration.toFixed(2) + ' s'; }
    function loop() {
      if (!playing) return;
      var t = audio && !audio.paused ? audio.currentTime : t0 + (performance.now() - c0) / 1000;
      if (t >= P.duration) { playing = false; btn.textContent = '▶'; if (audio) audio.pause(); return; }
      show(t); requestAnimationFrame(loop);
    }
    function toggle() {
      playing = !playing; btn.textContent = playing ? '❚❚' : '▶';
      if (playing) { t0 = P.time >= P.duration - 0.05 ? 0 : P.time; c0 = performance.now(); if (audio) { audio.currentTime = t0; audio.play().catch(function () {}); } loop(); }
      else if (audio) audio.pause();
    }
    btn.onclick = toggle;
    range.oninput = function () { if (playing) toggle(); show(parseFloat(range.value)); };
    addEventListener('keydown', function (e) { if (e.code === 'Space') { e.preventDefault(); toggle(); } });
    addEventListener('resize', fit); fit(); show(P.time);
  }
})();
