"""Звук для моушн-ролика: эффекты по списку моментов, посчитаны кодом, чужих записей нет.
   python sound.py out/film.mp4                                   моменты из out/cues.json рядом с роликом
   python sound.py out/film.mp4 --at "whoosh:1.2,click:3.4"       моменты вручную (whoosh click type pop hit logo word)
   python sound.py out/film.mp4 --music трек.mp3 --music-db -8    с музыкой (режим B), звуки ролика сохраняются
   Пишет film-sound.mp4 рядом. Нужны ffmpeg и numpy."""
import argparse, json, pathlib, re, subprocess, sys
import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SR = 48000
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("film"); ap.add_argument("--at"); ap.add_argument("--music"); ap.add_argument("--music-db", type=float, default=-8.); ap.add_argument("--fx-db", type=float, default=0.); ap.add_argument("--out")
a = ap.parse_args()
film = pathlib.Path(a.film)
rng = np.random.default_rng(7)
T = lambda d: np.arange(int(d * SR)) / SR


def pcm(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vn", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True)
    return np.frombuffer(r.stdout, "<f4").reshape(-1, 2).copy() if not r.returncode and r.stdout else None


def band(n, lo, hi):
    s = np.fft.rfft(rng.standard_normal(n)); q = np.fft.rfftfreq(n, 1 / SR)
    x = np.fft.irfft(s / (1 + (lo / np.maximum(q, 1)) ** 4) / (1 + (q / hi) ** 4), n)
    return x / np.abs(x).max()


def tone(d, f0, f1, g, k):
    x = T(d)
    return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-x * g)) / SR) * np.exp(-x * k) * np.minimum(1, x / .002)


def whoosh(v):                                                   # четыре разных, чтобы не повторялись; пик ровно в момент
    d = (.50, .62, .44, .56)[v % 4]; x = T(d); p = d * .62; e = np.exp(-((x - p) / (d * .17)) ** 2); hi = (1800, 2600, 3400, 2200)[v % 4]
    return .42 * e * (band(len(x), 180, hi) + .5 * e * band(len(x), hi * .6, hi * 2.4)), p


def make(kind, v):
    """Звук и время до его главной точки."""
    if kind == "whoosh":
        return whoosh(v)
    if kind == "click":
        n = int(.06 * SR); s = .5 * band(n, 1500, 7000) * np.exp(-T(.06) * 190); m = int(.028 * SR); s[m:] += .28 * (band(n, 1200, 5000) * np.exp(-T(.06) * 220))[:n - m]
        return s + .25 * tone(.06, 900, 500, 60, 90), 0
    if kind == "key":
        return (.16 + .05 * (v % 3)) * band(int(.04 * SR), 900 + 300 * (v % 4), 5200) * np.exp(-T(.04) * 170), 0
    if kind == "pop":
        return .34 * tone(.16, 300, 720 + 60 * (v % 3), 24, 26), 0
    if kind == "word":
        return .40 * tone(.16, 210, 90, 34, 24) + .12 * band(int(.16 * SR), 800, 4000) * np.exp(-T(.16) * 70), 0
    if kind == "hit":
        x = T(1.1); return .85 * tone(1.1, 150, 42, 22, 5) + .30 * band(len(x), 200, 3500) * np.exp(-x * 18), 0
    if kind == "logo":
        x = T(1.8); c = sum(g * np.sin(2 * np.pi * f * x) for f, g in ((220, .16), (330, .11), (440, .09), (660, .05))); return .55 * tone(1.8, 110, 48, 18, 3.2) + c * np.minimum(1, x / .03) * np.exp(-x * 2.4), 0
    sys.exit(f"нет звука {kind}: whoosh click type pop hit logo word")


dur = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", str(film)], capture_output=True, text=True).stdout.strip(" ,\r\n"))
if a.at:
    ev = [{"t": float(x.split(":")[1]), "kind": x.split(":")[0].strip(), "note": ""} for x in a.at.split(",")]
else:
    c = film.parent / "cues.json"
    ev = json.loads(c.read_text("utf-8"))["events"] if c.exists() else sys.exit(f"нет {c}: отрендерь ролик или дай --at")
N = int(dur * SR); fx = np.zeros((N + SR * 3, 2)); cnt = {}


def put(kind, t, g=1.):
    v = cnt[kind] = cnt.get(kind, -1) + 1; s, lead = make(kind, v); i = int((t - lead) * SR)
    if i < 0:
        s = s[-i:]; i = 0
    if i >= len(fx):
        return
    s = s[:len(fx) - i]; pan = 0 if kind in ("hit", "logo", "word") else .25 * (-1) ** v
    fx[i:i + len(s), 0] += s * g * (1 - pan); fx[i:i + len(s), 1] += s * g * (1 + pan)


for e in ev:
    if e["kind"] == "type":                                      # печать: ровно столько, сколько идёт текст
        m = re.search(r"([\d.]+)\s*s", e.get("note", "")); t, end = e["t"], e["t"] + (float(m[1]) if m else .8)
        while t < end:
            put("key", t); t += .062 + rng.uniform(0, .035)
    elif e["kind"] == "logo" and e["t"] < 1:                     # логотип в начале: мягко, чтобы удар остался финалу
        put("logo", e["t"], .6)
    else:
        put(e["kind"], e["t"])
out = fx[:N] * 10 ** (a.fx_db / 20)
own = pcm(film)
if own is not None and np.abs(own).max() > .001:
    n = min(N, len(own)); out *= .4; out[:n] += own[:n]          # в ролике уже есть голос: эффекты тише
if a.music:
    m = pcm(a.music)
    if m is None:
        sys.exit(f"не открылась музыка {a.music}")
    m = m[:N]; out[:len(m)] += m * 10 ** (a.music_db / 20)
out[-int(.06 * SR):] *= np.linspace(1, 0, int(.06 * SR))[:, None]


def lufs(x):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", "-af", "ebur128", "-f", "null", "-"], input=x.astype("<f4").tobytes(), capture_output=True).stderr.decode("utf-8", "replace")
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])


g = 1.
for _ in range(5):                                               # к -14 LUFS, пик не выше -1.5 dB
    y = np.tanh(out * g) * .84; d = -14 - lufs(y); g *= 10 ** (min(8, d) / 20)
    if abs(d) < .3 or g > 14:
        break
y = np.tanh(out * g) * .84
dst = pathlib.Path(a.out) if a.out else film.with_name(film.stem + "-sound.mp4")
p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(film), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)], input=y.astype("<f4").tobytes(), capture_output=True)
if p.returncode:
    sys.exit(p.stderr.decode("utf-8", "replace")[-800:])
print(f"{len(ev)} моментов, {lufs(y):.1f} LUFS: {dst}")
