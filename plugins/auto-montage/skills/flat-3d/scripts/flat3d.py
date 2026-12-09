"""Мультик: плоские рисованные герои в объёмном мире.

python flat3d.py doctor                          что установлено
python flat3d.py init   "папка" [--example]      создать video.json и story.py (--example: готовый пример)
python flat3d.py words  "папка"                  слова озвучки с секундами
python flat3d.py sheet  "папка" [--at 0,1.5,3]   кадры мелко (без --at: 12 штук по ролику)
python flat3d.py render "папка" [--preview]      ролик с титрами и звуком
"""
import argparse, difflib, glob, hashlib, json, os, re, shutil, subprocess, sys, time, wave
from pathlib import Path

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "montage" / "scripts"))
FPS, SR = 30, 48000
AUDIO = (".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aac")


def die(t):
    print("ОШИБКА:", t)
    sys.exit(1)


def blender():
    win = glob.glob(os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Blender Foundation", "Blender *", "blender.exe"))
    win.sort(key=lambda p: [int(x) for x in re.findall(r"\d+", Path(p).parent.name)], reverse=True)
    c = [os.environ.get("BLENDER"), shutil.which("blender"), *win, "/Applications/Blender.app/Contents/MacOS/Blender"]
    return next((str(x) for x in c if x and os.path.exists(x)), None)


def doctor(a):
    ok, b = True, blender()
    v = re.search(r"Blender (\d+)\.(\d+)", subprocess.run([b, "--version"], capture_output=True).stdout.decode("utf-8", "replace")) if b else None
    rows = [(v and (int(v[1]), int(v[2])) >= (4, 2), "Blender " + (f"{v[1]}.{v[2]}" if v else ""), "скачай с blender.org версию 5.2 (проверено на ней)"),
            (shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg", "установи полную сборку ffmpeg")]
    for m, p in (("numpy", "numpy"), ("PIL", "pillow"), ("faster_whisper", "faster-whisper")):
        try:
            __import__(m); rows.append((True, p, ""))
        except ImportError:
            rows.append((False, p, f"python -m pip install {p}"))
    for good, n, fix in rows:
        ok &= bool(good); print(("есть  " if good else "НЕТ   ") + n + ("" if good else ": " + fix))
    print("Всё готово." if ok else "Сначала поставь то, чего нет.")
    sys.exit(0 if ok else 1)


def init(a):
    f = Path(a.folder).resolve(); f.mkdir(parents=True, exist_ok=True)
    src = HERE.parent / ("example" if a.example else "start")
    for p in src.iterdir():
        if not (f / p.name).exists():
            shutil.copy(p, f / p.name)
    print("Готово:", f)


def load(folder):
    f = Path(folder).resolve()
    for n in ("video.json", "story.py"):
        if not (f / n).exists():
            die(f"нет {f / n}, сначала init")
    try:
        c = json.loads((f / "video.json").read_text("utf-8-sig"))
    except json.JSONDecodeError as e:
        die(f"video.json: {e}")
    if c.get("format", "9:16") not in ("9:16", "16:9"):
        die("format: 9:16 или 16:9")
    (f / ".3d").mkdir(exist_ok=True)
    return f, c


def own(f, c, k):
    """Файл из video.json (voice, music) или None."""
    if not c.get(k):
        return None
    p = Path(c[k]) if Path(c[k]).is_absolute() else f / c[k]
    return p if p.exists() else die(f"{k}: нет файла {p}")


def pcm(path, ch=1):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"], capture_output=True)
    if r.returncode:
        die(f"не открылся звук {path}")
    return np.frombuffer(r.stdout, "<f4").copy()


def norm(s):
    return "".join(x for x in s.lower() if x.isalnum())


def voice(f, c):
    """Длина, слова и громкость голоса. Нет озвучки: время слов прикидывается по тексту."""
    import numpy as np
    v, text, tail = own(f, c, "voice"), [w for w in c.get("script", "").split() if norm(w)], c.get("tail", .6)
    if not v and not text:
        return {"dur": float(c.get("duration") or die("в video.json нужен script, voice или duration")), "words": [], "env": []}
    if not v:
        t, ws = .15, []
        for w in text:
            d = .12 + .042 * len(norm(w)); ws.append([w, round(t, 3), round(t + d, 3)]); t += d + (.28 if w[-1] in ".?!" else .12 if w[-1] in ",:;" else .02)
        env = [0.] * (int(t * FPS) + 2)
        for _, a, b in ws:
            for i in range(int(a * FPS), int(b * FPS) + 1):
                env[i] = .35 + .65 * abs(np.sin(i * 1.1))
        return {"dur": round(t + tail, 3), "words": ws, "env": env, "draft": True}
    x = pcm(v); from common import transcribe
    got = [[w["w"], w["s"], w["e"]] for w in transcribe(v, f / ".3d", c.get("lang"))["words"]]
    if text and got:                                             # буквы берём из сценария, время из распознавания
        out = []
        for op, a0, a1, b0, b1 in difflib.SequenceMatcher(None, [norm(w[0]) for w in got], [norm(w) for w in text], False).get_opcodes():
            if op == "equal":
                out += [[text[b0 + i], *got[a0 + i][1:]] for i in range(a1 - a0)]
            elif b1 > b0:
                s = got[a0][1] if a0 < a1 else (got[a0 - 1][2] if a0 else 0.); e = got[a1 - 1][2] if a0 < a1 else (got[a0][1] if a0 < len(got) else len(x) / SR)
                n = sum(len(w) for w in text[b0:b1]); p = s
                for w in text[b0:b1]:
                    q = p + (e - s) * len(w) / n; out.append([w, round(p, 3), round(q, 3)]); p = q
        got = out
    h = SR // FPS; n = len(x) // h; e = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)); e = np.clip(e / (np.percentile(e, 95) + 1e-6), 0, 1)
    return {"dur": round(len(x) / SR + tail, 3), "words": got, "env": [round(float(k), 3) for k in e]}


def prep(folder):
    f, c = load(folder); v = voice(f, c)
    (f / ".3d" / "voice.json").write_text(json.dumps(v, ensure_ascii=False), "utf-8")
    return f, c, v


def words(a):
    _, _, v = prep(a.folder)
    print(f"Длина {v['dur']} с" + (", озвучки нет: время примерное" if v.get("draft") else ""))
    print(" ".join(f"{w}[{s:.2f}]" for w, s, _ in v["words"]))


def run_blender(f, mode, what):
    b = blender() or die("Blender не найден, см. doctor")
    t0 = time.time()
    p = subprocess.run([b, "-b", "--factory-startup", "--python-exit-code", "3", "--python", str(HERE / "play.py"), "--", str(f / ".3d"), str(f), mode, what], stdin=subprocess.DEVNULL, capture_output=True, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"})
    t = (p.stdout + p.stderr).decode("utf-8", "replace").splitlines()
    (f / ".3d" / "log.txt").write_text("\n".join(t), "utf-8")
    for x in t:
        if x.startswith("CHECK"):
            print(x[6:])
    err = [x for x in t if x.strip() and not re.match(r"Fra:|Saved|Time|CHECK|\d\d:\d\d", x.strip())]
    return p.returncode, "\n".join(err)[-1600:], time.time() - t0


def sheet_img(files, dst, cols, w, label):
    from PIL import Image, ImageDraw
    ims = [Image.open(x).convert("RGB") for x in files]; h = round(w * ims[0].height / ims[0].width)
    im = Image.new("RGB", (cols * w, -(-len(ims) // cols) * h))
    for i, x in enumerate(ims):
        x = x.resize((w, h), Image.LANCZOS); ImageDraw.Draw(x).text((6, 5), label[i], fill=(255, 0, 0)); im.paste(x, (i % cols * w, i // cols * h))
    im.save(dst, quality=88); print("Открой и проверь:", dst)


def sheet(a):
    f, c, v = prep(a.folder)
    at = a.at or ",".join(f"{v['dur'] * (i + .5) / 12:.2f}" for i in range(12))
    r, err, s = run_blender(f, "sheet", at)
    if r:
        die(err)
    fs = sorted((f / ".3d" / "sheet").glob("*.png")); tall = c.get("format", "9:16") == "9:16"
    sheet_img(fs, f / ".3d" / "sheet.jpg", (4 if len(fs) <= 8 else 6) if tall else 3, (400 if len(fs) <= 8 else 300) if tall else 620, [x.stem[2:] for x in fs]); print(f"{s:.0f} с")


# ================= звук =================
def synth():
    """Все эффекты посчитаны здесь, чужих записей нет."""
    import numpy as np
    rng = np.random.default_rng(5); T = lambda d: np.arange(int(d * SR)) / SR

    def band(n, lo, hi):
        s = np.fft.rfft(rng.standard_normal(n)); q = np.fft.rfftfreq(n, 1 / SR); x = np.fft.irfft(s / (1 + (lo / np.maximum(q, 1)) ** 4) / (1 + (q / hi) ** 4), n)
        return x / np.abs(x).max()

    def tone(d, f0, f1, g, k):
        x = T(d); return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-x * g)) / SR) * np.exp(-x * k) * np.minimum(1, x / .002)
    x = T(.3); a = T(.35); e = np.exp(-((a - .2) / .07) ** 2); s = T(.6); c = T(.5)
    return {"pop": .6 * tone(.14, 320, 780, -0 + 22, 30), "step": .5 * tone(.1, 140, 80, 40, 45) + .22 * band(int(.1 * SR), 300, 2200) * np.exp(-T(.1) * 60),
            "thud": .9 * tone(.3, 170, 55, 28, 14) + .35 * band(len(x), 200, 1800) * np.exp(-x * 40), "knock": .7 * tone(.16, 420, 240, 60, 34) + .4 * band(int(.16 * SR), 600, 3800) * np.exp(-T(.16) * 70),
            "whoosh": .5 * e * band(len(a), 300, 2400), "ding": sum(g * tone(1.1, q, q, 1, k) for q, g, k in ((1046, .4, 4), (2093, .2, 6), (3140, .08, 9))),
            "splash": .5 * band(len(s), 500, 5000) * np.exp(-s * 7) * np.minimum(1, s / .02), "creak": .25 * np.sign(np.sin(2 * np.pi * np.cumsum(38 + 26 * np.sin(c * 7)) / SR)) * band(len(c), 500, 1500) * np.sin(np.pi * c / .5)}


def mix(f, c, v, n):
    import numpy as np
    N = int(n / FPS * SR); ev = json.loads((f / ".3d" / "sfx.json").read_text("utf-8")); lib = synth(); fxs = np.zeros(N + SR * 2)
    for t, name, g in ev:
        p = c.get("sounds", {}).get(name)
        if p and name not in lib.get("_own", {}):
            lib.setdefault("_own", {})[name] = pcm(f / p)
        s = lib.get("_own", {}).get(name, lib.get(name))
        if s is None:
            die(f"нет звука {name}, есть: " + ", ".join(k for k in lib if k != "_own"))
        i = max(0, int(t * SR)); m = min(len(s), len(fxs) - i)
        if m > 0:
            fxs[i:i + m] += s[:m] * g
    out = fxs[:N] * 10 ** (c.get("sfx_db", -7 if c.get("voice") else -3) / 20); vp, mp = own(f, c, "voice"), own(f, c, "music")
    vo = np.zeros(N)
    if vp:
        x = pcm(vp)[:N]; loud = np.sqrt(np.mean(x[np.abs(x) > .02] ** 2)) if (np.abs(x) > .02).any() else .1
        vo[:len(x)] = x * .27 / loud
    if mp:
        m = pcm(mp); m = np.tile(m, N // len(m) + 1)[:N]; m *= .16 / (np.sqrt(np.mean(m ** 2)) + 1e-6); h = SR // 50
        e = np.array([np.abs(vo[i * h:(i + 1) * h]).max() for i in range(N // h + 1)]); k = np.convolve((e > .03).astype(float), np.ones(25) / 25, "same")
        g = np.interp(np.arange(N) / h, np.arange(len(k)), 10 ** ((c.get("music_db", -13) + 6 * (1 - np.minimum(1, k * 2))) / 20)); fade = np.minimum(1, (N - np.arange(N)) / (.8 * SR)); out = out + m * g * fade
    out = out + vo; out = np.tanh(out * 1.25) * .84
    with wave.open(str(f / ".3d" / "mix.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())


# ================= титры и сборка =================
def captions(f, c, v):
    k = {"on": True, "words": 2, "chars": 13, "y": .70, "size": 66, "font": "Arial Black", **c.get("captions", {})}; W, H = (1080, 1920) if c.get("format", "9:16") == "9:16" else (1920, 1080); g, cur = [], []
    for w in v["words"] if k["on"] else []:
        if cur and (len(cur) >= k["words"] or sum(len(x[0]) + 1 for x in cur) + len(w[0]) > k["chars"] or cur[-1][0][-1] in ".?!,:;" or w[1] - cur[-1][2] > .35):
            g.append(cur); cur = []
        cur.append(w)
    g += [cur] if cur else []; T = lambda s: f"{int(s // 3600)}:{int(s // 60) % 60:02d}:{s % 60:05.2f}"
    b = [f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
         f"Style: c,{k['font']},{k['size']},&H00FFFFFF,&H00FFFFFF,&H00140E10,&H80000000,0,0,0,0,100,100,0,0,1,6,3,5,40,40,0,1\n\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
    for i, x in enumerate(g):
        e = g[i + 1][0][1] if i + 1 < len(g) and g[i + 1][0][1] - x[-1][2] < .5 else x[-1][2] + .25
        s = " ".join(w[0] for w in x).replace("{", "(").replace("}", ")").replace("\\", "/")
        b.append(f"Dialogue: 0,{T(x[0][1])},{T(e)},c,,0,0,0,,{{\\pos({W // 2},{round(H * k['y'])})\\fscx86\\fscy86\\t(0,90,\\fscx100\\fscy100)}}{s}")
    (f / ".3d" / "caps.ass").write_text("\n".join(b), "utf-8")


def render(a):
    f, c, v = prep(a.folder); n = round(v["dur"] * FPS); d = f / ".3d" / "frames"; mode = "preview" if a.preview else "final"
    sig = hashlib.md5(b"".join(p.read_bytes() for p in (f / "story.py", f / ".3d" / "voice.json", HERE / "kit.py", f / "video.json")) + mode.encode()).hexdigest()
    if not (d / "sig").exists() or (d / "sig").read_text() != sig:       # что-то поменялось: кадры заново; нет: продолжаем с места обрыва
        shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True); (d / "sig").write_text(sig)
    print(f"{n} кадров, {n / FPS:.1f} с видео")
    for k in range(4):
        have = {int(p.stem[2:]) for p in d.glob("f_*.png") if p.stat().st_size}; miss = [i for i in range(1, n + 1) if i not in have]
        if not miss:
            break
        r, err, s = run_blender(f, mode, f"{miss[0]}-{n}")
        if r and (r == 3 or k == 3):
            die(err)
        if r:
            last = max(d.glob("f_*.png"), default=None); last and last.unlink(); print("Blender закрылся, продолжаю с последнего кадра")
    else:
        die("кадры посчитаны не все, запусти ещё раз: продолжит с места обрыва")
    mix(f, c, v, n); captions(f, c, v); (f / "ГОТОВО").mkdir(exist_ok=True); W, H = (1080, 1920) if c.get("format", "9:16") == "9:16" else (1920, 1080)
    dst = f / "ГОТОВО" / ("черновик.mp4" if a.preview else (re.sub(r'[\\/:*?"<>|]', "", c.get("name", "")).strip() or "мультик") + ".mp4")
    look = f"[0:v]scale={W}:{H}:flags=lanczos,format=gbrp,split[a][b];[b]scale=iw/4:-2,curves=all='0/0 0.62/0 1/1',gblur=sigma=9,scale={W}:{H}:flags=bilinear[g];[a][g]blend=all_mode=screen:all_opacity=0.30,vignette=angle=PI/11,eq=saturation=1.10:contrast=1.03,scale=out_color_matrix=bt709,format=yuv420p,ass=caps.ass[v]"
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-start_number", "1", "-i", "frames/f_%05d.png", "-i", "mix.wav", "-filter_complex", look, "-map", "[v]", "-map", "1:a", "-frames:v", str(n), "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-colorspace", "bt709", "-color_primaries", "bt709",
                        "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(dst)], cwd=f / ".3d", capture_output=True)
    if p.returncode:
        die(p.stderr.decode("utf-8", "replace")[-900:])
    got = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(dst)], capture_output=True).stdout.decode().strip(" ,\r\n")
    if got != str(n):
        die(f"в ролике {got} кадров вместо {n}")
    q = f / ".3d" / "qa"; shutil.rmtree(q, ignore_errors=True); q.mkdir(); m = 18
    for i in range(m):
        subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{(n - 1) / FPS * i / (m - 1) * .998:.3f}", "-i", str(dst), "-frames:v", "1", str(q / f"{i:02d}.png")])
    qs = sorted(q.glob("*.png")); sheet_img(qs, f / ".3d" / "final.jpg", 6 if H > W else 3, 300 if H > W else 620, [f"{(n - 1) / FPS * i / (m - 1):.1f}" for i in range(len(qs))]); shutil.rmtree(q); shutil.rmtree(d)
    print("Ролик:", dst)


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True)
for nme, fn in (("doctor", doctor), ("init", init), ("words", words), ("sheet", sheet), ("render", render)):
    q = sp.add_parser(nme); q.set_defaults(fn=fn)
    if nme != "doctor":
        q.add_argument("folder")
    if nme == "init":
        q.add_argument("--example", action="store_true")
    if nme == "sheet":
        q.add_argument("--at")
    if nme == "render":
        q.add_argument("--preview", action="store_true")
a = ap.parse_args()
a.fn(a)
