# v6 extra worlds (each phrase gets its own place): furniture for the bedroom and the lecture hall (both reuse the
# set_lab room with LAB_PROPS = False and their own PAL_OVERRIDE), the battlefield and the inside of the stomach.
# Exec'd after core.py (and after set_lab.py for the rooms). Every builder returns the objects a shot animates.
import random

DARKWOOD = flat("#5a3420", 0.55); LIGHTWOOD = flat("#a8703e", 0.55); LINEN = flat("#f4eee2", 0.85)

def bed(x, y, rotz=0.0, quilt="#5f86c4"):
    """Wooden bed along X: headboard at -X. Returns (blanket, mattress_top_z)."""
    par = bpy.data.objects.new("bed", None); sc.collection.objects.link(par)
    parts = [boxo((2.1, 1.15, 0.22), (0, 0, 0.36), DARKWOOD, bevel=0.02),           # frame
             boxo((2.0, 1.05, 0.2), (0, 0, 0.56), LINEN, bevel=0.06),              # mattress
             boxo((0.1, 1.25, 1.15), (-1.08, 0, 0.62), DARKWOOD, bevel=0.03),      # headboard
             boxo((0.1, 1.25, 0.72), (1.08, 0, 0.42), DARKWOOD, bevel=0.03)]       # footboard
    for sy in (-0.58, 0.58):
        for sx in (-1.08, 1.08): parts.append(cylo(0.06, 0.08, (sx, sy, 1.24 if sx < 0 else 0.82), flat("#c9a24a", 0.4), verts=16))
    for k in range(5): parts.append(cylo(0.025, 0.75, (-1.08, -0.42 + k * 0.21, 0.78), LIGHTWOOD, verts=10))   # headboard spindles
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(-0.78, 0, 0.72)); pil = bpy.context.object; pil.scale = (0.75, 1.35, 0.42)
    pil.data.materials.append(LINEN); bpy.ops.object.shade_smooth(); parts.append(pil)
    bl = boxo((1.5, 1.22, 0.46), (0, 0, 0), flat(quilt, 0.8), bevel=0.12)   # built at the origin: boxo bakes loc into the mesh (PITFALLS 54)   # puffy quilt: its top (1.07) hides a lying card's body
    sb = bl.modifiers.new("s", "SUBSURF"); sb.levels = 2
    wv = bl.modifiers.new("w", "WAVE"); wv.height = 0.025; wv.width = 0.35; wv.speed = 0.0
    for p in parts: p.parent = par
    par.location = (x, y, 0); par.rotation_euler = (0, 0, rotz)
    bl.parent = None; bl.location = (x + 0.36 * math.cos(rotz), y + 0.36 * math.sin(rotz), 0.84); bl.rotation_euler = (0, 0, rotz)
    return bl

def nightstand(x, y):
    boxo((0.5, 0.42, 0.55), (x, y, 0.28), DARKWOOD, bevel=0.02); boxo((0.42, 0.02, 0.18), (x, y + 0.215, 0.38), LIGHTWOOD, bevel=0.01)
    cylo(0.02, 0.03, (x, y + 0.23, 0.38), flat("#c9a24a", 0.4), rot=(math.radians(90), 0, 0), verts=10)
    return 0.56

def wardrobe(x, y, rotz=0.0):
    o = boxo((1.2, 0.6, 2.2), (x, y, 1.1), DARKWOOD, bevel=0.03); o.rotation_euler = (0, 0, rotz)
    for dx in (-0.3, 0.3): boxo((0.54, 0.02, 1.9), (x + dx, y + 0.31, 1.15), LIGHTWOOD, bevel=0.01)
    boxo((1.3, 0.7, 0.1), (x, y, 2.25), DARKWOOD, bevel=0.02)

def candle(x, y, z, night_keys=None):
    cylo(0.06, 0.02, (x, y, z + 0.01), flat("#c9a24a", 0.4), verts=20); cylo(0.025, 0.16, (x, y, z + 0.1), flat("#f4efe2", 0.6), verts=14)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, location=(x, y, z + 0.205)); f = bpy.context.object; f.scale = (1, 1, 1.8)
    f.data.materials.append(flat("#ffc86a", 0.5, emit=4)); bpy.ops.object.shade_smooth()
    l = light("POINT", (x, y, z + 0.3), 0, (1.0, 0.68, 0.35), 0.05)
    if night_keys: keyed(l, "data.energy", [(fr, 40 * n) for fr, n in night_keys])
    return l

def blackboard(x, z, text, w=2.6, h=1.2):
    boxo((w + 0.12, 0.05, h + 0.12), (x, -3.95, z), DARKWOOD, bevel=0.01); boxo((w, 0.03, h), (x, -3.92, z), flat("#2f4a3a", 0.85))
    boxo((w, 0.12, 0.04), (x, -3.88, z - h / 2 - 0.02), DARKWOOD)
    to_cards(text3d(text, (x, -3.895, z + 0.1), 0.32, "#f2efe6", depth=0.002, name="chalk"))   # no ink on chalk (Freestyle left a dot under the Л)

def tiers(rows):
    """Lecture-hall tiers rising towards the back wall: rows = [(y, platform_z)]. Each row: platform, bench, desk front."""
    for y, z in rows:
        if z > 0: boxo((7.6, 0.9, z), (0, y, z / 2), LIGHTWOOD, bevel=0.01)
        boxo((7.4, 0.3, 0.06), (0, y - 0.05, z + 0.45), DARKWOOD, bevel=0.01)                 # bench seat
        boxo((7.4, 0.06, 0.95), (0, y + 0.42, z + 0.48), DARKWOOD, bevel=0.01)                # desk front (hides the legs)
        boxo((7.5, 0.32, 0.04), (0, y + 0.3, z + 0.97), LIGHTWOOD, bevel=0.01)                # desk top
        for k in range(-3, 4): boxo((0.04, 0.02, 0.6), (k * 1.05, y + 0.455, z + 0.45), LIGHTWOOD)   # panel strips

def lectern(x, y):
    boxo((0.7, 0.5, 1.0), (x, y, 0.5), DARKWOOD, bevel=0.02); boxo((0.8, 0.6, 0.05), (x, y, 1.02), LIGHTWOOD, bevel=0.01)
    boxo((0.6, 0.02, 0.7), (x, y + 0.26, 0.5), LIGHTWOOD, bevel=0.01)
    return 1.045

# ---------------- battlefield ----------------
def grass(nt, bsdf):
    tc = nt.nodes.new("ShaderNodeTexCoord"); ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 0.35; nt.links.new(tc.outputs["Object"], ns.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = hexc("#5f8a3a"); rp.color_ramp.elements[1].color = hexc("#9aa848")
    nt.links.new(ns.outputs["Fac"], rp.inputs[0]); nt.links.new(rp.outputs[0], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.95

def build_field(N):
    """Dusk battlefield: rolling grass, earthworks, sandbags, broken fence, a cannon, shell craters, smoke columns and bursts."""
    rnd = random.Random(11)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0)); bpy.context.object.data.materials.append(tex_mat("grass", grass))
    HILL = flat("#6f8f44", 0.95); FAR = flat("#8c9a6a", 0.95); DIRT = flat("#7a5638", 0.95); SAND = flat("#c9b080", 0.85)
    for x, y, r, m in [(-14, -40, 16, FAR), (10, -48, 22, FAR), (30, -35, 14, FAR), (-30, -30, 12, HILL), (4, -22, 9, HILL)]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, -r * 0.72)); h = bpy.context.object; h.scale = (1.6, 1, 1); h.data.materials.append(m); bpy.ops.object.shade_smooth()
    for i in range(14):   # sandbag wall in front of him
        x = -2.6 + (i % 7) * 0.62 + (0.31 if i >= 7 else 0); z = 0.12 + (i // 7) * 0.22
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(x, -1.4, z)); b = bpy.context.object; b.scale = (1.0, 0.6, 0.38); b.data.materials.append(SAND); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=4, location=(0, -6, -3.2)); e = bpy.context.object; e.scale = (3, 0.8, 1); e.data.materials.append(DIRT); bpy.ops.object.shade_smooth()   # earthwork ridge
    for x in (-4.5, -3.2, -1.9, 2.8, 4.1):   # broken fence posts and a wire line
        cylo(0.05, 1.1 + rnd.random() * 0.4, (x, -3.0, 0.55), flat("#5a3a22", 0.8), rot=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.25, 0.25), 0), verts=8)
    cu = bpy.data.curves.new("wire", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.008; sp = cu.splines.new("POLY"); P_ = [(-4.5, -3.0, 0.9), (-3.2, -3.0, 0.75), (-1.9, -3.0, 0.95), (2.8, -3.0, 0.8), (4.1, -3.0, 0.92)]
    sp.points.add(len(P_) - 1)
    for i, p in enumerate(P_): sp.points[i].co = (p[0], p[1], p[2], 1)
    w = bpy.data.objects.new("wire", cu); sc.collection.objects.link(w); w.data.materials.append(flat("#3a3a40", 0.4))
    imp("cannon", (2.6, -2.2, 0.0), math.radians(-35), 1.3)
    for x, y in [(-3.5, -9), (5.5, -12), (-8, -16), (1.5, -5.2)]:   # craters
        cylo(1.0, 0.06, (x, y, 0.03), DIRT, verts=32).scale = (1.4, 0.9, 1)
    # smoke columns far away, slowly rising
    SMOKE = flat("#8a8590", 0.95)
    for k, (x, y) in enumerate([(-9, -24), (7, -30), (16, -20), (-18, -34)]):
        for j in range(6):
            bpy.ops.mesh.primitive_ico_sphere_add(radius=1.6 + j * 0.35, subdivisions=3, location=(x + j * 0.5, y, 1.5 + j * 1.6)); s_ = bpy.context.object
            s_.data.materials.append(SMOKE); bpy.ops.object.shade_smooth()
            keyed(s_, "location", [(1, (x + j * 0.5, y, 1.5 + j * 1.6)), (N, (x + j * 0.5 + 1.0, y, 2.2 + j * 1.8))], interp="LINEAR")
    # two shell bursts behind him (flash + light), timed to the voice ("умру, как солдат на поле боя")
    for (x, y, f0) in [(-5.5, -14, 6), (6.0, -18, 22)]:
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=3, location=(x, y, 1.2)); fb = bpy.context.object; fb.data.materials.append(flat("#ffb347", 0.5, emit=6)); bpy.ops.object.shade_smooth()
        keyed(fb, "scale", [(1, (0, 0, 0)), (f0, (0, 0, 0)), (f0 + 3, (2.4, 2.4, 2.0)), (f0 + 9, (3.2, 3.2, 2.6)), (f0 + 12, (0, 0, 0))])
        bl_ = light("POINT", (x, y + 3, 3), 0, (1.0, 0.6, 0.3), 2.0)
        keyed(bl_, "data.energy", [(1, 0), (f0, 0), (f0 + 2, 60000), (f0 + 10, 0)])
        for j in range(5):
            bpy.ops.mesh.primitive_ico_sphere_add(radius=0.9 + j * 0.3, subdivisions=2, location=(x + j * 0.3, y, 1.5)); sm = bpy.context.object; sm.data.materials.append(flat("#5a5560", 0.95)); bpy.ops.object.shade_smooth()
            keyed(sm, "scale", [(1, (0, 0, 0)), (f0 + 4, (0, 0, 0)), (f0 + 14, (1.4, 1.4, 1.4)), (N, (1.9, 1.9, 1.9))])
            keyed(sm, "location", [(f0 + 4, (x, y, 1.3)), (N, (x + j * 0.4, y, 2.5 + j * 1.1))])
    w = set_world("#f0a070", 0.55); sky_gradient(w, [(0.0, "#feb958"), (0.08, "#e4ab77"), (0.25, "#9298b5"), (0.6, "#4465b1")])
    s = light("SUN", (0, 0, 30), 4.2, (1.0, 0.72, 0.45), rot=(math.radians(74), 0, math.radians(160))); s.data.angle = math.radians(2)
    light("AREA", (0, 6, 4), 300, (0.75, 0.7, 1.0), 6, rot=(math.radians(60), 0, math.radians(180)))
    DEFER.append(lambda: shaft_volume((0, -18, 4), (60, 30, 10), 0.0025, (1.0, 0.8, 0.65)))

# ---------------- inside the stomach ----------------
def flesh(nt, bsdf):
    tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 0.32; wv.inputs["Distortion"].default_value = 3; wv.inputs["Detail"].default_value = 2
    nt.links.new(tc.outputs["Object"], wv.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = hexc("#b8455a"); rp.color_ramp.elements[1].color = hexc("#f08a8a"); nt.links.new(wv.outputs["Fac"], rp.inputs[0])
    nt.links.new(rp.outputs[0], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.35
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], bsdf.inputs["Normal"])
    bsdf.inputs["Subsurface Weight"].default_value = 0.2

def build_stomach(N):
    """A pink folded cave, an acid lake glowing yellow-green below, soda bubbles rising; commas drop in and burn."""
    rnd = random.Random(5)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=7, segments=64, ring_count=32, location=(0, 0, 1)); cave = bpy.context.object; cave.scale = (1.0, 1.6, 0.8)
    cave.data.materials.append(tex_mat("flesh", flesh)); bpy.ops.object.shade_smooth()
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.flip_normals(); bpy.ops.object.mode_set(mode="OBJECT")
    for i in range(9):   # rugae: big soft folds on the walls
        a = i / 9 * math.tau; bpy.ops.mesh.primitive_torus_add(major_radius=5.2, minor_radius=0.45, location=(0, -8 + i * 2.0, 1.2), rotation=(math.radians(90), 0, 0))
        t = bpy.context.object; t.scale = (1.0, 0.75, 1.0); t.data.materials.append(tex_mat("flesh", flesh)); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -2.2)); lake = bpy.context.object
    lake.data.materials.append(flat("#6a8420", 0.2, emit=0.12)); sb = lake.modifiers.new("s", "SUBSURF"); sb.levels = 4; sb.subdivision_type = "SIMPLE"
    wv = lake.modifiers.new("w", "WAVE"); wv.height = 0.12; wv.width = 1.2; wv.speed = 0.06
    light("POINT", (0, -1, 1.8), 500, (0.85, 1.0, 0.4), 3.0); light("POINT", (0, 4, 4), 900, (1.0, 0.75, 0.7), 2.0); light("POINT", (-3, -5, 2), 700, (1.0, 0.6, 0.6), 1.5)
    set_world("#3a0f18", 0.4)
    # soda bubbles rising from the lake
    for i in range(36):
        x, y = rnd.uniform(-3.5, 3.5), rnd.uniform(-6, 4); r = rnd.uniform(0.05, 0.16); t0 = rnd.randint(1, N)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, -2.0)); b = bpy.context.object; b.data.materials.append(tex_mat("glassbubble", glassm)); bpy.ops.object.shade_smooth()
        keyed(b, "location", [(1, (x, y, -2.0 + ((1 - t0) % 40) * 0.12)), (N, (x + rnd.uniform(-0.3, 0.3), y, -2.0 + ((N - t0) % 40) * 0.12 + 1.5))], interp="LINEAR")
    # commas tumble down into the acid; each flares orange and is gone (on "убивает микробов")
    pops = [14 + i * 3 for i in range(14)]
    for i, p in enumerate(pops):
        x, y = rnd.uniform(-2.2, 2.2), rnd.uniform(-3.5, 2.0)
        c = comma((x, y, 2.5), rnd.uniform(0.28, 0.4), rnd.uniform(-0.6, 0.6), color=rnd.choice(["#2fb8b0", "#38c7d8", "#57d39a"]), emit=0.9, tilt=rnd.uniform(-0.3, 0.3))
        keyed(c, "location", [(1, (x, y, 2.5 + (p - 1) * 0.11)), (p, (x, y, -1.9))])
        keyed(c, "scale", [(1, (1, 1, 1)), (p, (1, 1, 1)), (p + 3, (0, 0, 0))])
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.35, subdivisions=2, location=(x, y, -1.95)); fl = bpy.context.object; fl.data.materials.append(flat("#ff8a2a", 0.5, emit=5)); bpy.ops.object.shade_smooth()
        keyed(fl, "scale", [(1, (0, 0, 0)), (p, (0, 0, 0)), (p + 2, (1.3, 1.3, 1.6)), (p + 8, (0, 0, 0))])
