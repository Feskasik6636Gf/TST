/* Onyx Motion demo B: "hero object + kinetic type" — 9:16, 60 fps, 8.8 s.
   3D phone flies in -> camera dives over the screen -> flash cut -> words on paper -> blink -> neon words on black -> logo in silence.
   Word cues here are hand-set; with music take them from beats.js (tools/beats.py):
   scene starts = strong hits, word cues = O.beats(sceneStart, sceneEnd). */
O.ready(function () {
  P.film({ width: 1080, height: 1920, fps: 60 });

  /* the screen needs real detail (text, small shapes): flat blocks look dead in a fly-over */
  var COLS = ['#2f6bff', '#14235e', '#7aa2ff', '#0f1a44', '#2f6bff', '#1b2f86', '#14235e', '#7aa2ff', '#2f6bff'];
  var tile = function (i, c) {
    return '<i class="tile" style="position:absolute;left:' + (4 + (i % 3) * 32) + '%;top:' + (46 + Math.floor(i / 3) * 16.5) + '%;width:29%;height:15%;border-radius:[[12]];overflow:hidden;' +
      'background:linear-gradient(150deg,' + c + ',#070a16)"><b style="position:absolute;left:10%;bottom:12%;width:' + (38 + i * 5) + '%;height:[[5]];border-radius:9px;background:#fff;opacity:.85"></b>' +
      '<b style="position:absolute;right:10%;top:12%;width:[[16]];height:[[16]];border-radius:50%;border:[[3]] solid #fff;opacity:.8"></b></i>';
  };
  var T = function (x, y, size, txt, col) { return '<span style="position:absolute;left:' + x + '%;top:' + y + '%;font-size:[[' + size + ']];font-weight:700;color:' + (col || '#e9ecf5') + ';white-space:nowrap">' + txt + '</span>'; };
  var SCREEN = '<div style="position:absolute;inset:0;background:#0c0e14">' + T(9, 2.2, 13, '9:41') +
    '<i style="position:absolute;left:8%;top:8%;width:22%;aspect-ratio:1;border-radius:50%;background:#2f6bff;box-shadow:0 0 [[30]] #2f6bff"></i>' +
    T(36, 9, 20, 'onyx.studio') + T(36, 13.4, 13, 'Motion for products', '#8b93ad') +
    T(9, 22, 19, '128') + T(9, 25.6, 11, 'posts', '#8b93ad') + T(40, 22, 19, '48.2K') + T(40, 25.6, 11, 'followers', '#8b93ad') + T(74, 22, 19, '312') + T(74, 25.6, 11, 'following', '#8b93ad') +
    '<i style="position:absolute;left:8%;top:31%;width:40%;height:4.6%;border-radius:[[10]];background:#2f6bff"></i>' + T(21, 32.1, 13, 'Follow') +
    '<i style="position:absolute;left:52%;top:31%;width:40%;height:4.6%;border-radius:[[10]];background:#1c2030"></i>' + T(62, 32.1, 13, 'Message') +
    [0, 1, 2, 3].map(function (i) { return '<i style="position:absolute;left:' + (8 + i * 22) + '%;top:38%;width:15%;aspect-ratio:1;border-radius:50%;border:[[3]] solid ' + ['#2f6bff', '#7aa2ff', '#ff5c8a', '#ffd21f'][i] + '"></i>'; }).join('') +
    COLS.map(function (c, i) { return tile(i, c); }).join('') + '</div>';
  var POP = [0, 1, 2].map(function (i) { return tile(i, ['#3d7bff', '#22388f', '#8fb2ff'][i]); }).join('');

  /* 1. hero: phone flies in from depth, tiles lift off the screen, the camera dives low over it */
  var a = O.scene('hero', { at: 0, end: 2.7, acc: '#2f6bff', fog: [{ x: 0.5, y: 0.56, w: 900, c: '#1438c8', o: 0.5 }] });
  a.html('<div class="center" style="transform-style:preserve-3d">' + O.phone({ id: 'ph', w: 420, screen: SCREEN, pop: POP }) + '</div>');
  a.tween('#ph', { at: 0, dur: 0.9, ease: 'out', from: { z: -2600, rotY: 540, rotX: 28, rot: -24 }, to: { rotY: 0, rotX: 0, rot: 0 } });
  a.cam({ at: 0, dur: 0.01, from: { scale: 1.3 }, to: { scale: 1.3 } });
  O.fogPulse(a, { at: 0.8, peak: 0.85, down: 0.5 });
  a.tween('#ph-pop .tile', { at: 0, dur: 0.01, from: { opacity: 0 }, to: { opacity: 0 } });
  a.tween('#ph-pop .tile', { at: 0.95, stagger: 0.07, dur: 0.5, ease: 'back', from: { opacity: 0, z: 0 }, to: { z: 150, opacity: 1 } });
  a.cam({ at: 0.88, dur: 0.45, ease: 'in', to: { scale: 2.3, rotX: 22, y: -260 } });       /* the dive starts right at the landing, down to the tiles... */
  a.cam({ at: 1.33, dur: 1.45, ease: 'linear', to: { scale: 4.0, rotX: 48, y: 1100 } }); /* ...then flies low up the screen and is still moving when the cut comes */
  O.cue(0.05, 'whoosh'); O.cue(0.9, 'hit'); O.cue(0.98, 'pop');

  /* 2. words on paper: one word per cue, the camera hops with a tilt */
  var b = O.scene('paper', { at: 2.7, end: 5.3, paper: true, acc: '#7a3cff' });
  b.html('<div class="k-stack" id="k1"><span class="k-word">make</span><span class="k-word k-box" style="margin-left:[[90]]">it</span>' +
    '<span class="k-word k-acc" style="margin-left:[[40]]">move</span><span class="k-word" style="margin-left:[[200]]">on the</span>' +
    '<span class="k-word k-xl" style="margin-left:[[120]]">beat</span></div>');
  O.kinetic(b, '#k1', { cues: [0.12, 0.5, 0.86, 1.3, 1.72], zoom: 1.0, rot: -9 });

  /* 3. neon words on black: each line its own colour */
  var c = O.scene('neon', { at: 5.3, end: 7.6, vig: false });
  c.html('<div class="k-stack" id="k2"><span class="k-word k-neon" style="--c:#ff2d46">bold</span>' +
    '<span class="k-word k-neon" style="--c:#ffd21f;margin-left:[[60]]">bright</span>' +
    '<span class="k-word k-neon k-xl" style="--c:#2f9bff;margin-left:[[20]]">loud</span></div>');
  O.kinetic(c, '#k2', { cues: [0.12, 0.62, 1.12], zoom: 1.0, rot: -6 });
  O.cam(c, { at: 1.42, dur: 0.85, ease: 'inOut', on: O.rect(c, '#k2 .k-word:last-child'), zoom: 1.8, rot: -1 });   /* exit push into the last word */

  /* 4. logo: sound stops here, the logo stands in silence */
  var d = O.scene('logo', { at: 7.6, end: 8.8, acc: '#ffffff', fog: [{ x: 0.5, y: 0.5, w: 520, c: '#ffffff', o: 0.16 }] });
  d.html('<div class="center">' + O.logo({ id: 'lg', name: 'Onyx' }) + '</div>');
  O.focusIn(d, '#lg', { at: 0.1, dur: 0.55 });
  d.cam({ at: 0, dur: 0.7, ease: 'outExpo', from: { scale: 2.0 }, to: { scale: 1.55 } });

  O.x.flash(a, b);
  O.x.iris(b, c);
  P.x.blur(c, d, { dur: 0.4 });
  P.start();
});
