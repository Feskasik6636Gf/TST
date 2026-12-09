"""Join the rendered chunks in story order, add the voiceover (-14 LUFS) and 1-2 word captions, write /tmp/final/*."""
import glob, json, os, re, subprocess, sys
os.makedirs("/tmp/final", exist_ok=True)
files = sorted(glob.glob("chunks/*/*.mp4"), key=lambda p: (int(re.search(r"s(\d)_", p).group(1)), int(re.search(r"_(\d{4})", p).group(1))))
print("chunks:", len(files)); open("/tmp/list.txt", "w").write("".join("file '%s'\n" % os.path.abspath(f) for f in files))
subprocess.run("ffmpeg -loglevel error -y -f concat -safe 0 -i /tmp/list.txt -c copy /tmp/video_raw.mp4", shell=True, check=True)
# captions from the voice word timings (whisper words, light spelling fixes)
W = json.load(open("voice/words.json")); FIX = {"королевская": "королевское", "поля": "поле", "каждый": "каждые", "ее": "её", "все": "всё"}
toks = []
for w in W:
    t = re.sub(r"[.,?!–—]", "", w["w"]).strip()
    if not t: continue
    if toks and (t.startswith("-") or toks[-1]["w"] in ("не",) and t == "сли"): toks[-1]["w"] = (toks[-1]["w"] + t.lstrip("-")) if t.startswith("-") else "несли"; toks[-1]["e"] = w["e"]; continue
    toks.append(dict(w=FIX.get(t, t), s=w["s"], e=w["e"]))
def ts(x): h = int(x // 3600); m = int(x % 3600 // 60); return "%d:%02d:%05.2f" % (h, m, x % 60)
ev = []; i = 0
while i < len(toks):
    grp = toks[i:i + 2] if len(toks[i]["w"]) < 5 and i + 1 < len(toks) and len(toks[i + 1]["w"]) < 7 else toks[i:i + 1]
    s = grp[0]["s"]; nxt = toks[i + len(grp)]["s"] if i + len(grp) < len(toks) else grp[-1]["e"] + 0.5
    ev.append("Dialogue: 0,%s,%s,Cap,,0,0,0,,%s" % (ts(s), ts(max(grp[-1]["e"], min(nxt, grp[-1]["e"] + 0.25))), " ".join(g["w"] for g in grp).upper())); i += len(grp)
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Cap,DejaVu Sans,86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,7,0,2,40,40,520,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
""" + "\n".join(ev) + "\n"
open("/tmp/cap.ass", "w").write(ass)
vf = "subtitles=/tmp/cap.ass"
af = "loudnorm=I=-14:TP=-2:LRA=11,apad"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "/tmp/video_raw.mp4", "-i", "voice/vo.mp3", "-vf", vf, "-af", af, "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-crf", "18", "-maxrate", "9M", "-bufsize", "18M", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", "/tmp/final/potato_short.mp4"], check=True)
subprocess.run("ffmpeg -loglevel error -y -i /tmp/final/potato_short.mp4 -vf scale=720:1280:flags=lanczos -c:v libx264 -crf 27 -preset slow -c:a aac -b:a 128k -movflags +faststart /tmp/final/potato_phone.mp4", shell=True, check=True)
subprocess.run("ffmpeg -hide_banner -i /tmp/final/potato_short.mp4 -af ebur128 -f null - 2>&1 | grep -E 'I:|Duration' | tail -2; ffmpeg -i /tmp/final/potato_short.mp4 -vf freezedetect=n=0.001:d=0.2 -an -f null - 2>&1 | grep -c freeze_start || true; ls -la /tmp/final", shell=True)
