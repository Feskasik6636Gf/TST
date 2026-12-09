"""Разбор: темп, цвет, зумы, звук примера; речь, моменты и обзорные листы клипов."""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from common import *


def ycc(rgb):
    r, g, b = [rgb[..., i].astype(np.float32) for i in range(3)]
    y = .2126 * r + .7152 * g + .0722 * b
    return y, (b - y) / 1.8556, (r - y) / 1.5748


def visual(path, cache):
    """Склейки, движение по полсекунды, статистика цвета."""
    out = Path(cache) / f"vis-{key(path)}.json"
    if out.exists():
        return jload(out)
    info = probe(path)
    fps = 1 if info["image"] else min(30, info["fps"] or 30)
    diff, stats, prev = [], [], None
    step = max(1, round(fps / 2))
    for i, f in enumerate(frames(path, fps)):
        if prev is not None:
            diff.append(float(np.abs(f.astype(np.int16) - prev).mean()))
        prev = f.astype(np.int16)
        if i % step == 0:
            y, cb, cr = ycc(f)
            stats.append([y.mean(), y.std(), cb.mean(), cb.std(), cr.mean(), cr.std(),
                          np.percentile(y, 2), np.percentile(y, 98)])
    d = np.array(diff or [0.0])
    k = max(3, round(fps * .4))
    cuts = []
    for i, v in enumerate(d):
        if v < 12:
            continue
        near = np.r_[d[max(0, i - k):i], d[i + 1:i + 1 + k]]
        if len(near) and v > 3.0 * np.median(near) + 4 and v >= near.max() * .8:
            t = (i + 1) / fps
            if not cuts or t - cuts[-1] > .17:
                cuts.append(round(t, 3))
    half = max(1, round(fps / 2))
    clean = d.copy()
    for c in cuts:
        j = round(c * fps) - 1
        clean[max(0, j - 1):j + 2] = np.median(d)
    motion = [round(float(clean[i:i + half].mean()), 2) for i in range(0, len(clean), half)]
    st = np.array([s for s in stats if s[0] > 8] or stats or [[128, 50, 0, 10, 0, 10, 5, 250]]).mean(0)
    names = ["y", "y_std", "cb", "cb_std", "cr", "cr_std", "black", "white"]
    r = {"cuts": cuts, "motion": motion, "color": {n: round(float(v), 2) for n, v in zip(names, st)}}
    jsave(out, r)
    return r


def font(size):
    for f in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def sheet(path, times, out, cols=6, w=240):
    """Обзорный лист кадров с таймкодами: Клод смотрит его глазами."""
    info = probe(path)
    ims = []
    for t in times:
        f = next(frames(path, 30, w, None if info["image"] else min(t, max(0, info["dur"] - .1)),
                        None if info["image"] else 1), None)
        if f is None:
            continue
        im = Image.fromarray(f).convert("RGB")
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 62, 19], fill=(0, 0, 0))
        d.text((3, 1), f"{t:.1f}s", fill=(255, 230, 0), font=font(15))
        ims.append(im)
    if not ims:
        return None
    W, H = ims[0].size
    S = Image.new("RGB", (cols * W, math.ceil(len(ims) / cols) * H))
    for i, im in enumerate(ims):
        S.paste(im, (i % cols * W, i // cols * H))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    S.save(out, quality=86)
    return str(out)


def beats(path, t0=0, dur=240):
    """Темп и сетка долей музыки."""
    sr, hop, n = 22050, 512, 1024
    x = pcm(path, sr, 1, t0, dur)
    if len(x) < sr * 4:
        return None
    m = (len(x) - n) // hop
    win = np.hanning(n)
    S = np.log1p(50 * np.abs(np.fft.rfft(np.stack([x[i * hop:i * hop + n] * win for i in range(m)]), axis=1)))
    on = np.maximum(0, np.diff(S, axis=0)).sum(1)
    on = np.maximum(0, on - np.convolve(on, np.ones(43) / 43, "same"))
    if on.std() < 1e-6:
        return None
    fr = sr / hop
    size = 1 << (2 * len(on)).bit_length()
    ac = np.fft.irfft(np.abs(np.fft.rfft(on, size)) ** 2)[:len(on)]
    best = (0, 0, 0)
    for bpm in np.arange(70, 180, .25):
        lag = fr * 60 / bpm
        sc = sum(np.interp(lag * k, np.arange(len(ac)), ac) for k in (1, 2, 4)) * math.exp(-.5 * (math.log2(bpm / 120) / .9) ** 2)
        if sc > best[0]:
            best = (sc, bpm, lag)
    _, bpm, lag = best
    idx = np.arange(len(on))
    offs = np.linspace(0, lag, 24, endpoint=False)
    ph = max(offs, key=lambda o: np.interp(np.arange(o, len(on), lag), idx, on).sum())
    # подтягиваем каждую долю к реальному удару, чтобы сетка не уплывала
    t, g = ph, []
    while t < len(on):
        a, b = int(max(0, t - lag * .12)), int(min(len(on), t + lag * .12 + 1))
        if b > a and on[a:b].max() > on.mean() + on.std():
            t = .6 * t + .4 * (a + int(on[a:b].argmax()))
        g.append(round((t + 1) / fr + t0, 3))
        t += lag
    return {"bpm": round(float(bpm), 1), "beats": g}


def zooms(path, cuts, dur, limit=36):
    """Насколько план наезжает/отъезжает от начала до конца."""
    try:
        import cv2
    except ImportError:
        return None
    edges = [0, *cuts, dur]
    shots = [(a, b) for a, b in zip(edges, edges[1:]) if b - a > .5]
    if len(shots) > limit:
        shots = [shots[int(i)] for i in np.linspace(0, len(shots) - 1, limit)]
    orb, bf, res = cv2.ORB_create(600), cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True), []
    for a, b in shots:
        g = [next(frames(path, 30, 360, t, 1), None) for t in (a + .1, b - .15)]
        if any(x is None for x in g):
            continue
        (k1, d1), (k2, d2) = [orb.detectAndCompute(cv2.cvtColor(x, cv2.COLOR_RGB2GRAY), None) for x in g]
        if d1 is None or d2 is None:
            continue
        m = bf.match(d1, d2)
        if len(m) < 25:
            continue
        M, inl = cv2.estimateAffinePartial2D(np.float32([k1[i.queryIdx].pt for i in m]),
                                             np.float32([k2[i.trainIdx].pt for i in m]), ransacReprojThreshold=3)
        if M is None or inl.sum() < 18 or inl.mean() < .3:
            continue
        s = math.hypot(M[0, 0], M[1, 0])
        if .5 < s < 2:
            res.append((s, b - a))
    if len(res) < 3:
        return None
    s = np.array([r[0] for r in res])
    amt = np.abs(s - 1)
    z = amt > .025
    return {"measured_shots": len(res), "share": round(float(z.mean()), 2), "in_share": round(float((s > 1.025).mean()), 2),
            "amount": round(float(np.median(amt[z])), 3) if z.any() else 0.0}


def loudness(path):
    _, err = ff("-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-")
    tail = err[err.rfind("Summary:"):]
    I = re.search(r"I:\s+(-?[\d.]+) LUFS", tail)
    P = re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
    return {"lufs": float(I[1]) if I else None, "peak": float(P[1]) if P else None}


def reference(path, work, lang=None, tag="ref"):
    path, work = Path(path), Path(work)
    info = probe(path)
    if not info["video"] or info["image"]:
        raise MontageError("Пример должен быть видео")
    log(f"Разбираю: {path.name} ({info['dur']:.1f} с, {info['w']}x{info['h']})")
    vis = visual(path, work / "cache")
    dur, cuts = info["dur"], vis["cuts"]
    edges = np.array([0, *cuts, dur])
    L = np.diff(edges)
    hook = [b - a for a, b in zip(edges, edges[1:]) if a < 3]
    W = transcribe(path, work / "cache", lang)
    words = W["words"]
    vert = info["h"] > info["w"]
    st = {"source": path.name, "duration": round(dur, 2),
          "format": "short" if vert else "long", "fps": 60 if info["fps"] > 50 else 30,
          "pace": {"cuts_per_min": round(len(cuts) / dur * 60, 1), "hook_shot": round(float(np.mean(hook)), 2),
                   "median": round(float(np.median(L)), 2), "p25": round(float(np.percentile(L, 25)), 2),
                   "p75": round(float(np.percentile(L, 75)), 2)},
          "motion": round(float(np.median(vis["motion"])), 2),   # сколько картинка движется внутри планов
          "color": vis["color"]}
    z = zooms(path, cuts, dur)
    if z:
        st["zoom"] = z
    au = {}
    if info["audio"]:
        au.update(loudness(path))
        x = pcm(path)
        db = rms_db(x, 16000)
        if len(words) > 8:
            mask = np.zeros(len(db), bool)
            for w in words:
                mask[int(w["s"] * 100):int(w["e"] * 100) + 1] = True
            gaps = [b["s"] - a["e"] for a, b in zip(words, words[1:])]
            span = words[-1]["e"] - words[0]["s"]
            au["speech"] = True
            au["words_per_sec"] = round(len(words) / max(1, span), 2)
            au["max_pause"] = round(float(np.clip(np.percentile(gaps, 95), .12, .8)), 2)
            # тишина между словами = уровень музыки под голосом
            if (~mask).sum() > 30:
                rel = float(np.median(db[~mask]) - np.percentile(db[mask], 70))
                au["music_under_voice_db"] = round(float(np.clip(rel, -34, -8)), 1)
                au["has_background"] = rel > -38
        else:
            au["speech"] = False
            b = beats(path, 0, min(dur, 240))
            if b and len(cuts) > 4:
                g = np.array(b["beats"])
                near = np.mean([np.abs(g - c).min() < .07 for c in cuts])
                au.update(bpm=b["bpm"], cuts_on_beat=round(float(near), 2), chance_on_beat=round(min(1, .14 * b["bpm"] / 60), 2))
    st["audio"] = au
    sh = work / "look"
    looks = {"hook": sheet(path, np.arange(0, min(dur, 4), .34), sh / f"{tag}-hook.jpg", 6, 300)}
    mids = [(a + b) / 2 for a, b in zip(edges, edges[1:])]
    if len(mids) < 12:
        mids = list(np.linspace(.2, dur - .2, 18))
    if len(mids) > 36:
        mids = [mids[int(i)] for i in np.linspace(0, len(mids) - 1, 36)]
    looks["shots"] = sheet(path, mids, sh / f"{tag}-shots.jpg", 6, 240)
    if words:
        pick = [words[int(i)] for i in np.linspace(0, len(words) - 1, min(6, len(words)))]
        looks["captions"] = sheet(path, [(w["s"] + w["e"]) / 2 for w in pick], sh / f"{tag}-captions.jpg", 3, 480)
    st["look_at"] = looks
    st["transcript"] = " ".join(w["w"] for w in words)[:6000]
    return st


def fetch(url, folder, limit=600):
    """Ролик по ссылке (YouTube, TikTok, Instagram) -> файл для разбора + сведения о нём."""
    if not re.match(r"https?://", url):
        raise MontageError("Нужна ссылка, которая начинается с http")
    try:
        import yt_dlp
    except ImportError:
        raise MontageError("Для ссылок нужен yt-dlp: `python -m pip install -U yt-dlp`")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    opt = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True, "socket_timeout": 20}
    try:
        with yt_dlp.YoutubeDL({**opt, "extract_flat": "in_playlist", "playlistend": 1}) as y:
            i = y.extract_info(url, download=False)
        if i.get("_type") == "playlist":
            raise MontageError("Это канал или плейлист. Нужна ссылка на один ролик")
        if i.get("is_live"):
            raise MontageError("Это прямой эфир, его не разобрать")
        dur = i.get("duration") or 0
        out = folder / f"{re.sub(r'[^0-9A-Za-z_-]', '', str(i['id']))}.mp4"
        if not out.exists():
            log(f"Скачиваю: {i.get('title')} ({tc(dur)})")
            opt.update(outtmpl=str(out.with_suffix("")) + ".%(ext)s", merge_output_format="mp4",
                       format_sort=["res:720", "vcodec:h264", "acodec:aac"], postprocessors=[{"key": "FFmpegVideoRemuxer", "preferedformat": "mp4"}])
            if dur > limit * 1.5:
                log(f"  ролик длинный, беру первые {limit // 60} минут")
                opt["download_ranges"] = yt_dlp.utils.download_range_func(None, [(0, limit)])
            with yt_dlp.YoutubeDL(opt) as y:
                y.download([url])
    except yt_dlp.utils.DownloadError as e:
        raise MontageError(f"Не скачалось: {str(e)[-300:]}\nОбнови: `python -m pip install -U yt-dlp`. Не помогло: положи ролик файлом в «{D_REF}»")
    if not out.exists():
        raise MontageError(f"Ролик не сохранился. Положи его файлом в «{D_REF}»")
    meta = {"url": url, **{k: i.get(k) for k in ("title", "channel", "duration", "view_count", "like_count", "upload_date", "tags")},
            "description": (i.get("description") or "")[:800]}
    return out, meta


def compare(a, b):
    """Таблица «пример / наш»: числа, по которым видно, похоже или нет."""
    def g(d, *k):
        for x in k:
            d = d.get(x) if isinstance(d, dict) else None
        return d
    rows = [("длина, с", "duration"), ("склеек в минуту", "pace", "cuts_per_min"), ("план в первые 3 с", "pace", "hook_shot"),
            ("средний план, с", "pace", "median"), ("движение внутри планов", "motion"), ("доля планов с наездом", "zoom", "share"),
            ("слов в секунду", "audio", "words_per_sec"), ("пауза не длиннее, с", "audio", "max_pause"),
            ("фон под голосом, дБ", "audio", "music_under_voice_db"), ("громкость, LUFS", "audio", "lufs"),
            ("яркость", "color", "y"), ("контраст", "color", "y_std")]
    out = ["| | пример | наш | |", "|---|---|---|---|"]
    for n, *k in rows:
        x, y = g(a, *k), g(b, *k)
        if x is None and y is None:
            continue
        far = ""
        if x is None or y is None:
            far = "нет данных"
        elif n.startswith(("громк", "фон")):
            far = "расходится" if abs(x - y) > 4 else ""
        elif n != "длина, с" and abs(x - y) > max(.3 * abs(x), .1):
            far = "расходится"
        out.append(f"| {n} | {'-' if x is None else x} | {'-' if y is None else y} | {far} |")
    return "\n".join(out)


def scan(root, work, lang=None):
    """Каталог всего материала в папке."""
    root, work = Path(root), Path(work)
    idx = {"media": {}, "voice": [], "music": [], "sfx": []}
    for f in files(root / D_CLIPS, VIDEO | IMAGE):
        rel = f.relative_to(root).as_posix()
        info = dict(probe(f))
        if not info["video"]:
            log(f"  пропускаю {rel}: нет картинки")
            continue
        log("Клип:", rel)
        vis = visual(f, work / "cache")
        m = {**info, **vis, "words": []}
        if not info["image"]:
            if info["audio"]:
                m["words"] = transcribe(f, work / "cache", lang)["words"]
                db = rms_db(pcm(f), 16000, .5)
                m["loud"] = [round(float(v), 1) for v in db]
            n = int(np.clip(info["dur"] / .6, 12, 36))
            m["sheet"] = sheet(f, np.linspace(.1, max(.2, info["dur"] - .2), n), work / "look" / f"clip-{key(f)}.jpg")
        else:
            m["sheet"] = str(f)
        m["speech"] = len(m["words"]) > 5 and len(m["words"]) / max(1, info["dur"]) > .35
        idx["media"][rel] = m
    for f in files(root / D_VOICE, AUDIO | VIDEO):
        rel = f.relative_to(root).as_posix()
        log("Озвучка:", rel)
        idx["voice"].append({"src": rel, "dur": probe(f)["dur"], "words": transcribe(f, work / "cache", lang)["words"]})
    for f in files(root / D_MUSIC, AUDIO | VIDEO):
        idx["music"].append({"src": f.relative_to(root).as_posix(), "dur": probe(f)["dur"], **(beats(f) or {})})
    for f in files(root / D_SFX, AUDIO):
        idx["sfx"].append({"src": f.relative_to(root).as_posix(), "dur": probe(f)["dur"]})
    return idx


def speech_spans(path, words, max_pause, t0=0.0, t1=None, pad=(.06, .12)):
    """Куски речи без длинных пауз. Слова не режем: границы только между ними."""
    ws = [w for w in words if w["e"] > t0 and (t1 is None or w["s"] < t1)]
    if not ws:
        return []
    db = rms_db(pcm(path), 16000)
    loud, floor = np.percentile(db, 90), np.percentile(db, 8)
    sep = loud - floor > 18           # тишина правда тихая: можно верить громкости
    thr = max(loud - 30, floor + 7)
    end = min(len(db) / 100, t1 or 1e9)
    spans, a = [], max(t0, ws[0]["s"] - pad[0] - .04)
    for p, n in zip(ws, ws[1:]):
        lo, hi = (p["s"] + p["e"]) / 2, (n["s"] + n["e"]) / 2
        g = None
        if sep:
            q = np.r_[False, db[int(lo * 100):int(hi * 100)] < thr, False].astype(np.int8)
            e = np.diff(q)
            runs = list(zip(np.where(e == 1)[0], np.where(e == -1)[0]))
            if runs:
                i, j = max(runs, key=lambda r: r[1] - r[0])
                g = (lo + i / 100, lo + j / 100)
        else:
            g = (p["e"], n["s"])
        if g and g[1] - g[0] > max(max_pause, pad[0] + pad[1] + .04):
            spans.append((round(a, 3), round(g[0] + pad[1], 3)))
            a = g[1] - pad[0]
    spans.append((round(a, 3), round(min(end, ws[-1]["e"] + pad[1] + .1), 3)))
    return spans
