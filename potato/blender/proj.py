# Where do points land in the 1080x1920 frame for a camera (loc, target, lens)? Used to design shots without rendering.
# python proj.py "loc" "target" lens name=x,y,z ...   -> pixel x,y (0..1080, 0..1920) and depth; '!' marks off-screen
import sys, math
import numpy as np
def proj(loc, tgt, lens, p):
    c, t, p = (np.array(v, dtype=float) for v in (loc, tgt, p)); f = t - c; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f)
    d = p - c; z = d @ f
    tv = 12 / lens; th = tv * 9 / 16
    return 540 + 540 * (d @ r) / (z * th), 960 - 960 * (d @ u) / (z * tv), z
if __name__ == "__main__":
    loc = eval(sys.argv[1]); tgt = eval(sys.argv[2]); lens = float(sys.argv[3])
    for a in sys.argv[4:]:
        n, xyz = a.split("="); x, y, z = proj(loc, tgt, lens, eval(xyz))
        off = "" if 0 <= x <= 1080 and 0 <= y <= 1920 and z > 0 else " !"
        print(f"{n:10s} x={x:6.0f} y={y:6.0f} d={z:5.2f}{off}")
def show(cams, pts):
    for cam in cams:
        print("==", cam)
        for n, p in pts.items():
            x, y, z = proj(cam[0], cam[1], cam[2], p); off = "" if 0 <= x <= 1080 and 0 <= y <= 1920 and z > 0 else " !"
            print(f"   {n:10s} x={x:6.0f} y={y:6.0f} d={z:5.2f}{off}")
