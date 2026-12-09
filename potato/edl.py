# v6 edit: tighten the voice pauses to 0.2 s, dissolve every join (8 frames, no time consumed), trim the tail.
# In:  src/film/words.ts (word timing of public/audio/vo.wav), the CUT table, public/shots/*.mp4
# Out: public/audio/vo_v6.wav, src/film/words_v6.ts, .tmp/timemap.json (old->new seconds for the SFX), public/shots/edit_v6.mp4
import json, re, subprocess, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
CAPLEAD = 0.07   # captions appear 0.07 s before the word (the card shows ~1 frame late)
FPS = 30; D = 8; KEEP = 0.2; KQ = 3; HARD = {"h11_drink"}   # one hard cut: on "И выпил."
CUT = [("h01_hook", 129), ("h02_hamburg", 105), ("h03_koch", 63), ("h04_micro", 69), ("h05_munich", 141), ("h06_train", 108),
       ("h07_soda", 69), ("h08_chart", 72), ("h09_cake", 135), ("h10_helmet", 44), ("h11_drink", 82), ("h12_week", 159),
       ("h13_portrait", 105), ("h14_kochmen", 72), ("h15_border", 135), ("h16_filter", 39), ("h17_street", 99), ("h18_jars", 66), ("h19_final", 78)]
src = open("src/film/words.ts", encoding="utf-8").read()
W = [(float(a), float(b), w) for a, b, w in re.findall(r'\[([\d.]+),\s*([\d.]+),\s*"([^"]*)"\]', src)]
# removed intervals (old seconds), frame-aligned
PROTECT = {"h12_week": (96, 125)}   # shot frames where the picture must not be sped up (the quilt flies off, he springs up): that pause stays long
ZOOM = {"h04_micro": 0.0011}   # a slow digital push (+8 % over the shot) so the eyepiece view never stands still
HEADKEEP = {"h04_micro": 12}   # frames at a shot's head never cut (the eyepiece iris opens in f1-11)
BOUND = []; acc = 0
for name, n in CUT: BOUND.append((acc / FPS, name)); acc += n
fr = lambda t: round(t * FPS) / FPS
R = []; SQ = []   # R: removed from the voice; SQ: the subset inside one shot - the picture is squeezed there instead of cut (no mid-shot dissolve)
def silences(th_db=-45, min_len=0.3):
    """Real pauses of the voice track (energy based): the word timings from the TTS include their trailing silence."""
    import wave, numpy as np
    w = wave.open("public/audio/vo.wav"); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768; w.close()
    h = int(sr * 0.01); n = len(x) // h; r = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-9; lo = r < 10 ** (th_db / 20)
    out = []; i = 0
    while i < n:
        if lo[i]:
            j = i
            while j < n and lo[j]: j += 1
            if (j - i) * 0.01 >= min_len: out.append((i * 0.01, j * 0.01))
            i = j
        else: i += 1
    return out
LAST_END = W[-1][1]
for g0, g1 in silences():
    if g1 > LAST_END: continue   # the tail is trimmed separately
    if g1 - g0 <= 0.3: continue
    cuts = [(c, nm) for c, nm in BOUND if g0 - 0.03 <= c <= g1 + 0.03 and c > 0]
    if cuts:   # the pause straddles a join: cut on both sides of it, the join itself stays a clean boundary (no slivers)
        c, nm = cuts[0]; hk = HEADKEEP.get(nm, 0) / FPS
        if c - (g0 + KEEP / 2) >= 2 / FPS: R.append((fr(g0 + KEEP / 2), c))
        if (g1 - KEEP / 2) - (c + hk) >= 3 / FPS: R.append((fr(c + hk), fr(g1 - KEEP / 2)))
    else:
        a = fr(g0 + KQ / FPS); b = fr(g1 - KQ / FPS)   # internal pause: KQ frames of silence stay on each side of the squeezed core
        sh = [(nm, c) for c, nm in BOUND if c <= g0][-1]; lo_, hi_ = PROTECT.get(sh[0], (9999, 9999))
        if (g1 - sh[1]) * FPS > lo_ and (g0 - sh[1]) * FPS < hi_: continue
        if b - a >= 4 / FPS: R.append((a, b)); SQ.append((a, b))   # inside a shot: voice cut, picture sped up over the pause (idle poses) - a mid-shot dissolve ghosts the scene
END_OLD = fr(W[-1][1] + KEEP)
TOTAL_OLD = sum(n for _, n in CUT) / FPS
R.append((END_OLD, TOTAL_OLD))
def new_t(t):
    s = 0.0
    for a, b in R:
        if t >= b: s += b - a
        elif t > a: s += t - a
    return t - s
# kept spans of the old timeline -> clips per shot
starts = []; acc = 0
for name, n in CUT: starts.append((name, acc, acc + n)); acc += n
kept = []; t = 0.0
for a, b in sorted(set(R) - set(SQ)):
    if a > t: kept.append((t, a))
    t = max(t, b)
clips = []
for k0, k1 in kept:
    f0, f1 = round(k0 * FPS), round(k1 * FPS)
    for name, s0, s1 in starts:
        lo, hi = max(f0, s0), min(f1, s1)
        if hi > lo:
            sq = []   # squeezed source ranges (shot frames) inside this clip: the removed span plus KEEP/2 on each side plays in KEEP
            for a, b in SQ:
                A = round(a * FPS) - KQ; B = round(b * FPS) + KQ
                if A >= lo and B <= hi: sq.append((A - s0, B - s0))
            clips.append([name, lo - s0, hi - s0, s1 - s0, sq])   # shot, in, out (shot frames), shot length, squeezes
for c in clips:
    if c[2] - c[1] < 6: print("WARNING sliver", c)
KF = 2 * KQ
print(len(R) - 1, "pauses cut, %.2f s ->" % TOTAL_OLD, "%.2f s" % new_t(TOTAL_OLD), len(clips), "clips")
# picture: ffmpeg trim + clone-pad + xfade chain (each soft join: both sides extended by D/2, so no time is consumed)
inputs = []; fc = []; labels = []
for i, (name, a, b, L, sq) in enumerate(clips):
    hard_in = name in HARD and a == 0; hard_out = i < len(clips) - 1 and clips[i + 1][0] in HARD and clips[i + 1][1] == 0   # only the shot's own join
    soft_in = i > 0 and not hard_in; soft_out = i < len(clips) - 1 and not hard_out
    ha = D // 2 if soft_in else 0; hb = D // 2 if soft_out else 0
    s0 = max(0, a - ha); s1 = min(L, b + hb); pre = ha - (a - s0); post = hb - (s1 - b)
    inputs += ["-i", "public/shots/%s.mp4" % name]
    pts = [s0]; kinds = []
    for A, B in sorted(sq): pts += [A, B]; kinds += [0, 1]
    pts.append(s1); kinds.append(0)
    kinds = [0] + kinds if False else kinds
    parts = []; k = 0; cursor = s0; rem = 0
    for A, B in sorted(sq):
        if A > cursor: parts.append(("n", cursor, A))
        parts.append(("q", A, B)); rem += (B - A) - KF; cursor = B
    parts.append(("n", cursor, s1))
    labs = []
    for n_, (kind, p0, p1) in enumerate(parts):
        lab = "c%d_%d" % (i, n_); labs.append("[%s]" % lab)
        if kind == "n":
            zm = ZOOM.get(name, 0)
            zf = (",scale=w='iw*(1+%.5f*(n+%d))':h='ih*(1+%.5f*(n+%d))':eval=frame,crop=1080:1920" % (zm, p0, zm, p0)) if zm else ""
            fc.append("[%d:v]trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS%s,fps=30,settb=1/30[%s]" % (i, p0, p1, zf, lab))
        else:   # squeeze: KF output frames sampled from the span with a smooth ramp (starts and ends near 1x, peaks mid-way): no jerk
            L = p1 - p0; idx = []
            for j in range(KF):
                u = j / (KF - 1); f = 0.4 * u + 0.6 * u * u * (3 - 2 * u)
                k = round((L - 1) * f); k = max(k, (idx[-1] + 1) if idx else 0); idx.append(min(k, L - 1 - (KF - 1 - j)))
            assert len(set(idx)) == KF, idx
            sel = "+".join("eq(n\,%d)" % k for k in idx)
            fc.append("[%d:v]trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS,select='%s',setpts=N/30/TB,fps=30,settb=1/30[%s]" % (i, p0, p1, sel, lab))
    f = "".join(labs) + ("concat=n=%d:v=1:a=0,fps=30,settb=1/30" % len(parts) if len(parts) > 1 else "null")
    if pre or post: f += ",tpad=start_mode=clone:start=%d:stop_mode=clone:stop=%d" % (pre, post)
    fc.append(f + ",fps=30,format=yuv420p[c%d]" % i); clips[i] += [ha, hb, rem]
CL = lambda c: (c[2] - c[1]) - c[7]   # frames the clip plays (squeezes shortened)
cur = "c0"; length = CL(clips[0]) + clips[0][6]
for i in range(1, len(clips)):
    ln = CL(clips[i]) + clips[i][5] + clips[i][6]
    if clips[i][5]:
        fc.append("[%s][c%d]xfade=transition=fade:duration=%.4f:offset=%.4f[x%d]" % (cur, i, D / FPS, (length - D) / FPS, i)); length += ln - D
    else:
        fc.append("[%s][c%d]concat=n=2:v=1:a=0,fps=30,settb=1/30[x%d]" % (cur, i, i)); length += ln
    cur = "x%d" % i
open(".tmp/edit_v6.filter", "w").write(";\n".join(fc))
print("picture frames", length, "= %.2f s" % (length / FPS))
json.dump({"R": R, "clips": clips}, open(".tmp/timemap.json", "w"))
# captions
with open("src/film/words_v6.ts", "w", encoding="utf-8") as fo:
    fo.write("// v6: words.ts re-timed after the pause cut (edl.py)\nexport const WORDS_V6: [number, number, string][] = " +
             json.dumps([[round(max(0.0, new_t(a) - CAPLEAD), 3), round(max(0.0, new_t(b) - CAPLEAD), 3), w] for a, b, w in W], ensure_ascii=False) + ";\n")
# voice: keep the complement of R
import wave, numpy as np
wi = wave.open("public/audio/vo.wav"); sr = wi.getframerate(); ch = wi.getnchannels(); sw = wi.getsampwidth()
x = np.frombuffer(wi.readframes(wi.getnframes()), dtype=np.int16).reshape(-1, ch); wi.close()
print("vo.wav", sr, ch, sw, "%.2f s" % (len(x) / sr))
kept_all = []; t_ = 0.0
for a_, b_ in sorted(R):
    if a_ > t_: kept_all.append((t_, a_))
    t_ = max(t_, b_)
parts = []
for k0, k1 in kept_all:
    seg = x[int(round(k0 * sr)):int(round(k1 * sr))].astype(np.float32); n = min(len(seg), int(0.004 * sr))
    if n: seg[:n] *= np.linspace(0, 1, n)[:, None]; seg[-n:] *= np.linspace(1, 0, n)[:, None]   # 4 ms fades: no clicks at the joins
    parts.append(seg)
y = np.concatenate(parts).astype(np.int16)
wo = wave.open("public/audio/vo_v6.wav", "wb"); wo.setnchannels(ch); wo.setsampwidth(2); wo.setframerate(sr); wo.writeframes(y.tobytes()); wo.close()
print("vo_v6.wav %.2f s" % (len(y) / sr))
if "--picture" in sys.argv:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex_script", ".tmp/edit_v6.filter", "-map", "[%s]" % cur,
                    "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", "public/shots/edit_v6.mp4"], check=True)
    print("edit_v6.mp4 written")
