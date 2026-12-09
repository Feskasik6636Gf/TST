"""3D-герой в Blender: бег, удар, лицо.

python hero3d.py doctor                 что установлено
python hero3d.py setup                  скачать генератор людей MPFB (один раз)
python hero3d.py init   "папка" [--code]  создать scene.json (--code: и копию скриптов для новых движений)
python hero3d.py hero   "папка"         собрать героя, лист проверки
python hero3d.py sheet  "папка" [--frames 10,50,86]  кадры сцены мелко
python hero3d.py render "папка" [--preview]  ролик со звуком
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, time, wave
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
FPS, PUNCH, HIT = 30, 44, 21
# Отдельные настройки Blender: личные настройки пользователя не трогаем. Путь короткий, иначе MPFB не распакуется в Windows.
RES = Path(os.environ.get("HERO3D_HOME") or Path.home() / ".auto-montage" / "bl")
MPFB = RES / "extensions" / "blender_org" / "mpfb"
EMOTIONS = ("smirk", "angry", "yell", "surprise")
COLORS = ("skin", "hair", "shirt", "shorts", "shoes", "eyes")


def die(t):
    print("ОШИБКА:", t)
    sys.exit(1)


def blender():
    c = [os.environ.get("BLENDER"), shutil.which("blender"), "/Applications/Blender.app/Contents/MacOS/Blender"]
    win = glob.glob(os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Blender Foundation", "Blender *", "blender.exe"))
    win.sort(key=lambda p: [int(x) for x in re.findall(r"\d+", Path(p).parent.name)], reverse=True)
    return next((str(x) for x in c[:2] + win + c[2:] if x and os.path.exists(x)), None)


def version(b):
    t = subprocess.run([b, "--version"], capture_output=True).stdout.decode("utf-8", "replace")
    m = re.search(r"Blender (\d+)\.(\d+)", t)
    return (int(m[1]), int(m[2])) if m else (0, 0)


def env():
    return {**os.environ, "BLENDER_USER_RESOURCES": str(RES), "PYTHONIOENCODING": "utf-8"}


def doctor(a=None):
    ok = True

    def line(good, name, fix=""):
        nonlocal ok
        ok &= bool(good)
        print(("есть  " if good else "НЕТ   ") + name + ("" if good else ": " + fix))
    b = blender()
    v = version(b) if b else (0, 0)
    line(v >= (4, 2), f"Blender {v[0]}.{v[1]}" if b else "Blender", "скачай с blender.org версию 5.2 (проверено на ней) или новее, либо укажи путь в переменной BLENDER")
    line(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg", "установи полную сборку ffmpeg")
    for m, p in (("numpy", "numpy"), ("PIL", "pillow")):
        try:
            __import__(m); line(True, p)
        except ImportError:
            line(False, p, f"python -m pip install {p}")
    line(MPFB.exists(), "MPFB (генератор людей)", "запусти setup")
    print("Всё готово." if ok else "Сначала поставь то, чего нет.")
    if a:
        sys.exit(0 if ok else 1)
    return ok


def setup(a):
    b = blender() or die("Blender не найден, см. doctor")
    if MPFB.exists():
        return print("MPFB уже стоит:", MPFB)
    RES.mkdir(parents=True, exist_ok=True)
    for c in (["sync"], ["install", "mpfb", "--enable"]):
        p = subprocess.run([b, "--online-mode", "--command", "extension", *c], env=env(), capture_output=True)
    if not (MPFB / "data" / "targets").exists():
        t = (p.stdout + p.stderr).decode("utf-8", "replace").splitlines()
        die("MPFB не установился:\n" + "\n".join(x for x in t if "PROGRESS" not in x)[-1500:] + "\nЕсли путь слишком длинный, задай короткий в переменной HERO3D_HOME.")
    print("MPFB установлен:", MPFB)


def load(folder):
    f = Path(folder).resolve() / "scene.json"
    if not f.exists():
        die(f"нет {f}, сначала init")
    c = json.loads(f.read_text("utf-8-sig"))
    h = c.get("hero", {})
    for k in COLORS:
        v = h.get(k, "#000000")
        if not all(isinstance(x, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", x) for x in (v if isinstance(v, list) else [v])):
            die(f"hero.{k}: нужен цвет вида #35B5A2 или пара [свет, тень]")
    for k in ("muscle", "weight"):
        if not 0 <= h.get(k, .5) <= 1:
            die(f"hero.{k}: число от 0 до 1")
    s = c.get("shots", [])
    if not s or [x for x in ("run", "punch", "face") if x in s] != s:
        die('shots: любые из "run", "punch", "face", в этом порядке, без повторов')
    if not 1 <= c.get("run_sec", 2) <= 6 or not 1.4 <= c.get("face_sec", 1.4) <= 4:
        die("run_sec от 1 до 6, face_sec от 1.4 до 4")
    if c.get("emotion", "smirk") not in EMOTIONS:
        die("emotion: " + ", ".join(EMOTIONS))
    if c.get("format", "16:9") not in ("16:9", "9:16"):
        die("format: 16:9 или 9:16")
    return f, c


def ranges(c):
    """Кадры планов внутри сцены: те же формулы в anim.py."""
    e1 = round(c.get("run_sec", 64 / 30) * FPS); e2 = e1 + PUNCH; end = e2 + round(c.get("face_sec", 1.4) * FPS)
    r = {"run": (1, e1), "punch": (e1 + 1, e2), "face": (e2 + 1, end)}
    return [(s, *r[s]) for s in c["shots"]]


def run_blender(folder, script, blend, *rest):
    b = blender() or die("Blender не найден, см. doctor")
    if not MPFB.exists():
        die("нет MPFB, запусти setup")
    out = folder / ".3d"; out.mkdir(exist_ok=True)
    own = folder / script
    cmd = [b, "-b", *([str(out / blend)] if blend else []), "--python-exit-code", "3", "--python", str(own if own.exists() else HERE / script),
           "--", str(out), str(folder / "scene.json"), *map(str, rest)]
    t0 = time.time()
    p = subprocess.run(cmd, env=env(), stdin=subprocess.DEVNULL, capture_output=True)
    t = (p.stdout + p.stderr).decode("utf-8", "replace").splitlines()
    (out / "log.txt").write_text("\n".join(t), "utf-8")
    if p.returncode:
        die("Blender упал:\n" + "\n".join(x for x in t if x.strip())[-1800:] + "\nЧасто причина в памяти: закрой тяжёлые программы и повтори.")
    for x in t:
        if x.startswith("CHECK"):
            print(x[6:])
    print(f"{script}: {time.time() - t0:.0f} с")
    return out


def sheet(files, dst, cols, w, labels=True):
    from PIL import Image, ImageDraw
    ims = [Image.open(f).convert("RGB") for f in files]
    h = round(w * ims[0].height / ims[0].width)
    im = Image.new("RGB", (cols * w, -(-len(ims) // cols) * h))
    for i, x in enumerate(ims):
        x = x.resize((w, h), Image.LANCZOS)
        if labels:
            ImageDraw.Draw(x).text((6, 5), Path(files[i]).stem.split("_")[-1], fill=(255, 0, 0))
        im.paste(x, (i % cols * w, i // cols * h))
    im.save(dst, quality=88)
    print("Открой и проверь:", dst)


def init(a):
    f = Path(a.folder).resolve(); f.mkdir(parents=True, exist_ok=True)
    if not (f / "scene.json").exists():
        shutil.copy(HERE.parent / "scene.json", f / "scene.json")
    if a.code:
        for n in ("hero.py", "anim.py"):
            if not (f / n).exists():
                shutil.copy(HERE / n, f / n)
    print("Готово:", f / "scene.json")


def hero(a):
    f, _ = load(a.folder)
    o = run_blender(f.parent, "hero.py", None)
    sheet([o / f"t{i}.png" for i in range(1, 7)], o / "hero.jpg", 3, 480, False)


def need_hero(folder):
    b = folder / ".3d" / "hero.blend"
    c = json.dumps(json.loads((folder / "scene.json").read_text("utf-8-sig")).get("hero", {}), sort_keys=True)
    m = folder / ".3d" / "hero.json"
    if not b.exists() or not m.exists() or m.read_text("utf-8") != c or (folder / "hero.py").exists() and (folder / "hero.py").stat().st_mtime > b.stat().st_mtime:
        print("Собираю героя...")
        run_blender(folder, "hero.py", None)


def sheet_cmd(a):
    f, c = load(a.folder); need_hero(f.parent)
    fr = a.frames
    if not fr:
        fr = ",".join(str(round(x + (y - x) * k / 3)) for _, x, y in ranges(c) for k in range(4))
        hit = [x + HIT for s, x, _ in ranges(c) if s == "punch"]
        fr = ",".join(map(str, sorted({*map(int, fr.split(",")), *hit})))
    o = run_blender(f.parent, "anim.py", "hero.blend", "sheet", fr)
    tall = c.get("format") == "9:16"
    sheet(sorted(glob.glob(str(o / "sheet" / "*.png"))), o / "sheet.jpg", 6 if tall else 3, 270 if tall else 620)


def sound(c, dst):
    """Шаги, замах и удар: всё посчитано здесь, чужих записей нет. Свои файлы: scene.json -> sounds."""
    import numpy as np
    SR = 48000
    rng = np.random.default_rng(5)
    total = sum(y - x + 1 for _, x, y in ranges(c)) / FPS
    out = np.zeros(int(total * SR) + SR * 3)

    def band(n, lo, hi):
        s = np.fft.rfft(rng.standard_normal(n)); q = np.fft.rfftfreq(n, 1 / SR)
        s *= 1 / (1 + (lo / np.maximum(q, 1)) ** 4) / (1 + (q / hi) ** 4)
        x = np.fft.irfft(s, n)
        return x / np.abs(x).max()

    def t(d):
        return np.arange(int(d * SR)) / SR

    def thump(d, f0, f1, k):
        x = t(d)
        return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-x * 30)) / SR) * np.exp(-x * k) * np.minimum(1, x / .002)

    def step():
        x = t(.16)
        return .6 * thump(.16, 130, 62, 32) + .35 * band(len(x), 300, 2600) * np.exp(-x * 48) * np.minimum(1, x / .003)

    def whoosh():
        x = t(.42); e = np.exp(-((x - .27) / .085) ** 2)
        return .6 * e * (band(len(x), 250, 1400) + .6 * e * band(len(x), 900, 4200))

    def hit():
        x = t(1.5); n = len(x)
        s = 1.1 * thump(1.5, 190, 44, 5.5) + .8 * band(n, 500, 7000) * np.exp(-x * 34) + .45 * band(n, 60, 900) * np.exp(-x * 5)
        for d in rng.uniform(.12, .95, 16):                     # стук осколков
            i = int(d * SR); m = int(.07 * SR); y = t(.07)[:m]
            s[i:i + m] += band(m, 250, 2200) * np.exp(-y * 70) * .30 * (1 - d * .7)
        return s

    def skid():
        x = t(.4)
        return .35 * band(len(x), 500, 3500) * np.minimum(1, x / .02) * (1 - x / .4) ** 1.5

    own, made = c.get("sounds", {}), {"step": step, "whoosh": whoosh, "hit": hit, "skid": skid}

    def put(name, at, g):
        p = own.get(name)
        if p:
            p = Path(p) if Path(p).is_absolute() else Path(c["_dir"]) / p
            r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True)
            if r.returncode:
                die(f"звук {name}: не открылся {p}")
            s = np.frombuffer(r.stdout, "<f4")
        else:
            s = made[name]()
        i = max(0, int(at * SR)); n = min(len(s), len(out) - i)
        out[i:i + n] += s[:n] * g

    at = 0
    for s, x, y in ranges(c):
        if s == "run":                                          # носок касается земли в фазах 0 и 0.5, цикл 17 кадров
            k = 1
            while (f := (k * .5 - .1) * 17) < y - x:
                put("step", at + f / FPS, .5 + .06 * (k % 2)); k += 1
        elif s == "punch":
            put("skid", at, .7); put("whoosh", at + HIT / FPS - .30, .8); put("hit", at + HIT / FPS, 1.0)
        at += (y - x + 1) / FPS
    out = out[:int(total * SR)]
    out[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))
    out = np.tanh(out * 2.6)
    out *= .8 / max(.01, np.abs(out).max())
    with wave.open(str(dst), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())


def render(a):
    f, c = load(a.folder); d = f.parent; c["_dir"] = str(d); need_hero(d)
    n = sum(y - x + 1 for _, x, y in ranges(c))
    print(f"Считаю {n} кадров ({n / FPS:.1f} с видео)...")
    o = run_blender(d, "anim.py", "hero.blend", "preview" if a.preview else "final", ",".join(f"{x}-{y}" for _, x, y in ranges(c)))
    fr = sorted((o / "final").glob("f_*.png"))
    if len(fr) != n:
        die(f"кадров {len(fr)}, а нужно {n}")
    for i, p in enumerate(fr):                                  # номера подряд, если какой-то план пропущен
        p.rename(p.with_name(f"n_{i:05d}.png"))
    sound(c, o / "sound.wav")
    (d / "ГОТОВО").mkdir(exist_ok=True)
    dst = d / "ГОТОВО" / ("черновик.mp4" if a.preview else (re.sub(r'[\\/:*?"<>|]', "", c.get("name", "")).strip() or "3D-герой") + ".mp4")
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(o / "final" / "n_%05d.png"), "-i", str(o / "sound.wav"),
                        "-vf", "scale=out_color_matrix=bt709", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                        "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)], capture_output=True)
    if p.returncode:
        die(p.stderr.decode("utf-8", "replace")[-900:])
    g = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(dst)], capture_output=True).stdout.decode().strip(" ,\r\n")
    if g != str(n):
        die(f"в ролике {g} кадров вместо {n}, кадры оставлены в {o / 'final'}")
    ns = sorted((o / "final").glob("n_*.png"))
    sheet([ns[round(i * (len(ns) - 1) / 11)] for i in range(12)], o / "final.jpg", 6 if c.get("format") == "9:16" else 3, 270 if c.get("format") == "9:16" else 620)
    shutil.rmtree(o / "final")
    print("Ролик:", dst)


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sp = ap.add_subparsers(dest="cmd", required=True)
for n, fn in (("doctor", doctor), ("setup", setup), ("init", init), ("hero", hero), ("sheet", sheet_cmd), ("render", render)):
    q = sp.add_parser(n); q.set_defaults(fn=fn)
    if n not in ("doctor", "setup"):
        q.add_argument("folder")
    if n == "init":
        q.add_argument("--code", action="store_true")
    if n == "sheet":
        q.add_argument("--frames")
    if n == "render":
        q.add_argument("--preview", action="store_true")
a = ap.parse_args()
a.fn(a)
