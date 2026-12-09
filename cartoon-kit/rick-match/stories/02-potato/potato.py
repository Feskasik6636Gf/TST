"""02 potato: "He posted soldiers to guard a potato field and told them to look the other way."  VO 77.3 s, 8 scenes.
blender -b -y --factory-startup -P potato.py -- --scene N --out DIR [--samples 8] [--pct 40] [--frames a-b|a,b] [--cpu] [--simonly]
Scene frame f=1 is the VO time SCENE_T[N][0]. One key light, cards face the camera, ONE continuous camera path per scene."""
import bpy, os, sys, json, math, random, time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d"), os.path.join(HERE, "rig")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import r4lib as R4
import toonrig as TR

FPS = 24
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
WORDS_PATH = os.path.join(REPO, "voice", "words.json")
SCENE_T = {1: (0.0, 4.9), 2: (4.9, 9.2), 3: (9.2, 24.4), 4: (24.4, 33.6), 5: (33.6, 42.2), 6: (42.2, 57.6), 7: (57.6, 67.8), 8: (67.8, 77.3)}
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
SN = int(arg("--scene", "1")); T0, T1 = SCENE_T[SN]; NF = int(round((T1 - T0) * FPS))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "dbg", "s%d_test" % SN)))
SPP = int(arg("--samples", "8")); PCT = int(arg("--pct", "40"))
fr = arg("--frames", "1-%d" % NF)
FRAMES = [f for part in fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
t0 = time.time()
def log(*x): print("[s%d %.0fs]" % (SN, time.time() - t0), *x, flush=True)
def V(*c): return Vector(c)
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def smooth(x0, x1, f): return ease((f - x0) / max(1e-6, (x1 - x0)))
def fof(t): return int(round((t - T0) * FPS)) + 1       # VO second -> scene frame

bpy.ops.wm.read_factory_settings(use_empty=True)
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.resolution_percentage = PCT; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
sc.render.use_persistent_data = True
if "--cpu" in a: sc.cycles.device = "CPU"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.03; cam.data.clip_end = 600; cam.rotation_mode = "QUATERNION"
cam.data.dof.use_dof = True; cam.data.dof.aperture_blades = 7

# ================================================================ the world
DAY, NIGHT = "kloofendal_48d_partly_cloudy_puresky_4k.hdr", "kloppenheim_07_puresky_4k.hdr"
def gz(x, y):
    z = 0.05 * S.fbm(x, y, 0.07, 2, 3.0) + max(0.0, math.hypot(x, y - 10) - 70) * 0.03
    if 5.5 < y < 31 and abs(x) < 17:   # furrows run away from the lens: rows of ridges
        z += 0.085 * (0.5 + 0.5 * math.sin(x * 2.5)) * smooth(5.5, 7.5, y) * smooth(31, 29, y) * smooth(17, 15, abs(x))
    return z

def moon_plain(az, el, dist=650.0, R=22.0):
    d = Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=48, ring_count=24, location=Vector((0, 10, 1.5)) + d * dist); o = bpy.context.active_object
    o.data.materials.append(S.flat_mat("moon_plain", "#f2f0e6", rough=1.0, emit=4.5)); o.visible_shadow = False; o.visible_glossy = False

def sky_light(time_of_day):
    if time_of_day == "night":
        S.sky(NIGHT, 1.0, rot=40, sky_only=(1.7, 0.75), tint="#a8b8ff", sat=1.25)
        s = S.sun(205, 32.0, 4.2, "#b8ccff", angle=0.5, name="moon"); key = S.key_from_sun(s); moon_plain(205, 32.0); S.star_dome(center=(0, 10, 0.0))
        S.sun(25.0, 40.0, 0.7, "#7a90d8", angle=55.0, name="sky_fill", shadow=False)
        sc.view_settings.exposure = 0.55; hz = ("#9aaee0", 0.0006)
    else:
        el, en, col = {"day": (34.0, 8.5, "#fff2dc"), "morning": (16.0, 8.5, "#ffd0a0"), "dusk": (9.0, 8.0, "#ff9a5a")}[time_of_day]
        S.sky(DAY, 1.0, sky_only=(1.05, 1.0), sun_az=-62, sat=1.3)
        SA = S.sky_sun_az(-62); s = S.sun(SA, el, en, col, angle=S.KEY_ANGLE); key = S.key_from_sun(s)
        S.bounce_fill(s, 0.4, "#cfe0ff" if time_of_day == "day" else "#ffd8b8")
        sc.view_settings.exposure = {"day": 0.0, "morning": 0.3, "dusk": 0.45}[time_of_day]; hz = ("#ffe8c8", 0.0007)
    S.haze((0, 10, 12), (400, 400, 26), hz[1], hz[0], 0.7)
    return key

def world(time_of_day="day", manor=True, potatoes=1.0, seed=3):
    key = sky_light(time_of_day)
    hc = "#2e3c60" if time_of_day == "night" else "#e8d0a8"
    gm = S.ground_mat("ground", ([("leafy_grass", "#4a6a6a", 3.0, 0.55), ("dry_ground_01", "#5a4a5a", 2.5, 0.7), ("raked_dirt", "#4a3a4a", 2.0, 0.7)] if time_of_day == "night" else [("leafy_grass", "#7a9a3c", 3.0, 0.55), ("dry_ground_01", "#7a5a3a", 2.5, 0.7), ("raked_dirt", "#6a4a30", 2.0, 0.7)]),
                      haze_col=hc, haze_d=(80, 900, 0.8))
    S.ground("ground", (330, 260), (330, 260), gz, gm, {"g1": lambda x, y: 1.0 if (5.5 < y < 31 and abs(x) < 17) else 0.0,
             "g2": lambda x, y: 1.0 if (5.5 < y < 31 and abs(x) < 17 and math.sin(x * 2.5) < 0.2) else 0.0}, center=(0, 20))
    hm = S.ground_mat("hills", [("forest_ground_04", "#6a8a40", 8, 0.4)], haze_col=hc, haze_d=(120, 1400, 0.93))
    S.hill_ring("hills", 0, 20, 140, 900, 90, hm, seed=3.0)
    green = ("#2a4a1a", "#559a2a", "#9acb50") if time_of_day != "night" else ("#1a2f28", "#3a5f4a", "#7aa890")
    if potatoes > 0:
        S.grass_scatter(int(1300 * potatoes), lambda r: (r.uniform(-15, 15), r.uniform(6.8, 29)), gz, tint=green, h=(0.34, 0.52), seed=seed, low=2, shadow=True)
        S.grass_scatter(260, lambda r: (r.uniform(-9, 9), r.uniform(-3, 5.2)), gz, tint=("#3a5a1a", "#7aaa3a", "#c8d86a"), h=(0.18, 0.34), seed=seed + 5, low=1, shadow=True)
    S.fence([(-17 + 3.4 * k, 6.0) for k in range(11)] + [(17, 6.0)], gz, seed=1)
    S.fence([(-17, 6.0)] + [(-17, 6.0 + 4.0 * k) for k in range(1, 7)], gz, seed=2)
    S.fence([(17, 6.0)] + [(17, 6.0 + 4.0 * k) for k in range(1, 7)], gz, seed=4)
    if manor:
        S.F.farmhouse((-24.0, 66.0, gz(-24, 66)), math.radians(185), s=1.9, color="#e6d4a8", trim="#f4efe2", roof="#4a5a8a", name="manor", night=(time_of_day == "night"))
        S.F.barn((30.0, 46.0, gz(30, 46) - 0.1), math.radians(200), s=1.4, name="barn_f", color="#8a5a3a", night=(time_of_day == "night"))
        S.F.windmill((-34.0, 40.0, gz(-34, 40)), math.radians(170), s=1.2, spin=1.0)
    S.trees(14, lambda r: (r.choice([-1, 1]) * r.uniform(24, 70), r.uniform(0, 70)), gz, h=(6, 9), seed=2, leaf="#6a9a4a" if time_of_day != "night" else "#3a5a4a")
    return key

# ================================================================ cast
TOONS = []
KEY = None
def person(name, role, pos, h=1.85, seed=0, root=None):
    p = Vector(pos); t = TR.Toon(name, role, h, KEY, cam, seed=seed, root=root or (lambda f, p=p: p.copy())); TOONS.append(t); return t
EXPR = dict(smirk=dict(eo=0.75, mouth="smirk"), sly=dict(eo=0.55, mouth="smirk"))
def face(t, f, kind, **kw):   # a named face over the controls the rig knows
    P = dict(
        neutral=dict(eo=0.8, arc=0.0, mo_open=0.0, mo_smile=0.1, brow=0.0),
        smug=dict(eo=0.6, arc=0.0, mo_open=0.0, mo_smile=0.7, mo_asym=0.8, brow=-0.05),
        laugh=dict(eo=0.0, arc=1.0, mo_open=0.65, mo_smile=0.95, mo_wide=1.2, mo_teeth=1.0, brow=0.05),
        bored=dict(eo=0.45, arc=0.0, mo_open=0.0, mo_smile=0.0, brow=0.03),
        whistle=dict(eo=0.7, arc=0.0, mo_open=0.2, mo_smile=0.0, mo_wide=0.5, brow=0.04),
        shock=dict(eo=1.0, ew=1.0, mo_open=0.7, mo_smile=0.0, brow=0.12, brow_lift=0.08),
        sad=dict(eo=0.8, ew=0.3, mo_open=0.0, mo_smile=-0.3, brow=0.14),
        scheme=dict(eo=0.5, arc=0.0, mo_open=0.0, mo_smile=0.8, mo_asym=0.9, brow=-0.15),
        proud=dict(eo=0.5, arc=0.4, mo_open=0.2, mo_smile=0.9, brow=0.0),
        grin=dict(eo=0.0, arc=1.0, mo_open=0.3, mo_smile=1.0, mo_teeth=1.0),
        worry=dict(eo=0.95, ew=0.5, mo_open=0.1, mo_smile=-0.2, brow=0.12, sweat=0.0),
    )[kind]; P = dict(P); P.update(kw); t.key(f, **P)

def finish_cast(frames):
    for t in TOONS: t.solve(frames)

def fire_camera(keys):
    path = R4.FlowCamL(keys); path.key_camera(cam, range(1, NF + 1)); return path

# ================================================================ scenes
def scene1():
    """0-4.9 s "Он поставил солдат охранять картофельное поле и велел им смотреть в другую сторону." King, back row of soldiers looking away."""
    global KEY
    KEY = world("morning"); k = person("king", "king", (0.0, 3.4, 0.0), 1.85, seed=1)
    xs = [-6.2, -3.6, -1.3, 1.4, 3.8, 6.4]; ys = [8.4, 7.6, 8.9, 7.4, 8.6, 7.9]
    sol = [person("sol%d" % i, "soldier", (x, y, 0.0), 1.82 + 0.03 * (i % 3), seed=10 + i) for i, (x, y) in enumerate(zip(xs, ys))]
    # king: smug, nods, hands behind his back then one hand sweeping the field on "велел" (~3.7 s)
    face(k, 1, "smug"); k.key(1, lean=-2, tilt=-3, aLx=-0.9, aLy=2.8, aRx=1.0, aRy=2.8, fL=0, fR=0)
    k.key(fof(0.9), lean=2, tilt=2); k.key(fof(2.6), lean=-3, tilt=-5, aRx=1.2, aRy=3.2)
    k.key(fof(3.3), lean=4, tilt=3, aRx=1.9, aRy=6.0, squash=1.04); k.key(fof(3.9), lean=3, aRx=2.4, aRy=5.6); k.key(fof(4.6), lean=0, aRx=1.0, aRy=3.0, squash=1.0)
    face(k, fof(2.4), "scheme"); face(k, fof(3.4), "proud"); face(k, fof(4.4), "smug")
    for i, t in enumerate(sol):   # each one stares somewhere else; one counts clouds, one whistles
        face(t, 1, "bored", look=(1.0 if i % 2 else -1.0)); t.key(1, tilt=(-4 if i % 2 else 5), lean=(1 if i % 2 else -1))
        t.key(fof(1.0 + 0.25 * i), tilt=(-6 if i % 2 else 7), lean=(2 if i % 2 else -2), hop=0.0)
        t.key(fof(3.8 + 0.1 * i), tilt=(-10 if i % 2 else 10), look=(1.0 if i % 2 else -1.0))
    face(sol[2], fof(1.2), "whistle", look=-1.0); face(sol[2], fof(2.2), "bored", look=-1.0); sol[2].key(fof(1.4), tilt=12); sol[2].key(fof(2.6), tilt=-14, look=-1.0)
    face(sol[4], fof(3.7), "whistle", look=1.0)
    keys = [(1, V(-3.0, -4.2, 1.55), V(0.0, 5.5, 1.7), 30.0), (40, V(-1.7, -2.6, 1.5), V(0.0, 5.0, 1.7), 34.0),
            (80, V(-0.5, -1.2, 1.45), V(0.0, 5.0, 1.65), 38.0), (118, V(0.0, -0.4, 1.45), V(0.0, 5.0, 1.6), 40.0)]
    return keys, (lambda f: V(0, 3.4, 1.5), 3.5)

def scene2():
    """4.9-9.2 s the court laughs: king centre, courtiers in wigs, one wig flies off."""
    global KEY
    KEY = world("morning"); k = person("king", "king", (0.0, 4.0, 0.0), 1.85, seed=1)
    pts = [(-2.0, 5.0), (-1.0, 6.2), (1.3, 5.8), (2.2, 4.8), (-3.3, 7.0), (3.3, 7.2)]
    cs = [person("c%d" % i, "courtier", (x, y, 0.0), 1.78 + 0.04 * (i % 2), seed=30 + i) for i, (x, y) in enumerate(pts)]
    face(k, 1, "smug")
    for i, t in enumerate(cs):
        f0 = 1 + 3 * i; face(t, f0, "laugh"); t.key(f0, lean=-4); t.key(f0 + 5, lean=5, hop=0.1, tilt=-8, squash=1.04); t.key(f0 + 10, lean=-5, hop=0.0, tilt=6, squash=0.97)
        for j in range(f0 + 15, NF, 10): t.key(j, lean=(5 if (j // 10 + i) % 2 else -5), hop=(0.12 if (j // 10 + i) % 3 == 0 else 0.0), tilt=(-8 if (j // 10 + i) % 2 else 8), squash=(1.04 if (j // 10) % 2 else 0.97))
    k.key(1, lean=0, tilt=0); k.key(40, lean=-2, tilt=3); k.key(90, lean=2, tilt=-3)
    keys = [(1, V(1.8, -0.2, 1.75), V(0.0, 5.2, 1.5), 28.0), (50, V(1.0, 0.4, 1.7), V(0.0, 5.4, 1.5), 27.0), (NF, V(0.0, 0.9, 1.7), V(0.0, 5.5, 1.5), 26.0)]
    return keys, (lambda f: V(0, 4.0, 1.5), 4.5)


# ---- helpers for walking, carrying and time-lapse
def fwd_of(root_fn, f):
    d = root_fn(f + 0.5) - root_fn(f - 0.5); d.z = 0
    return d.normalized() if d.length > 1e-5 else V(1, 0, 0)
def make_steps(root_fn, f_a, f_b, period=12, swing=7, lead=0.3, side=0.09, phase=0.0, arc=0.16):
    ev = {"L": [], "R": []}; k = 0
    while True:
        for s_, off in (("L", 0.0), ("R", period / 2)):
            fl = f_a + phase + k * period + off; fd = fl + swing
            r_ = root_fn(fd); F_ = fwd_of(root_fn, fd); Sd = V(F_.y, -F_.x, 0) * (side if s_ == "L" else -side)
            p = r_ + F_ * lead + Sd; p.z = 0.0; ev[s_].append((fl, fd, p, arc))
        k += 1
        if f_a + phase + k * period > f_b + period: break
    return ev
def plant_fn(ev, start):
    def fn(f):
        cur = start.copy()
        for (fl, fd, tgt, arc) in ev:
            if f < fl: return cur
            if f < fd:
                t = (f - fl) / (fd - fl); e = t * t * (3 - 2 * t); p = cur.lerp(tgt, e); p.z += arc * math.sin(math.pi * t); return p
            cur = tgt
        return cur
    return fn
def walker(name, role, pts, f_a, speed, h=1.8, seed=0, start_hold=True):
    """walks the polyline pts at `speed` m/frame from frame f_a; feet planted by world-space steps"""
    P = [Vector(p) for p in pts]; cum = [0.0]
    for p0, p1 in zip(P, P[1:]): cum.append(cum[-1] + (p1 - p0).length)
    def at(d):
        d = max(0.0, min(cum[-1], d)); i = max(j for j in range(len(P) - 1) if cum[j] <= d) if len(P) > 1 else 0
        if i >= len(P) - 1: return P[-1].copy()
        return P[i].lerp(P[i + 1], (d - cum[i]) / max(1e-6, cum[i + 1] - cum[i]))
    def root(f):
        t = f - f_a
        return at(0.0 if t <= 0 else speed * (t - 2.5 * (1 - math.exp(-t / 2.5))))
    t = person(name, role, P[0], h, seed=seed, root=root)
    f_end = f_a + int(cum[-1] / speed) + 8
    ev = make_steps(root, f_a, f_end, period=12, swing=7, lead=0.3, phase=seed % 3)
    t.plant["L"] = plant_fn(ev["L"], P[0] + V(-0.1, 0.1, 0)); t.plant["R"] = plant_fn(ev["R"], P[0] + V(0.1, -0.1, 0))
    d0 = (P[1] - P[0]); t.key(1, pL=0, pR=0, dir=(1 if d0.x >= 0 else -1)); t.key(max(1, f_a - 2), pL=0, pR=0); t.key(f_a + 3, pL=1, pR=1)
    t.key(f_end, pL=1, pR=1); t.key(f_end + 6, pL=0, pR=0)
    return t, f_end
CARRY = []
def carry(t, n=1, r=0.12, col="#8a6a3a"):
    """brown tubers held in a hand (follow the hand every frame)"""
    out = []
    for i in range(n):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=14, ring_count=8); o = bpy.context.active_object; o.scale = (1.25, 0.9, 0.85)
        o.data.materials.append(S.flat_mat("tuber%d" % len(CARRY), col, rough=0.8)); o.hide_render = True; CARRY.append((o, t, i)); out.append(o)
    return out
def world_lapse(f_keys):
    """time-lapse: key the sun's height/colour/energy, the sky's tint and strength over f_keys=[(frame, dict(el, en, col, sky, tint, expo))]"""
    suns = {o.name: o for o in bpy.data.objects if o.type == "LIGHT"}
    sun_o = suns["sun"]; fill = suns.get("bounce_fill"); w = sc.world; nt = w.node_tree
    bgs = [n for n in nt.nodes if n.type == "BACKGROUND"]; tints = []
    for bg in bgs:
        src = bg.inputs["Color"].links[0].from_socket; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0; nt.links.new(src, mx.inputs["A"]); nt.links.new(mx.outputs["Result"], bg.inputs["Color"]); tints.append(mx)
    base_en = sun_o.data.energy; moon = S.sun(40.0, 40.0, 0.0, "#a8b8ff", angle=0.55, name="moon_l")
    az0 = math.degrees(math.atan2(sun_o["dir_from"][1], sun_o["dir_from"][0]))
    for f, d in f_keys:
        el = d["el"]; az = az0
        dd = -Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
        sun_o.rotation_quaternion = dd.to_track_quat("-Z", "Y"); sun_o.keyframe_insert("rotation_quaternion", frame=f)
        sun_o.data.energy = d["en"]; sun_o.data.keyframe_insert("energy", frame=f); sun_o.data.color = S.lin(d["col"])[:3]; sun_o.data.keyframe_insert("color", frame=f)
        if fill: fill.data.energy = d["en"] * 0.4; fill.data.keyframe_insert("energy", frame=f)
        md = -Vector((math.cos(math.radians(38)) * math.cos(math.radians(140)), math.cos(math.radians(38)) * math.sin(math.radians(140)), math.sin(math.radians(38))))
        moon.rotation_mode = "QUATERNION"; moon.rotation_quaternion = md.to_track_quat("-Z", "Y"); moon.keyframe_insert("rotation_quaternion", frame=f)
        moon.data.energy = d.get("moon", 0.0); moon.data.keyframe_insert("energy", frame=f)
        for mx in tints: mx.inputs["B"].default_value = S.lin(d["tint"]); mx.inputs["B"].keyframe_insert("default_value", frame=f)
        sc.view_settings.exposure = d["expo"]; sc.view_settings.keyframe_insert("exposure", frame=f)
    S_ONE_NOTE.append("lapse")
S_ONE_NOTE = []

def huts(spec, tod="day"):
    for (x, y, rz, sz, col) in spec:
        S.F.farmhouse((x, y, gz(x, y)), math.radians(rz), s=sz, color=col, trim="#e8dcc0", roof="#6a4a38", name="hut", night=(tod == "night"), seed=int(abs(x) * 7))

def scene3():
    """9.2-24.4 s hunger / potatoes grow everywhere / the peasants hate them."""
    global KEY
    KEY = world("day", manor=False, potatoes=0.6)
    huts([(-10, 17, 160, 1.0, "#d8c8a0"), (8, 19, 200, 1.1, "#cdbb94"), (24, 15, 215, 0.9, "#d8c8a0")])
    roles = ["peasant", "peasant2", "peasant3", "peasant4", "peasant5"]; xs = [-2.4, -1.2, 0.1, 1.3, 2.5]; ys = [6.4, 4.8, 5.6, 4.4, 6.0]
    ps = [person("p%d" % i, r, (x, y, 0.0), 1.72 + 0.05 * (i % 3), seed=40 + i) for i, (r, x, y) in enumerate(zip(roles, xs, ys))]
    for i, t in enumerate(ps):
        face(t, 1, "sad"); t.key(1, lean=(-3 if i % 2 else 3), tilt=(6 if i % 2 else -6), aLx=-0.5, aLy=3.0, aRx=0.6, aRy=3.0)
        for j in range(20, fof(18.2), 36): t.key(j + 3 * i, lean=(-4 if (j // 36 + i) % 2 else 4), tilt=(7 if (j // 36 + i) % 2 else -7), squash=0.98)
        f_h = fof(18.4) + 3 * i   # "ненавидели": recoil, pointing, shaking heads
        face(t, f_h, "shock"); t.key(f_h, lean=-9, tilt=-10, aLx=-1.3, aLy=5.2, aRx=1.4, aRy=5.2, squash=1.05); t.key(f_h + 8, lean=6, tilt=8, aLy=4.2, aRy=5.6)
        face(t, fof(21.0) + 2 * i, "sad", ew=0.0); t.key(fof(21.0) + 2 * i, lean=-5, tilt=-9, aLx=-0.9, aLy=3.4, aRx=1.0, aRy=3.4)
        t.key(fof(23.0) + 2 * i, lean=5, tilt=7)
    keys = [(1, V(2.6, -0.4, 1.8), V(0.0, 5.2, 1.4), 24.0), (120, V(1.6, 0.4, 1.75), V(0.1, 5.2, 1.4), 25.0),
            (240, V(0.6, 0.9, 1.7), V(0.1, 5.2, 1.4), 26.0), (365, V(-0.6, 1.3, 1.65), V(0.2, 5.2, 1.4), 27.0)]
    return keys, (lambda f: V(1.0, 5.3, 1.4), 4.5)

def scene4():
    """24.4-33.6 s he sends sacks, they refuse; then the trick: guards by day, gone at night. ONE locked shot, light day -> night."""
    global KEY
    KEY = world("day", manor=True, potatoes=1.0)
    xs = [-2.6, -1.3, 0.0, 1.3, 2.6]; ys = [8.0, 7.4, 8.4, 7.4, 8.1]
    sol = []
    for i, (x, y) in enumerate(zip(xs, ys)):
        t, fe = walker("sol%d" % i, "soldier", [(x, y, 0), (x + (22 if i % 2 else -22), y + 1.0, 0)], fof(30.0) + 5 * i, 0.075, 1.82, seed=10 + i); sol.append(t)
        face(t, 1, "bored", look=(1.0 if i % 2 else -1.0)); t.key(1, tilt=(-5 if i % 2 else 5)); t.key(fof(26.0) + 3 * i, tilt=(8 if i % 2 else -8))
        face(t, fof(30.0) + 5 * i, "grin", look=0.0)
    world_lapse([(1, dict(el=34, en=8.5, col="#fff2dc", tint="#ffffff", expo=0.0)), (fof(28.0), dict(el=30, en=8.5, col="#fff2dc", tint="#ffffff", expo=0.0)),
                 (fof(29.6), dict(el=9, en=7.5, col="#ff9a5a", tint="#ffd8b0", expo=0.25)), (fof(30.8), dict(el=0.5, en=2.0, col="#ff6a40", tint="#8a88c8", expo=0.6, moon=1.5)),
                 (fof(31.9), dict(el=-6, en=0.0, col="#6a78d0", tint="#a8b8ff", expo=0.55, moon=4.2)), (NF, dict(el=-6, en=0.0, col="#6a78d0", tint="#a8b8ff", expo=0.55, moon=4.2))])
    keys = [(1, V(-0.6, 2.4, 1.8), V(0.0, 8.0, 1.5), 23.0), (110, V(-0.3, 2.7, 1.8), V(0.0, 8.0, 1.5), 23.6), (NF, V(0.0, 3.0, 1.8), V(0.0, 8.0, 1.5), 24.0)]
    return keys, (lambda f: V(0.0, 8.0, 1.4), 6.0)

def scene5():
    """33.6-42.2 s night: peasants think 'if guarded it is valuable', the first one climbs the fence."""
    global KEY
    KEY = world("night", manor=True, potatoes=1.0)
    p0 = person("p0", "peasant", (-0.4, 3.6, 0.0), 1.75, seed=50); p1 = person("p1", "peasant2", (1.0, 3.2, 0.0), 1.72, seed=51); p2 = person("p2", "peasant3", (-1.8, 3.0, 0.0), 1.78, seed=52)
    for t in (p0, p1, p2): face(t, 1, "worry"); t.key(1, lean=-3, tilt=-4, aLx=-0.6, aLy=3.4, aRx=0.7, aRy=3.4)
    face(p0, fof(34.6), "scheme"); p0.key(fof(34.6), lean=4, tilt=5, aRx=1.0, aRy=6.2, squash=1.04); p0.key(fof(36.0), lean=-3, tilt=-3, aRy=3.4)
    face(p1, fof(36.4), "shock"); p1.key(fof(36.4), lean=-7, tilt=-8, aRx=1.4, aRy=5.4); p1.key(fof(38.0), lean=3, aRy=3.4); face(p1, fof(38.0), "scheme")
    face(p2, fof(37.4), "scheme"); p2.key(fof(37.4), lean=5, tilt=6, aLx=-1.3, aLy=5.2); p2.key(fof(39.0), lean=-2)
    # the climber goes over the fence: hop, hang, drop
    cl = person("cl", "peasant4", (2.3, 2.8, 0.0), 1.74, seed=53, root=lambda f: V(2.3 + 0.5 * smooth(fof(39.0), fof(40.6), f), 2.8 + 3.8 * smooth(fof(39.3), fof(41.0), f), 0.45 * math.sin(math.pi * smooth(fof(39.5), fof(40.6), f)) * 1.2))
    face(cl, 1, "worry", look=-1.0); face(cl, fof(39.4), "scheme"); cl.key(fof(39.0), lean=-3); cl.key(fof(40.0), lean=10, aLy=6.2, aRy=6.2, squash=1.06); cl.key(fof(41.0), lean=-4, aLy=3.4, aRy=3.4, squash=0.95)
    sold = person("s0", "soldier", (3.4, 8.0, 0.0), 1.82, seed=60); face(sold, 1, "whistle", look=-1.0); sold.key(1, tilt=10, look=-1.0)
    keys = [(1, V(0.8, -0.8, 1.7), V(0.2, 3.6, 1.4), 25.0), (110, V(0.6, -0.4, 1.65), V(0.3, 3.5, 1.4), 26.0), (NF, V(0.5, 0.2, 1.7), V(0.5, 3.9, 1.5), 27.0)]
    return keys, (lambda f: V(0.0, 3.4, 1.4), 5.0)

def scene6():
    """42.2-57.6 s the night heist: peasants dig and carry tubers, plant at home; soldiers look the other way."""
    global KEY
    KEY = world("night", manor=True, potatoes=1.0)
    runners = []
    paths = [[(-8, 6.5, 0), (-3, 11, 0), (4, 16, 0)], [(8, 7.0, 0), (2, 12, 0), (-5, 17, 0)], [(-2, 20, 0), (-1, 11, 0), (-6, 4.0, 0)], [(5, 22, 0), (3, 12, 0), (7, 4.2, 0)]]
    roles = ["peasant", "peasant2", "peasant3", "peasant4"]
    for i, pt in enumerate(paths):
        t, fe = walker("w%d" % i, roles[i], pt, 8 + 14 * i, 0.07, 1.74, seed=70 + i); runners.append(t); face(t, 1, "scheme"); carry(t, 1)
    dig = [person("d%d" % i, r, (x, y, 0.0), 1.72, seed=80 + i) for i, (r, x, y) in enumerate([("peasant5", -3.5, 12.2), ("peasant", 3.2, 13.4)])]
    for i, t in enumerate(dig):
        face(t, 1, "scheme")
        for j in range(4, NF, 20): t.key(j + 4 * i, lean=-9, squash=0.94, aLy=1.2, aRy=1.2, tilt=-6); t.key(j + 4 * i + 10, lean=4, squash=1.04, aLy=4.0, aRy=4.0, tilt=3)
    sol = [person("s%d" % i, "soldier", (x, y, 0.0), 1.82, seed=90 + i) for i, (x, y) in enumerate([(-7.0, 9.0), (7.4, 9.6)])]
    for i, t in enumerate(sol):
        face(t, 1, "whistle", look=(-1.0 if i else 1.0))
        for j in range(10, NF, 40): t.key(j + 7 * i, tilt=(12 if (j // 40 + i) % 2 else -12), look=(-1.0 if i else 1.0)); face(t, j + 7 * i + 18, "bored", look=(-1.0 if i else 1.0))
    keys = [(1, V(-6.0, -3.0, 2.2), V(0.0, 10.0, 1.3), 25.0), (130, V(-2.0, -1.0, 2.1), V(0.0, 10.5, 1.3), 28.0), (250, V(2.4, -0.2, 2.0), V(0.0, 11.0, 1.3), 30.0), (NF, V(4.6, 0.6, 2.0), V(-0.5, 11.0, 1.3), 30.0)]
    return keys, (lambda f: V(0.0, 11.0, 1.3), 5.0)

def scene7():
    """57.6-67.8 s years pass: ONE locked shot, the field greens and the villagers proudly eat, relit dawn -> noon -> gold."""
    global KEY
    KEY = world("morning", manor=True, potatoes=1.0)
    huts([(-12, 16, 160, 1.0, "#d8c8a0"), (13, 17, 200, 1.1, "#cdbb94")])
    ps = [person("p%d" % i, r, (x, y, 0.0), 1.74 + 0.04 * (i % 3), seed=100 + i) for i, (r, x, y) in enumerate(zip(["peasant", "peasant2", "peasant3", "peasant4", "peasant5"], [-2.3, -1.15, 0.0, 1.15, 2.3], [5.2, 4.0, 5.4, 4.2, 5.0]))]
    for i, t in enumerate(ps):
        face(t, 1, "proud"); t.key(1, lean=(2 if i % 2 else -2))
        for j in range(8, NF, 28): t.key(j + 3 * i, lean=(-3 if (j // 28 + i) % 2 else 3), hop=(0.08 if (j // 28 + i) % 3 == 0 else 0.0), tilt=(5 if (j // 28 + i) % 2 else -5)); face(t, j + 3 * i + 8, ("grin" if (j // 28 + i) % 2 else "proud"))
    world_lapse([(1, dict(el=14, en=8.0, col="#ffd0a0", tint="#fff0e0", expo=0.3)), (NF // 2, dict(el=44, en=9.0, col="#fff6e8", tint="#ffffff", expo=-0.05)),
                 (NF, dict(el=12, en=8.0, col="#ffb070", tint="#ffe8c8", expo=0.35))])
    keys = [(1, V(0.8, 0.0, 1.7), V(0.0, 5.0, 1.4), 24.0), (NF, V(0.5, 0.3, 1.7), V(0.0, 5.0, 1.4), 24.6)]
    return keys, (lambda f: V(0.0, 5.0, 1.4), 5.0)

def scene8():
    """67.8-77.3 s the king smiles silently on his balcony; the peasants below chew. Last word 'украсть' then a ~0.6 s hold."""
    global KEY
    KEY = world("dusk", manor=True, potatoes=1.0)
    S.F  # balcony: a stone block he stands on
    mat = S.flat_mat("balcony", "#b8a890", rough=0.9)
    
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4.0, 1.3)); b = bpy.context.active_object; b.scale = (6.0, 3.0, 2.6); b.data.materials.append(mat)
    k = person("king", "king", (0.0, 4.0, 2.6), 1.85, seed=1)
    face(k, 1, "smug"); k.key(1, lean=-2, tilt=-3, aLx=-0.9, aLy=2.8, aRx=1.0, aRy=2.8); k.key(fof(70.5), lean=2, tilt=3); face(k, fof(72.5), "proud"); k.key(fof(73.0), lean=-3, tilt=-5, aRx=1.3, aRy=3.4)
    k.key(fof(76.0), lean=2, tilt=4); face(k, fof(75.9), "scheme")
    ps = [person("p%d" % i, r, (x, y, 0.0), 1.72 + 0.04 * (i % 3), seed=120 + i) for i, (r, x, y) in enumerate(zip(["peasant", "peasant2", "peasant3", "peasant4", "peasant5"], [-2.2, -1.1, 0.0, 1.1, 2.2], [0.6, -0.5, 0.8, -0.3, 0.7]))]
    for i, t in enumerate(ps):
        face(t, 1, "grin"); carry(t, 1)
        for j in range(6, NF, 18): t.key(j + 2 * i, lean=(4 if (j // 18 + i) % 2 else -4), hop=(0.06 if (j // 18 + i) % 2 else 0.0), tilt=(-5 if (j // 18 + i) % 2 else 5), aLy=(5.2 if (j // 18 + i) % 2 else 3.4), aRy=(3.4 if (j // 18 + i) % 2 else 5.0))
    keys = [(1, V(1.4, -6.0, 3.3), V(0.0, 4.0, 3.2), 24.0), (80, V(0.8, -5.2, 3.3), V(0.0, 4.0, 3.3), 26.0), (NF, V(0.3, -4.6, 3.3), V(0.0, 4.0, 3.5), 28.0)]
    return keys, (lambda f: V(0.0, 4.0, 4.0), 4.0)

SCENES = {1: scene1, 2: scene2, 3: scene3, 4: scene4, 5: scene5, 6: scene6, 7: scene7, 8: scene8}
keys, focus = SCENES[SN]()
finish_cast(list(range(1, NF + 1)))
PATH = fire_camera(keys)
def cam_q(f):
    l_, a_, n_ = PATH.at(f); return l_, (a_ - l_).to_track_quat("-Z", "Y"), n_
S_ONE = S.one_shadow_check()
log("scene ready, %d people, %d frames" % (len(TOONS), NF))
if "--simonly" in a: sys.exit(0)

# ================================================================ render
FACEPNG = TR.paint_faces(TOONS, list(FRAMES), python=os.environ.get("FACE_PY", "python3"))
log("faces painted")
os.makedirs(OUT, exist_ok=True)
fcs, fst = focus
for f in FRAMES:
    sc.frame_set(f)
    l_, q_, n_ = cam_q(f); cam.data.dof.aperture_fstop = fst
    cam.data.dof.focus_distance = max(0.2, (fcs(f) - l_).dot(q_ @ V(0, 0, -1)))
    def pose_all(f_, sub):
        for t_ in TOONS: t_.pose(f_, FACEPNG[(t_.name, f_)] if (t_.name, f_) in FACEPNG else None, sub)
        bpy.context.view_layer.update()
        for (o_, t_, i_) in CARRY:
            o_.hide_render = False; o_.location = t_.hands["L" if i_ % 2 == 0 else "R"].matrix_world.translation + V(0.0, 0.0, 0.02)
    TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % f), f, pose_all, (0.0,), SPP, None)
    log("frame %d" % f)
log("DONE")
