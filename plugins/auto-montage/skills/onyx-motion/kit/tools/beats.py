"""Music -> beat and accent times for Onyx Motion (kinetic words and cuts land on these).
   python beats.py track.mp3 --out <project folder> [--min-gap 0.12] [--strong 1.6]
   Writes beats.json and beats.js:
     window.BEATS = {tempo, onsets: [s...], strong: [s...]}   onsets = every audible hit, strong = the loud ones (cuts go here)
   Prints the list so you can pick cues by eye. Needs: ffmpeg on PATH, numpy, scipy."""
import argparse, json, os, subprocess, tempfile, wave

import numpy as np
from scipy.signal import stft

ap = argparse.ArgumentParser()
ap.add_argument('audio')
ap.add_argument('--out', default='.')
ap.add_argument('--min-gap', type=float, default=0.12, help='shortest time between two hits, seconds')
ap.add_argument('--strong', type=float, default=1.6, help='a hit is strong when it is this many times the median hit')
a = ap.parse_args()

tmp = os.path.join(tempfile.mkdtemp(), 'a.wav')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.audio, '-ar', '22050', '-ac', '1', '-c:a', 'pcm_s16le', tmp], check=True)
with wave.open(tmp, 'rb') as w:
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

hop = 256
f, t, Z = stft(x, fs=sr, nperseg=1024, noverlap=1024 - hop, padded=False, boundary=None)
mag = np.log1p(40 * np.abs(Z))
flux = np.maximum(0, np.diff(mag, axis=1)).sum(axis=0)          # spectral flux: how much new energy arrives
flux = np.concatenate([[0], flux])
win = max(3, int(0.35 * sr / hop))
local = np.convolve(flux, np.ones(win) / win, mode='same')
score = flux - local * 1.25                                      # hits stand out of their neighbourhood
gap = max(1, int(a.min_gap * sr / hop))
peaks = [i for i in range(1, len(score) - 1) if score[i] > 0 and score[i] == score[max(0, i - gap):i + gap + 1].max()]
if not peaks:
    raise SystemExit('no hits found: is the track silent?')
vals = np.array([score[i] for i in peaks])
keep = vals > np.median(vals) * 0.35
peaks = [p for p, k in zip(peaks, keep) if k]
vals = vals[keep]
med = float(np.median(vals))
onsets = [round(float(t[p]), 3) for p in peaks]
strong = [o for o, v in zip(onsets, vals) if v >= med * a.strong]

# tempo from the autocorrelation of the hit curve, 70..180 bpm
env = np.maximum(0, score)
ac = np.correlate(env, env, mode='full')[len(env) - 1:]
lo, hi = int(60 / 180 * sr / hop), int(60 / 70 * sr / hop)
tempo = round(60 / ((lo + int(np.argmax(ac[lo:hi]))) * hop / sr), 1) if hi < len(ac) else 0

data = {'tempo': tempo, 'onsets': onsets, 'strong': strong}
os.makedirs(a.out, exist_ok=True)
json.dump(data, open(os.path.join(a.out, 'beats.json'), 'w'), indent=1)
open(os.path.join(a.out, 'beats.js'), 'w').write('window.BEATS = ' + json.dumps(data) + ';\n')
print(f'tempo ~{tempo} bpm (may be half or double), {len(onsets)} hits, {len(strong)} strong')
print('strong:', ' '.join(f'{s:.2f}' for s in strong))
print('all:   ', ' '.join(f'{s:.2f}' for s in onsets))
