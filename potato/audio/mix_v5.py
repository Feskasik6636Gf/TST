# Sound mix for the Blender cut (19 shots). Voice (edge-tts) + Mixkit music bed + Mixkit effects on the actions.
import sys, os, random
HERE = os.path.dirname(os.path.abspath(__file__)); RC = os.environ.get("RC_ROOT") or os.path.dirname(HERE)   # project root; this file lives in <project>/_audio
sys.path.insert(0, HERE); os.chdir(os.path.join(HERE, "lib"))
from mixlib import Mix
DUR = 59.0
VO = os.path.join(RC, "public", "audio", "vo.wav")
m = Mix(DUR)
m.add("m_595.mp3", 0.0, target=-25, dur=DUR, loop=True, bus="music", fin=0.02, fout=1.5)
random.seed(5)
# v7: only real recordings (Mixkit foley / field recordings). No whooshes, pops, "bloops" or UI sounds: they are sound design, not recordings.
# H01 hook: three gulps, the glass slammed down on the table
m.add("x_sip.mp3", 0.62, target=-25); m.add("x_glass_clink.mp3", 1.74, target=-29); m.add("r_wood.mp3", 1.74, target=-31)
# H02 Hamburg: street air, the counter ticks, every second one falls
m.add("r_street.mp3", 3.7, target=-41, dur=4.4, fin=0.5, fout=0.8, start=10.0); m.add("r_fastclock.mp3", 4.45, target=-34, dur=1.5, fout=0.15)
for k in range(7): m.add("r_fall.mp3", 6.45 + k * 0.09 + random.random() * 0.04, target=-33 - random.random() * 3, pan=random.uniform(-0.6, 0.6))
# H03-H04 Koch, into the eyepiece: water bubbles of the microbes
m.add("x_deep_bubbles.mp3", 9.95, target=-34, dur=2.2, fout=0.5)
# H05 Munich: calendar flips, the jar of soil
for k in range(8): m.add("x_page.mp3", 13.55 + k * 0.14, target=-37, pan=0.3)
m.add("r_wood.mp3", 16.0, target=-31)
# H06 train
m.add("x_steam_train.mp3", 16.85, target=-23, dur=3.75, fin=0.1, fout=0.4); m.add("x_horn_far.mp3", 17.15, target=-31, dur=2.0, fout=0.5)
# H07 soda, H08 the stomach
m.add("x_soda.mp3", 20.5, target=-29, dur=2.2, fout=0.5); m.add("x_sip.mp3", 21.0, target=-27)
m.add("x_deep_bubbles.mp3", 23.0, target=-35, dur=2.1, fout=0.5)
# H09 cake, eager students, refusal
m.add("x_crowd_cheer.mp3", 26.4, target=-30, dur=1.2, fout=0.4); m.add("r_wood.mp3", 27.73, target=-31)
# H10 soldier: distant thunder-like rumble of the guns
m.add("r_thunder.mp3", 29.75, target=-30, dur=2.6, fin=0.1, fout=1.0)
# H11 drink
m.add("x_sip.mp3", 31.25, target=-25); m.add("x_glass_clink.mp3", 32.2, target=-31)
# H12 the week: fast clock
m.add("x_clock.mp3", 33.9, target=-33, dur=2.9, fout=0.4, rate=1.6)
# H13 Munich 1854 street air, the medal taps
m.add("r_street.mp3", 39.2, target=-41, dur=3.5, fin=0.5, fout=0.8, start=20.0)
for k in range(4): m.add("r_metal.mp3", 41.7 + k * 0.17, target=-36)
# H16 filter, H17 street, H18 jars, H19 final
m.add("x_pour.mp3", 49.6, target=-31, dur=1.3, fout=0.3)
m.add("r_street.mp3", 50.9, target=-41, dur=3.3, fin=0.5, fout=0.8, start=30.0)
m.add("r_pourwater.mp3", 55.5, target=-35, dur=0.9, fout=0.3); m.add("x_glass_clink.mp3", 57.25, target=-29)
print(m.render(VO, os.path.join(HERE, "mix_final.wav"), vo_target=-16.0, duck_db=6.0, end_fade=0.6))
