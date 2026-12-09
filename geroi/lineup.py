"""Четыре героя выходят на поле стадиона. Запуск:
blender -b --python lineup.py -- OUT_DIR preview|final dlinny silach ruka blondin
Берёт <герой>/.3d/hero.blend (собран плагином hero-3d), ставит позы, строит стадион, рендерит общий план и портреты."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
OUT, MODE, NAMES = A[0], A[1], A[2:]
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
random.seed(7)


def lin(x):
    return tuple(((int(x[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)) + (1,)


# ---------------- герои ----------------
# x, y, поворот, шаг (какая нога впереди, длина), руки (отвод), лицо
SETUP = {
    "dlinny":  dict(x=-2.55, y=.15, yaw=4, step=("Left", 15), knee=34, arms=(.10, .30), face=dict(eye_LR_slit=.95, eyebrows_LR_down=.5), head=(6, 0, -4)),
    "silach":  dict(x=-.92, y=-.10, yaw=0, step=("Right", 11), knee=8, arms=(.42, .10), face=dict(mouth_corner_puller=.65, eye_LR_slit=.25), head=(0, 0, 0)),
    "ruka":    dict(x=.80, y=0, yaw=-2, step=("Left", 9), knee=8, arms=(.16, .05), face=dict(eye_LR_slit=.1), head=(2, 0, 0)),
    "blondin": dict(x=2.35, y=.25, yaw=-6, step=("Right", 16), knee=12, arms=(.12, .45), face=dict(mouth_corner_puller=.45, eyebrows_left_up=.8, eye_LR_opened_up=.3), head=(-4, 0, 8)),
}
heroes = {}
for nm in NAMES:
    path = os.path.join(HERE, nm, ".3d", "hero.blend")
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = [n for n in src.objects if n not in ("Sun", "Cam")]
    col = bpy.data.collections.new(nm); sc.collection.children.link(col)
    objs = [o for o in dst.objects if o]
    for o in objs:
        col.objects.link(o)
    rig = next(o for o in objs if o.type == "ARMATURE")
    body = next(o for o in objs if o.type == "MESH" and o.data.shape_keys and not o.name.startswith("Hero_line") and "line" not in o.name)
    heroes[nm] = (rig, body, objs)

R = lambda a, ax: Matrix.Rotation(math.radians(a), 3, ax)


def aim_bone(rig, name, d):
    """Повернуть кость (в пространстве скелета), чтобы смотрела по d."""
    pb = rig.pose.bones["mixamorig:" + name]
    m = pb.matrix.copy()
    y = m.to_3x3().col[1].normalized()
    rot = y.rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()
    h = m.to_translation()
    pb.matrix = Matrix.Translation(h) @ rot @ Matrix.Translation(-h) @ m
    bpy.context.view_layer.update()


def keep_rest_rot(rig, name, extra=None):
    pb = rig.pose.bones["mixamorig:" + name]
    r = pb.bone.matrix_local.to_3x3()
    if extra:
        r = extra @ r
    pb.matrix = Matrix.Translation(pb.matrix.to_translation()) @ r.to_4x4()
    bpy.context.view_layer.update()


def shape(body, **k):
    kb = body.data.shape_keys.key_blocks
    for n, v in k.items():
        n = n.replace("_", "-")
        for q in ([n] if n in kb else [n.replace("LR", "left"), n.replace("LR", "right")]):
            if q in kb:
                kb[q].value = v


for nm, (rig, body, objs) in heroes.items():
    S = SETUP[nm]
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    bpy.context.view_layer.update()
    # руки вниз, чуть в стороны, локоть мягко согнут
    out, fw = S["arms"]
    for side, sg in (("Left", 1), ("Right", -1)):
        swing = (.10 if side == S["step"][0] else -.10)      # рука идёт против ноги
        aim_bone(rig, side + "Arm", (sg * out, -swing, -1))
        aim_bone(rig, side + "ForeArm", (sg * out * .7, -swing - fw * .5 - .12, -1))
        keep_rest_rot(rig, side + "Hand", None)
        aim_bone(rig, side + "Hand", rig.pose.bones["mixamorig:" + side + "ForeArm"].matrix.to_3x3().col[1])
    # шаг навстречу камере
    fwd, ang = S["step"]
    for side, sg in (("Left", 1), ("Right", -1)):
        if side == fwd:
            a = math.radians(ang)
            aim_bone(rig, side + "UpLeg", (sg * .04, -math.sin(a), -math.cos(a)))
            k = math.radians(ang - S["knee"] * .5)
            aim_bone(rig, side + "Leg", (sg * .03, -math.sin(k) + .0, -math.cos(k)))
            keep_rest_rot(rig, side + "Foot", R(-max(0, ang - 12), "X"))
        else:
            a = math.radians(-ang * .55)
            aim_bone(rig, side + "UpLeg", (sg * .04, -math.sin(a), -math.cos(a)))
            k = math.radians(-ang * .55 - S["knee"])
            aim_bone(rig, side + "Leg", (sg * .03, -math.sin(k), -math.cos(k)))
            keep_rest_rot(rig, side + "Foot", R(S["knee"] * .6, "X"))
        keep_rest_rot(rig, side + "ToeBase", None) if False else None
    p, r_, y_ = S["head"]
    for bn, k in (("Neck", .4), ("Head", .6)):
        pb = rig.pose.bones["mixamorig:" + bn]
        m = pb.matrix.copy(); h = m.to_translation()
        pb.matrix = Matrix.Translation(h) @ (R(y_ * k, "Z") @ R(r_ * k, "Y") @ R(p * k, "X")).to_4x4() @ Matrix.Translation(-h) @ m
        bpy.context.view_layer.update()
    shape(body, **S["face"])
    rig.location = (S["x"], S["y"], 0)
    rig.rotation_euler = (0, 0, math.radians(S["yaw"]))
    bpy.context.view_layer.update()
    # опустить на землю по самой низкой точке обуви
    dg = bpy.context.evaluated_depsgraph_get()
    zmin = 9
    for o in objs:
        if o.type == "MESH" and o.name.startswith("Shoe") and "line" not in o.name:
            e = o.evaluated_get(dg)
            zmin = min(zmin, min((e.matrix_world @ v.co).z for v in e.data.vertices))
    rig.location.z -= zmin
    print("HERO", nm, "ground", round(zmin, 3))

# толщина контура для общего плана
for o in bpy.data.objects:
    if o.name.split(".")[0].endswith("_line") and "Line" in o.modifiers:
        o.modifiers["Line"].strength *= 1.55


# ---------------- материалы окружения ----------------
def mat(name, base, shade=None, noise=None, flat=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    n = lambda k: t.nodes.new(k)
    em, o = n("ShaderNodeEmission"), n("ShaderNodeOutputMaterial")
    t.links.new(em.outputs[0], o.inputs[0])
    if flat:
        em.inputs[0].default_value = lin(base); return m
    d, s, r, x = n("ShaderNodeBsdfDiffuse"), n("ShaderNodeShaderToRGB"), n("ShaderNodeValToRGB"), n("ShaderNodeMix")
    d.inputs[0].default_value = (1, 1, 1, 1); r.color_ramp.interpolation = "CONSTANT"
    r.color_ramp.elements[1].position = .33
    x.data_type = "RGBA"; x.inputs[6].default_value = lin(shade or base); x.inputs[7].default_value = lin(base)
    t.links.new(d.outputs[0], s.inputs[0]); t.links.new(s.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], x.inputs[0])
    out = x.outputs[2]
    if noise:
        g, v, c, y = n("ShaderNodeNewGeometry"), n("ShaderNodeTexNoise"), n("ShaderNodeValToRGB"), n("ShaderNodeMix")
        v.inputs["Scale"].default_value = noise[1]; c.color_ramp.interpolation = "CONSTANT"; c.color_ramp.elements[1].position = noise[2]
        y.data_type = "RGBA"; y.blend_type = "MULTIPLY"; y.inputs[7].default_value = lin(noise[0])
        t.links.new(g.outputs["Position"], v.inputs["Vector"]); t.links.new(v.outputs[0], c.inputs[0]); t.links.new(c.outputs[0], y.inputs[0]); t.links.new(out, y.inputs[6])
        out = y.outputs[2]
    t.links.new(out, em.inputs[0])
    return m


def box(name, c, s, m, rot=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    d = bpy.data.meshes.new(name); bm.to_mesh(d); bm.free(); d.materials.append(m)
    o = bpy.data.objects.new(name, d); o.location = c; o.rotation_euler.z = math.radians(rot); sc.collection.objects.link(o)
    return o


def cyl(name, c, r, hgt, m, seg=16):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=hgt)
    d = bpy.data.meshes.new(name); bm.to_mesh(d); bm.free(); d.materials.append(m)
    for p in d.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, d); o.location = c; sc.collection.objects.link(o)
    return o


grass = mat("Grass", "#6CB04E", "#3E7E44", ("#CFE3A8", .45, .5))
grass2 = mat("Grass2", "#62A548", "#38743F", ("#CFE3A8", .45, .5))
white = mat("White", "#F6F4EE", "#B6B2C4")
wall = mat("Wall", "#D9DBE2", "#A3A7B8", ("#EEF0F4", .25, .6))
blue = mat("Blue", "#3E5AA8", "#253770")
seat = mat("Seat", "#6F86BE", "#46588C")
seat2 = mat("Seat2", "#8BA0CF", "#5A6CA0")
roof = mat("Roof", "#4A5578", "#2E3652")
brick = mat("Brick", "#C9876A", "#8A5A52")
dark = mat("Dark", "#3A4058", "#232838")
green_tree = mat("Tree", "#8FB86E", "#5E8A5A")
flagm = mat("Flag", "#E9ECF2", "#9EA6BC")

# поле полосами покоса
for i in range(-12, 13):
    box(f"Field{i}", (i * 4.0, 25, -.05), (4.0, 110, .1), grass if i % 2 else grass2)
for y in (-3.2, 9.0):
    box(f"LineH{y}", (0, y, .004), (80, .09, .004), white)
box("LineV", (-11.5, 25, .004), (.09, 110, .004), white)
# травинки у ног: маленькие треугольники
gb = bmesh.new()
for i in range(5000):
    c = Vector((random.uniform(-6, 6), random.uniform(-4, 2.5), 0))
    w = random.uniform(.008, .016); hh = random.uniform(.03, .07); a = random.uniform(0, math.pi)
    d = Vector((math.cos(a), math.sin(a), 0)) * w
    gb.faces.new((gb.verts.new(c - d), gb.verts.new(c + d), gb.verts.new(c + Vector((random.uniform(-.02, .02), random.uniform(-.02, .02), hh)))))
gd = bpy.data.meshes.new("Blades"); gb.to_mesh(gd); gb.free(); gd.materials.append(mat("Blade", "#8CCB5E", "#4E8C47"))
bo = bpy.data.objects.new("Blades", gd); sc.collection.objects.link(bo); bo.visible_shadow = False

# стена и трибуны за ней
box("Wall", (0, 16, 1.4), (90, .5, 2.8), wall)
box("WallStrip", (0, 15.7, .25), (90, .1, .5), blue)
for st in range(10):
    box(f"Tier{st}", (0, 17 + st * 1.3, 2.4 + st * .9), (90, 1.35, .9), seat if st % 2 else seat2)
box("Roof", (0, 23, 12.6), (90, 14, .6), roof)
for k in range(-4, 5):
    box(f"RoofPost{k}", (k * 10, 29.5, 7), (.4, .4, 11), dark)
# справа большое здание-табло, слева кирпичный корпус и деревья
box("Stand2", (19, 20, 6), (14, 8, 12), mat("Stand2", "#C8CCD8", "#8E94AC"))
box("Board", (16.5, 15.9, 6.5), (6, .3, 3.4), dark)
box("Brick", (-17, 24, 4), (12, 8, 8), brick)
for i in range(5):
    t = cyl(f"Tree{i}", (-9 - i * 2.2, 22 + random.uniform(-1, 1), 3.2), 1.9, 4.5, green_tree, 12)
# стойки регби: две H
for gx in (-5.5, 6.5):
    for dx in (-1.4, 1.4):
        cyl(f"Post{gx}{dx}", (gx + dx, 11, 3.5), .09, 7, white)
        cyl(f"Pad{gx}{dx}", (gx + dx, 11, .8), .2, 1.6, blue)
    box(f"Bar{gx}", (gx, 11, 3.0), (2.8, .14, .14), white)
# мачты освещения и флаг
for lx in (-14, 13):
    cyl(f"Mast{lx}", (lx, 18, 9), .25, 18, dark)
    box(f"Lamp{lx}", (lx, 17.8, 18.2), (3.2, .5, 2.2), mat(f"LampM{lx}", "#EEF0F6", "#AEB4C8"))
cyl("FlagPole", (3.5, 20, 8), .07, 16, white)
fb = box("FlagCloth", (4.5, 20, 14.9), (2.0, .05, 1.3), flagm)
for i in range(5):
    box(f"FlagStripe{i}", (3.7 + i * .4, 19.95, 14.9), (.14, .05, 1.3), mat(f"FS{i}", "#7684A8", "#4C5878"))
# скамейки
for bx in (5.5, 8.5):
    box(f"Bench{bx}", (bx, 13.5, .45), (2.2, .5, .1), dark)
    box(f"BenchB{bx}", (bx, 13.75, .8), (2.2, .08, .6), dark)
    for lx in (-.9, .9):
        box(f"BL{bx}{lx}", (bx + lx, 13.5, .22), (.08, .4, .44), dark)

# зрители по краям: плоские фигуры без лиц
CROWD = [("#2F7A60", "#1E4A3E"), ("#E8C04A", "#A0822E"), ("#6F84C6", "#46568C"), ("#8C94B0", "#5A6078"), ("#3B4F86", "#24305A")]
SK = [("#E7B897", "#A9786A"), ("#C99070", "#8A5A4E"), ("#F1CDB4", "#B49088")]


def person(x, y, colr, sk, s=1.0, umbrella=False):
    m1, m2 = mat("P", *colr), mat("S", *sk)
    b = cyl("Pb", (x, y, .62 * s), .2 * s, 1.24 * s, m1, 12); b.scale = (1, .6, 1)
    cyl("Pl", (x, y, .3 * s), .17 * s, .6 * s, mat("L", "#3A4262", "#232A40"), 10).scale = (1, .6, 1)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.13 * s, location=(x, y, 1.42 * s)); hd = bpy.context.object; hd.data.materials.append(m2)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.135 * s, location=(x, y + .02, 1.47 * s)); hr_ = bpy.context.object
    hr_.data.materials.append(mat("H", *random.choice((("#4A3428", "#2A1C18"), ("#B06A3A", "#6E3E26"), ("#2A2A30", "#141418"))))); hr_.scale = (1, 1, .7)
    if umbrella:
        cyl("UmS", (x + .1, y, 1.55 * s), .02, 1.0, dark)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.85, location=(x + .1, y, 2.05)); u = bpy.context.object
        u.scale = (1, 1, .38); u.data.materials.append(mat("Umb", "#F2C93A", "#B08A22"))


for i, (x, y) in enumerate([(-5.2, 1.0), (-4.6, 1.9), (-5.9, 2.4), (-4.1, 3.0), (4.6, 1.6), (5.3, 2.4), (4.4, 3.6), (6.0, 1.2)]):
    person(x, y, CROWD[i % 5], SK[i % 3], random.uniform(.95, 1.08), umbrella=(i == 1))

# ---------------- небо, свет ----------------
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
nt = w.node_tree
bg = nt.nodes["Background"]; bg.inputs[0].default_value = (.35, .62, .95, 1); bg.inputs[1].default_value = .08
tc, sep, rp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
e = rp.color_ramp.elements
e[0].position = .50; e[0].color = lin("#F3DA9C")
e[1].position = .62; e[1].color = lin("#AEB8CC")
e.new(.56).color = lin("#E9D7B0")
lp, bg2, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeMixShader")
nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs[2], rp.inputs[0]); nt.links.new(rp.outputs[0], bg2.inputs[0])
bg2.inputs[1].default_value = 1
nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(bg2.outputs[0], mx.inputs[2])
nt.links.new(mx.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_WORLD").inputs[0])
cl = [mat("Cl1", "#C3CAD8", flat=True), mat("Cl2", "#D6DBE5", flat=True), mat("Cl3", "#A9B2C4", flat=True)]
for k in range(26):
    c = Vector((random.uniform(-110, 110), random.uniform(90, 140), random.uniform(28, 70)))
    bm = bmesh.new()
    for j in range(8):
        g = (j - 3.5) * 6
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=(7 - abs(j - 3.5) * 1.1) * random.uniform(.8, 1.2), matrix=Matrix.Translation((g, random.uniform(-2, 2), random.uniform(0, 2))))
    for v in bm.verts:
        v.co.z = max(v.co.z * .45, -1)
    d = bpy.data.meshes.new("Cloud"); bm.to_mesh(d); bm.free(); d.materials.append(cl[k % 3])
    o = bpy.data.objects.new(f"Cloud{k}", d); o.location = c; sc.collection.objects.link(o); o.visible_shadow = False

sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.3; sun.data.angle = 0; sun.rotation_euler = (math.radians(55), 0, math.radians(32))
sc.collection.objects.link(sun)

# ---------------- камера и рендер ----------------
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.0
try:
    sc.render.engine = "BLENDER_EEVEE"
except TypeError:
    sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.view_settings.view_transform = "Standard"
sc.eevee.taa_render_samples = 48 if MODE == "final" else 16
rd = sc.render
rd.image_settings.file_format = "PNG"


def shot(name, loc, at, lens, size, focus):
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (Vector(focus) - Vector(loc)).length
    rd.resolution_x, rd.resolution_y = size
    rd.resolution_percentage = 100 if MODE == "final" else 50
    rd.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)


shot("lineup.png", (0, -8.6, 1.05), (0, 0, 1.12), 33, (1920, 1080), (0, 0, 1))
for nm in NAMES:
    x, y = SETUP[nm]["x"], SETUP[nm]["y"]
    for o in bpy.data.objects:                       # в портрете соседи не мешают
        pass
    shot(f"{nm}.png", (x * .92, y - 5.2, 1.0), (x, y, 1.0), 42, (1080, 1920), (x, y, 1))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "lineup.blend"))
