/* Onyx Motion demo: the words of a song on a drum (O.drum), 9:16, 60 fps, 7.2 s. Open drum.html.
   Real job: take the syllable times from the vocal stem (demucs -> consonant onsets), the beat from tools/beats.py. */
O.ready(function () {
  P.film({ width: 1080, height: 1920, fps: 60 });
  var BEAT = { t0: 0.02, period: 0.517 };                                   /* 116 BPM */
  var ring = '<circle cx="50" cy="50" r="40" fill="none" stroke="currentColor" stroke-width="12"/><circle cx="50" cy="50" r="12" fill="currentColor"/>';

  /* 1. paper */
  var a = O.scene('paper', { at: 0, end: 4.1, paper: true, acc: '#1f6fd1' });
  O.drum(a, [
    { syl: [['EVE', 0.12], ['RY', 0.55]] },
    { syl: [['SYL', 1.00], ['LA', 1.22], ['BLE', 1.46]], cls: 'acc' },
    { syl: [['LANDS', 1.95]], cls: 'dk' },
    { syl: [['ON', 2.42], [' THE', 2.66]] },
    { syl: [['V{o}', 2.98], ['ICE', 3.30]], cls: 'xl' },
    { syl: [['.', 3.56], ['.', 3.70], ['.', 3.84]], cls: 'xl acc' }
  ], { beat: BEAT, glyphs: { o: ring } });

  /* 2. neon on black */
  var b = O.scene('neon', { at: 4.1, end: 7.2, vig: false });
  O.drum(b, [
    { syl: [['BORN', 4.22]], cls: 'neon', style: '--c:#ff2d46' },
    { syl: [['ON', 4.62], [' THE', 4.84]], cls: 'neon', style: '--c:#f4f6f6' },
    { syl: [['RIGHT', 5.16]], cls: 'neon xl', style: '--c:#ffd21f' },
    { syl: [['GONE', 5.70]], cls: 'neon', style: '--c:#2f9bff' },
    { syl: [['TO', 6.10], [' THE', 6.30]], cls: 'neon', style: '--c:#f4f6f6' },
    { syl: [['LEFT', 6.62]], cls: 'neon xl', style: '--c:#ff2d46' }
  ], { beat: BEAT });

  O.x.flash(a, b);
  P.start();
});
