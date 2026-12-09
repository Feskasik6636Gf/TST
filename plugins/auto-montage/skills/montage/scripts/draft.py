"""Черновой план монтажа. Клод потом правит plan.json: хук, порядок, смысл."""
import random
from pathlib import Path

import numpy as np

from analyze import speech_spans
from common import *


def merge(a, b):
    r = dict(a)
    for k, v in b.items():
        r[k] = merge(r[k], v) if isinstance(v, dict) and isinstance(r.get(k), dict) else v
    return r


def build_style(niche, ref):
    """Ниша даёт основу, замеры примера её перекрывают."""
    s = dict(niche)
    if not ref:
        return s
    s = merge(s, {k: ref[k] for k in ("pace", "color", "format", "fps", "duration") if k in ref})
    s["from_ref"] = ref["source"]
    z, a = ref.get("zoom"), ref["audio"]
    if z:
        s["zoom"] = merge(s.get("zoom", {}), {"share": z["share"], **({"amount": min(.3, z["amount"])} if z["amount"] else {})})
    au = {}
    if a.get("max_pause"):
        au["max_pause"] = a["max_pause"]
    if a.get("has_background"):
        au["under_voice_db"] = a["music_under_voice_db"]
    if a.get("cuts_on_beat") is not None:
        au["on_beat"] = a["cuts_on_beat"] > a["chance_on_beat"] + .2
    s["audio"] = merge(s.get("audio", {}), au)
    for k in ("captions", "hook_text", "look", "notes"):   # вписал Клод, посмотрев на кадры
        if k in ref:
            s[k] = merge(s.get(k, {}), ref[k]) if isinstance(ref[k], dict) else ref[k]
    return s


class Shots:
    def __init__(self, st, seed):
        self.p, self.r, self.z = st["pace"], random.Random(seed), st.get("zoom", {})
        self.n = 0

    def length(self, t):
        if t < 3:
            return max(.4, min(3.5, self.p["hook_shot"]))
        lo, m, hi = self.p["p25"], self.p["median"], self.p["p75"]
        return max(.35, self.r.triangular(min(lo, m), max(hi, m) + .01, m))

    def zoom(self, still=False, talk=False):
        self.n += 1
        a = self.z.get("amount", .1)
        if talk:      # говорящий: крупность меняется на склейке
            return {"type": "punch", "amount": round(max(.1, a), 3)} if self.n % 2 == 0 else {"type": "none"}
        if still or self.r.random() < self.z.get("share", .4):
            kinds = ["in", "out", "in", "pan"] if still else self.z.get("kinds", ["in", "in", "out"])
            return {"type": kinds[self.n % len(kinds)], "amount": round(max(.07, a) if still else a, 3)}
        return {"type": "none"}


def window(m, dur, used, want):
    """Лучший ещё не взятый кусок клипа: движение + всплески звука."""
    if m["dur"] <= dur + .1:
        return 0.0
    mot = np.array(m["motion"] or [0.0])
    sc = (mot - mot.mean()) / (mot.std() + 1e-6)
    if m.get("loud"):
        l = np.interp(np.arange(len(mot)), np.arange(len(m["loud"])), m["loud"])
        sc = sc + .8 * (l - np.median(l)) / (l.std() + 1e-6)
    best, bt = -1e9, 0.0
    for t in np.arange(.05, m["dur"] - dur - .05, .25):
        if any(t < b and t + dur > a for a, b in used):
            continue
        part = sc[int(t * 2):int((t + dur) * 2) + 1]
        s = float(part.mean()) if len(part) else 0.0
        s -= 3 * sum(t - .05 < c < t + dur + .05 for c in m["cuts"])
        if want is not None:
            s -= abs(t - want) / max(1, m["dur"]) * 2.5
        if s > best:
            best, bt = s, float(t)
    if best == -1e9:                       # всё занято: берём заново
        used.clear()
        return max(0.0, min(m["dur"] - dur - .05, want or 0))
    return bt


def fit_for(m, W, H, st):
    ar, A = m["w"] / m["h"], W / H
    keep = min(ar / A, A / ar)             # сколько кадра останется при обрезке
    if ar < A:                             # вертикальное в горизонтальный кадр: обрезка съест почти всё
        return "cover" if keep > .7 else "blur"
    return "cover" if keep > .55 or (keep > .3 and st.get("crop_wide", True)) else "blur"


def make(root, idx, st, fmt, uhd=False, target=None, seed=1):
    root = Path(root)
    W, H = (1080, 1920) if fmt == "short" else (1920, 1080)
    if uhd:
        W, H = W * 2, H * 2
    fps = st.get("fps", 30)
    media = idx["media"]
    if not media:
        raise MontageError(f"В папке «{D_CLIPS}» пусто: положи туда клипы или картинки")
    sh = Shots(st, seed)
    au = st.get("audio", {})

    def q(t):
        return round(t * fps) / fps

    plan = {"format": {"w": W, "h": H, "fps": fps}, "video": [], "voice": [], "music": [], "sfx": [], "texts": [],
            "captions": merge({"on": True}, st.get("captions", {})), "chapters": [],
            "grade": {"target": st.get("color"), "strength": st.get("grade_strength", .8)}, "look": st.get("look", {}),
            "audio": {"under_voice_db": au.get("under_voice_db", -18), "solo_db": au.get("solo_db", -6), "lufs": -14},
            "meta": {"title": "", "description": "", "tags": []}}
    maxp = au.get("max_pause", .3)
    names = list(media)
    talkers = [k for k in names if media[k]["speech"]]
    used = {}

    def visual_seg(k, dur, want):
        m = media[k]
        seg = {"src": k, "in": 0.0, "dur": round(dur, 4), "fit": fit_for(m, W, H, st), "zoom": sh.zoom(m["image"])}
        if not m["image"]:
            seg["in"] = round(window(m, dur, used.setdefault(k, []), want), 3)
            if m["dur"] < dur:
                seg["speed"] = round(max(.5, m["dur"] / dur), 3)
            used[k].append((seg["in"], seg["in"] + dur))
        return seg

    if idx["voice"]:
        plan["mode"] = "voiceover"
        marks, t = [], 0.0                 # начала слов на таймлайне
        for v in idx["voice"]:
            spans = speech_spans(root / v["src"], v["words"], maxp) if v["words"] else [(0, v["dur"])]
            for a, b in spans:
                plan["voice"].append({"src": v["src"], "in": a, "out": b})
                ws = [w for w in v["words"] if a <= (w["s"] + w["e"]) / 2 < b]
                # второе число: штраф за склейку посреди фразы
                marks += [(t + w["s"] - a, 0 if not i or ws[i - 1]["w"][-1] in ".!?…" else .15 if ws[i - 1]["w"][-1] in ",;:—" else .45)
                          for i, w in enumerate(ws)]
                t += b - a
        T = t + .4
        marks = np.array(marks or [(0.0, 0.0)])
        med = st["pace"]["median"]
        k = 1.0
        if all(media[n]["image"] for n in names):   # картинок больше, чем планов: ускоряемся, чтобы показать все
            k = min(1.0, max(T / len(names) / med, 1.2 / med))
        cuts, t = [0.0], 0.0
        while True:
            d = sh.length(t) * k
            near = marks[(marks[:, 0] > t + d * .5) & (marks[:, 0] < t + d * 1.5)]
            t = q(float(near[(np.abs(near[:, 0] - t - d) / d + near[:, 1]).argmin(), 0]) if len(near) else t + d)
            if t > T - .5 * min(med, 1.5):
                break
            cuts.append(t)
        cuts.append(int(np.ceil(T * fps)) / fps)
        S = len(cuts) - 1
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            j = i * len(names) / S
            n = names[int(j)]
            plan["video"].append(visual_seg(n, b - a, (j % 1) * media[n]["dur"]))
    elif talkers:
        plan["mode"] = "talking"
        lim = max(1.6, st["pace"]["p75"])
        for k in talkers:
            m = media[k]
            for a, b in speech_spans(root / k, m["words"], maxp):
                while b - a > lim * 1.5:        # длинный кусок делим между словами сменой крупности
                    ws = [w["s"] - .03 for w in m["words"] if a + .6 < w["s"] < b - .6]
                    if not ws:
                        break
                    d = q(min(ws, key=lambda x: abs(x - a - lim)) - a)
                    plan["video"].append({"src": k, "in": round(a, 3), "dur": round(d, 4), "speech": True})
                    a += d
                d = min(int(np.ceil((b - a) * fps)), int((m["dur"] - a) * fps)) / fps
                if d > .15:
                    plan["video"].append({"src": k, "in": round(a, 3), "dur": round(d, 4), "speech": True})
        for s in plan["video"]:
            s.update(fit=fit_for(media[s["src"]], W, H, st), zoom=sh.zoom(talk=True), focus=[.5, .38])
        rest = [k for k in names if k not in talkers]
        if rest:
            plan["b_roll_unused"] = rest    # Клод расставит перебивки по смыслу
    else:
        plan["mode"] = "action"
        T = target or min(st.get("duration") or 30, 60 if fmt == "short" else 3600)
        T = min(T, max(3, sum(m["dur"] or 3 for m in media.values()) * .9))
        g = np.array(idx["music"][0].get("beats", [])) if idx["music"] else np.array([])
        g = g - g[0] if len(g) else g
        cuts, t = [0.0], 0.0
        while t < T - .3:
            d = sh.length(t)
            near = g[(g > t + d * .6) & (g < t + d * 1.5)] if au.get("on_beat", True) and len(g) else []
            t = q(float(near[np.abs(near - t - d).argmin()]) if len(near) else t + d)
            t = q(T) if t > T - .3 else t      # последний план заканчивается ровно в нужную секунду
            cuts.append(t)
        S = len(cuts) - 1
        w = np.array([m["dur"] or 3 for m in media.values()]) ** .5
        edge = np.cumsum(w) / w.sum()
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            j = int(np.searchsorted(edge, (i + .5) / S)) if S > len(names) else int(i * len(names) / S)
            n = names[min(j, len(names) - 1)]
            seg = visual_seg(n, b - a, None)
            if not media[n]["image"] and media[n]["audio"]:
                seg["gain"] = -8 if idx["music"] else 0
            plan["video"].append(seg)
    if not plan["video"]:
        raise MontageError("Не из чего собрать план: в клипах нет ни речи, ни движения")
    if idx["music"]:
        m = idx["music"][0]
        plan["music"] = [{"src": m["src"], "at": 0, "in": (m.get("beats") or [0])[0] if plan["mode"] == "action" else 0}]
    h = dict(st.get("hook_text", {}))
    if h.pop("on", False):
        plan["texts"].append({"text": "", "at": 0, "dur": 2.5, **h})
    tr = st.get("transition")
    if tr:
        for i, s in enumerate(plan["video"]):
            if i and i % tr.get("every", 6) == 0:
                s["trans"] = tr["type"]
    return plan
