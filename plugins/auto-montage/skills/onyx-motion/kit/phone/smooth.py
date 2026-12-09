"""Smoothness check of a video, frame by frame: how much the picture changes between neighbouring frames (a stand-in for speed).
   Finds   stutter - a frame that repeats the previous one inside a move (change near zero between two big changes);
           jolts   - the speed jumps up or down by more than a factor within one or two frames.
   usage: python phone/smooth.py video.mp4 [start end]      (prints the curve every 4th frame and the list of problems)"""
import subprocess, sys
import numpy as np
v = sys.argv[1]; a, b = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0, 1e9)
fps = eval(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', v], capture_output=True, text=True).stdout.strip().split(',')[0])
W, H = 108, 192
cmd = ['ffmpeg', '-v', 'error', '-ss', str(a), '-i', v] + (['-t', str(b - a)] if b < 1e8 else []) + ['-vf', 'scale=%d:%d' % (W, H), '-f', 'rawvideo', '-pix_fmt', 'gray', '-']
raw = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, dtype=np.uint8).reshape(-1, H, W).astype(np.float32)
d = np.abs(raw[1:] - raw[:-1]).mean(axis=(1, 2))
t = a + (np.arange(len(d)) + 1) / fps
print('%d frames at %g fps' % (len(raw), fps))
print(' '.join('%.2f:%.1f' % (t[i], d[i]) for i in range(0, len(d), 4)))
stut = [round(float(t[i]), 3) for i in range(1, len(d) - 1) if d[i] < 0.25 * min(d[i - 1], d[i + 1]) and min(d[i - 1], d[i + 1]) > 0.8]
sm = np.convolve(d, np.ones(3) / 3, mode='same')
jolt = [(round(float(t[i]), 2), round(float(sm[i - 2]), 1), round(float(sm[i + 2]), 1)) for i in range(3, len(d) - 3)
        if max(sm[i - 2], sm[i + 2]) > 4 and max(sm[i - 2], sm[i + 2]) > 2.6 * (min(sm[i - 2], sm[i + 2]) + 0.6) and abs(d[i]) < 60]
# keep one jolt per 0.15 s
out = []
for j in jolt:
    if not out or j[0] - out[-1][0] > 0.15: out.append(j)
print('stutter (repeated frame inside a move):', len(stut), stut[:30])
print('jolts (speed x2.6 within 4 frames; time, before, after):', len(out), out)
