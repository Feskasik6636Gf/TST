"""Voiceover -> word timestamps for Pearl Motion.
   python cues.py voice.wav --out <project folder> [--lang en] [--model small] [--prompt "Names, Brands"]
   Writes words.json and words.js (window.VO_WORDS = [{w, s, e}, ...]) and prints the heard text with times.
   Needs: ffmpeg on PATH, pip install faster-whisper numpy."""
import argparse, json, os, subprocess, sys, tempfile, wave

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('audio')
ap.add_argument('--out', default='.')
ap.add_argument('--lang', default=None)
ap.add_argument('--model', default='small')
ap.add_argument('--prompt', default=None, help='names and rare words to help recognition')
a = ap.parse_args()

tmp = os.path.join(tempfile.mkdtemp(), 'a.wav')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.audio, '-ar', '16000', '-ac', '1', '-c:a', 'pcm_s16le', tmp], check=True)
with wave.open(tmp, 'rb') as w:
    audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

from faster_whisper import WhisperModel  # noqa: E402

model = WhisperModel(a.model, device='cpu', compute_type='int8')
segs, info = model.transcribe(audio, language=a.lang, word_timestamps=True, initial_prompt=a.prompt)
words = []
for s in segs:
    print(f'[{s.start:6.2f}-{s.end:6.2f}] {s.text.strip()}')
    for x in s.words or []:
        words.append({'w': x.word.strip(), 's': round(float(x.start), 3), 'e': round(float(x.end), 3)})

os.makedirs(a.out, exist_ok=True)
with open(os.path.join(a.out, 'words.json'), 'w', encoding='utf-8') as f:
    json.dump(words, f, ensure_ascii=False, indent=0)
with open(os.path.join(a.out, 'words.js'), 'w', encoding='utf-8') as f:
    f.write('window.VO_WORDS = ' + json.dumps(words, ensure_ascii=False) + ';\n')
print(f'{len(words)} words, language {info.language}, {len(audio) / 16000:.2f} s -> words.json, words.js', file=sys.stderr)
