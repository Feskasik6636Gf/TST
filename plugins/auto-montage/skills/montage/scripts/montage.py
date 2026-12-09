#!/usr/bin/env python3
"""Автомонтаж. Порядок: doctor, init, ref, scan, draft, timeline, render --preview, render, clean."""
import argparse
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))
for s in (sys.stdout, sys.stderr):
    s.reconfigure(encoding="utf-8", errors="replace")


def doctor():
    ok = True
    for b in ("ffmpeg", "ffprobe"):
        f = shutil.which(b)
        ok &= bool(f)
        print("есть " if f else "НЕТ  ", b)
    for m, p in (("numpy", "numpy"), ("PIL", "pillow"), ("faster_whisper", "faster-whisper"), ("cv2", "opencv-python-headless"), ("yt_dlp", "yt-dlp")):
        f = importlib.util.find_spec(m) is not None
        ok &= f
        print("есть " if f else "НЕТ  ", p)
    if ok:
        from common import encoder, ff
        flt, _ = ff("-filters")
        for f in ("ass", "perspective", "lut3d", "zscale", "alimiter"):
            if f" {f} " not in flt:
                ok = False
                print("НЕТ   фильтр ffmpeg", f, "(нужна полная сборка ffmpeg)")
        print("кодер:", encoder())
        if shutil.which("nvidia-smi"):
            print("Речь распознаётся быстрее и точнее на видеокарте. Если scan пишет «видеокарта не подошла»: "
                  "`python -m pip install nvidia-cublas-cu12 nvidia-cudnn-cu12` (по желанию, около 1 ГБ)")
    print("ВСЁ ГОТОВО" if ok else "Чего-то не хватает. ffmpeg: Windows `winget install Gyan.FFmpeg`, Mac `brew install ffmpeg`. "
          "Библиотеки: `python -m pip install numpy pillow faster-whisper opencv-python-headless yt-dlp`")
    return 0 if ok else 1


def phrases(words):
    out, cur = [], []
    for w in words:
        if cur and (w["s"] - cur[-1]["e"] > .6 or cur[-1]["w"][-1] in ".!?…" or len(cur) > 24):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return "\n".join(f"  {g[0]['s']:.2f}-{g[-1]['e']:.2f} {' '.join(w['w'] for w in g)}" for g in out)


def qa(plan, tl, out, work, ref, preview):
    """Проверка готового файла по факту, а не по плану."""
    import numpy as np
    from analyze import loudness, sheet, visual
    from common import ff, probe, tc
    p, bad, F = probe(out), [], plan["format"]
    err = ff("-i", out, "-vf", "blackdetect=d=0.4:pix_th=0.06,freezedetect=n=0.0005:d=3", "-an", "-f", "null", "-")[1]
    lo = loudness(out)
    print(f"\nПРОВЕРКА {out.name}: {p['dur']:.2f} с, {p['w']}x{p['h']}, {p['fps']} к/с, {lo['lufs']} LUFS, пик {lo['peak']} dB")
    if abs(p["dur"] - tl["dur"]) > .1:
        bad.append(f"длина {p['dur']:.2f} вместо {tl['dur']:.2f} с")
    if not preview and (p["w"], p["h"]) != (F["w"], F["h"]):
        bad.append("не тот размер кадра")
    if lo["lufs"] is None or lo["lufs"] < -50:
        bad.append("звука нет")
    elif abs(lo["lufs"] - plan["audio"].get("lufs", -14)) > 1.5:
        bad.append(f"громкость {lo['lufs']} LUFS далеко от цели")
    if lo["peak"] is not None and lo["peak"] > -.3:
        bad.append("звук может трещать: пик почти 0 dB")
    bad += [f"чёрный экран {a}-{b} с" for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err)]
    bad += [f"картинка замерла с {m} с" for m in re.findall(r"freeze_start: ([\d.]+)", err)]
    if not plan["meta"].get("title"):
        bad.append("не написаны название и описание (meta в plan.json)")
    if any(not t.get("text") for t in plan.get("texts", [])):
        bad.append("пустой текст хука (texts в plan.json): впиши или убери")
    L = [s["n"] / F["fps"] for s in tl["segs"]]
    print(f"темп: средний план {np.median(L):.2f} с, склеек в минуту {(len(L) - 1) / tl['dur'] * 60:.1f}")
    if ref:
        c, r = visual(out, work / "cache")["color"], ref["color"]
        print(f"у примера: средний план {ref['pace']['median']} с, склеек в минуту {ref['pace']['cuts_per_min']}")
        print(f"цвет (пример в скобках): яркость {c['y']:.0f} ({r['y']:.0f}), контраст {c['y_std']:.0f} ({r['y_std']:.0f}), "
              f"насыщенность {c['cb_std'] + c['cr_std']:.0f} ({r['cb_std'] + r['cr_std']:.0f})")
    d = p["dur"]
    print("лист хука:", sheet(out, np.arange(0, min(d, 4), .34), work / "look" / "out-hook.jpg", 6, 300))
    print("лист ролика:", sheet(out, np.linspace(.2, max(.3, d - .2), 30), work / "look" / "out-all.jpg", 6, 260))
    print("ЗАМЕЧАНИЯ:\n  " + "\n  ".join(bad) if bad else "Технически чисто. Теперь посмотри оба листа глазами.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cmd", choices=["doctor", "init", "niches", "ref", "scan", "draft", "timeline", "render", "check", "compare", "save-niche", "clean"])
    ap.add_argument("root", nargs="?", default=".", help="рабочая папка")
    ap.add_argument("--niche", default="universal")
    ap.add_argument("--ref", help="файл примера (по умолчанию первый в «1 ПРИМЕР»)")
    ap.add_argument("--url", help="ссылка на ролик-пример")
    ap.add_argument("--video", help="готовый ролик для compare")
    ap.add_argument("--no-ref", action="store_true", help="черновик только по нише")
    ap.add_argument("--format", choices=["short", "long"])
    ap.add_argument("--4k", dest="uhd", action="store_true")
    ap.add_argument("--target", type=float, help="длина ролика без речи, секунды")
    ap.add_argument("--lang", help="язык речи: ru, en, es")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--name", default="", help="имя готового файла или своей ниши")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--force", action="store_true", help="заменить plan.json")
    a = ap.parse_args()
    if a.cmd == "doctor":
        return doctor()
    from common import D_CLIPS, D_FONTS, D_MUSIC, D_NICHES, D_OUT, D_REF, D_SFX, D_VOICE, VIDEO, MontageError, files, jload, jsave, tc
    root = Path(a.root).resolve()
    work = root / ".work"
    if a.cmd == "init":
        for d in (D_REF, D_CLIPS, D_VOICE, D_MUSIC, D_SFX, D_FONTS, D_NICHES, D_OUT):
            (root / d).mkdir(parents=True, exist_ok=True)
        for f in (HERE / "workspace").iterdir():
            if not (root / f.name).exists():
                shutil.copy(f, root / f.name)
        print("Папка готова:", root)
        return 0
    niches = {f.stem: f for d in (HERE / "niches", root / D_NICHES) if d.exists() for f in sorted(d.glob("*.json"))}
    if a.cmd == "niches":
        for k, f in niches.items():
            print(f"{k}: {jload(f).get('about', '')}")
        return 0
    if not (root / D_CLIPS).exists():
        raise MontageError(f"{root} не похожа на рабочую папку. Сначала: montage.py init <папка>")
    if a.niche not in niches:
        raise MontageError(f"Нет ниши {a.niche}. Есть: {', '.join(niches)}")
    plan_f, ref_f, idx_f = root / "plan.json", work / "ref.json", work / "index.json"
    ref = jload(ref_f) if ref_f.exists() and not a.no_ref else None

    if a.cmd == "ref":
        from analyze import reference
        meta = None
        if a.url:
            from analyze import fetch
            a.ref, meta = fetch(a.url, root / D_REF)
        f = Path(a.ref).resolve() if a.ref else next(iter(files(root / D_REF, VIDEO)), None)
        if not f:
            raise MontageError(f"В «{D_REF}» нет видео")
        ref = reference(f, work, a.lang)
        if meta:
            ref["about_video"] = meta
        jsave(ref_f, ref)
        print(json.dumps(ref, ensure_ascii=False, indent=1))
        print("Сохранено:", ref_f)
    elif a.cmd == "scan":
        from analyze import scan
        idx = scan(root, work, a.lang)
        jsave(idx_f, idx)
        for k, m in idx["media"].items():
            print(f"\n## {k} | {'картинка' if m['image'] else format(m['dur'], '.1f') + ' с'} | {m['w']}x{m['h']}"
                  f"{' | HDR' if m['hdr'] else ''}{' | есть речь' if m['speech'] else ''}\nкадры: {m['sheet']}")
            if m["words"]:
                print(phrases(m["words"]))
        for v in idx["voice"]:
            print(f"\n## ОЗВУЧКА {v['src']} | {v['dur']:.1f} с\n{phrases(v['words'])}")
        for v in idx["music"]:
            print(f"Музыка: {v['src']} | {v['dur']:.0f} с | {v.get('bpm', '?')} BPM")
        for v in idx["sfx"]:
            print(f"Звук: {v['src']} | {v['dur']:.2f} с")
        if not idx["media"]:
            raise MontageError(f"В «{D_CLIPS}» пусто")
    elif a.cmd == "draft":
        from draft import build_style, make
        if plan_f.exists() and not a.force:
            raise MontageError("plan.json уже есть. Собрать заново: --force (старый сохранится как plan.old.json)")
        if not idx_f.exists():
            raise MontageError("Сначала команда scan")
        st = build_style(jload(niches[a.niche]), ref)
        fmt = a.format or st.get("format", "short")
        plan = make(root, jload(idx_f), st, fmt, a.uhd, a.target, a.seed)
        if plan_f.exists():
            shutil.copy(plan_f, root / "plan.old.json")
        jsave(plan_f, plan)
        d = sum(s["dur"] for s in plan["video"])
        print(f"Черновик: {plan_f}\nрежим {plan['mode']}, {len(plan['video'])} планов, {d:.1f} с, формат {fmt}")
        if fmt == "short" and d > 180:
            print("ВНИМАНИЕ: длиннее 3 минут, для шортса убери слабые куски")
        print("\n".join("- " + n for n in st.get("notes", [])))
    elif a.cmd in ("timeline", "render", "check"):
        from render import render, timeline, validate
        if not plan_f.exists() or not idx_f.exists():
            raise MontageError("Нет plan.json: сначала scan и draft")
        plan, idx = jload(plan_f), jload(idx_f)
        words = {**{k: m["words"] for k, m in idx["media"].items()}, **{v["src"]: v["words"] for v in idx["voice"]}}
        validate(root, plan)
        tl = timeline(plan, words)
        if a.cmd == "timeline":
            for i, s in enumerate(tl["segs"]):
                e = s["t"] + s["n"] / plan["format"]["fps"]
                said = " ".join(w["w"] for w in tl["words"] if s["t"] <= (w["s"] + w["e"]) / 2 < e)
                print(f"[{i}] {s['t']:.2f}-{e:.2f} {Path(s['src']).name} с {s.get('in', 0):.1f} "
                      f"{(s.get('zoom') or {}).get('type', 'none')}{' ' + s['trans'] if s.get('trans') else ''} | {said}")
            print(f"Всего {tc(tl['dur'])} ({tl['dur']:.2f} с)")
            return 0
        name = re.sub(r'[\\/:*?"<>|\n]', "", a.name or plan["meta"].get("title") or "видео").strip(" .")[:80] or "видео"
        out = work / "preview.mp4" if a.preview else root / D_OUT / f"{name}.mp4"
        if a.cmd == "render":
            i = 2
            while out.exists() and not a.preview:     # готовые ролики никогда не затираем
                out = out.with_name(f"{name} v{i}.mp4")
                i += 1
            render(root, plan, words, work, out, a.preview)
            print("Готово:", out)
        elif not out.exists():
            raise MontageError(f"Нет файла {out}: сначала render")
        qa(plan, tl, out, work, ref, a.preview)
    elif a.cmd == "compare":
        from analyze import compare, reference
        if not ref or not a.video:
            raise MontageError("Нужны разобранный пример (команда ref) и --video с готовым роликом")
        ours = reference(Path(a.video).resolve(), work, a.lang, "our")
        print(compare(ref, ours))
        print("листы примера:", ref["look_at"], "\nнаши листы:", ours["look_at"])
    elif a.cmd == "save-niche":
        from draft import build_style
        if not a.name or not ref:
            raise MontageError("Нужны --name и разобранный пример (команда ref)")
        st = build_style(jload(niches[a.niche]), ref)
        st["about"] = f"своя ниша, снята с примера {ref['source']}"
        jsave(root / D_NICHES / f"{a.name}.json", st)
        print("Сохранено:", root / D_NICHES / f"{a.name}.json")
    elif a.cmd == "clean":
        def size():
            return sum(f.stat().st_size for f in work.rglob("*") if f.is_file()) if work.exists() else 0
        n = size()
        for d in ("segs", "lut", "fonts"):
            shutil.rmtree(work / d, ignore_errors=True)
        for f in ("mix.wav", "mix.f32", "preview.mp4", "final.part.mp4"):
            (work / f).unlink(missing_ok=True)
        print(f"Временные файлы удалены, освобождено {(n - size()) / 1e9:.2f} ГБ. Клипы, план и готовые видео на месте.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        if type(e).__name__ != "MontageError":
            raise
        print("ОШИБКА:", e, file=sys.stderr)
        sys.exit(1)
