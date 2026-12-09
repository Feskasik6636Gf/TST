"""Запускается в Blender: читает story.py проекта и считает кадры."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
p = os.path.join(kit.DIR, "story.py")
with open(p, encoding="utf-8-sig") as fh:
    src = fh.read()
exec(compile(src, p, "exec"), {k: v for k, v in vars(kit).items() if not k.startswith("__")})
kit.play()
