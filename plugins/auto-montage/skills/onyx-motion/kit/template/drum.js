/* O.drum — the words of a song on a "drum".
   Every word is its own block on one long line. The camera chases the syllable being sung and keeps it on the RIGHT of
   the frame, so a word is born on the right, crosses the middle and leaves to the left; it only ever travels right, so a
   word that has left never comes back. Letters bend round a cylinder by their distance from the lens axis: on the right
   they come out turned away and unroll towards the viewer, on the left they roll away.
   The whole camera path is ONE smoothed curve (keys per syllable -> straight lines -> a wide Hann window), so nothing hops.

   O.drum(s, words, opts)
     words: [{ syl: [['FOR', 0.72], ['GET', 1.25]], cls: 'acc', style: '' }, ...]
            time = FILM second where the VOICE starts the syllable (consonant onset in the vocal stem);
            '{name}' inside the text = a picture letter from opts.glyphs (svg body, viewBox 0 0 100 100)
     opts:  width, height   film size (1080 x 1920)
            lead      letters land this much before the voice (0.10)
            gap       px between words on the line (90)
            off       how far right of the lens axis a syllable lands, screen px (width / 3)
            smooth    half width of the smoothing window, s (0.17) — smaller = sharper camera, check with probe.mjs
            enter     px a letter slides in from the right (260)
            leftFlat/leftR, rightFlat/rightR   the drum: flat zone and radius per side (230/520, 120/420)
            ys        vertical zigzag of the words, px ([-70, 130, -130, 120, -90, 150, -50])
            fit, zoom camera zoom per word = fit / word width, clamped to zoom ([0.95, 1.25]); fit = 0.7 * width
            angles    [[yaw, pitch, roll], ...] cycled per word ([[-16, 6, -3], [-6, 1.5, 1.5]])
            beat      { t0: first kick (film s), period: s } -> a soft zoom pump on every kick; pump = its size (0.04)
            onFrame   function (t, c, W) — c = [x, y, zoom, yaw, pitch, roll]; move your own layers (parallax) here
   Needs drum.css. Check smoothness BEFORE rendering: node <skill>/kit/tools/probe.mjs  (worst jerk must stay under ~7). */
(function () {
  var cl = function (x) { return x < 0 ? 0 : x > 1 ? 1 : x; };
  var s3 = function (u) { u = cl(u); return u * u * (3 - 2 * u); };
  O.drum = function (s, words, o) {
    o = o || {};
    var FW = o.width || 1080, FH = o.height || 1920, LEAD = o.lead == null ? 0.10 : o.lead, GAP = o.gap || 90,
      OFF = o.off || FW / 3, HS = o.smooth || 0.17, PD = 1300, ENT = o.enter == null ? 260 : o.enter,
      LF = o.leftFlat || 230, LR = o.leftR || 520, RF = o.rightFlat || 120, RR = o.rightR || 420,
      ys = o.ys || [-70, 130, -130, 120, -90, 150, -50], fit = o.fit || 0.7 * FW, zr = o.zoom || [0.95, 1.25],
      ang = o.angles || [[-16, 6, -3], [-6, 1.5, 1.5]], beat = o.beat, pump = o.pump == null ? 0.04 : o.pump, GL = o.glyphs || {};

    var h = '<div class="dr-world" style="width:' + FW + 'px;height:' + FH + 'px;transform-origin:' + FW / 2 + 'px ' + FH / 2 + 'px">';
    words.forEach(function (w) {
      h += '<div class="dr-word"><span class="dr-t ' + (w.cls || '') + '" style="' + (w.style || '') + '">';
      w.syl.forEach(function (c) {
        c[0].match(/\{\w+\}|[\s\S]/g).forEach(function (ch, j) {
          var g = ch.length > 1 ? ch.slice(1, -1) : null;
          h += '<span class="dr-ch' + (g ? ' dr-gl' : '') + '" data-t="' + (c[1] - s.at).toFixed(3) + '" data-j="' + j + '">' +
            (g ? '<svg viewBox="0 0 100 100">' + GL[g] + '</svg>' : ch === ' ' ? '&nbsp;' : ch) + '</span>';
        });
      });
      h += '</span></div>';
    });
    s.html((o.before || '') + h + '</div>');

    var q = function (c) { return [].slice.call(s.el.querySelectorAll(c)); };
    var chs = q('.dr-ch'), blks = q('.dr-word'), world = s.$('.dr-world'), W = null, K = null, endT = s.end - s.at;

    function layout() {
      W = []; K = []; var x = 0;
      blks.forEach(function (bk, i) {
        var w = bk.offsetWidth, hh = bk.offsetHeight, cy = ys[i % ys.length], syl = {}, a = ang[i % ang.length];
        bk.style.left = x + 'px'; bk.style.top = (cy - hh / 2) + 'px';
        [].forEach.call(bk.querySelectorAll('.dr-ch'), function (e) {
          var st = parseFloat(e.dataset.t), l = x + e.offsetLeft, r = syl[st] || (syl[st] = [1e9, -1e9, st]);
          e._wx = l + e.offsetWidth / 2; e._wy = cy; e._b = i; r[0] = Math.min(r[0], l); r[1] = Math.max(r[1], l + e.offsetWidth);
        });
        var zm = Math.max(zr[0], Math.min(zr[1], fit / w));
        W.push({ cx: x + w / 2, cy: cy, w: w, h: hh, zm: zm, st: [zm, a[0], a[1], a[2]],
          syl: Object.keys(syl).map(function (k) { return syl[k]; }).sort(function (p, n) { return p[2] - n[2]; }) });
        x += w + GAP;
      });
      /* keys [x, y, zoom, yaw, pitch, roll]: one per syllable — its RIGHT edge sits OFF screen px right of the lens axis
         as it lands, so the frame never cuts it */
      W.forEach(function (w, i) {
        var off = OFF / w.zm, key = function (t, ax) { K.push({ t: t, p: [ax, w.cy, w.st[0], w.st[1], w.st[2], w.st[3]] }); };
        w.syl.forEach(function (r) { key(Math.max(0, r[2] - LEAD + 0.03), r[1] - off); });
        var lk = K[K.length - 1], nx = W[i + 1];
        if (!nx) key(endT + 0.3, Math.max(w.cx + 0.05 * w.w, lk.p[0] + 60));                               /* the last word glides on to the middle */
        else if (Math.max(0, nx.syl[0][2] - LEAD + 0.03) - lk.t > 0.5) key(lk.t + 0.32, Math.max(w.cx, lk.p[0] + 30));   /* a long gap: bring the word to the middle */
      });
      K.forEach(function (k, j) { if (j) { k.t = Math.max(k.t, K[j - 1].t + 0.02); k.p[0] = Math.max(k.p[0], K[j - 1].p[0] + 4); } });   /* only ever to the right */
    }
    function lin(t, c) {
      if (t <= K[0].t) return K[0].p[c];
      var n = K.length - 1; if (t >= K[n].t) return K[n].p[c];
      var j = 0; while (t >= K[j + 1].t) j++;
      return K[j].p[c] + (K[j + 1].p[c] - K[j].p[c]) * (t - K[j].t) / (K[j + 1].t - K[j].t);
    }
    function cam(t) {
      var c = [0, 0, 0, 0, 0, 0], sw = 0, n, k;
      for (n = -20; n <= 20; n++) {                                           /* a wide soft window over the path = no corners left in it */
        var w = 0.5 * (1 + Math.cos(Math.PI * n / 21)), tt = t + HS * n / 20; sw += w;
        for (k = 0; k < 6; k++) c[k] += w * lin(tt, k);
      }
      for (k = 0; k < 6; k++) c[k] /= sw;
      var ei = Math.pow(1 - cl(t / 0.7), 3);                                   /* the scene opens further back and pushes in */
      c[1] -= 50 * ei; c[2] *= 1 - 0.24 * ei; c[5] *= 1 + 1.4 * ei;
      if (beat) {                                                             /* the kick: in fast, out slow, no corner */
        var ph = (((t + s.at - beat.t0) / beat.period) % 1 + 1) % 1;
        c[2] *= 1 + pump * (ph < 0.14 ? s3(ph / 0.14) : 1 - s3((ph - 0.14) / 0.6));
      }
      return c;
    }
    s.custom(function (t) {
      if (!W || t < 0.05) layout();
      var c = cam(t), age = [];
      blks.forEach(function (bk, i) {   /* a word the camera has passed sails on to the left, softens and dims — by how far behind it is */
        var u = Math.max(0, c[0] - W[i].cx - 0.2 * W[i].w) / 700, a = Math.sqrt(u * u + 0.04) - 0.2;
        age.push(a);
        bk.style.transform = a > 0.001 ? 'translateX(' + (-110 * a).toFixed(2) + 'px)' : '';
        bk.style.filter = a > 0.07 ? 'blur(' + Math.min(12, 4.5 * a).toFixed(2) + 'px)' : '';
        bk.style.opacity = Math.max(0.4, 1 - 0.18 * a);
      });
      chs.forEach(function (ch) {   /* a letter starts 0.05 s early, slides in through the bend and LANDS lead before the voice */
        var t0 = parseFloat(ch.dataset.t) - LEAD + ch.dataset.j * 0.008, p = cl((t - t0 + 0.05) / 0.13), e = 1 - Math.pow(1 - p, 3);
        var ent = (1 - e) * ENT, dx = ch._wx - 110 * age[ch._b] - c[0] + ent, dy = ch._wy - c[1], ax = Math.abs(dx), sg = dx < 0 ? -1 : 1,
          fl = sg < 0 ? LF : RF, rr = sg < 0 ? LR : RR, th = sg * Math.max(0, ax - fl) / rr;
        if (p === 0 || Math.abs(th) > 1.45) { ch.style.opacity = 0; return; }
        var z = rr * (Math.cos(th) - 1), k = PD / (PD - z), tx = sg * (Math.min(ax, fl) + rr * Math.sin(Math.abs(th))) * k - dx + ent, ty = dy * k - dy;
        ch.style.opacity = Math.min(1, p * 1.7) * cl((1.45 - Math.abs(th)) / 0.35);
        ch.style.transform = 'translate(' + tx.toFixed(2) + 'px,' + (ty + (1 - e) * 10).toFixed(2) + 'px) perspective(900px) rotateY(' + (th * 57.3).toFixed(2) + 'deg) scale(' + k.toFixed(4) + ')';
        ch.style.filter = e < 1 ? 'blur(' + ((1 - e) * 7).toFixed(1) + 'px)' : '';
      });
      world.style.transform = 'perspective(1100px) rotateZ(' + c[5].toFixed(3) + 'deg) rotateY(' + c[3].toFixed(3) + 'deg) rotateX(' + c[4].toFixed(3) + 'deg) scale(' + c[2].toFixed(4) +
        ') translate(' + (FW / 2 - c[0]).toFixed(2) + 'px,' + (FH / 2 - c[1]).toFixed(2) + 'px)';
      if (o.onFrame) o.onFrame(t, c, W);
    });
  };
})();
