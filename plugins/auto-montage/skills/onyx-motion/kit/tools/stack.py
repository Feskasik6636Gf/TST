"""16:9 films -> one 9:16 "breakdown" reel: 2 or 3 panels stacked, a label over each, a call to action in the middle.
   The first panel gives the length and the sound.

   two panels, the lower one is a screen recording (editor, timeline, code):
     python stack.py film.mp4 screen.mp4 --labels "Final Render" "Behind The Scenes" --cta "Comment \"FILE\"" --sub "I'll send you the project file" --out reel.mp4
   two panels, the lower one drawn from the film's own sound (moving waveform):
     python stack.py film.mp4 --wave --labels "Motion Design" "Sound Design" --cta "Comment \"SFX\"" --out reel.mp4
   three films in a column:
     python stack.py a.mp4 b.mp4 c.mp4 --title "3 products. 3 animations." --out reel.mp4

   Needs: ffmpeg on PATH, pip install pillow."""
import argparse, os, subprocess, sys, tempfile

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('panels', nargs='+')
ap.add_argument('--wave', action='store_true', help='add a panel with the moving waveform of the first film')
ap.add_argument('--labels', nargs='*', default=[])
ap.add_argument('--title', default='')
ap.add_argument('--cta', default='')
ap.add_argument('--sub', default='')
ap.add_argument('--accent', default='#35f08a')
ap.add_argument('--out', default='reel.mp4')
a = ap.parse_args()

W, H, BG = 1080, 1920, (8, 8, 9)
n = len(a.panels) + (1 if a.wave else 0)
if n not in (2, 3): sys.exit('give 2 or 3 panels (or one film and --wave)')

def probe(path, entry):
    return subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', entry, '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip()
dur = float(probe(a.panels[0], 'format=duration').split(',')[0])
num, den = probe(a.panels[0], 'stream=r_frame_rate').split(',')[0].split('/')
fps = round(float(num) / float(den))

def font(size, bold=True):
    for f in (['segoeuib.ttf', 'arialbd.ttf'] if bold else ['segoeui.ttf', 'arial.ttf']):
        try: return ImageFont.truetype(os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts', f), size)
        except OSError: pass
    return ImageFont.load_default()

# panel boxes. Two panels: labels above each, everything inside the safe zone y 220-1600. Three: tight column.
PW = 1040 if n == 2 else 996
PH = round(PW * 9 / 16)
X = (W - PW) // 2
ys = [300, 990] if n == 2 else [150, 150 + PH + 30, 150 + 2 * (PH + 30)]

ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
acc = tuple(int(a.accent.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
for i, y in enumerate(ys):
    d.rounded_rectangle([X - 2, y - 2, X + PW + 1, y + PH + 1], radius=10, outline=(255, 255, 255, 60), width=2)
    if i < len(a.labels):
        if n == 2: d.text((X + 6, y - 62), a.labels[i], font=font(42), fill=(255, 255, 255, 255))
        else: d.text((X + 18, y + 14), a.labels[i], font=font(34), fill=(255, 255, 255, 235))
if a.title: d.text((W // 2, 84 if n == 3 else 170), a.title, font=font(46), fill=(255, 255, 255, 255), anchor='mm')
if a.cta:
    cy = ys[-1] + PH // 2 if n == 2 else ys[1] + PH + 15
    f1, f2 = font(50), font(30, False)
    w1 = d.textlength(a.cta, font=f1); w2 = d.textlength(a.sub, font=f2) if a.sub else 0
    bw, bh = max(w1, w2) + 72, 150 if a.sub else 96
    d.rounded_rectangle([W / 2 - bw / 2, cy - bh / 2, W / 2 + bw / 2, cy + bh / 2], radius=22, fill=(10, 10, 11, 225), outline=acc + (255,), width=3)
    d.text((W // 2, cy - (26 if a.sub else 0)), a.cta, font=f1, fill=acc + (255,), anchor='mm')
    if a.sub: d.text((W // 2, cy + 36), a.sub, font=f2, fill=(235, 235, 238, 255), anchor='mm')
png = os.path.join(tempfile.mkdtemp(), 'overlay.png'); ov.save(png)

cmd = ['ffmpeg', '-v', 'error', '-y', '-i', a.panels[0]]
for p in a.panels[1:]:
    cmd += (['-loop', '1'] if p.lower().endswith(('.png', '.jpg', '.jpeg')) else ['-stream_loop', '-1']) + ['-i', p]
cmd += ['-loop', '1', '-i', png]
k = len(a.panels)                       # index of the overlay input
fc = [f'color=c=0x{BG[0]:02x}{BG[1]:02x}{BG[2]:02x}:s={W}x{H}:r={fps}[bg]']
names = []
for i in range(k):
    fc.append(f'[{i}:v]fps={fps},scale={PW}:{PH}:force_original_aspect_ratio=increase,crop={PW}:{PH},setsar=1[p{i}]'); names.append(f'p{i}')
if a.wave:
    fc.append(f'[0:a]showwaves=s={PW}x{PH}:mode=cline:rate={fps}:colors=0x{a.accent.lstrip("#")}:scale=sqrt,format=rgba[pw]'); names.append('pw')
last = 'bg'
for i, nm in enumerate(names):
    fc.append(f'[{last}][{nm}]overlay={X}:{ys[i]}[o{i}]'); last = f'o{i}'
fc.append(f'[{last}][{k}:v]overlay=0:0,format=yuv420p[v]')
cmd += ['-filter_complex', ';'.join(fc), '-map', '[v]', '-map', '0:a?', '-t', f'{dur:.3f}', '-r', str(fps),
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', a.out]
subprocess.run(cmd, check=True)
print(f'{a.out}: {W}x{H}, {dur:.2f} s, {fps} fps, {n} panels')
