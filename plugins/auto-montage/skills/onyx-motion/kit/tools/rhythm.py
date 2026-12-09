"""Rhythm check of a finished film against the measured reference numbers (see references/motion.md).
   python rhythm.py out/film.mp4
   Prints: length, fps, hard cuts, share of still frames, holds, motion energy per half second, and a verdict per rule.
   Every film is sampled at 30 frames per second first, so 30 and 60 fps films are judged the same way.
   Needs: ffmpeg on PATH."""
import re, subprocess, sys

mp4 = sys.argv[1]
p = subprocess.run(['ffmpeg', '-v', 'info', '-i', mp4, '-vf', "fps=30,scale=320:-2,select='gte(scene,0)',metadata=print", '-an', '-f', 'null', '-'],
                   capture_output=True, text=True, encoding='utf-8', errors='ignore')
t, s, cur = [], [], None
for line in p.stderr.splitlines():
    m = re.search(r'pts_time:([\d.]+)', line)
    if m: cur = float(m.group(1))
    m = re.search(r'scene_score=([\d.]+)', line)
    if m and cur is not None: t.append(cur); s.append(float(m.group(1)))
if not t: raise SystemExit('could not read frames from ' + mp4)
dur = t[-1]; fps = round(len(t) / dur) if dur else 0
cuts = []
for a, b in zip(t, s):
    if b > 0.25 and (not cuts or a - cuts[-1] > 0.15): cuts.append(round(a, 2))
STILL = 0.0015
still = sum(1 for b in s if b < STILL) / len(s)
holds, start = [], None
for a, b in zip(t, s):
    if b < STILL:
        if start is None: start = a
    else:
        if start is not None and a - start >= 0.3: holds.append((round(start, 2), round(a, 2)))
        start = None
if start is not None and t[-1] - start >= 0.3: holds.append((round(start, 2), round(t[-1], 2)))
bins = {}
for a, b in zip(t, s): bins.setdefault(int(a * 2), []).append(b)
energy = [round(1000 * sum(v) / len(v)) for k, v in sorted(bins.items())]
at_end = bool(holds) and holds[-1][1] >= t[-1] - 0.05
inner = holds[:-1] if at_end else holds
longest = max([b - a for a, b in inner], default=0)
dead = run = 0
for e in energy[:-4]:                      # the last 2 s belong to the final logo
    run = run + 1 if e <= 1 else 0
    dead = max(dead, run)
dead *= 0.5
tail = t[-1] - holds[-1][0] if at_end else 0

print(f'{mp4}: {dur:.2f} s, {fps} fps, hard cuts {len(cuts)} {cuts}')
print(f'still frames {still:.0%}, holds {holds}')
print('energy per 0.5 s:', energy)
def rule(ok, text): print(('  OK   ' if ok else '  FIX  ') + text)
rule(0.15 <= still <= 0.45, f'still share {still:.0%} (reference 16-42%: bursts and short rests; below = restless, above = slideshow)')
rule(longest <= 1.0, f'longest hold inside the film {longest:.2f} s (reference: 0.3-0.9 s, only the final logo may stand longer)')
rule(dead <= 1.0, f'longest stretch with almost no motion {dead:.1f} s (reference: no more than 1 s outside the final logo)')
rule(tail >= 0.5 or (len(energy) >= 2 and max(energy[-2:]) <= 2), f'final hold {tail:.2f} s (reference: logo stands 0.5-2 s)')
rule(len(cuts) / max(dur, 1) <= 0.7, f'{len(cuts) / max(dur, 1):.2f} hard cuts per second (reference: 0-0.6; most changes are moves, not cuts)')
