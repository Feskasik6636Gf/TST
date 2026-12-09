"""Hero shot in Blender: one continuous flight of a real 3D camera around a phone, 0 - 5.45 s (two bars of the track).
   The path:
     0.00-0.72  the phone tumbles in from the depth, its light back flashes, it is in place on the hit
     0.72-1.39  it settles (still turning a little), the camera only creeps
     1.39-2.15  hit: pieces leave the screen, the camera dives behind the bottom edge and rushes low over the grid
     2.15-2.73  slow macro drift over the buttons and story circles: time to read
     2.73-3.45  second move, up to the profile header (avatar and name), a short rest
     3.45-4.08  the camera flies around the avatar to the far side of the phone
     4.08-5.45  hit: a hologram grows out of the avatar (rings + the avatar standing up), slow push-in until the cut
   The phone lies with the screen up (+Z), top of the screen at +Y. Frames are film time x 60.
   run:  blender -b -P phone/shot.py -- --stills 0,20,43,83      (check frames -> phone/stills)
         blender -b -P phone/shot.py -- --anim 0 327 [--out seq] (png sequence -> phone/seq/f_####.png, RGBA)
         blender -b -P phone/shot.py -- --save                   (phone/shot.blend to look at by hand)"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'tex')
FPS, LAST = 60, 327
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

AVA = (-0.0234, 0.0480)   # centre of the avatar on the screen, metres
# ---------- camera path ----------
# (time s, camera position, look-at point, roll deg, lens mm, f-stop, focus = share of the way to the look-at point, up: 0 = screen top, 1 = screen normal)
# metres; the phone is 0.0715 x 0.1496, centre at 0. Seen from above the phone stands upright in frame; in the low flight "up" is the screen normal.
CAM = [
    (0.00, (-0.060, -0.090, 0.560), (0.000,  0.000, 0.000),    3, 50,  8.0, 1.0, 0),   # the phone flies in, the camera creeps
    (0.72, (-0.052, -0.084, 0.505), (0.000,  0.000, 0.000),    3, 50,  8.0, 1.0, 0),   # hit: the phone is here
    (1.39, (-0.040, -0.090, 0.420), (0.000, -0.002, 0.000),    4, 48,  8.0, 1.0, 0),   # hit: a slow push all the way here; pieces lift, the dive starts
    (1.78, (-0.022, -0.125, 0.085), (0.000, -0.020, 0.004),    9, 30,  9.0, 0.9, 1),   # low behind the bottom edge
    (2.05, (-0.017, -0.045, 0.042), (-0.006, 0.012, 0.008),   12, 25, 10.0, 0.7, 1),   # rushing over the grid...
    (2.35, (-0.016, -0.018, 0.036), (-0.011, 0.030, 0.008),   12, 24, 11.0, 0.6, 1),   # ...each leg about three times slower than the last: no jolt
    (2.73, (-0.015, -0.007, 0.034), (-0.012, 0.036, 0.008),   12, 24, 11.0, 0.6, 1),   # macro drift over buttons and circles
    (3.25, (-0.028, -0.010, 0.062), (-0.014, 0.047, 0.000),    7, 28, 10.0, 1.0, 1),   # up to the profile header
    (3.45, (-0.029, -0.007, 0.061), (-0.015, 0.048, 0.000),    6, 28, 10.0, 1.0, 1),   # a short rest: avatar and name are read
    ]
# the flight around the avatar is a true arc: the angle runs evenly, the radius dips a little, the height falls
def _polar(deg, r, z): a = math.radians(deg); return (AVA[0] + r * math.cos(a), AVA[1] + r * math.sin(a), z)
def _orbit(t0, t1, n=6):
    x0, y0, z0 = CAM[-1][1]; r0 = math.hypot(x0 - AVA[0], y0 - AVA[1]); a0 = math.atan2(y0 - AVA[1], x0 - AVA[0])
    a1 = math.radians(116 - 360); r1, z1 = 0.049, 0.034; g = CAM[-1][2]
    for k in range(1, n + 1):
        u = k / n; a = a0 + (a1 - a0) * u; r = r0 + (r1 - r0) * u - 0.006 * math.sin(math.pi * u)
        CAM.append((t0 + (t1 - t0) * u, (AVA[0] + r * math.cos(a), AVA[1] + r * math.sin(a), z0 + (z1 - z0) * u),
                    (g[0] + (AVA[0] - g[0]) * u, g[1] + (AVA[1] - g[1]) * u, 0.005 * u), 6 - 12 * u, 28 + 2 * u, 10 - 2 * u, 1.0, 1))
_orbit(3.45, 4.08)                                                                       # hit at 4.08: behind the top edge, the hologram ignites
END_CAM = _polar(104, 0.035, 0.027)
CAM += [
    (5.47, END_CAM, (AVA[0], AVA[1], 0.010), -8, 34, 7.0, 1.0, 1),                        # slow push-in, still going round a little, until the cut
    (6.00, _polar(100, 0.032, 0.0262), (AVA[0], AVA[1], 0.0105), -8.5, 35, 7.0, 1.0, 1),  # past the cut, so that the move is alive on the last frame
]
LAND = 0.72               # the phone is in place
LIFT_AT = 1.39            # pieces leave the screen on this hit
LIFT = {                  # piece: (height m, rotX deg, rotY deg, rotZ deg, delay s). High enough to read as floating, not as a double
    'tile0': (0.016, 7, -8, -6, 0.00), 'tile1': (0.026, -4, 5, 4, 0.05), 'tile2': (0.020, 8, 9, 7, 0.10),
    'hl0': (0.012, 0, 0, 0, 0.06), 'hl1': (0.016, 0, 0, 0, 0.10), 'hl2': (0.014, 0, 0, 0, 0.14), 'hl3': (0.018, 0, 0, 0, 0.18),
    'btn0': (0.010, 0, 0, 0, 0.12), 'btn1': (0.013, 0, 0, 0, 0.16),
}
HOLO_AT = 4.08            # hologram: rings start a little earlier so that they are bright on the hit
RINGS = [0.0022, 0.0052, 0.0082, 0.0112]      # ring heights over the avatar
GOLD = (1.0, 0.70, 0.30)

# ---------- helpers ----------
def pchip(ts, ys):
    """shape-preserving cubic through the keys: no overshoot, smooth speed"""
    n = len(ts); h = [ts[i + 1] - ts[i] for i in range(n - 1)]; dl = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    d = [0.0] * n
    for i in range(1, n - 1):
        if dl[i - 1] * dl[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; d[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])
    d[0], d[-1] = dl[0], dl[-1] * 0.5
    def f(t):
        t = min(max(t, ts[0]), ts[-1]); i = 0
        while i < n - 2 and t > ts[i + 1]: i += 1
        s = (t - ts[i]) / h[i]; s2, s3 = s * s, s * s * s
        return (2 * s3 - 3 * s2 + 1) * ys[i] + (s3 - 2 * s2 + s) * h[i] * d[i] + (-2 * s3 + 3 * s2) * ys[i + 1] + (s3 - s2) * h[i] * d[i + 1]
    return f
def track(idx, sub=None):
    ts = [k[0] for k in CAM]
    return pchip(ts, [k[idx] if sub is None else k[idx][sub] for k in CAM])
def clamp(u): return min(max(u, 0.0), 1.0)
def out_back(u, s=1.6):
    u = clamp(u) - 1.0; return u * u * ((s + 1) * u + s) + 1.0
def rrect(w, h, r, seg=10):
    r = min(r, w / 2, h / 2); pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for j in range(seg + 1):
            a = math.radians(a0 + 90 * j / seg); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts
def plate(name, w, h, r, z=0.0, mat=None, seg=10, thick=0.0):
    """flat rounded plate, uv = whole image; thick > 0 makes it a slab going down from z"""
    pts = rrect(w, h, r, seg); me = bpy.data.meshes.new(name); bm = bmesh.new()
    top = [bm.verts.new((x, y, z)) for x, y in pts]; face = bm.faces.new(top)
    uv = bm.loops.layers.uv.new('uv')
    for lp in face.loops: lp[uv].uv = (lp.vert.co.x / w + 0.5, lp.vert.co.y / h + 0.5)
    if thick:
        bot = [bm.verts.new((x, y, z - thick)) for x, y in pts]; bm.faces.new(bot[::-1])
        for i in range(len(pts)):
            j = (i + 1) % len(pts); bm.faces.new((top[j], top[i], bot[i], bot[j]))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if mat: me.materials.append(mat)
    return ob
def principled(name, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m, b
def emission(name, color=None, png=None, strength=1.0):
    """light alone, no reflections: floating pieces and the hologram"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Strength'].default_value = strength
    if png:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(png, check_existing=True); t.extension = 'EXTEND'; nt.links.new(t.outputs['Color'], e.inputs['Color'])
    else: e.inputs['Color'].default_value = (*color, 1)
    nt.links.new(e.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface']); return m
def screen_mat(name, png, rough=0.12):
    """glass that shows the picture"""
    m, b = principled(name, **{'Base Color': (0, 0, 0, 1), 'Roughness': rough, 'Specular IOR Level': 0.07})
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(png); t.extension = 'EXTEND'
    m.node_tree.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0
    return m

# ---------- scene ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
try: sc.render.engine = 'BLENDER_EEVEE'
except TypeError: sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, LAST
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.compression = 20
ee = sc.eevee
for k, v in dict(taa_render_samples=32, use_raytracing=True, motion_blur_steps=3, bokeh_max_size=160.0).items():
    try: setattr(ee, k, v)
    except Exception as e: print('eevee', k, e)
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.9
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.05, 0.03, 0.13, 1); bg.inputs[1].default_value = 0.3

lay = json.load(open(os.path.join(TEX, 'layout.json')))
BW, SW = 0.0715, 0.0671; K = SW / lay['W']; SH = lay['H'] * K; BH = SH + (BW - SW); TH = 0.0080

root = bpy.data.objects.new('phone', None); sc.collection.objects.link(root)
metal, _ = principled('metal', **{'Base Color': (0.62, 0.60, 0.68, 1), 'Metallic': 1.0, 'Roughness': 0.34})     # light titanium: the back is seen on the way in
glass, _ = principled('glass', **{'Base Color': (0.004, 0.004, 0.008, 1), 'Roughness': 0.08, 'Specular IOR Level': 0.07})
lens, _ = principled('lens', **{'Base Color': (0.01, 0.01, 0.02, 1), 'Roughness': 0.05, 'Metallic': 0.6})

body = plate('body', BW, BH, 0.0115, z=0.0, mat=metal, seg=14, thick=TH)
bev = body.modifiers.new('bevel', 'BEVEL'); bev.width = 0.0016; bev.segments = 5; bev.limit_method = 'ANGLE'; bev.angle_limit = math.radians(50)
body.modifiers.new('wn', 'WEIGHTED_NORMAL')
for p in body.data.polygons: p.use_smooth = True
front = plate('front', BW - 0.0014, BH - 0.0014, 0.0108, z=0.00006, mat=glass, seg=14)
# the screen without the pieces: each piece is its own plate, so nothing doubles when it lifts
disp = plate('display', SW, SH, 0.0088, z=0.00012, mat=screen_mat('display', os.path.join(TEX, 'screen_base.png')), seg=14)
isl = plate('island', 0.034, 0.036, 0.009, z=0.0, mat=metal, thick=0.0016); isl.location = (0.0145, 0.050, -TH - 0.0016); isl.rotation_euler = (math.pi, 0, 0)
parts = [body, front, disp, isl]
for lx, ly in ((0.0065, 0.058), (0.0065, 0.042), (0.0225, 0.050)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.0062, depth=0.0016, location=(lx, ly, -TH - 0.0022))
    c = bpy.context.active_object; c.data.materials.append(lens); parts.append(c)
for o in parts: o.parent = root

pieces = {}
for p in lay['pieces']:
    r = min(p['w'], p['h']) / 2 if str(p['r']).endswith('%') else float(p['r'])
    ob = plate(p['name'], p['w'] * K, p['h'] * K, r * K, mat=emission('m_' + p['name'], png=os.path.join(TEX, p['name'] + '.png')), seg=12)
    ob.location = ((p['x'] + p['w'] / 2 - lay['W'] / 2) * K, (lay['H'] / 2 - (p['y'] + p['h'] / 2)) * K, 0.0002)
    ob.parent = root; pieces[p['name']] = ob

# hologram over the avatar: gold rings and the avatar standing up, facing where the camera ends
ava = next(p for p in lay['pieces'] if p['name'] == 'avatar'); AR = ava['w'] / 2 * K
gold = emission('gold', color=GOLD, strength=1.5)
rings = []
for i, hz in enumerate(RINGS):
    bpy.ops.mesh.primitive_torus_add(major_radius=AR * (1.16 + 0.03 * i), minor_radius=0.00016, major_segments=96, minor_segments=8, location=(AVA[0], AVA[1], 0.0003))
    r = bpy.context.active_object; r.data.materials.append(gold); r.parent = root; rings.append((r, hz))
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=AR * 1.12, depth=1.0, end_fill_type='NOTHING', location=(AVA[0], AVA[1], 0.0003))
wall = bpy.context.active_object; wall.parent = root; wall.hide_render = True      # (a body of light inside the rings looked like a solid can: off)
up = plate('avatar_up', ava['w'] * K, ava['h'] * K, AR, mat=emission('m_up', png=os.path.join(TEX, 'avatar.png')), seg=12)
endp = Vector(END_CAM); yaw = math.atan2(-(endp.x - AVA[0]), endp.y - AVA[1])
up.rotation_euler = (Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.radians(-82), 4, 'X') @ Matrix.Rotation(math.pi, 4, 'Z')).to_euler()
up.parent = root

def area(name, loc, look, size, energy, color):
    L = bpy.data.lights.new(name, 'AREA'); L.shape = 'RECTANGLE'; L.size, L.size_y = size; L.energy = energy; L.color = color
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area('key', (0.22, -0.10, 0.30), (0, 0, 0), (0.25, 0.25), 2.4, (1.0, 0.88, 0.70))            # warm, from the right: flashes on the back
area('rim', (-0.26, 0.18, 0.10), (0, 0, 0), (0.30, 0.12), 4.0, (0.45, 0.30, 1.0))            # violet, from far left
area('strip', (0.02, 0.42, 0.10), (0, 0.05, 0), (0.50, 0.10), 0.8, (0.62, 0.50, 1.0))        # glare on the glass seen from the low flight

cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_start, cam_d.clip_end = 0.004, 20
cam_d.dof.use_dof = True; cam.rotation_mode = 'QUATERNION'

# ---------- animation, a key on every frame ----------
P = [track(1, i) for i in range(3)]; T = [track(2, i) for i in range(3)]; ROLL, LENS, FST, FOC, UPM = track(3), track(4), track(5), track(6), track(7)
# every camera channel is then smoothed in time (a bell about 0.2 s wide): no move starts or stops abruptly
import numpy as np
F0, F1 = sc.frame_start - 40, sc.frame_end + 40
def smooth(fn, sigma=5.0, n=15):
    y = np.array([fn(f / FPS) for f in range(F0, F1 + 1)]); k = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma) ** 2); k /= k.sum()
    return np.convolve(np.pad(y, n, mode='edge'), k, mode='valid')
CH = [smooth(fn) for fn in P + T + [ROLL, LENS, FST, FOC, UPM]]
prev = None
for f in range(sc.frame_start - 1, sc.frame_end + 2):
    t = f / FPS; c = [float(ch[f - F0]) for ch in CH]
    pos = Vector(c[0:3]); tgt = Vector(c[3:6]); a = clamp(c[10]) * math.pi / 2
    fw = (tgt - pos).normalized(); right = fw.cross(Vector((0, math.cos(a), math.sin(a)))).normalized(); upv = right.cross(fw)
    q = Matrix((right, upv, -fw)).transposed().to_quaternion() @ Euler((0, 0, math.radians(c[6]))).to_quaternion()
    if prev is not None: q.make_compatible(prev)
    prev = q.copy()
    cam.location = pos; cam.rotation_quaternion = q
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
    cam_d.lens = c[7]; cam_d.dof.focus_distance = (tgt - pos).length * c[9]; cam_d.dof.aperture_fstop = c[8]
    cam_d.keyframe_insert('lens', frame=f); cam_d.keyframe_insert('dof.focus_distance', frame=f); cam_d.keyframe_insert('dof.aperture_fstop', frame=f)
    # the phone tumbles in from the depth around its long axis: in place at LAND, the last of the turn dies out softly after it
    e = 1 - (1 - clamp(t / LAND)) ** 3; s = 1 - (1 - clamp(t / 1.39)) ** 4.4      # 22 degrees of the turn are still left at LAND and die out softly
    root.location = (0.02 * (1 - e), -0.03 * (1 - e), -2.2 * (1 - e) ** 1.6)
    root.rotation_euler = (0.55 * (1 - s), math.radians(-540) * (1 - s), -0.5 * (1 - s))
    root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
    for name, (hgt, rx, ry, rz, dl) in LIFT.items():
        ob = pieces[name]; k = out_back((t - LIFT_AT - dl) / 0.55) if t > LIFT_AT + dl else 0.0
        ob.location.z = 0.0002 + hgt * k; ob.rotation_euler = (math.radians(rx) * k, math.radians(ry) * k, math.radians(rz) * k)
        ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_euler', frame=f)
    # hologram
    for i, (r, hz) in enumerate(rings):
        k = out_back((t - (HOLO_AT - 0.14) - 0.06 * i) / 0.4, 1.2) if t > HOLO_AT - 0.14 + 0.06 * i else 0.0
        pulse = 1 + 0.06 * math.exp(-((t - 4.75) / 0.12) ** 2)                     # a breath on the next beat
        r.location.z = 0.0003 + hz * k; r.scale = (max(k, 0.001) * pulse,) * 2 + (1,)
        r.keyframe_insert('location', frame=f); r.keyframe_insert('scale', frame=f)
    k = clamp((t - HOLO_AT + 0.14) / 0.45); k = 1 - (1 - k) ** 3
    wall.scale = (max(k, 0.001), max(k, 0.001), max(RINGS[-1] * k, 0.00001)); wall.location.z = 0.0003 + RINGS[-1] * k / 2
    wall.keyframe_insert('location', frame=f); wall.keyframe_insert('scale', frame=f)
    k = out_back((t - HOLO_AT) / 0.5, 1.4) if t > HOLO_AT else 0.0
    up.location = (AVA[0], AVA[1], 0.0006 + (AR + 0.0085) * k + 0.0006 * math.sin((t - HOLO_AT) * 2.2) * (1 if t > HOLO_AT else 0)); up.scale = (max(k, 0.001),) * 3
    up.keyframe_insert('location', frame=f); up.keyframe_insert('scale', frame=f)

# ---------- output ----------
if '--save' in argv: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'shot.blend'))
if '--stills' in argv:
    os.makedirs(os.path.join(HERE, 'stills'), exist_ok=True)
    for f in [int(x) for x in argv[argv.index('--stills') + 1].split(',')]:
        sc.frame_set(f); sc.render.filepath = os.path.join(HERE, 'stills', 's_%04d.png' % f); bpy.ops.render.render(write_still=True)
if '--anim' in argv:
    i = argv.index('--anim'); sc.frame_start, sc.frame_end = int(argv[i + 1]), int(argv[i + 2])
    seq = argv[argv.index('--out') + 1] if '--out' in argv else 'seq'
    sc.render.filepath = os.path.join(HERE, seq, 'f_'); bpy.ops.render.render(animation=True)
