/* Onyx Motion demo A: "UI ad" — 16:9, 60 fps, 11.9 s, no voice, no music (sound design only).
   logo sting -> prompt bar in macro -> typing -> dropdown -> click send -> loader -> result window -> logo.
   Keep the structure, replace the content. Product "Onyx" is made up.
   Rhythm rule: a burst of movement every 1.5-2.5 s, rests of 0.3-0.9 s, nothing stands longer than 1 s before the logo. */
O.ready(function () {
  P.film({ width: 1920, height: 1080, fps: 60 });
  var ACC = '#35f08a';
  var hide = function (s, sel, v) { var f = v || { opacity: 0 }; s.tween(sel, { at: 0, dur: 0.01, from: f, to: f }); };

  /* 1. logo sting (0-1.3): the mark comes out of blur with a ring of light, the name slides out of it */
  var s1 = O.scene('sting', { at: 0, end: 1.3, acc: ACC, fog: [{ x: 0.5, y: 0.5, w: 520, o: 0 }] });
  s1.html('<div class="center">' + O.logo({ id: 'lg', name: 'Onyx' }) + '</div><i class="o-ring" id="burst" style="left:50%;top:50%"></i>');
  O.focusIn(s1, '#lg-mark', { at: 0.03, dur: 0.6, from: { scale: 2.8, blur: 44, rot: -120 } });
  s1.tween('#lg-name', { at: 0.42, dur: 0.45, ease: 'outExpo', from: { opacity: 0, x: -46, blur: 12 } });
  hide(s1, '#burst');
  s1.tween('#burst', { at: 0.3, dur: 0.75, ease: 'out', from: { scale: 0.4, opacity: 0.9 }, to: { scale: 9, opacity: 0 } });
  s1.tween('.o-fog', { at: 0.05, dur: 0.4, ease: 'out', from: { opacity: 0 }, to: { opacity: 0.6 } });
  s1.tween('.o-fog', { at: 0.5, dur: 0.7, ease: 'inOut', to: { opacity: 0.3 } });
  s1.cam({ at: 0, dur: 0.9, ease: 'outExpo', from: { scale: 2.5 }, to: { scale: 1.6 } });
  O.cue(0.05, 'logo');

  /* 2. ask (1.3-5.7): one bar, the camera lives inside it */
  var s2 = O.scene('ask', { at: 1.3, end: 5.7, acc: ACC, dof: true,
    fog: [{ x: 0.2, y: 0.8, w: 760, c: '#1e6bff', o: 0.34 }, { x: 0.84, y: 0.18, w: 640, o: 0.3 }] });
  s2.html('<div class="center"><div style="position:relative">' +
    O.bar({ id: 'bar', w: 1000, placeholder: 'Ask anything…', model: 'Onyx Fast' }) +
    O.menu({ id: 'menu', title: 'Select model', style: 'right:[[96]];bottom:[[118]]', items: [
      { name: 'Onyx 2', tag: 'NEW', note: 'Best for big plans' }, { name: 'Onyx Fast', note: 'Quick answers' }, { name: 'Onyx Mini', note: 'Lightweight' }] }) +
    '</div></div>' + O.cursor('cur'));
  hide(s2, '.o-dof', { '--dof': 9 }); hide(s2, '#menu'); hide(s2, '#cur', { opacity: 0, x: 520, y: 330 });
  O.focusIn(s2, '#bar', { at: 0, dur: 0.6 });
  O.sweep(s2, '#bar', { at: 0.15, dur: 0.9 });
  O.cam(s2, { at: 0, dur: 0, on: '#bar', zoom: 2.7, dx: 620, dy: 90 });            /* very close on the text field */
  O.typeIn(s2, '#bar-text', { at: 0.35, dur: 1.0, text: 'Plan my product launch', ph: '#bar-ph' });
  O.cam(s2, { at: 0.3, dur: 1.25, on: '#bar', zoom: 2.0, dx: 150, dy: 60 }); /* eases back along the typing */
  O.sweep(s2, '#bar', { at: 1.05, dur: 0.6 }); O.glow(s2, '#bar', { at: 1.35, peak: 0.7, rest: 0.15, down: 0.4 });   /* typing done: the bar answers */
  O.cam(s2, { at: 1.6, dur: 0.5, on: '#bar-model', zoom: 1.7, dy: 235, whip: 7 }); /* jumps to the model chip */
  s2.tween('#menu', { at: 2.0, dur: 0.36, ease: 'outExpo', from: { opacity: 0, y: 26, scale: 0.9, blur: 14 } });
  O.cue(1.3 + 2.0, 'pop');
  O.cam(s2, { at: 2.1, dur: 1.0, on: '#bar-model', zoom: 1.95, dy: 270, ease: 'linear' }); /* slow push while choosing */
  O.state(s2, '#menu-1', 'on', 2.2, 2.6);                                          /* the highlight walks up the list */
  O.state(s2, '#menu-0', 'on', 2.6);
  O.click(s2, { cursor: '#cur', target: '#menu-0', at: 3.0, travel: 0.5, from: [520, 330], ox: 120 });
  O.state(s2, '#bar-model', 'on', 3.0); O.setText(s2, '#bar-model-name', 'Onyx 2', 3.0);   /* the choice shows in the chip */
  O.fogPulse(s2, { at: 3.0 });
  s2.out('#menu', { at: 3.12, dur: 0.26, to: { y: 18, scale: 0.94 } });
  O.cam(s2, { at: 3.15, dur: 0.5, on: '#bar-send', zoom: 2.5, dx: -160, whip: 7 }); /* jumps to the send button */
  O.click(s2, { cursor: '#cur', target: '#bar-send', at: 3.95, travel: 0.4, state: 'on', oy: 10 });
  O.glow(s2, '#bar', { at: 3.95, peak: 1, rest: 0.45 });
  O.fogPulse(s2, { at: 3.95, peak: 0.75 });

  /* 3. think (5.7-7.0): loader and three coloured key words, the camera falls back */
  var s3 = O.scene('think', { at: 5.7, end: 7.0, acc: ACC, fog: [{ x: 0.5, y: 0.56, w: 680, o: 0.3 }] });
  s3.html('<div class="center">' + O.loader('Thinking', 'ld') +
    '<div class="o-h2" id="kw" style="margin-top:[[44]]"><span style="color:#ff6b6b">Research,</span> <span style="color:#ffc24d">Timeline,</span> <span class="o-acc">Budget.</span></div></div>');
  O.spin(s3, '.o-spin');
  var kw = s3.words('#kw', { at: 0.3, step: 0.22, dur: 0.4 });
  kw.forEach(function (t) { O.fogPulse(s3, { at: t, peak: 0.55, down: 0.2 }); O.cue(5.7 + t, 'pop'); });
  s3.cam({ at: 0, dur: 1.5, ease: 'out', from: { scale: 2.3 }, to: { scale: 1.5 } });

  /* 4. result (7.0-10.3): tilted window, lines arrive, the camera glides down and pulls back */
  var s4 = O.scene('result', { at: 7.0, end: 10.3, acc: ACC, dof: true,
    fog: [{ x: 0.78, y: 0.76, w: 800, o: 0.3 }, { x: 0.16, y: 0.2, w: 600, c: '#1e6bff', o: 0.26 }] });
  s4.html('<div class="center" style="transform-style:preserve-3d">' + O.win({ id: 'win', w: 1180, tabs: ['launch-plan.md', 'budget.csv'], lines: [
    '<span class="c"># Launch plan: 6 weeks</span>',
    '<span class="k">week 1</span>  <span class="f">research</span>   <span class="s">"20 customer calls"</span>',
    '<span class="k">week 2</span>  <span class="f">landing</span>    <span class="s">"waitlist page live"</span>',
    '<span class="k">week 3</span>  <span class="f">content</span>    <span class="s">"12 short videos"</span>',
    { html: '<span class="k">week 4</span>  <span class="f">launch</span>     <span class="ok">ready</span>', cls: 'add' },
    '<span class="k">budget</span>  <span class="n">$4,200</span>     <span class="c">// under plan</span>'] }) + '</div>' +
    '<div class="o-pill abs" id="pill" style="left:calc(50% + [[250]]);top:calc(50% + [[262]])">' + O.icon('check') + 'Plan ready in 4 s</div>');
  s4.tween('.o-dof', { at: 0, dur: 2.4, ease: 'inOut', from: { '--dof': 10 }, to: { '--dof': 3 } });
  s4.tween('#win', { at: 0, dur: 2.3, ease: 'inOut', from: { rotY: -26, rotX: 13 }, to: { rotY: 0, rotX: 0 } });
  s4.tween('#win .o-ln', { at: 0.25, stagger: 0.15, dur: 0.32, ease: 'outExpo', from: { opacity: 0, x: -26, blur: 6 } });
  O.cam(s4, { at: 0, dur: 0, on: '#win .o-ln:nth-child(1)', zoom: 1.85 });
  O.cam(s4, { at: 0.15, dur: 1.3, on: '#win .o-ln:nth-child(5)', zoom: 1.85 });
  O.sweep(s4, '#win', { at: 1.0, dur: 0.8 });
  O.glow(s4, '#win', { at: 1.05, peak: 1, rest: 0.45, down: 1.0 });
  O.fogPulse(s4, { at: 1.05, peak: 0.6 });
  O.cam(s4, { at: 1.55, dur: 0.8, zoom: 1.2 });
  hide(s4, '#pill');
  s4.tween('#pill', { at: 2.2, dur: 0.45, ease: 'back', from: { opacity: 0, scale: 0.6, y: 20 } });
  O.cue(7.0 + 2.2, 'pop');
  s4.tween('#win', { at: 2.5, dur: 0.8, ease: 'in', to: { rotY: 18, rotX: -7, scale: 0.9 } });   /* exit move: the window turns away into the blur */
  s4.tween('#pill', { at: 2.75, dur: 0.4, ease: 'in', to: { opacity: 0, y: -16, blur: 8 } });

  /* 5. outro (10.3-11.9): the logo stands 0.8-2 s */
  var s5 = O.scene('outro', { at: 10.3, end: 11.9, acc: ACC, fog: [{ x: 0.5, y: 0.5, w: 480, o: 0.3 }] });
  s5.html('<div class="center">' + O.logo({ id: 'lg2', name: 'Onyx' }) + '<div class="o-sub" id="url" style="margin-top:[[26]]">onyx.app</div></div>');
  O.focusIn(s5, '#lg2', { at: 0.05, dur: 0.5 });
  s5.tween('#url', { at: 0.35, dur: 0.4, from: { opacity: 0, y: 14, blur: 8 } });
  s5.cam({ at: 0, dur: 0.7, ease: 'outExpo', from: { scale: 1.9 }, to: { scale: 1.5 } });
  O.cue(10.35, 'logo');

  /* transitions: every scene change has a reason */
  O.x.zoom(s1, s2, { dur: 0.5 });                       /* through the logo into the product */
  O.x.zoom(s2, s3, { on: '#bar-send', dur: 0.55 });     /* through the pressed button */
  P.x.blur(s3, s4, { dur: 0.45 });                      /* thought -> answer */
  P.x.blur(s4, s5, { dur: 0.5 });
  P.start();
});
