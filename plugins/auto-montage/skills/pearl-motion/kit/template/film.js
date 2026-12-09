/* Demo film "Penny" (an invented budgeting app). It uses every recipe of the kit.
   Keep the structure, replace the content. All scene starts are taken from the voiceover. */
P.film({ width: 1920, height: 1080, fps: 30, audio: 'audio/vo.wav' });   // demo has no voice file: words.js holds the timings, put your own voice here
var t = P.t, x = P.x;

/* ---- scene starts, anchored to spoken phrases ---- */
var T = {
  list: t('No spreadsheets') - 0.2,
  just: t('Just Penny') - 0.2,
  sky: P.tEnd('Just Penny') + 0.3,
  ui: t('type one sentence') - 0.15,
  click: P.tEnd('press enter') + 0.12,
  cards: t('Rent') - 0.2,
  ring: t('A whole month') - 0.25,
  sky2: t('One sentence did') - 0.25,
  night: t('And right now') - 0.3,
  cta: t('Try it free') - 0.3
};
T.price = t("Then it's just", T.cta) - 0.3; /* the number before it stays complete on screen for at least 0.8 s */
T.end = P.tEnd('a month', T.price) + 1.2;

var MINI_BG = '<div class="abs" style="inset:0;background:linear-gradient(112deg,#f7f1e4,#f2eef0 46%,#dddff9)"></div>';
var LOGO = function (size, id, cls) { return '<div class="icon ' + (cls || '') + '"' + (id ? ' id="' + id + '"' : '') + ' style="width:[[' + size + ']];height:[[' + size + ']]"><span class="serif" style="font-size:[[' + size * 0.7 + ']];line-height:1">P</span></div>'; };

/* 1. hook: small line, giant keyword, serif answer */
var s1 = P.scene('hook', { at: 0, end: T.list });
s1.html('<div class="center"><div class="cap muted" id="a">What if your</div><div class="hero" id="b" style="margin:[[4]] 0 [[14]]">budget</div><div class="h2 serif" id="c">planned itself?</div></div>');
s1.words('#a', { vo: 'What if your' });
s1.tween('#b', { at: t('budget') - 0.08, dur: 0.8, ease: 'outExpo', from: { opacity: 0, blur: 34, scale: 1.3 } });
s1.words('#c', { vo: 'planned itself' });
s1.cam({ at: 0, dur: T.list + 0.3, ease: 'linear', to: { scale: 1.07 } });

/* 2. list: one row in focus, the roll moves on the next phrase */
var s2 = P.scene('list', { at: T.list, end: T.just });
s2.html('<div class="center"><div id="roll" class="h1" style="text-align:left">' +
  '<div id="r1" style="height:[[130]];line-height:[[130]]"><span class="accent">→</span> No spreadsheets.</div>' +
  '<div id="r2" style="height:[[130]];line-height:[[130]]"><span class="accent">→</span> No guilt.</div></div></div>');
var g = t('No guilt') - T.list;
s2.tween('#roll', { at: g - 0.12, dur: 0.55, ease: 'inOut', from: { y: 65 }, to: { y: -65 } });
s2.in('#r1', { at: 0.05, from: { y: 40 } });
s2.tween('#r1', { at: g - 0.12, dur: 0.4, to: { opacity: 0.16, blur: 3 } });
s2.tween('#r2', { at: 0.15, dur: 0.4, from: { opacity: 0, blur: 3 }, to: { opacity: 0.16, blur: 3 } });
s2.tween('#r2', { at: g - 0.12, dur: 0.4, to: { opacity: 1, blur: 0 } });
s2.cam({ at: 0, dur: T.just - T.list + 0.3, ease: 'linear', to: { scale: 1.05 } });

/* 3. the product: name on the left, a tilted object on the right */
var s3 = P.scene('just', { at: T.just, end: T.sky });
s3.html('<div class="abs h1" id="j" style="left:[[300]];top:[[470]]">Just <span class="accent">Penny.</span></div>' +
  '<div class="abs" id="ic" style="left:[[1160]];top:[[340]]">' + LOGO(400, 'icon') + '</div>');
s3.words('#j', { vo: 'Just Penny' });
s3.tween('#ic', { at: 0.05, dur: 0.9, ease: 'outExpo', from: { x: 160, rotY: -55, rotX: 10, opacity: 0, blur: 16 }, to: { rotY: -16, rotX: 6 } });
s3.tween('#ic', { at: 0.95, dur: 2.5, ease: 'linear', to: { rotY: -6, rotX: 3, y: -14 } });

/* 4. the world: a laptop in the clouds, then the camera flies into its screen */
var s4 = P.scene('sky', { at: T.sky, end: T.ui, bg: 'sky' });
s4.html('<div class="center"><div id="lw">' + P.laptop({ id: 'lap', w: 720, screen: MINI_BG + '<div class="abs" style="left:21.4%;top:35%;width:57.2%;height:30%;border-radius:[[9]];background:rgba(255,255,255,.88)"></div>' }) + '</div></div>');
s4.hud('<div class="abs pill" id="p1" style="left:[[170]];top:[[440]]">Open it,</div>');
s4.in('#lw', { at: 0, dur: 0.9, from: { y: 70, scale: 0.9, blur: 12 } });
s4.in('#p1', { at: t('Open it') - T.sky - 0.05, dur: 0.5, ease: 'back', from: { scale: 0.7, y: 0, blur: 6 } });
s4.cam({ at: 0, dur: T.ui - T.sky + 0.2, ease: 'linear', to: { scale: 1.05 } });

/* 5. UI: typing synced to the voice, the cursor clicks on the last word */
var s5 = P.scene('ui', { at: T.ui, end: T.click });
s5.html('<div class="center"><div class="win" id="win" style="width:[[1100]]">' +
  '<div class="row" style="gap:[[16]];margin-bottom:[[26]]">' + LOGO(56) + '<div class="cap">Penny</div></div>' +
  '<div class="prompt"><span id="q">Plan my whole month</span><div class="send" id="send">↑</div><div class="cursor" id="cur" style="right:[[22]];bottom:[[-6]]"></div></div></div></div>');
var ck = T.click - T.ui;
s5.type('#q', { at: 0.15, dur: t('and press') - T.ui - 0.3 });
s5.tween('#cur', { at: Math.max(0.3, ck - 0.95), dur: 0.75, ease: 'inOut', from: { x: 300, y: 280 }, to: { x: 0, y: 0 } });
s5.tween('#send', { at: ck - 0.12, dur: 0.1, to: { scale: 0.82 } });
s5.tween('#send', { at: ck, dur: 0.3, ease: 'back', to: { scale: 1 } });
s5.cam({ at: 0, dur: ck + 0.8, ease: 'linear', to: { scale: 1.05 } });

/* 6. one word on a full color field */
var s6 = P.scene('watch', { at: T.click, end: T.cards, bg: 'blue' });
s6.html('<div class="center"><div class="hero white" id="wt">Watch.</div></div>');
s6.tween('#wt', { at: t('Watch') - T.click - 0.05, dur: 0.7, ease: 'outExpo', from: { opacity: 0, blur: 30, scale: 1.35 } });
s6.cam({ at: 0, dur: T.cards - T.click + 0.3, ease: 'linear', to: { scale: 1.08 } });

/* 7. cards in depth: each comes into focus on its word, price tags pop */
var s7 = P.scene('cards', { at: T.cards, end: T.ring });
var items = [['Rent', '$1,200', 'g-violet'], ['Food', '$340', 'g-mint'], ['Fun', '$120', 'g-coral']];
s7.html('<div class="abs cap" id="line" style="left:0;right:0;top:[[120]];text-align:center">Every dollar finds <span class="accent">its place.</span></div>' +
  '<div class="abs row" style="left:0;right:0;top:[[300]];justify-content:center;gap:[[80]];transform-style:preserve-3d">' +
  items.map(function (it, i) {
    return '<div class="cw" id="c' + i + '" style="position:relative"><div class="card" style="width:[[420]]"><div class="art ' + it[2] + '" style="height:[[330]]"></div>' +
      '<div style="padding:[[26]] [[32]] [[34]]"><div class="h2">' + it[0] + '</div><div class="micro">this month</div></div></div>' +
      '<div class="tag abs" id="t' + i + '" style="right:[[-36]];top:[[-24]];font-size:[[34]];z-index:6">' + it[1] + '</div></div>';
  }).join('') + '</div>' +
  '<div class="abs checks rowed" id="ck" style="left:0;right:0;top:[[905]];justify-content:center"><div class="check">Sorting expenses</div><div class="check">Setting limits</div><div class="check">Building your month</div></div>');
var cue = [t('Rent'), t('food'), t('fun')].map(function (v) { return v - T.cards; }), rest = [26, 0, -26];
var ev = t('Every dollar') - T.cards;
items.forEach(function (_, i) {
  s7.tween('#c' + i, { at: 0.02 + i * 0.07, dur: 0.8, ease: 'outExpo', from: { y: 150, opacity: 0, blur: 16, rotY: rest[i] * 2, scale: 0.94 }, to: { rotY: rest[i], blur: 3, scale: 0.94 } });
  s7.tween('#c' + i, { at: cue[i] - 0.05, dur: 0.45, ease: 'outExpo', to: { blur: 0, scale: 1.05, rotY: rest[i] * 0.5 } });
  if (i < 2) s7.tween('#c' + i, { at: cue[i + 1] - 0.05, dur: 0.45, to: { blur: 2.5, scale: 0.94, rotY: rest[i] } });
  s7.tween('#t' + i, { at: cue[i] + 0.1, dur: 0.45, ease: 'back', from: { scale: 0, opacity: 0 } });
  s7.tween('#c' + i, { at: ev - 0.05 + i * 0.06, dur: 0.6, ease: 'inOut', to: { blur: 0, scale: 1, rotY: 0, y: 26 } });
});
s7.words('#line', { vo: 'Every dollar finds its place', mode: 'ghost', lineLead: ev - 0.35 });
/* glitch: the cards break up for a moment as they snap into place (target the card, its wrapper #cN is what moves) */
items.forEach(function (_, i) { s7.glitch('#c' + i + ' .card', { at: ev - 0.1 + i * 0.07, dur: 0.4, seed: 4 + i }); });
/* checklist: the work is being done, step by step */
s7.checklist('#ck', { times: [ev, ev + 0.4, ev + 0.8], done: [ev + 0.55, ev + 0.95, ev + 1.45] });
s7.cam({ at: 0, dur: T.ring - T.cards + 0.3, ease: 'linear', from: { x: 34 }, to: { x: -34, scale: 1.04 } });

/* 8. headline inside a 3D ring: cards pass behind and in front of the words */
var s8 = P.scene('ring', { at: T.ring, end: T.sky2 });
var days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun', 'Mon'], arts = ['g-blue', 'g-coral', 'g-mint', 'g-violet', 'g-sun', 'g-ink', 'g-blue', 'g-coral'];
/* the ring sits low and is tilted: far cards pass behind the words, near cards pass under them, never over */
s8.html('<div class="ring" id="ring" style="top:58%">' + days.map(function (d, i) {
  return '<div class="card" style="width:[[220]]"><div class="art ' + arts[i] + '" style="height:[[150]]"></div><div style="padding:[[14]] [[18]] [[18]]"><div class="cap" style="font-size:[[40]]">' + d + '</div><div class="micro">planned</div></div></div>';
}).join('') + '</div>' +
  '<div class="center" id="head" style="padding-bottom:[[250]]">' +
  '<div class="pill light" id="wk" style="margin-bottom:[[26]];font-size:[[36]]"><span class="slot"><span>Week 1</span><span>Week 2</span><span>Week 3</span><span>Week 4</span></span></div>' +
  '<div class="h1" id="h1">A whole month,</div><div class="h1 serif accent" id="h2" style="font-size:[[124]]">planned in seconds.</div></div>');
var d8 = T.sky2 - T.ring;
s8.ring('#ring', { radius: 520, spin: [-25, 55], tilt: -14, dur: d8 + 1 });
s8.words('#h1', { vo: 'A whole month' });
s8.words('#h2', { vo: 'planned in seconds' });
s8.in('#wk', { at: 0.35, dur: 0.5, ease: 'back', from: { scale: 0.7, y: 0, blur: 6 } });
s8.slot('.slot', { times: [0.4, 0.4 + (d8 - 0.5) / 4, 0.4 + (d8 - 0.5) / 2, 0.4 + (d8 - 0.5) * 0.75] });

/* 9. callback: the camera pulls back out of the same laptop */
var s9 = P.scene('sky2', { at: T.sky2, end: T.night, bg: 'sky', seed: 23 });
s9.html('<div class="center"><div id="lw2">' + P.laptop({ id: 'lap2', w: 640, screen: MINI_BG + '<div class="center" style="padding-bottom:[[62]]"><div style="font-weight:700;font-size:[[33]];letter-spacing:-.04em">A whole month,</div><div class="serif accent" style="font-size:[[40]]">planned in seconds.</div></div>' }) + '</div></div>');
s9.hud('<div class="abs pill" id="q1" style="left:[[150]];top:[[430]]">One sentence</div><div class="abs pill" id="q2" style="right:[[130]];top:[[560]]">did all of that.</div>');
s9.in('#q1', { at: t('One sentence did') - T.sky2 - 0.05, dur: 0.5, ease: 'back', from: { scale: 0.7, y: 0, blur: 6 } });
s9.in('#q2', { at: t('did all') - T.sky2 - 0.05, dur: 0.5, ease: 'back', from: { scale: 0.7, y: 0, blur: 6 } });
s9.cam({ at: 0, dur: T.night - T.sky2 + 0.3, ease: 'linear', from: { scale: 1.06 }, to: { scale: 1 } });

/* 10. mood flip: dark, glowing horizon, the viewer's doubt */
var s10 = P.scene('night', { at: T.night, end: T.cta, bg: 'night' });
s10.html('<div class="abs cap glow" id="n1" style="left:0;right:0;top:[[290]];text-align:center">And right now you\'re thinking…</div>' +
  '<div class="abs hero glow" id="n2" style="left:0;right:0;top:[[380]];text-align:center">too easy.</div>');
s10.words('#n1', { vo: "And right now you're thinking", mode: 'ghost', ghost: 0.3 });
s10.tween('#n2', { at: t('too easy') - T.night - 0.05, dur: 0.8, ease: 'outExpo', from: { opacity: 0, blur: 40, scale: 1.4 } });
s10.cam({ at: 0, dur: T.cta - T.night, ease: 'out', from: { scale: 1.12, y: 40 } });

/* 11. offer: a number assembles from pixels, a mascot reacts */
var PIG = ['.ee.....ee.', '.ppppppppp.', 'ppkpppppkpp', 'ppppppppppp', 'pppphhhpppp', 'ppppdhdpppp', '.ppppppppp.', '..ll...ll..'];
var PAL = { e: '#f06f98', p: '#ff93b4', k: '#2a1b2e', h: '#ffc4d6', d: '#d9507c', l: '#e0668f' };
var s11 = P.scene('cta', { at: T.cta, end: T.price });
s11.html('<div class="abs cap" id="f1" style="left:0;right:0;top:[[190]];text-align:center">Try it free for</div>' +
  '<div class="abs row" style="left:0;right:0;top:[[330]];justify-content:center;gap:[[56]];align-items:flex-end">' + P.pixelText('30', 40, 'num') +
  '<div class="pill" id="dy" style="font-size:[[70]];padding:[[20]] [[46]]">days</div></div>' +
  '<div class="abs" id="pig" style="left:[[330]];top:[[650]]">' + P.sprite(PIG, PAL, 22) + '</div>');
var nq = P.tEnd('free for', T.cta) - T.cta;
s11.words('#f1', { vo: 'Try it free for', mode: 'ghost' });
s11.pixels('#num', { at: nq - 0.1, dur: 0.9 });
s11.in('#dy', { at: t('days', T.cta) - T.cta - 0.05, dur: 0.5, ease: 'back', from: { scale: 0.5, y: 0, blur: 6 } });
s11.tween('#pig', { at: 0.15, dur: 0.9, ease: 'spring', from: { x: -720, rot: -18 } });
s11.tween('#pig', { at: nq + 0.5, dur: 0.16, ease: 'out', to: { y: -46 } });
s11.tween('#pig', { at: nq + 0.66, dur: 0.24, ease: 'in', to: { y: 0 } });
s11.cam({ at: 0, dur: T.price - T.cta + 0.4, ease: 'linear', to: { scale: 1.04 } });

/* 12. the fine print: a lens sweeps over the word and shows what is really there */
var sP = P.scene('price', { at: T.price, end: T.end });
sP.html('<div class="abs cap" id="pl" style="left:0;right:0;top:[[200]];text-align:center">Then it\'s just</div>' +
  '<div class="abs row" style="left:0;right:0;top:[[340]];justify-content:center;gap:[[44]]">' +
  '<div id="lw3"><div class="lens-box card" id="lb" style="width:[[640]];height:[[300]]"><div class="lens-a hero" style="font-size:[[190]]">FREE</div><div class="lens-b hero coral" style="font-size:[[190]]">$9.00</div></div></div>' +
  '<div class="pill" id="mo" style="font-size:[[60]];padding:[[18]] [[40]]">a month</div></div>');
var lq = P.tEnd("Then it's just", T.price) - T.price;
sP.words('#pl', { vo: "Then it's just", mode: 'ghost' });
sP.in('#lw3', { at: 0.05, dur: 0.8, from: { y: 70, rotX: 24 } });
sP.lens('#lb', { at: lq - 0.05, dur: 0.9, from: [60, 150], to: [580, 150], r: 105 });
sP.in('#mo', { at: t('a month', T.price) - T.price - 0.05, dur: 0.5, ease: 'back', from: { scale: 0.5, y: 0, blur: 6 } });
sP.cam({ at: 0, dur: T.end - T.price + 0.4, ease: 'linear', to: { scale: 1.05 } });

/* 13. end card */
var s12 = P.scene('end', { at: T.end, dur: 2.2, bg: 'blue' });
s12.html('<div class="center">' + LOGO(190, 'lg', 'inv') + '<div class="h1 white" id="nm" style="margin-top:[[30]]">Penny</div><div class="h2 serif white" id="tg">Budget, done.</div></div>');
s12.in('#lg', { at: 0.1, dur: 0.8, ease: 'back', from: { scale: 0.5, y: 0 } });
s12.words('#nm', { at: 0.3 });
s12.words('#tg', { at: 0.55, step: 0.14 });
s12.cam({ at: 0, dur: 2.2, ease: 'linear', to: { scale: 1.05 } });

/* ---- transitions: every cut has a reason ---- */
x.blur(s1, s2);
x.whip(s2, s3, { dir: 'up' });
x.ripple(s3, s4, { from: '#icon', color: '#ffffff' });
x.push(s4, s5, { rect: '#lap-screen', dur: 0.95 });
x.ripple(s5, s6, { from: '#send' });
x.whip(s6, s7, { dir: 'left' });
x.blur(s7, s8);
x.pull(s8, s9, { rect: '#lap2-screen', dur: 0.95 });
x.blur(s9, s10, { dur: 0.6 });
x.blur(s10, s11);
x.whip(s11, sP, { dir: 'left' });
x.pixel(sP, s12);

P.start();
