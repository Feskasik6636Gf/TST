# Retimes the Fish Audio voice-over onto the word times of the finished edit (src/film/words_v6.ts + CAPLEAD), so the burned/rendered
# captions and the picture stay valid. Method (v3): the Fish take is cut ONLY at silent gaps between words (the centre of the longest
# low-energy run, i.e. a real pause or the deepest dip), pieces are contiguous in the source (nothing is padded, repeated or
# clipped), every piece is time-stretched with ffmpeg atempo so that its words land on the target times, joined with a 5 ms crossfade.
# Real pauses (>= REALPAUSE of silence) always separate units; inside a unit extra cuts are made only where one rate would drift.
# In:  ../fish/{audio/words.json,parts.json,takes.json}, src/film/words_v6.ts (target word times), .tmp/timemap.json (duration)
# Out: public/audio/vo_v6.wav (final voice, edit timeline), ../fish/fit_report.txt   (words_v6.ts is NOT touched)
import json, re, os, subprocess, sys, wave, difflib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
FISH = os.path.join(HERE, "..", "fish"); sys.stdout.reconfigure(encoding="utf-8")
norm = lambda t: re.sub(r"[^а-яa-z0-9 ]", "", t.lower().replace("ё", "е")).split()
SR = 44100; FMIN, FMAX = 0.9, 1.75         # allowed extra stretch on top of the Fish 1.3x generation (per piece)
PAUSE_DB, DIP_DB = -42.0, -34.0; REALPAUSE = 0.06
ERR_INT = 0.12                             # extra cut inside a unit when its words drift further than this from the targets
CAPLEAD = 0.07                             # words_v6.ts times are 0.07 s earlier than the voice
DURATION = float(sys.argv[1]) if len(sys.argv) > 1 else 56.833

tg = open("src/film/words_v6.ts", encoding="utf-8").read()
TG = [(max(0.0, float(a) + CAPLEAD), float(b) + CAPLEAD, w) for a, b, w in re.findall(r'\[(-?[\d.]+),\s*(-?[\d.]+),\s*"([^"]*)"\]', tg)]
TG[0] = (0.0, TG[0][1], TG[0][2])

def decode(p):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(b, np.int16).astype(np.float32) / 32768
H = int(SR * 0.005)
def env_db(x):
    n = len(x) // H; return 20 * np.log10(np.sqrt((x[:n * H].reshape(n, H) ** 2).mean(1)) + 1e-9)

FW = json.load(open(os.path.join(FISH, "audio", "words.json"), encoding="utf-8"))
PARTS = json.load(open(os.path.join(FISH, "parts.json"), encoding="utf-8"))
TAKES = json.load(open(os.path.join(FISH, "takes.json"), encoding="utf-8"))
words = []; takes = {}
for pk in sorted(PARTS, key=lambda k: int(k[1:])):
    st = norm(PARTS[pk]); fwd = FW[TAKES[pk]]["words"]; wt = [(norm(w["w"]) or [""])[0] for w in fwd]
    sm = difflib.SequenceMatcher(None, st, wt, autojunk=False); m = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or (tag == "replace" and (i2 - i1) == (j2 - j1)):
            for d in range(i2 - i1): m[i1 + d] = j1 + d
    pos = [None] * len(st)
    for i, j in m.items(): pos[i] = (fwd[j]["s"], fwd[j]["e"])
    for i in range(len(st)):
        if pos[i] is None:
            l = next((k for k in range(i - 1, -1, -1) if pos[k]), None); r = next((k for k in range(i + 1, len(st)) if pos[k]), None)
            lo = pos[l][1] if l is not None else 0.0; hi = pos[r][0] if r is not None else fwd[-1]["e"]
            n_ = (r if r is not None else len(st)) - (l if l is not None else -1) - 1; idx = i - (l if l is not None else -1) - 1
            pos[i] = (lo + (hi - lo) * idx / n_, lo + (hi - lo) * (idx + 1) / n_)
    x = decode(os.path.join(FISH, "audio", TAKES[pk] + ".mp3")); takes[pk] = (x, env_db(x))
    for p in pos: words.append(dict(take=pk, s=p[0], e=p[1]))
    print(pk, TAKES[pk], "matched %d/%d" % (len(m), len(st)))
N = len(words); assert N == len(TG), (N, len(TG))

def longest_run(seg, th):
    low = seg < th; best = None; k = 0
    while k < len(seg):
        if low[k]:
            j = k
            while j < len(seg) and low[j]: j += 1
            if best is None or (j - k) > (best[1] - best[0]): best = (k, j)
            k = j
        else: k += 1
    return best
def cut_point(pk, i):
    """Gap between script words i and i+1 of one take -> (cut time = centre of the longest silent run, pause seconds (< PAUSE_DB), dip seconds (< DIP_DB))."""
    x, db = takes[pk]; a = int(max(0, words[i]["e"] - 0.04) / 0.005); b = int(min(len(db) * 0.005, words[i + 1]["s"] + 0.04) / 0.005) + 1
    seg = db[a:b + 1]
    if len(seg) == 0: return (words[i]["e"] + words[i + 1]["s"]) / 2, 0.0, 0.0
    r1 = longest_run(seg, PAUSE_DB); r2 = longest_run(seg, DIP_DB)
    d1 = (r1[1] - r1[0]) * 0.005 if r1 else 0.0; d2 = (r2[1] - r2[0]) * 0.005 if r2 else 0.0
    r = r1 or r2
    if r: return (a + (r[0] + r[1]) / 2) * 0.005, d1, d2
    k = int(seg.argmin()); return (a + k) * 0.005, 0.0, 0.0
cuts = {i: cut_point(words[i]["take"], i) for i in range(N - 1) if words[i]["take"] == words[i + 1]["take"]}

def edge_c0(i0):   # source time where a unit starting at word i0 begins
    pk = words[i0]["take"]; x, db = takes[pk]
    if (i0 - 1) in cuts: return cuts[i0 - 1][0]
    aud = np.where(db > -50)[0]; return max(0.0, aud[0] * 0.005 - 0.02) if len(aud) else 0.0
def edge_c1(i1):   # source time where a unit ending at word i1 ends
    pk = words[i1]["take"]; x, db = takes[pk]
    if i1 in cuts: return cuts[i1][0]
    aud = np.where(db > -50)[0]; return min(len(x) / SR, (aud[-1] + 1) * 0.005 + 0.03) if len(aud) else len(x) / SR

# piece = (first word, last word): its source span [c0,c1], target span [t0,t1]; f = (c1-c0)/(t1-t0)
def piece_span(u, v, fnom=1.3):
    c0 = edge_c0(u); c1 = edge_c1(v)
    t0 = TG[u][0] - (words[u]["s"] - c0) / fnom if (u - 1) not in cuts else (TG[u - 1][1] + TG[u][0]) / 2
    t1 = TG[v][1] + (c1 - words[v]["e"]) / fnom if v not in cuts else (TG[v][1] + TG[v + 1][0]) / 2
    return c0, c1, t0, t1
def lin_err(ids):
    """max error of the words of one piece if it is stretched uniformly (anchored on its span)"""
    u, v = ids[0], ids[-1]; c0, c1, t0, t1 = piece_span(u, v)
    f = (c1 - c0) / max(t1 - t0, 1e-3)
    return max(abs((t0 + (words[i]["s"] - c0) / f) - TG[i][0]) for i in ids), f
def split(ids):
    err, f = lin_err(ids)
    if err <= ERR_INT or len(ids) < 6: return [ids]
    cand = [((cuts[i][1] * 10 + cuts[i][2]), i) for k_, i in enumerate(ids) if 2 <= k_ <= len(ids) - 3 and i in cuts]
    if not cand: return [ids]
    d, i = max(cand); k = ids.index(i) + 1
    return split(ids[:k]) + split(ids[k:])
pieces = []; cur = [0]
for i in range(N - 1):
    if words[i]["take"] != words[i + 1]["take"] or (i in cuts and cuts[i][1] >= REALPAUSE): pieces += split(cur); cur = [i + 1]
    else: cur.append(i + 1)
pieces += split(cur)
print(len(pieces), "pieces")

def stretch(x, f):
    if abs(f - 1) < 0.003: return x
    chain = []; r = f
    while r > 2.0: chain.append(2.0); r /= 2.0
    chain.append(r)
    b = subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", ",".join("atempo=%.5f" % c for c in chain), "-f", "s16le", "-ar", str(SR), "-ac", "1", "-"],
                       input=(x * 32767).astype(np.int16).tobytes(), capture_output=True).stdout
    return np.frombuffer(b, np.int16).astype(np.float32) / 32768
out = np.zeros(int(DURATION * SR) + 2 * SR, np.float32); got = [None] * N; rep = []; prev_end = None; prev_last = None
XF = int(0.005 * SR)
for ids in pieces:
    u, v = ids[0], ids[-1]; pk = words[u]["take"]; x, db = takes[pk]
    c0, c1, t0, t1 = piece_span(u, v)
    f = min(max((c1 - c0) / max(t1 - t0, 1e-3), FMIN), FMAX)
    contiguous = prev_last is not None and (u - 1) in cuts and prev_last == u - 1   # an extra cut inside a unit: continue exactly where the previous piece ended
    start = prev_end if contiguous else t0
    seg = stretch(x[int(c0 * SR): int(c1 * SR)].copy(), f)
    a = int(round(start * SR)) - (XF // 2 if contiguous else 0)
    fin = XF if contiguous else int(0.008 * SR); fout = int(0.008 * SR)
    seg[:fin] *= np.linspace(0, 1, fin); seg[-fout:] *= np.linspace(1, 0, fout)
    if a < 0: seg = seg[-a:]; a = 0
    e = min(len(out), a + len(seg)); out[a:e] += seg[: e - a]
    for i in ids: got[i] = (start + (words[i]["s"] - c0) / f, start + (words[i]["e"] - c0) / f)
    prev_end = start + len(seg) / SR - (0 if not contiguous else 0); prev_last = v
    rep.append((pk, round(c0, 2), round(c1, 2), len(ids), round(f, 2), round(start, 2), round(prev_end, 2)))
print("take  src_from src_to  words  stretch  start  end")
for r in rep: print(*r)
err = [abs(got[i][0] - TG[i][0]) for i in range(N)]
print("stretch min %.2f max %.2f | word start error vs target: mean %.3f  max %.2f s  (p95 %.2f)" % (min(r[4] for r in rep), max(r[4] for r in rep), sum(err) / N, max(err), sorted(err)[int(.95 * N)]))
out = out[: int(DURATION * SR)]; out *= 0.89 / np.abs(out).max()
wo = wave.open("public/audio/vo_v6.wav", "wb"); wo.setnchannels(1); wo.setsampwidth(2); wo.setframerate(SR); wo.writeframes((out * 32767).astype(np.int16).tobytes()); wo.close()
open(os.path.join(FISH, "fit_report.txt"), "w", encoding="utf-8").write("\n".join(" ".join(map(str, r)) for r in rep))
print("vo_v6.wav written, %.2f s" % (len(out) / SR))
