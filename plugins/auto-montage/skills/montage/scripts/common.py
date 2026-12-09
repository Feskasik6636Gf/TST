"""Общие функции: ffmpeg, чтение медиа, кэш, распознавание речи."""
import hashlib, json, os, re, shutil, subprocess, sys
from functools import lru_cache
from pathlib import Path

import numpy as np

VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".ts"}
IMAGE = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
AUDIO = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".opus"}
D_REF, D_CLIPS, D_VOICE, D_MUSIC, D_SFX, D_FONTS, D_NICHES, D_OUT = (
    "1 ПРИМЕР", "2 КЛИПЫ", "3 ОЗВУЧКА", "4 МУЗЫКА", "5 ЗВУКИ", "ШРИФТЫ", "НИШИ", "ГОТОВО")
SR = 48000


class MontageError(Exception):
    pass


def log(*a):
    print(*a, flush=True)


def run(cmd, cwd=None, binary=False):
    cmd = [str(c) for c in cmd]
    p = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True)
    if p.returncode:
        err = p.stderr.decode("utf-8", "replace")[-1800:]
        raise MontageError(f"{cmd[0]} упал:\n{err}\nкоманда: {' '.join(cmd)[:900]}")
    return p.stdout if binary else (p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace"))


def ff(*args, cwd=None, binary=False):
    return run(["ffmpeg", "-hide_banner", "-nostdin", "-y", *args], cwd=cwd, binary=binary)


def natural(p):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", str(p))]


def files(folder, exts):
    folder = Path(folder)
    if not folder.exists():
        return []
    return sorted((f for f in folder.rglob("*") if f.suffix.lower() in exts and not f.name.startswith(".")), key=natural)


def jload(p):
    return json.loads(Path(p).read_text("utf-8-sig"))


def jsave(p, d):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")


def key(path):
    st = os.stat(path)
    return hashlib.md5(f"{Path(path).resolve()}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest()[:12]


@lru_cache(None)
def probe(path):
    path = str(path)
    out, _ = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    d = json.loads(out)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"
              and not s.get("disposition", {}).get("attached_pic")), None)
    a = any(s["codec_type"] == "audio" for s in d["streams"])
    img = Path(path).suffix.lower() in IMAGE
    r = {"dur": 0.0 if img else float(d["format"].get("duration", 0)), "audio": a, "image": img, "video": bool(v)}
    if v:
        w, h = v["width"], v["height"]
        rot = next((int(float(s["rotation"])) for s in v.get("side_data_list", []) if "rotation" in s), 0)
        if rot % 180:
            w, h = h, w
        n, m = (v.get("avg_frame_rate") or "0/1").split("/")
        r.update(w=w, h=h, fps=round(float(n) / float(m), 3) if float(m) else 0.0,
                 hdr=v.get("color_transfer") in ("arib-std-b67", "smpte2084"))
        if not img and v.get("duration"):
            r["dur"] = float(v["duration"])
    return r


HDR = "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,"


def frames(path, fps, w=96, t0=None, dur=None):
    """Поток маленьких RGB-кадров (numpy)."""
    info = probe(path)
    h = max(2, round(w * info["h"] / info["w"] / 2) * 2)
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    if t0 is not None:
        cmd += ["-ss", f"{max(0, t0):.3f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    vf = (HDR if info["hdr"] else "") + (f"fps={fps}," if not info["image"] else "") + f"scale={w}:{h}:flags=area"
    cmd += ["-i", str(path), "-an", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    size = w * h * 3
    try:
        while True:
            b = p.stdout.read(size)
            if len(b) < size:
                break
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    finally:
        p.stdout.close()
        p.kill()
        p.wait()


def pcm(path, sr=16000, ch=1, t0=None, dur=None, speed=1.0):
    args = []
    if t0 is not None:
        args += ["-ss", f"{max(0, t0):.6f}"]
    if dur is not None:
        args += ["-t", f"{dur:.6f}"]
    args += ["-i", path, "-vn"]
    if abs(speed - 1) > 1e-3:
        s, chain = speed, []
        while s > 2:
            chain.append("atempo=2"); s /= 2
        while s < .5:
            chain.append("atempo=0.5"); s /= .5
        args += ["-af", ",".join(chain + [f"atempo={s:.5f}"])]
    raw = ff("-v", "error", *args, "-ac", ch, "-ar", sr, "-f", "f32le", "-", binary=True)
    x = np.frombuffer(raw, np.float32)
    return x.reshape(-1, ch) if ch > 1 else x


def rms_db(x, sr, hop=.01):
    n = int(sr * hop)
    m = len(x) // n
    if not m:
        return np.full(1, -90.0)
    return 10 * np.log10(np.mean(x[:m * n].reshape(m, n) ** 2, axis=1) + 1e-9)


_model = None


def _cuda_dlls():
    """Windows: библиотеки CUDA из pip-пакетов nvidia-* или torch, если они стоят."""
    import site
    for sp in {*site.getsitepackages(), site.getusersitepackages()}:
        for d in [*Path(sp).glob("nvidia/*/bin"), Path(sp) / "torch" / "lib"]:
            if d.is_dir():
                os.environ["PATH"] = str(d) + os.pathsep + os.environ["PATH"]


def _whisper(cpu=False):
    global _model
    if _model is None and os.name == "nt":
        _cuda_dlls()
    from faster_whisper import WhisperModel
    if cpu or _model is None:
        want = os.environ.get("MONTAGE_WHISPER")
        gpu = not cpu and shutil.which("nvidia-smi") is not None
        name = want or ("large-v3" if gpu else "medium" if (os.cpu_count() or 4) >= 12 else "small")
        log(f"  Whisper: {name} на {'видеокарте' if gpu else 'процессоре'} (первый раз скачивается модель)")
        _model = WhisperModel(name, device="cuda" if gpu else "cpu", compute_type="int8_float16" if gpu else "int8")
    return _model


def transcribe(path, cache, lang=None):
    """Слова с таймкодами: [{w, s, e}]. Результат кэшируется."""
    out = Path(cache) / f"words-{key(path)}-{lang or 'auto'}.json"
    if out.exists():
        return jload(out)
    if not probe(path)["audio"]:
        return {"lang": None, "words": []}
    x = pcm(path)
    if len(x) < 8000 or rms_db(x, 16000).max() < -55:
        return {"lang": None, "words": []}

    def go(cpu):
        segs, info = _whisper(cpu).transcribe(x, language=lang, word_timestamps=True, vad_filter=True,
                                              condition_on_previous_text=False)
        words = []
        for s in segs:
            if s.no_speech_prob > .6 and s.avg_logprob < -.8:
                continue  # выдуманный текст на музыке и шуме
            words += [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for w in s.words if w.word.strip()]
        return {"lang": info.language, "words": words}
    try:
        r = go(False)
    except Exception as e:  # нет CUDA-библиотек, мало памяти
        log(f"  видеокарта не подошла ({str(e)[:90]}), считаю на процессоре")
        try:
            r = go(True)
        except (RuntimeError, MemoryError):     # мало оперативной памяти: берём самую лёгкую модель
            log("  не хватает памяти, беру лёгкую модель: в словах возможны ошибки")
            os.environ["MONTAGE_WHISPER"] = "base"
            r = go(True)
    jsave(out, r)
    return r


@lru_cache(None)
def encoder():
    for enc in ("h264_nvenc", "h264_videotoolbox"):
        try:
            ff("-v", "error", "-f", "lavfi", "-i", "color=s=640x360:d=0.2", "-c:v", enc, "-f", "null", "-")
            return enc
        except MontageError:
            pass
    return "libx264"


def vcodec(q, fast=False):
    e = encoder()
    if e == "h264_nvenc":
        return ["-c:v", e, "-preset", "p3" if fast else "p6", "-rc", "vbr", "-cq", q, "-b:v", "0", "-maxrate", "160M", "-bufsize", "200M"]
    if e == "h264_videotoolbox":
        return ["-c:v", e, "-q:v", 80 if fast else 70]
    return ["-c:v", e, "-preset", "veryfast" if fast else "medium", "-crf", q]


def tc(t):
    t = int(t)
    h, m, s = t // 3600, t // 60 % 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
