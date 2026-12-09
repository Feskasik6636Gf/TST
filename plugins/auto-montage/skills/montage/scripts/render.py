"""plan.json -> готовое видео. Планы кэшируются: правка одного плана не пересчитывает остальные."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np

from analyze import visual
from common import *

ZOOMS = {"none", "in", "out", "punch", "snap", "bounce", "pan", "shake"}
TRANS = {None, "flash", "dip", "whip"}
POP = "{\\fscx82\\fscy82\\t(0,90,\\fscx104\\fscy104)\\t(90,150,\\fscx100\\fscy100)}"    # титр выпрыгивает


def validate(root, plan):
    root, bad, fps = Path(root), [], plan["format"]["fps"]
    if not plan.get("video"):
        raise MontageError("В плане нет ни одного плана (video пустой)")
    for i, s in enumerate(plan["video"]):
        p, tag = root / s["src"], f"video[{i}] {s['src']}"
        if not p.exists():
            bad.append(f"{tag}: файла нет")
            continue
        info, sp = probe(p), s.get("speed", 1)
        if s["dur"] * fps < 1.5:
            bad.append(f"{tag}: план короче 2 кадров")
        if not .25 <= sp <= 8:
            bad.append(f"{tag}: speed должна быть 0.25-8")
        elif not info["image"] and s.get("in", 0) + s["dur"] * sp > info["dur"] + .12:
            bad.append(f"{tag}: нужно до {s.get('in', 0) + s['dur'] * sp:.2f} с, а клип длится {info['dur']:.2f} с")
        z = (s.get("zoom") or {}).get("type", "none")
        if z not in ZOOMS:
            bad.append(f"{tag}: нет зума {z}, есть {sorted(ZOOMS)}")
        if s.get("trans") not in TRANS:
            bad.append(f"{tag}: нет перехода {s['trans']}, есть flash, dip, whip")
        if (s.get("speech") or s.get("gain") is not None) and not info["audio"]:
            bad.append(f"{tag}: нужен звук клипа, а в файле его нет")
    for k in ("voice", "music", "sfx"):
        for i, a in enumerate(plan.get(k, [])):
            if not (root / a["src"]).exists():
                bad.append(f"{k}[{i}]: нет файла {a['src']}")
    if bad:
        raise MontageError("В плане ошибки:\n  " + "\n  ".join(bad))
    dur = timeline(plan)["dur"]
    v = sum(x["out"] - x["in"] + x.get("gap", 0) for x in plan.get("voice", []))
    if v > dur + .1:
        raise MontageError(f"Голос {v:.2f} с длиннее картинки {dur:.2f} с: добавь планы или обрежь голос")


def timeline(plan, words=None):
    """Точные кадры планов + слова, пересчитанные на готовое видео."""
    fps, t, f0, segs, out = plan["format"]["fps"], 0.0, 0, [], []
    for s in plan["video"]:
        t += s["dur"]
        f1 = max(f0 + 1, round(t * fps))
        segs.append({**s, "f0": f0, "n": f1 - f0, "t": f0 / fps})
        f0 = f1
    if words:
        t = 0.0
        for v in plan.get("voice", []):
            t += v.get("gap", 0)
            for w in words.get(v["src"], []):
                if v["in"] <= (w["s"] + w["e"]) / 2 < v["out"]:
                    out.append({"w": w["w"], "s": t + max(0, w["s"] - v["in"]), "e": t + min(v["out"], w["e"]) - v["in"]})
            t += v["out"] - v["in"]
        for s in segs:
            if s.get("speech"):
                a, sp = s.get("in", 0), s.get("speed", 1)
                b = a + s["n"] / fps * sp
                for w in words.get(s["src"], []):
                    if a <= (w["s"] + w["e"]) / 2 < b:
                        out.append({"w": w["w"], "s": s["t"] + max(0, w["s"] - a) / sp, "e": s["t"] + (min(b, w["e"]) - a) / sp})
        out.sort(key=lambda w: w["s"])
        fix = {k.lower(): v for k, v in plan.get("captions", {}).get("fix", {}).items()}
        for w in out:
            core = w["w"].strip(".,!?…:;«»\"()—-")
            if core and core.lower() in fix:
                w["w"] = w["w"].replace(core, fix[core.lower()])
        out = [w for w in out if w["w"]]
    return {"segs": segs, "frames": f0, "dur": f0 / fps, "words": out}


# ---------- картинка ----------
def make_lut(src, tgt, strength, out, n=33):
    """LUT, который подтягивает цвет клипа к цвету примера (с ограничениями, чтобы не убить картинку)."""
    g = np.linspace(0, 255, n)
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")     # в .cube быстрее всего меняется красный
    y = .2126 * r + .7152 * gg + .0722 * b
    cb, cr = (b - y) / 1.8556, (r - y) / 1.5748
    k = np.clip(tgt["y_std"] / max(8, src["y_std"]), .75, 1.35)
    piv = src["y"]
    want = piv + np.clip(tgt["y"] - piv, -38, 38)
    # яркость двигаем гаммой: чёрное и белое остаются на месте
    gam = np.log(np.clip(want / 255, .06, .94)) / np.log(np.clip(piv / 255, .06, .94))
    y2 = 255 * np.clip(((y - piv) * k + piv) / 255, 0, 1) ** np.clip(gam, .6, 1.6)
    sat = np.clip((tgt["cb_std"] + tgt["cr_std"] + 2) / (src["cb_std"] + src["cr_std"] + 2), .6, 1.35)
    lum = np.clip(np.minimum(y, 255 - y) / 50, 0, 1)   # чисто чёрное и белое не красим
    cb2 = cb * sat + np.clip(tgt["cb"] - src["cb"] * sat, -9, 9) * lum
    cr2 = cr * sat + np.clip(tgt["cr"] - src["cr"] * sat, -9, 9) * lum
    y2, cb2, cr2 = [a + (c - a) * strength for a, c in ((y, y2), (cb, cb2), (cr, cr2))]
    R, B = y2 + 1.5748 * cr2, y2 + 1.8556 * cb2
    G = (y2 - .2126 * R - .0722 * B) / .7152
    with open(out, "w") as f:
        f.write(f"LUT_3D_SIZE {n}\n")
        np.savetxt(f, np.clip(np.stack([R, G, B], -1) / 255, 0, 1).reshape(-1, 3), fmt="%.5f")


def lut_name(src, tgt, power):
    return hashlib.md5(json.dumps([key(src), tgt, power]).encode()).hexdigest()[:12] + ".cube"


def zoom_filter(z, focus, n, fps, trans):
    """Плавный зум без дрожания: perspective считает доли пикселя, zoompan так не умеет."""
    z = z or {}
    ty, a = z.get("type", "none"), float(z.get("amount", .1))
    X, Y = [str(v) for v in (focus or (.5, .5))]
    p, T = f"(on/{max(1, n - 1)})", f"(on/{fps})"

    def ease(x):
        return f"(1-pow(1-clip({x},0,1),3))"
    at = float(z.get("at", .3))
    Z = {"none": "1", "in": f"1+{a}*{p}", "out": f"1+{a}*(1-{p})", "punch": f"{1 + a}", "pan": f"{1 + a}",
         "snap": f"1+{a}*" + ease(f"({T}-{at})/0.22"),
         "bounce": f"1+{a}*(1-" + ease(T + "/0.35") + ")", "shake": f"{1 + a}"}[ty]
    if ty == "pan":
        X = p if z.get("dir", 1) > 0 else f"(1-{p})"
    if ty == "shake":
        X, Y = f"(0.5+0.4*sin({T}*41)*exp(-{T}*5))", f"(0.5+0.4*cos({T}*53)*exp(-{T}*5))"
    if trans == "whip":
        Z = f"({Z})*(1+0.45*(1-" + ease(T + "/0.24") + "))"
    if Z == "1":
        return ""
    w, h = f"(W/({Z}))", f"(H/({Z}))"
    l, t = f"((W-{w})*{X})", f"((H-{h})*{Y})"
    r, b = f"({l}+{w})", f"({t}+{h})"
    return (f",perspective=x0='{l}':y0='{t}':x1='{r}':y1='{t}':x2='{l}':y2='{b}':x3='{r}':y3='{b}'"
            ":interpolation=linear:sense=source:eval=frame")


def render_seg(root, plan, s, segdir, lutdir, scale):
    F = plan["format"]
    W, H, fps, n = int(F["w"] * scale) // 2 * 2, int(F["h"] * scale) // 2 * 2, F["fps"], s["n"]
    src = Path(root) / s["src"]
    info, sp, look = probe(src), s.get("speed", 1), plan.get("look", {})
    tgt, power = plan.get("grade", {}).get("target"), s.get("grade", plan.get("grade", {}).get("strength", .6))
    body = {k: s.get(k) for k in ("in", "fit", "zoom", "focus", "trans", "speed", "flip", "fade_out")}
    sig = json.dumps([key(src), body, n, W, H, fps, tgt, power, look, encoder()], sort_keys=True)
    out = segdir / (hashlib.md5(sig.encode()).hexdigest()[:16] + ".mp4")
    if out.exists():
        return out
    fx, fy = s.get("focus") or (.5, .5)
    if info["image"]:
        inp, pre = ["-loop", "1", "-framerate", fps, "-t", f"{n / fps + .5:.3f}", "-i", src], ""
    else:
        inp = ["-ss", f"{s.get('in', 0):.4f}", "-t", f"{n / fps * sp + .5:.4f}", "-i", src]
        pre = (HDR if info["hdr"] else "") + f"setpts=(PTS-STARTPTS)/{sp},fps={fps},"
    if s.get("flip"):
        pre += "hflip,"
    cs = "out_color_matrix=bt709:out_range=tv"
    if s.get("fit", "cover") == "blur":
        sw, sh = W // 8 // 2 * 2, H // 8 // 2 * 2
        vf = (f"[0:v]{pre}split[a][b];[a]scale={sw}:{sh}:force_original_aspect_ratio=increase:{cs},crop={sw}:{sh},setsar=1,"
              f"gblur=sigma=6,eq=brightness=-0.08,scale={W}:{H}:flags=bicubic,setsar=1[bg];"
              f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos:{cs},setsar=1[fg];"
              "[bg][fg]overlay=(W-w)/2:(H-h)/2:format=yuv420")
    else:
        vf = (f"[0:v]{pre}scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos:{cs},"
              f"crop={W}:{H}:(iw-ow)*{fx}:(ih-oh)*{fy},setsar=1")
    vf += ",format=yuv420p" + zoom_filter(s.get("zoom"), s.get("focus"), n, fps, s.get("trans"))
    if tgt and power > 0:
        vf += f",lut3d=file={lut_name(src, tgt, power)}:interp=tetrahedral,scale={cs},format=yuv420p"
    if look.get("vignette"):
        vf += f",vignette=angle={.2 + .5 * look['vignette']:.3f}"
    if look.get("grain"):
        vf += f",noise=alls={int(look['grain'])}:allf=t"
    if s.get("trans") == "flash":
        vf += ",fade=t=in:st=0:d=0.14:color=white"
    if s.get("trans") == "dip":
        vf += ",fade=t=in:st=0:d=0.35"
    if s.get("fade_out"):
        vf += f",fade=t=out:st={max(0, n / fps - s['fade_out']):.3f}:d={s['fade_out']}"
    vf += ",tpad=stop_mode=clone:stop=-1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[v]"
    tmp = out.with_suffix(".part.mp4")
    ff("-v", "error", *inp, "-filter_complex", vf, "-map", "[v]", "-an", "-frames:v", n,
       *vcodec(18 if H * W > 4e6 else 15, True), "-bf", "0", "-g", fps, "-pix_fmt", "yuv420p",
       "-video_track_timescale", fps * 1000, tmp, cwd=lutdir)
    tmp.replace(out)
    return out


# ---------- субтитры ----------
def ass_color(c):
    c = c.lstrip("#")
    return f"&H00{c[4:6]}{c[2:4]}{c[0:2]}".upper()


def ass_time(t):
    c = max(0, round(t * 100))
    return f"{c // 360000}:{c // 6000 % 60:02d}:{c // 100 % 60:02d}.{c % 100:02d}"


def ass_safe(s):
    return s.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", "\\N")


def groups(words, c):
    """Слова -> титры: рвём на паузах, точках и по длине."""
    cap, chars, res, cur = c.get("words", 3), c.get("max_chars", 18), [], []
    for w in words:
        if cur and (len(cur) >= cap or w["s"] - cur[-1]["e"] > .45 or cur[-1]["w"][-1] in ".!?…"
                    or sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > chars):
            res.append(cur)
            cur = []
        cur.append(w)
    res += [cur] if cur else []
    for g, n in zip(res, res[1:]):                # предлог уходит к своему слову: «на кухне», а не «свет на»
        if len(g) > 1 and g[-1]["w"].isalpha() and len(g[-1]["w"]) <= 2 and n[0]["s"] - g[-1]["e"] < .45                 and sum(len(x["w"]) + 1 for x in n) + len(g[-1]["w"]) <= chars + 2:
            n.insert(0, g.pop())
        if len(n) == 1 and len(g) >= 4 and n[0]["s"] - g[-1]["e"] < .45 and g[-1]["w"][-1] not in ".!?…":
            k = len(g) - (len(g) + 1) // 2        # одинокое последнее слово: делим строку поровну
            n[:0] = g[-k:]
            del g[-k:]
    return res


def captions(plan, tl, out):
    F, c = plan["format"], plan.get("captions", {})
    k = 1080 / min(F["w"], F["h"])            # размеры титров заданы для 1080 и одинаковы в 4К
    W, H = round(F["w"] * k), round(F["h"] * k)
    fnt, size, up = c.get("font", "Arial Black"), c.get("size", 108), c.get("upper", True)
    col, act = ass_color(c.get("color", "#FFFFFF")), ass_color(c.get("active", "#FFE100"))
    m, box = round(W * .07), c.get("box")

    def style(name, font, size, color, box, outline, ocol, shadow):
        return (f"Style: {name},{font},{size},{color},{color},{ass_color(box) if box else ocol},&H80000000,-1,0,0,0,100,100,0,0,"
                f"{3 if box else 1},{14 if box else outline},{0 if box else shadow},5,{m},{m},0,1\n")
    head = ("[Script Info]\nScriptType: v4.00+\nWrapStyle: 0\nScaledBorderAndShadow: yes\nYCbCr Matrix: TV.709\n"
            f"PlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,"
            "OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,"
            "Alignment,MarginL,MarginR,MarginV,Encoding\n")
    head += style("cap", fnt, size, col, box, c.get("outline", 7), ass_color(c.get("outline_color", "#000000")), c.get("shadow", 2))
    ev = []
    for i, t in enumerate(plan.get("texts", [])):
        head += style(f"t{i}", t.get("font", fnt), t.get("size", 76), ass_color(t.get("color", "#FFFFFF")), t.get("box"), t.get("outline", 7), "&H00000000", t.get("shadow", 0))
        if t.get("text"):
            ev.append(f"Dialogue: 2,{ass_time(t['at'])},{ass_time(t['at'] + t['dur'])},t{i},,0,0,0,,"
                      f"{{\\pos({W // 2},{round(H * t.get('y', .2))})\\fad(0,120)}}{POP if t.get('pop') else ''}{ass_safe(t['text'])}")
    if c.get("on", True) and tl["words"]:
        gs = groups(tl["words"], c)
        y = round(H * c.get("y", .68 if H > W else .88))
        for gi, g in enumerate(gs):
            nxt = gs[gi + 1][0]["s"] if gi + 1 < len(gs) else tl["dur"]
            end = min(g[-1]["e"] + .25, nxt, tl["dur"])
            if nxt - end < .12:
                end = nxt
            txt = [ass_safe(w["w"].upper() if up else w["w"]) for w in g]
            if c.get("strip", True):
                txt = [x.strip(".,;:…—") or x for x in txt]
            fs = min(size, int((W - 2 * m) / max(1, max(map(len, txt)) * (.6 if up else .52))))
            pre = f"{{\\pos({W // 2},{y})\\fs{fs}}}"
            pop = POP if c.get("pop", True) else ""
            lit = c.get("karaoke", True) and len(g) > 1
            parts = g if lit else g[:1]
            for i, w in enumerate(parts):
                a, b = w["s"], parts[i + 1]["s"] if i + 1 < len(parts) else end
                if round(b * 100) <= round(a * 100):
                    continue
                line = " ".join(f"{{\\c{act}&}}{x}{{\\c{col}&}}" if lit and j == i else x for j, x in enumerate(txt))
                if c.get("accent_every") and len(g) == 1 and gi % c["accent_every"] == 0:
                    line = f"{{\\c{act}&}}{line}"
                ev.append(f"Dialogue: 1,{ass_time(a)},{ass_time(b)},cap,,0,0,0,,{pre}{pop if i == 0 else ''}{line}")
    Path(out).write_text(head + "\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n"
                         + "\n".join(ev) + "\n", "utf-8")


# ---------- звук ----------
def mix(root, plan, tl, work):
    root, N = Path(root), round(tl["dur"] * SR)
    A, fps, hop = plan.get("audio", {}), plan["format"]["fps"], SR // 100
    bus = {b: np.memmap(work / f"bus-{b}.f32", np.float32, "w+", shape=(N, 2)) for b in ("voice", "fx", "music")}

    def put(b, x, at, gain=0.0, edge=.006):
        i = round(at * SR)
        x = np.array(x[:max(0, N - i)], np.float32) * np.float32(10 ** (gain / 20))
        if len(x) < 4:
            return
        e = min(len(x) // 2, int(edge * SR))     # микрозатухание: без щелчков на стыках
        r = np.linspace(0, 1, e, dtype=np.float32)[:, None]
        x[:e] *= r
        x[len(x) - e:] *= r[::-1]
        bus[b][i:i + len(x)] += x

    def env(x):
        return np.array([np.sqrt(np.mean(np.square(x[i:i + hop]))) for i in range(0, len(x) // hop * hop, hop)] or [0.0])

    def level(e):
        hot = e[e > max(1e-4, e.max() * .05)]
        return 20 * np.log10(np.sqrt(np.mean(hot ** 2))) if len(hot) else -90.0
    t = 0.0
    for v in plan.get("voice", []):
        t += v.get("gap", 0)
        put("voice", pcm(root / v["src"], SR, 2, v["in"], v["out"] - v["in"]), t)
        t += v["out"] - v["in"]
    for s in tl["segs"]:
        if s.get("speech") or s.get("gain") is not None:
            sp, d = s.get("speed", 1), s["n"] / fps
            x = pcm(root / s["src"], SR, 2, s.get("in", 0), d * sp, sp)[:round(d * SR)]
            put("voice" if s.get("speech") else "fx", x, s["t"], s.get("gain") or 0)
    ev = env(bus["voice"])
    if level(ev) > -70:                          # голос всегда на одном уровне
        g = np.float32(10 ** ((-18 - level(ev)) / 20))
        for i in range(0, N, SR * 20):
            bus["voice"][i:i + SR * 20] *= g
        ev = ev * g
    for x in plan.get("sfx", []):
        y = pcm(root / x["src"], SR, 2)
        pk = np.abs(y).max() if len(y) else 0
        if pk:
            put("fx", y * (.5 / pk), x["at"], x.get("gain", -4), .002)
    ms = plan.get("music", [])
    for i, m in enumerate(ms):
        a = m.get("at", 0)
        stop = m.get("until", ms[i + 1]["at"] if i + 1 < len(ms) else tl["dur"])
        x = pcm(root / m["src"], SR, 2, m.get("in", 0))
        L = round((min(stop, tl["dur"]) - a) * SR)
        if len(x) < SR or L <= 0:
            continue
        x = x * np.float32(10 ** ((-18 - level(env(x))) / 20))
        y, pos, xf = np.zeros((L, 2), np.float32), 0, min(len(x) // 4, SR)
        while pos < L:                            # закольцовка с перекрёстным затуханием
            c = x.copy()
            if pos:
                c[:xf] *= np.linspace(0, 1, xf, dtype=np.float32)[:, None]
            if pos + len(c) < L:
                c[-xf:] *= np.linspace(1, 0, xf, dtype=np.float32)[:, None]
            k = min(len(c), L - pos)
            y[pos:pos + k] += c[:k]
            pos += len(c) - xf
        fo = max(1, min(L // 3, round(m.get("fade_out", 1.2) * SR)))
        y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None] ** 1.5
        put("music", y, a, m.get("gain", 0))
    # приглушение: музыка уходит чуть раньше слова и плавно возвращается
    solo, under = A.get("solo_db", -6), A.get("under_voice_db", -18)
    talk = ev > 10 ** (-40 / 20)
    hold = np.convolve(talk, np.ones(46), "full")[12:12 + len(talk)] > 0      # 0.12 с до и 0.33 с после
    g, cur = np.zeros(len(talk)), under if hold[0] else solo
    for i, v in enumerate(np.where(hold, under, solo)):
        cur += (v - cur) * (.22 if v < cur else .035)
        g[i] = cur
    raw = work / "mix.f32"
    with open(raw, "wb") as f:
        for i in range(0, N, SR * 20):
            j = min(N, i + SR * 20)
            gg = 10 ** (np.interp(np.arange(i, j) / hop, np.arange(len(g)), g) / 20)
            f.write((bus["voice"][i:j] + bus["fx"][i:j] + bus["music"][i:j] * gg[:, None]).astype(np.float32).tobytes())
    bus.clear()
    inp = ["-f", "f32le", "-ar", SR, "-ac", 2, "-i", raw]
    wav, gain = work / "mix.wav", 0.0
    want = A.get("lufs", -14)
    for _ in range(3):                            # лимитер съедает громкость: подгоняем по факту
        _, err = ff(*inp, "-af", f"volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.8:level=0:attack=2:release=60,aresample={SR},ebur128",
                    "-c:a", "pcm_s24le", wav)
        I = re.search(r"I:\s+(-?[\d.]+) LUFS", err[err.rfind("Summary:"):])
        lu = float(I[1]) if I else -70.0
        if lu < -60 or abs(want - lu) < .4:
            break
        gain = float(np.clip(gain + want - lu, -24, 24))
    for p in [raw, *work.glob("bus-*.f32")]:
        try:
            p.unlink()
        except OSError:
            pass
    return wav


# ---------- сборка ----------
def check_chapters(ch, dur):
    if not ch:
        return
    at = [c["at"] for c in ch] + [dur]
    e = []
    if at[0] != 0:
        e.append("первая глава должна быть с 0:00")
    if len(ch) < 3:
        e.append("YouTube показывает главы, только если их 3 и больше")
    if any(b - a < 10 for a, b in zip(at, at[1:])):
        e.append("каждая глава должна длиться от 10 секунд")
    if e:
        raise MontageError("Главы: " + "; ".join(e))


def publish_text(plan):
    m = plan.get("meta", {})
    s = f"НАЗВАНИЕ\n{m.get('title', '')}\n\nОПИСАНИЕ\n{m.get('description', '')}\n"
    if plan.get("chapters"):
        s += "\n" + "\n".join(f"{tc(c['at'])} {c['title']}" for c in plan["chapters"]) + "\n"
    return s + f"\nТЕГИ\n{', '.join(m.get('tags', []))}\n"


def render(root, plan, words, work, out, preview=False):
    root, work, out = Path(root), Path(work), Path(out)
    validate(root, plan)
    tl, F = timeline(plan, words), plan["format"]
    check_chapters(plan.get("chapters"), tl["dur"])
    scale = min(1, 540 / min(F["w"], F["h"])) if preview else 1
    px = F["w"] * F["h"] * scale ** 2
    segdir, lutdir, fontdir = work / "segs", work / "lut", work / "fonts"
    for d in (segdir, lutdir, fontdir):
        d.mkdir(parents=True, exist_ok=True)
    need = tl["dur"] * px / 2.07e6 * 8e6 + 2e9       # запас: планы + финал, около 64 Мбит/с на 1080p
    if shutil.disk_usage(work).free < need:
        raise MontageError(f"Мало места на диске: нужно около {need / 1e9:.0f} ГБ")
    tgt = plan.get("grade", {}).get("target")
    if tgt:
        for src, p in {(s["src"], s.get("grade", plan["grade"].get("strength", .6))) for s in tl["segs"]}:
            f = lutdir / lut_name(root / src, tgt, p)
            if p > 0 and not f.exists():
                make_lut(visual(root / src, work / "cache")["color"], tgt, p, f)
    log(f"Рендер: {len(tl['segs'])} планов, {tl['dur']:.1f} с, {int(F['w'] * scale)}x{int(F['h'] * scale)}, {F['fps']} к/с, {encoder()}")
    uniq, res = {}, [None] * len(tl["segs"])
    for i, s in enumerate(tl["segs"]):                # одинаковые планы считаем один раз
        uniq.setdefault(json.dumps({k: v for k, v in s.items() if k not in ("t", "f0")}, sort_keys=True), []).append(i)
    with ThreadPoolExecutor(2 if px > 4e6 else 4) as ex:
        fs = {ex.submit(render_seg, root, plan, tl["segs"][ii[0]], segdir, lutdir, scale): ii for ii in uniq.values()}
        try:
            for k, f in enumerate(as_completed(fs), 1):
                for i in fs[f]:
                    res[i] = f.result()
                if k % 20 == 0 or k == len(fs):
                    log(f"  планы {k}/{len(fs)}")
        except BaseException:
            ex.shutdown(cancel_futures=True)
            raise
    (work / "list.txt").write_text("".join(f"file 'segs/{p.name}'\n" for p in res), "utf-8")
    log("Звук и титры")
    wav = mix(root, plan, tl, work)
    captions(plan, tl, work / "caps.ass")
    for f in files(root / D_FONTS, {".ttf", ".otf"}):
        if not (fontdir / f.name).exists():
            shutil.copy(f, fontdir / f.name)
    args, mp = ["-f", "concat", "-safe", "0", "-i", "list.txt", "-i", wav.name], []
    if plan.get("chapters"):
        at = [c["at"] for c in plan["chapters"]] + [tl["dur"]]
        (work / "chapters.txt").write_text(";FFMETADATA1\n" + "".join(
            f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(a * 1000)}\nEND={int(b * 1000)}\ntitle="
            + re.sub(r"([=;#\\\n])", r"\\\1", c["title"]) + "\n" for a, b, c in zip(at, at[1:], plan["chapters"])), "utf-8")
        args, mp = args + ["-i", "chapters.txt"], ["-map_chapters", "2"]
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = work / "final.part.mp4"
    log("Финальная сборка")
    ff("-v", "error", *args, "-map", "0:v", "-map", "1:a", *mp, "-vf", "ass=caps.ass:fontsdir=fonts", "-frames:v", tl["frames"],
       *vcodec(26 if preview else 19, preview), "-pix_fmt", "yuv420p", "-r", F["fps"], "-g", F["fps"] * 2,
       "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
       "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", tmp.name, cwd=work)
    shutil.move(str(tmp), str(out))
    if not preview:
        out.with_name(out.stem + " — название и описание.txt").write_text(publish_text(plan), "utf-8-sig")
