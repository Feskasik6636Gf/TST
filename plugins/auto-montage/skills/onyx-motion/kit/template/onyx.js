/* Onyx Motion: dark macro-UI + kinetic-type extension for the Pearl engine (window.P). Load after pearl.js.
   Same rule as the engine: every frame is a pure function of time. */
(function () {
  'use strict';
  var P = window.P, clamp = P.clamp, lerp = P.lerp, ease = P.ease;
  var O = window.O = { cues: [], x: {} };
  window.__cues = O.cues;

  /* film entry: waits for fonts, so measured positions (O.rect, O.cam, O.click) are final. Call P.start() last inside fn. */
  O.ready = function (fn) {
    var f = document.fonts, list = ['400 20px "Pearl Sans"', '700 20px "Pearl Sans"'];
    (f && f.load ? Promise.all(list.map(function (s) { return f.load(s); })) : Promise.resolve()).then(fn, fn);
  };

  /* sound cue list for the sound pass: kind = whoosh | click | type | pop | riser | hit | logo | word */
  O.cue = function (t, kind, note) { O.cues.push({ t: Math.round(t * 1000) / 1000, kind: kind, note: note || '' }); };

  /* music hits from beats.js (tools/beats.py) that fall into [from, to) film seconds, returned as scene-local seconds.
     O.beats(2.7, 5.3) -> cues for O.kinetic of a scene that starts at 2.7;  O.beats(0, 99, true) -> the strong hits (cut points) */
  O.beats = function (from, to, strong) {
    var b = window.BEATS;
    if (!b) throw new Error('beats.js is not loaded: run tools/beats.py and include beats.js before film.js');
    return (strong ? b.strong : b.onsets).filter(function (t) { return t >= from && t < to; }).map(function (t) { return Math.round((t - from) * 1000) / 1000; });
  };

  /* ---------- icons ---------- */
  var IC = {
    plus: '<path d="M12 5v14M5 12h14"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18"/>',
    clip: '<path d="M20 11.5l-8.2 8.2a5 5 0 01-7.1-7.1l8.5-8.5a3.4 3.4 0 014.8 4.8l-8.4 8.4a1.8 1.8 0 01-2.6-2.6l7.6-7.5"/>',
    mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0013 0M12 17.5V21"/>',
    up: '<path d="M12 19V5M5.5 11.5L12 5l6.5 6.5"/>',
    right: '<path d="M5 12h14M12.5 5.5L19 12l-6.5 6.5"/>',
    chev: '<path d="M6 9l6 6 6-6"/>',
    check: '<path d="M4.5 12.5l5 5L19.5 7"/>',
    search: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
    spark: '<path d="M12 3l2 6.5L20.5 12 14 14.5 12 21l-2-6.5L3.5 12 10 9.5z"/>',
    file: '<path d="M7 3h7l4 4v14H7zM14 3v4h4"/>',
    dl: '<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>'
  };
  O.icon = function (n, cls) {
    return '<svg class="o-ic ' + (cls || '') + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' + (IC[n] || '') + '</svg>';
  };

  /* ---------- scene ---------- */
  /* O.scene(id, {at, end|dur, acc, paper, fog:[{x,y,w,c,o}], vig, dof}) — dark scene with accent colour, fog blobs, vignette */
  O.scene = function (id, o) {
    o = o || {};
    var s = P.scene(id, { at: o.at, end: o.end, dur: o.dur, bg: 'solid', color: o.color });
    if (o.acc) s.el.style.setProperty('--acc', o.acc);
    if (o.paper) s.bgEl.classList.add('o-paper');
    if (o.fog) O.fog(s, o.fog);
    if (o.vig !== false && !o.paper) s.hud('<i class="o-vig"></i>');
    if (o.dof) s.hud('<i class="o-dof"></i>');
    return s;
  };
  /* glowing fog blobs behind everything: x, y in frame fractions, w in design px. They drift slowly on their own. */
  O.fog = function (s, blobs) {
    var h = '';
    blobs.forEach(function (b) {
      h += '<i class="o-fog" style="left:' + b.x * 100 + '%;top:' + b.y * 100 + '%;width:[[' + (b.w || 700) + ']];background:' + (b.c || 'var(--acc)') + ';opacity:' + (b.o === undefined ? 0.45 : b.o) + '"></i>';
    });
    s.bgEl.insertAdjacentHTML('beforeend', P.u(h));
    var els = s.bgEl.querySelectorAll('.o-fog'), U = P.U;
    s.custom(function (t) {
      for (var i = 0; i < els.length; i++) els[i].style.transform = 'translate(-50%,-50%) translate3d(' + Math.sin(t * 0.5 + i * 2.1) * 46 * U + 'px,' + Math.cos(t * 0.4 + i * 1.3) * 30 * U + 'px,0)';
    });
    return s;
  };

  /* ---------- components (HTML strings; sizes in design px) ---------- */
  /* prompt bar: ids <id>, <id>-text, <id>-ph, <id>-model, <id>-send */
  O.bar = function (o) {
    o = o || {}; var id = o.id || 'bar';
    return '<div class="o-bar" id="' + id + '" style="width:[[' + (o.w || 980) + ']]">' +
      '<div class="o-bar-text">' + (o.placeholder ? '<span class="o-ph" id="' + id + '-ph">' + o.placeholder + '</span>' : '') + '<span id="' + id + '-text">' + (o.text || '') + '</span></div>' +
      '<div class="o-bar-tools">' + (o.tools || ['plus', 'globe', 'clip']).map(function (n) { return O.icon(n); }).join('') + '<span class="o-grow"></span>' +
      (o.model ? '<span class="o-chip" id="' + id + '-model"><span id="' + id + '-model-name">' + o.model + '</span>' + O.icon('chev') + '</span>' : '') +
      O.icon('mic') + '<span class="o-send" id="' + id + '-send">' + O.icon(o.send || 'up') + '</span></div></div>';
  };
  /* dropdown: items = ['Name', {name, tag, note}]; ids <id>, <id>-0, <id>-1 ... Position it yourself with style. */
  O.menu = function (o) {
    var id = o.id || 'menu';
    return '<div class="o-menu" id="' + id + '" style="width:[[' + (o.w || 430) + ']];' + (o.style || '') + '">' + (o.title ? '<div class="o-menu-title">' + o.title + '</div>' : '') +
      o.items.map(function (it, i) {
        var a = typeof it === 'string' ? { name: it } : it;
        return '<div class="o-item" id="' + id + '-' + i + '"><b>' + a.name + '</b>' + (a.tag ? '<i class="o-tag">' + a.tag + '</i>' : '<i></i>') + '<span></span>' + (a.note ? '<small>' + a.note + '</small>' : '') + '</div>';
      }).join('') + '</div>';
  };
  /* window with code or a list: lines = ['text', {html, cls: 'add' | 'del'}]; spans .k .s .c .n .f .ok colour the text */
  O.win = function (o) {
    var id = o.id || 'win';
    return '<div class="o-win" id="' + id + '" style="width:[[' + (o.w || 1100) + ']]"><div class="o-win-bar"><i></i><i></i><i></i>' +
      (o.tabs || []).map(function (t, i) { return '<span class="o-tab' + (i ? '' : ' on') + '">' + t + '</span>'; }).join('') + '</div><div class="o-win-body">' +
      o.lines.map(function (l, i) { var a = typeof l === 'string' ? { html: l } : l; return '<div class="o-ln' + (a.cls ? ' ' + a.cls : '') + '"><em>' + (i + 1) + '</em><span>' + a.html + '</span></div>'; }).join('') + '</div></div>';
  };
  O.loader = function (text, id) { return '<div class="o-loader" id="' + (id || 'loader') + '"><i class="o-spin"></i><span>' + text + '</span></div>'; };
  /* logo: mark = your own inline SVG (default: a neutral demo mark). ids <id>, <id>-mark, <id>-name */
  var MARK = '<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="4.2" stroke-linejoin="round"><path d="M24 4l17.3 10v20L24 44 6.7 34V14z"/><circle cx="24" cy="24" r="5.4" fill="currentColor" stroke="none"/></svg>';
  O.logo = function (o) {
    o = o || {}; var id = o.id || 'logo';
    return '<div class="o-logo" id="' + id + '"><span class="o-mark" id="' + id + '-mark">' + (o.mark || MARK) + '</span>' + (o.name ? '<span id="' + id + '-name">' + o.name + '</span>' : '') + '</div>';
  };
  O.cursor = function (id) { return '<i class="o-cursor" id="' + (id || 'cur') + '"></i>'; };
  /* 3D phone: screen = HTML of the screen, pop = HTML of layers that fly out of the screen (animate their z). ids <id>, <id>-screen, <id>-pop */
  O.phone = function (o) {
    o = o || {}; var id = o.id || 'phone', h = '', i;
    for (i = -5; i <= 5; i++) h += '<i class="o-ph-edge" style="transform:translateZ([[' + i * 2 + ']])"></i>';
    return '<div class="o-phone" id="' + id + '" style="width:[[' + (o.w || 380) + ']]">' + h + '<i class="o-ph-back"></i>' +
      '<div class="o-ph-front"><div class="o-ph-screen" id="' + id + '-screen">' + (o.screen || '') + '</div></div>' +
      '<div class="o-ph-pop" id="' + id + '-pop">' + (o.pop || '') + '</div></div>';
  };

  /* ---------- measuring ---------- */
  /* layout box of an element in design px, as if nothing moved. cx, cy = centre relative to the frame centre. */
  O.rect = function (s, sel) {
    var el = s.$(sel), st = s.el.style, d = st.display, w = s.world.style.transform;
    st.display = 'block'; s.world.style.transform = '';
    var r = P.rectOf(el);
    st.display = d; s.world.style.transform = w;
    return { x: r.x, y: r.y, w: r.w, h: r.h, cx: r.x + r.w / 2 - P.DW / 2, cy: r.y + r.h / 2 - P.DH / 2 };
  };

  /* ---------- movement ---------- */
  /* camera move that puts an element (or a point {cx, cy}) in the frame centre at a zoom.
     {at, dur, ease, on, zoom, dx, dy (screen offset), rot, rotX, rotY, whip: blur amount at the fastest point} */
  O.cam = function (s, o) {
    var c = o.on ? (o.on.cx !== undefined ? o.on : O.rect(s, o.on)) : { cx: 0, cy: 0 }, z = o.zoom || 1;
    var R = Math.PI / 180, a = (o.rot || 0) * R, ry = (o.rotY || 0) * R, rx = (o.rotX || 0) * R, vx = c.cx * z, vy = c.cy * z, d = o.dur === undefined ? 0.8 : o.dur, at = o.at || 0;
    /* the world is scaled, rolled, then turned around Y and X: follow the point through the same turns so that it lands on the lens axis */
    var x1 = vx * Math.cos(a) - vy * Math.sin(a), y1 = vx * Math.sin(a) + vy * Math.cos(a), z2 = -x1 * Math.sin(ry);
    var to = { scale: z, rot: o.rot || 0, rotX: o.rotX || 0, rotY: o.rotY || 0, x: -x1 * Math.cos(ry) + (o.dx || 0), y: -(y1 * Math.cos(rx) - z2 * Math.sin(rx)) + (o.dy || 0),
      z: -(y1 * Math.sin(rx) + z2 * Math.cos(rx)) };      /* and back to the focus plane, or a far word would swell or shrink with the perspective */
    if (d <= 0) { s.cam({ at: at, dur: 0.001, ease: 'linear', from: to, to: to }); return s; }
    s.cam({ at: at, dur: d, ease: o.ease || 'inOut', to: to });
    if (o.whip) {
      s.cam({ at: at, dur: d * 0.5, ease: 'inOut', to: { blur: o.whip } });
      s.cam({ at: at + d * 0.5, dur: d * 0.5, ease: 'inOut', to: { blur: 0 } });
      O.cue(s.at + at + d * 0.3, 'whoosh');
    }
    return s;
  };
  /* entrance "out of focus": blurred and slightly large -> sharp */
  O.focusIn = function (s, sel, o) {
    o = o || {};
    var f = { opacity: 0, blur: 26, scale: 1.14 }; for (var k in (o.from || {})) f[k] = o.from[k];
    return s.tween(sel, { at: o.at, dur: o.dur === undefined ? 0.6 : o.dur, ease: o.ease || 'outQuart', stagger: o.stagger, from: f, to: o.to });
  };
  /* class switch at a moment: O.state(s, '#menu-1', 'on', 2.4, 2.9) */
  O.state = function (s, sel, cls, at, until) {
    var els = s.$$(sel), key = '_o' + cls;
    return s.custom(function (t) {
      var on = t >= at && (until === undefined || t < until);
      for (var i = 0; i < els.length; i++) if (els[i][key] !== on) { els[i].classList.toggle(cls, on); els[i][key] = on; }
    });
  };
  /* text swap at a moment (a chip takes the chosen value): O.setText(s, '#bar-model-name', 'Pro', 3.0) */
  O.setText = function (s, sel, text, at) {
    var el = s.$(sel), was = el.textContent;
    return s.custom(function (t) { var v = t >= at ? text : was; if (el._txt !== v) { el.textContent = v; el._txt = v; } });
  };
  /* typing into a field with a caret; hides the placeholder. {at, dur, text, ph: selector} */
  O.typeIn = function (s, sel, o) {
    if (o.ph) O.state(s, o.ph, 'off', o.at);
    s.type(sel, { at: o.at, dur: o.dur, text: o.text, hold: o.hold === undefined ? 30 : o.hold });
    O.cue(s.at + o.at, 'type', 'for ' + (o.dur || 0).toFixed(2) + ' s');
    return s;
  };
  /* cursor flies to a target and clicks: the target dips, a ring spreads. The target must be at rest at that moment.
     {cursor, target, at: moment of the click, travel, from: [x, y] start point from the frame centre, state: class the target gets, hide} */
  var ringN = 0;
  O.click = function (s, o) {
    var cur = s.$(o.cursor || '.o-cursor'), c = O.rect(s, o.target), T = o.at, tr = o.travel === undefined ? 0.6 : o.travel, id = 'o-ring-' + (++ringN);
    var to = { x: c.cx + (o.ox || 0), y: c.cy + (o.oy || 6) };
    if (o.from) s.tween(cur, { at: T - tr, dur: tr, ease: 'inOut', from: { x: o.from[0], y: o.from[1], opacity: 0 }, to: to });
    else s.tween(cur, { at: T - tr, dur: tr, ease: 'inOut', to: to });
    s.tween(cur, { at: T - 0.07, dur: 0.07, ease: 'out', to: { scale: 0.8 } });
    s.tween(cur, { at: T + 0.03, dur: 0.22, ease: 'out', to: { scale: 1 } });
    s.tween(o.target, { at: T - 0.05, dur: 0.07, ease: 'out', to: { scale: 0.9 } });
    s.tween(o.target, { at: T + 0.03, dur: 0.34, ease: 'back', to: { scale: 1 } });
    s.html('<i class="o-ring" id="' + id + '" style="left:calc(50% + [[' + to.x.toFixed(1) + ']]);top:calc(50% + [[' + to.y.toFixed(1) + ']])"></i>');
    s.tween('#' + id, { at: 0, dur: 0.001, from: { opacity: 0 }, to: { opacity: 0 } });   /* hidden until the click */
    s.tween('#' + id, { at: T, dur: 0.5, ease: 'out', from: { scale: 0.35, opacity: 0.95 }, to: { scale: 2.3, opacity: 0 } });
    if (o.state) O.state(s, o.target, o.state, T);
    if (o.hide !== false && o.hide !== undefined) s.tween(cur, { at: T + o.hide, dur: 0.25, ease: 'in', to: { opacity: 0 } });
    O.cue(s.at + T, 'click');
    return s;
  };
  /* endless rotation for a spinner */
  O.spin = function (s, sel, speed) {
    var els = s.$$(sel); speed = speed || 420;
    return s.custom(function (t) { for (var i = 0; i < els.length; i++) els[i].style.transform = 'rotate(' + (t * speed) % 360 + 'deg)'; });
  };
  /* glow pulse through the css variable --glow of a bar or window: 0 -> peak -> rest */
  O.glow = function (s, sel, o) {
    o = o || {}; var at = o.at || 0;
    s.tween(sel, { at: at, dur: o.up || 0.18, ease: 'out', to: { '--glow': o.peak === undefined ? 1 : o.peak } });
    s.tween(sel, { at: at + (o.up || 0.18), dur: o.down || 0.7, ease: 'inOut', to: { '--glow': o.rest || 0 } });
    return s;
  };

  /* light band crosses a bar or a window once. {at, dur} */
  O.sweep = function (s, sel, o) {
    o = o || {};
    return s.tween(sel, { at: o.at || 0, dur: o.dur || 0.8, ease: o.ease || 'inOut', from: { '--sw': -40 }, to: { '--sw': 140 } });
  };
  /* the fog flares up on an action and settles. {at, peak, rest, up, down} */
  O.fogPulse = function (s, o) {
    o = o || {}; var at = o.at || 0, up = o.up || 0.16;
    s.$$('.o-fog').forEach(function (el) {
      if (el._base === undefined) el._base = parseFloat(el.style.opacity) || 0;   /* the opacity the blob was made with */
      var first = !el._pulsed; el._pulsed = true;
      s.tween(el, { at: at, dur: up, ease: 'out', from: first ? { opacity: el._base } : undefined, to: { opacity: o.peak === undefined ? Math.min(1, el._base + 0.3) : o.peak } });
      s.tween(el, { at: at + up, dur: o.down || 0.7, ease: 'inOut', to: { opacity: o.rest === undefined ? el._base : o.rest } });
    });
    return s;
  };

  /* ---------- kinetic type ---------- */
  /* Words of a .k-stack:
     - nothing pops: a word slides in from the side with a smear and LANDS on its cue; a .k-box grows out of a thin bar
       and its text rises inside; the first word is typed letter by letter, every letter easing in;
     - the camera travels in 3D along the line of words with soft starts and stops and keeps drifting in between;
     - words left behind sail off to the other side, dim and go out of focus.
     {cues: [scene second each word lands], zoom, rot (roll), persp, tilt: [[rotY, rotX, roll] per word],
      slide: px a word travels in (560; negative = from the left), inDur (0.36), move (camera move, 0.56), lead (the camera starts
      this long before the cue, 0.3), drift (share of the way to the next word, 0.14), end: scene second where the last drift
      stops (give it when another camera move follows), type: false = first word whole, dof: false, follow: false = still camera} */
  O.kinetic = function (s, sel, o) {
    var ws = s.$$(sel + ' .k-word'), cues = o.cues, z = o.zoom || 1.1, rot = o.rot === undefined ? -8 : o.rot, n = ws.length;
    if (!cues || cues.length < n) throw new Error('[' + s.id + '] kinetic needs a cue per word: ' + n + ' words, ' + (cues ? cues.length : 0) + ' cues');
    var slide = o.slide === undefined ? 560 : o.slide, inDur = o.inDur || 0.36, move = o.move || 0.56, lead = o.lead === undefined ? 0.3 : o.lead;
    var drift = o.drift === undefined ? 0.14 : o.drift, chars = null;
    if (o.type !== false && n && !ws[0].classList.contains('k-box')) {
      ws[0].innerHTML = ws[0].textContent.split('').map(function (c) { return '<span class="k-ch">' + (c === ' ' ? '&nbsp;' : c) + '</span>'; }).join('');
      chars = [].slice.call(ws[0].querySelectorAll('.k-ch'));
    }
    ws.forEach(function (w) { if (w.classList.contains('k-box')) w.innerHTML = '<span class="k-in">' + w.innerHTML + '</span>'; });
    var rects = ws.map(function (w) { return O.rect(s, w); });
    var tilt = o.tilt || ws.map(function (w, i) { var k = n > 1 ? i / (n - 1) : 0; return [24 - 44 * k, i % 2 ? 4 : 8, rot * (1.7 - 1.1 * k)]; });
    var mix = function (p, q, k) { return { cx: p.cx + (q.cx - p.cx) * k, cy: p.cy + (q.cy - p.cy) * k }; };
    if (o.persp) s.el.style.perspective = 'calc(' + o.persp + '*var(--u))';       /* a shorter lens: the perspective reads stronger */
    ws.forEach(function (w, i) {
      var r = rects[i], T = tilt[i], c = cues[i];
      if (i === 0 && chars) {
        var step = Math.min(0.05, 0.42 / chars.length);                             /* typed: each letter rises into its place */
        chars.forEach(function (ch, j) { s.tween(ch, { at: c + j * step, dur: 0.24, ease: 'out', from: { opacity: 0, y: 36, blur: 7 } }); });
      } else if (w.classList.contains('k-box')) {
        var inner = w.firstChild, a0 = Math.max(0, c - 0.3);                        /* a bar widens into the plate, the text rises inside */
        s.custom(function (t) {
          var k = ease.outQuart(clamp((t - a0) / 0.36)), m = ease.outQuart(clamp((t - a0 - 0.1) / 0.3));
          w.style.clipPath = t < a0 ? 'inset(0 100% 0 0)' : 'inset(0 ' + ((1 - (0.03 + 0.97 * k)) * 100).toFixed(2) + '% 0 0)';
          inner.style.transform = 'translateY(' + ((1 - m) * 105).toFixed(1) + '%)';
        });
      } else {
        s.tween(w, { at: Math.max(0, c - inDur * 0.75), dur: inDur, ease: 'outQuart', from: { opacity: 0, x: slide, blur: 12 } });   /* from the side, lands on the cue */
      }
      if (o.follow !== false) {
        var t0 = i ? Math.max(0, c - lead) : 0, next = i + 1 < n ? cues[i + 1] - lead : (o.end === undefined ? c + 1.0 : o.end), d = Math.min(i ? move : 0.8, next - t0);
        if (i === 0) O.cam(s, { at: 0, dur: 0, on: { cx: r.cx - r.w * 0.2, cy: r.cy - r.h * 0.5 }, zoom: z * 0.72, rotY: T[0] * 1.5, rotX: T[1] * 1.6, rot: T[2] * 2.6 });
        O.cam(s, { at: t0, dur: d, ease: i ? 'inOut' : 'out', on: r, zoom: z, rotY: T[0], rotX: T[1], rot: T[2] });
        var nr = rects[i + 1] || { cx: r.cx + r.w * 0.3, cy: r.cy + r.h * 0.2 }, nt = tilt[i + 1] || [T[0] - 10, T[1], T[2] * 0.5];
        if (next - t0 - d > 0.05) O.cam(s, { at: t0 + d, dur: next - t0 - d, ease: 'linear', on: mix(r, nr, drift), zoom: z * 1.04,
          rotY: T[0] + (nt[0] - T[0]) * drift * 1.4, rotX: T[1] + (nt[1] - T[1]) * drift, rot: T[2] + (nt[2] - T[2]) * drift * 1.4 });
        /* the words behind sail on to the other side and leave the focus */
        if (o.dof !== false) for (var j = 0; j < i; j++) s.tween(ws[j], { at: t0, dur: d, ease: 'inOut',
          to: { x: -Math.sign(slide || 1) * 110 * (i - j), blur: Math.min(12, 4.5 * (i - j)), opacity: Math.max(0.4, 1 - 0.18 * (i - j)) } });
      }
      O.cue(s.at + c, 'word', w.textContent);
    });
    return s;
  };

  /* ---------- transitions (declare at the end of the film; A = outgoing, B = incoming) ---------- */
  function over(A, B, t0, t1, fn) {
    A.to = Math.max(A.to, t1); B.from = Math.min(B.from, t0);
    B.custom(function (t) { var T = t + B.at; if (T >= t0 && T < t1) fn((T - t0) / (t1 - t0)); });
  }
  /* hard cut on the beat with a short flash. {dur, color} */
  O.x.flash = function (A, B, o) {
    o = o || {}; var d = o.dur || 0.28, pre = 0.07, T = B.at;
    A.hud('<i class="o-flash"></i>'); B.hud('<i class="o-flash"></i>');
    var fa = A.hudEl.lastElementChild, fb = B.hudEl.lastElementChild;
    if (o.color) { fa.style.background = o.color; fb.style.background = o.color; }
    A.custom(function (t) { fa.style.opacity = clamp((t + A.at - (T - pre)) / pre) * 0.9; });
    B.custom(function (t) { fb.style.opacity = (1 - ease.out(clamp(t / d))) * 0.9; });
    O.cue(T, 'hit');
  };
  /* camera flies through A into B. {dur, on: selector in A to fly into, at} */
  O.x.zoom = function (A, B, o) {
    o = o || {}; var d = o.dur || 0.5, T = o.at === undefined ? B.at : o.at, t0 = T - d * 0.55, t1 = T + d * 0.45, org = '';
    if (o.on) { var r = O.rect(A, o.on); org = (r.x + r.w / 2) * P.U + 'px ' + (r.y + r.h / 2) * P.U + 'px'; }
    over(A, B, t0, t1, function (k) {
      var e = ease.inOut(k);
      if (org) A.el.style.transformOrigin = org;
      P.apply(A.el, { scale: 1 + e * 2.2, blur: e * 26 });
      B.el.style.zIndex = 60;   /* B arrives larger than the frame, so its edges never show */
      P.apply(B.el, { opacity: clamp((e - 0.25) / 0.5), scale: 1.32 - 0.32 * e, blur: (1 - e) * 26 });
    });
    O.cue(t0 + d * 0.2, 'whoosh');
  };
  /* blink: A closes to a slit, B opens from it. {dur} */
  O.x.iris = function (A, B, o) {
    o = o || {}; var d = o.dur || 0.42, T = o.at === undefined ? B.at : o.at, t0 = T - d / 2, t1 = T + d / 2;
    over(A, B, t0, t1, function (k) {
      var open = k < 0.5 ? 1 - ease.inOut(k * 2) : ease.inOut((k - 0.5) * 2), el = k < 0.5 ? A.el : B.el, off = k < 0.5 ? B.el : A.el;
      el.style.clipPath = 'ellipse(' + (60 + open * 60) + '% ' + open * 75 + '% at 50% 50%)';
      off.style.clipPath = 'ellipse(0% 0% at 50% 50%)';
      B.el.style.zIndex = 60;
    });
    O.cue(t0, 'whoosh');
  };
})();
