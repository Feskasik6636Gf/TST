# Blender 5.x headless: build toon props with bevels and real secondary detail, paint flat colours as vertex colours,
# bake ambient occlusion into those colours (Cycles, vertex target), export each prop as GLB for three.js.
# usage: blender -b --factory-startup -P props.py -- OUT_DIR [prop ...]
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(os.path.dirname(__file__), "..", "public", "models")
ONLY = set(argv[1:])
os.makedirs(OUT, exist_ok=True)

def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x ** 2.2 for x in c] + [1.0]  # linear

def clear():
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete()
    for b in (bpy.data.meshes, bpy.data.materials, bpy.data.curves):
        for x in list(b): b.remove(x)

def finish(o, color, bevel=0.0, seg=2, subd=0, smooth=False):
    bpy.context.view_layer.objects.active = o
    if bevel > 0:
        m = o.modifiers.new("b", "BEVEL"); m.width = bevel; m.segments = seg; m.limit_method = "ANGLE"; m.angle_limit = math.radians(40)
    if subd:
        m = o.modifiers.new("s", "SUBSURF"); m.levels = subd; m.render_levels = subd
    for m in list(o.modifiers):
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=m.name)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    me = o.data
    a = me.color_attributes.get("Col") or me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    col = hexc(color)
    for d in a.data: d.color = col
    return o

def cyl(r, h, loc, color, verts=24, r2=None, rot=(0, 0, 0), bevel=0.0, smooth=True):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=loc, rotation=rot)
    return finish(bpy.context.object, color, bevel, smooth=smooth)

def box(sx, sy, sz, loc, color, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    return finish(o, color, bevel)

def torus(R, r, loc, color, rot=(0, 0, 0), maj=32, mn=12):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=maj, minor_segments=mn, location=loc, rotation=rot)
    return finish(bpy.context.object, color, smooth=True)

def sphere(r, loc, color, scale=(1, 1, 1), seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2, location=loc)
    o = bpy.context.object; o.scale = scale; bpy.ops.object.transform_apply(scale=True)
    return finish(o, color, smooth=True)

def lathe(profile, color, loc=(0, 0, 0), steps=32, name="lathe"):
    # profile: list of (r, z) from bottom to top -> surface of revolution around Z
    bm = bmesh.new()
    rings = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in profile])
    for i in range(steps):
        A, B = rings[i], rings[(i + 1) % steps]
        for k in range(len(profile) - 1):
            bm.faces.new((A[k], B[k], B[k + 1], A[k + 1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.location = loc
    me.update()
    return finish(o, color, smooth=True)

def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); o = bpy.context.object; o.name = name
    return o

def bake_ao(o, strength=0.85):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.device = "CPU"
    sc.render.bake.use_selected_to_active = False; sc.render.bake.target = "VERTEX_COLORS"
    me = o.data
    ao = me.color_attributes.new("AO", "FLOAT_COLOR", "CORNER")
    me.color_attributes.active_color = ao
    if not me.materials:
        mat = bpy.data.materials.new("m"); me.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    sc.world = sc.world or bpy.data.worlds.new("w")
    bpy.ops.object.bake(type="AO")
    col = me.color_attributes["Col"]
    for i, d in enumerate(col.data):
        k = ao.data[i].color[0]; f = 1 - strength * (1 - k)
        c = d.color; d.color = (c[0] * f, c[1] * f, c[2] * f, 1)
    me.color_attributes.remove(me.color_attributes["AO"])
    me.color_attributes.active_color = me.color_attributes["Col"]

def export(objs, name, glass=()):
    # solid parts are joined + AO baked; glass parts stay separate objects named glass_*
    solid = join(objs, name)
    bake_ao(solid)
    for g in glass:
        g.name = "glass_" + g.name; mw = g.matrix_world.copy(); g.parent = solid; g.matrix_parent_inverse = solid.matrix_world.inverted(); g.matrix_world = mw
    bpy.ops.object.select_all(action="DESELECT"); solid.select_set(True)
    for g in glass: g.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".glb"), use_selection=True, export_format="GLB", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_apply=True, export_yup=True)
    print("EXPORTED", name)

BRASS, BRASS_D, IRON, IRON_L, WOOD, WOOD_D, CREAM = "#d9a441", "#a8742a", "#2b2a33", "#4a4a56", "#8a5a32", "#6a4224", "#efe6d6"

def microscope():
    P = []
    # horseshoe foot: U made of three bevelled bars
    P.append(box(0.16, 0.05, 0.03, (0, -0.07, 0.015), IRON, 0.008))
    for x in (-0.06, 0.06): P.append(box(0.045, 0.16, 0.028, (x, 0.0, 0.014), IRON, 0.008))
    P.append(cyl(0.022, 0.03, (0, -0.06, 0.04), IRON_L, bevel=0.004))
    # pillar + arm (curved limb)
    P.append(box(0.035, 0.03, 0.16, (0, -0.07, 0.13), IRON, 0.008))
    P.append(box(0.03, 0.09, 0.03, (0, -0.035, 0.22), IRON, 0.008, rot=(math.radians(-20), 0, 0)))
    # stage with clips
    P.append(box(0.12, 0.11, 0.012, (0, 0.0, 0.12), IRON, 0.004))
    for x in (-0.035, 0.035): P.append(box(0.01, 0.045, 0.004, (x, 0.02, 0.128), BRASS, 0.0015))
    # mirror under the stage
    P.append(cyl(0.025, 0.006, (0, 0.0, 0.075), "#dfe8ef", rot=(math.radians(25), 0, 0)))
    P.append(torus(0.026, 0.004, (0, 0.0, 0.075), BRASS, rot=(math.radians(25), 0, 0)))
    # brass body tube, nosepiece, objectives, eyepiece
    P.append(cyl(0.022, 0.15, (0, 0.02, 0.24), BRASS, verts=32, rot=(math.radians(-12), 0, 0)))
    for z in (0.18, 0.3): P.append(torus(0.024, 0.004, (0, 0.02 - (z - 0.24) * 0.21, z), BRASS_D, rot=(math.radians(-12), 0, 0)))
    P.append(cyl(0.03, 0.02, (0, 0.033, 0.16), BRASS_D, verts=32))
    for dx in (-0.015, 0.015): P.append(cyl(0.007, 0.035, (dx, 0.035, 0.137), BRASS, r2=0.005))
    P.append(cyl(0.016, 0.045, (0, -0.005, 0.335), IRON, verts=24, rot=(math.radians(-12), 0, 0)))
    P.append(cyl(0.019, 0.008, (0, -0.01, 0.36), IRON_L, verts=24, rot=(math.radians(-12), 0, 0)))
    # focus knobs
    for x in (-0.03, 0.03): P.append(cyl(0.02, 0.012, (x, -0.06, 0.215), BRASS_D, rot=(0, math.radians(90), 0)))
    export(P, "microscope")

def tumbler():
    P = []
    glass = lathe([(0.0, 0.0), (0.032, 0.0), (0.034, 0.004), (0.036, 0.012), (0.04, 0.1), (0.041, 0.104), (0.038, 0.104), (0.035, 0.014), (0.0, 0.014)], "#e8f4fa", name="tumbler")
    export([sphere(0.001, (0, 0, -1), "#000000")] , "tumbler_dummy") if False else None
    liquid = lathe([(0.0, 0.016), (0.034, 0.016), (0.037, 0.075), (0.0, 0.075)], "#cfe9f6", name="liquid")
    rim = torus(0.0395, 0.0025, (0, 0, 0.104), "#f4fbff", maj=40, mn=8)
    base = cyl(0.033, 0.006, (0, 0, 0.003), "#d8ecf4", verts=40)
    export([base, rim], "tumbler", glass=[glass, liquid])

def street_pump():
    P = []
    P.append(cyl(0.6, 0.25, (0, 0, 0.125), "#8a8a92", verts=32, bevel=0.03))   # stone basin step
    P.append(lathe([(0.0, 0.25), (0.3, 0.25), (0.3, 0.35), (0.22, 0.42), (0.2, 1.8), (0.24, 1.9), (0.24, 2.0), (0.16, 2.1), (0.12, 2.35), (0.0, 2.45)], "#3f6f5a", name="column"))
    for z in (0.6, 1.2): P.append(torus(0.215, 0.025, (0, 0, z), "#2f5a4a"))
    P.append(sphere(0.09, (0, 0, 2.5), "#d9a441"))
    # spout
    P.append(cyl(0.06, 0.5, (0.32, 0, 1.25), "#2f5a4a", rot=(0, math.radians(70), 0)))
    P.append(cyl(0.075, 0.08, (0.55, 0, 1.17), "#2f5a4a", rot=(0, math.radians(70), 0)))
    # handle
    P.append(box(0.9, 0.06, 0.06, (-0.45, 0, 2.0), "#2f5a4a", 0.015, rot=(0, math.radians(-15), 0)))
    P.append(sphere(0.06, (-0.88, 0, 2.12), "#2f5a4a"))
    # trough
    P.append(box(1.1, 0.6, 0.35, (0.75, 0, 0.42), "#9a948c", 0.04))
    P.append(box(0.95, 0.45, 0.05, (0.75, 0, 0.58), "#7fb4da", 0.0))
    export(P, "street_pump")

def wall_tap():
    P = []
    P.append(box(0.12, 0.04, 0.16, (0, 0, 0), "#8a8a92", 0.01))
    P.append(cyl(0.025, 0.14, (0, 0.08, 0.02), BRASS, rot=(math.radians(90), 0, 0)))
    P.append(cyl(0.022, 0.06, (0, 0.15, -0.01), BRASS, rot=(0, 0, 0)))
    P.append(cyl(0.028, 0.012, (0, 0.15, -0.045), BRASS_D))
    P.append(cyl(0.012, 0.05, (0, 0.08, 0.06), BRASS))
    P.append(box(0.09, 0.016, 0.016, (0, 0.08, 0.09), BRASS_D, 0.005))
    export(P, "wall_tap")

def cannon():
    P = []
    barrel = lathe([(0.0, -0.05), (0.13, -0.05), (0.16, 0.0), (0.16, 0.12), (0.19, 0.14), (0.19, 0.2), (0.15, 0.22), (0.13, 1.2), (0.15, 1.22), (0.15, 1.3), (0.12, 1.32), (0.12, 1.5), (0.16, 1.55), (0.16, 1.62), (0.09, 1.62), (0.09, 1.0)], "#3a3640", name="barrel")
    barrel.rotation_euler = (0, math.radians(75), 0); barrel.location = (-0.3, 0, 0.95)
    bpy.context.view_layer.objects.active = barrel; bpy.ops.object.select_all(action="DESELECT"); barrel.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=True)
    P.append(barrel)
    P.append(sphere(0.07, (-0.38, 0, 0.92), "#3a3640"))
    P.append(cyl(0.06, 0.5, (0.0, 0, 0.92), "#3a3640", rot=(math.radians(90), 0, 0)))  # trunnion
    # trail carriage
    for y in (-0.22, 0.22): P.append(box(1.6, 0.07, 0.3, (-0.45, y, 0.55), WOOD, 0.02, rot=(0, math.radians(18), 0)))
    P.append(box(0.3, 0.5, 0.08, (-1.15, 0, 0.32), WOOD_D, 0.02))
    # spoked wheels
    for y in (-0.42, 0.42):
        P.append(torus(0.62, 0.05, (0, y, 0.66), WOOD_D, rot=(math.radians(90), 0, 0), maj=40))
        P.append(torus(0.62, 0.02, (0, y * 1.03, 0.66), IRON, rot=(math.radians(90), 0, 0), maj=40, mn=6))
        P.append(cyl(0.11, 0.16, (0, y, 0.66), WOOD_D, rot=(math.radians(90), 0, 0)))
        for k in range(12):
            a = 2 * math.pi * k / 12
            P.append(box(0.04, 0.035, 0.55, (math.cos(a) * 0.33, y, 0.66 + math.sin(a) * 0.33), WOOD, 0.008, rot=(0, -a + math.pi / 2, 0)))
    P.append(cyl(0.04, 1.0, (0, 0, 0.66), IRON, rot=(math.radians(90), 0, 0)))
    export(P, "cannon")

def locomotive():
    P = []
    RED, GREEN, BLK = "#8a2f2a", "#2f4a3a", "#26232b"
    P.append(box(6.6, 1.7, 0.35, (-0.3, 0, 0.95), BLK, 0.04))          # frame
    P.append(cyl(0.85, 4.0, (0.6, 0, 1.95), GREEN, verts=40, rot=(0, math.radians(90), 0)))   # boiler
    for x in (-0.6, 0.6, 1.8): P.append(torus(0.87, 0.04, (x, 0, 1.95), BRASS, rot=(0, math.radians(90), 0), maj=40))
    P.append(cyl(0.9, 0.7, (2.75, 0, 1.95), BLK, verts=40, rot=(0, math.radians(90), 0)))    # smokebox
    P.append(cyl(0.8, 0.06, (3.12, 0, 1.95), IRON_L, verts=40, rot=(0, math.radians(90), 0)))
    P.append(lathe([(0.28, 0), (0.24, 0.3), (0.22, 0.8), (0.34, 1.05), (0.4, 1.2), (0.0, 1.2)], BLK, loc=(2.7, 0, 2.6), name="chimney"))
    P.append(lathe([(0.3, 0), (0.3, 0.25), (0.22, 0.42), (0.0, 0.48)], BRASS, loc=(0.9, 0, 2.7), name="dome"))
    P.append(lathe([(0.18, 0), (0.18, 0.2), (0.0, 0.32)], BRASS, loc=(-0.4, 0, 2.72), name="whistle"))
    # cab with window openings (frame boxes)
    P.append(box(1.9, 2.0, 1.5, (-2.1, 0, 1.85), RED, 0.04))
    P.append(box(2.3, 2.3, 0.14, (-2.1, 0, 2.7), BLK, 0.05))
    for y in (-1.01, 1.01): P.append(box(0.8, 0.02, 0.6, (-2.0, y, 2.1), "#9fc4e0", 0.0))
    P.append(cyl(0.22, 0.25, (3.2, 0, 2.5), BRASS, rot=(0, math.radians(90), 0)))            # lamp
    P.append(box(0.5, 1.6, 0.6, (3.4, 0, 0.75), "#c94a3a", 0.03, rot=(0, math.radians(30), 0)))  # cowcatcher
    # wheels with spokes and rods
    for x, r in ((2.2, 0.5), (0.7, 0.78), (-0.95, 0.78), (-2.6, 0.5)):
        for y in (-0.92, 0.92):
            P.append(cyl(r, 0.14, (x, y, r + 0.1), "#c94a3a", verts=32, rot=(math.radians(90), 0, 0)))
            P.append(torus(r, 0.04, (x, y * 1.05, r + 0.1), BLK, rot=(math.radians(90), 0, 0), maj=32, mn=6))
            P.append(cyl(r * 0.25, 0.2, (x, y, r + 0.1), BLK, rot=(math.radians(90), 0, 0)))
    for y in (-1.02, 1.02): P.append(box(1.75, 0.05, 0.1, (-0.12, y, 0.95), IRON_L, 0.015))
    export(P, "locomotive")

def post_wagon():
    P = []
    Y = "#e0b84a"
    P.append(box(5.6, 2.1, 2.2, (0, 0, 2.0), Y, 0.04))
    for k in range(-6, 7): P.append(box(0.04, 2.12, 2.1, (k * 0.42, 0, 2.0), "#c99a34", 0.0))   # plank seams
    P.append(box(5.95, 2.35, 0.32, (0, 0, 3.2), "#3a3440", 0.13))
    P.append(box(5.4, 1.6, 0.18, (0, 0, 3.42), "#3a3440", 0.07))
    P.append(box(1.0, 2.14, 1.4, (0, 0, 1.85), "#c99a34", 0.02))   # door
    P.append(box(5.9, 2.3, 0.25, (0, 0, 0.85), "#2a2a32", 0.03))
    for x in (-1.8, 1.8):
        for y in (-1.0, 1.0):
            P.append(cyl(0.5, 0.14, (x, y, 0.62), "#c94a3a", rot=(math.radians(90), 0, 0)))
            P.append(torus(0.5, 0.035, (x, y * 1.05, 0.62), IRON, rot=(math.radians(90), 0, 0), maj=32, mn=6))
    export(P, "post_wagon")

def lab_table():
    P = []
    P.append(box(2.4, 1.1, 0.08, (0, 0, 0.82), WOOD, 0.02))
    P.append(box(2.3, 1.0, 0.18, (0, 0, 0.69), WOOD_D, 0.015))
    for x in (-0.75, 0.0, 0.75):
        P.append(box(0.6, 0.02, 0.13, (x, 0.51, 0.69), WOOD, 0.01))
        P.append(sphere(0.025, (x, 0.53, 0.69), BRASS))
    for x in (-1.12, 1.12):
        for y in (-0.48, 0.48):
            P.append(lathe([(0.05, 0), (0.06, 0.05), (0.04, 0.12), (0.045, 0.3), (0.035, 0.45), (0.05, 0.55), (0.045, 0.6), (0.0, 0.6)], WOOD_D, loc=(x, y, 0)))
    P.append(box(2.1, 0.06, 0.06, (0, -0.45, 0.15), WOOD_D, 0.01))
    export(P, "lab_table")

def flasks():
    P = []
    # Erlenmeyer, round-bottom on a ring stand, reagent bottle with stopper and label band, test tube rack
    er = lathe([(0.0, 0.0), (0.09, 0.0), (0.095, 0.01), (0.03, 0.16), (0.022, 0.2), (0.025, 0.21), (0.0, 0.21)], "#e8f4fa", loc=(-0.25, 0, 0), name="erl")
    erl_liq = lathe([(0.0, 0.004), (0.088, 0.004), (0.05, 0.08), (0.0, 0.08)], "#7ab158", loc=(-0.25, 0, 0), name="erl_liq")
    rb = sphere(0.075, (0.02, 0, 0.12), "#e8f4fa"); rb_neck = cyl(0.018, 0.1, (0.02, 0, 0.24), "#e8f4fa")
    rb_liq = sphere(0.062, (0.02, 0, 0.1), "#d9a441", scale=(1, 1, 0.7))
    stand = [box(0.2, 0.14, 0.012, (0.02, 0, 0.006), IRON, 0.003), cyl(0.008, 0.36, (0.1, 0, 0.18), IRON), torus(0.06, 0.006, (0.02, 0, 0.1), IRON)]
    bottle = lathe([(0.0, 0.0), (0.06, 0.0), (0.062, 0.01), (0.062, 0.16), (0.03, 0.2), (0.022, 0.22), (0.0, 0.22)], "#c87a3a", loc=(0.25, 0, 0), name="bottle")
    stopper = lathe([(0.018, 0.0), (0.024, 0.02), (0.03, 0.035), (0.0, 0.04)], "#e8dcc4", loc=(0.25, 0, 0.215), name="stopper")
    label = cyl(0.064, 0.05, (0.25, 0, 0.09), CREAM, verts=32)
    rack = [box(0.36, 0.09, 0.015, (0, 0.25, 0.13), WOOD, 0.004), box(0.36, 0.09, 0.015, (0, 0.25, 0.02), WOOD, 0.004)]
    for x in (-0.17, 0.17): rack.append(box(0.015, 0.09, 0.13, (x, 0.25, 0.075), WOOD, 0.003))
    tubes = []
    for k, c in enumerate(["#c8d890", "#e8d070", "#d8a0a0", "#a8d0c8", "#e0e0d0"]):
        x = -0.12 + k * 0.06
        tubes.append(lathe([(0.0, 0.03), (0.012, 0.035), (0.014, 0.05), (0.014, 0.22), (0.0, 0.22)], "#e8f4fa", loc=(x, 0.25, 0), name="tube%d" % k))
        P.append(cyl(0.011, 0.08 + k * 0.01, (x, 0.25, 0.08 + k * 0.005), c, verts=12))
    P += stand + [label, stopper, bottle] + rack + [erl_liq, rb_liq]
    export(P, "flasks", glass=[er, rb, rb_neck] + tubes)

def house(variant):
    # one Hamburg house front block, 5 wide x 8 deep, floors by variant; modelled windows, sills, cornice, door with steps, roof with overhang, chimney, dormer
    W, D = 5.0, 8.0
    floors = [3, 4, 2, 5][variant % 4]
    H = 1.4 + floors * 3.1
    wall = ["#e8d9bd", "#b5583e", "#d9b48a", "#c9d2dc"][variant % 4]
    trim = ["#f4ecd8", "#e8dcc4", "#f4ecd8", "#f0ece4"][variant % 4]
    roof = ["#a54a38", "#4f6e6a", "#8c3c34", "#6a5a6a"][variant % 4]
    P = []
    P.append(box(W, D, H, (0, 0, H / 2), wall, 0.05))
    P.append(box(W + 0.12, D + 0.12, 1.0, (0, 0, 0.5), "#9a8a7a", 0.04))       # plinth
    for f in range(floors):
        z = 1.4 + f * 3.1 + 1.55
        P.append(box(W + 0.16, 0.1, 0.14, (0, D / 2 + 0.05, z - 1.62), trim, 0.03))   # floor band
        nwin = 2 if W < 5.5 else 3
        for k in range(nwin):
            x = -W / 2 + (k + 0.5) * W / nwin
            P.append(box(1.0, 0.12, 1.7, (x, D / 2 + 0.02, z), "#2e3a5a", 0.0))         # glass (dark)
            P.append(box(1.16, 0.16, 0.12, (x, D / 2 + 0.06, z + 0.9), trim, 0.03))    # lintel
            P.append(box(1.24, 0.24, 0.1, (x, D / 2 + 0.1, z - 0.9), trim, 0.03))      # sill
            P.append(box(0.06, 0.14, 1.7, (x, D / 2 + 0.06, z), trim, 0.0))             # mullion
            P.append(box(1.0, 0.14, 0.06, (x, D / 2 + 0.06, z + 0.2), trim, 0.0))       # transom
            if variant % 2 == 0:
                for s in (-1, 1): P.append(box(0.42, 0.08, 1.7, (x + s * 0.74, D / 2 + 0.06, z), ["#3f7f6a", "#7a3a34", "#2f5a7a", "#5a7a3a"][(k + f + variant) % 4], 0.02))
    # door with steps
    P.append(box(1.2, 0.2, 2.2, (W * 0.25, D / 2 + 0.02, 1.1 + 0.4), "#5a3a26", 0.03))
    P.append(box(1.6, 0.6, 0.2, (W * 0.25, D / 2 + 0.3, 0.1), "#9a8a7a", 0.03))
    # cornice
    P.append(box(W + 0.4, D + 0.4, 0.3, (0, 0, H + 0.15), trim, 0.06))
    # gabled roof with overhang
    rh = 3.0
    bm = bmesh.new()
    o = 0.4
    vs = [bm.verts.new(v) for v in [(-W / 2 - o, -D / 2 - o, H + 0.3), (W / 2 + o, -D / 2 - o, H + 0.3), (W / 2 + o, D / 2 + o, H + 0.3), (-W / 2 - o, D / 2 + o, H + 0.3), (0, -D / 2 - o, H + 0.3 + rh), (0, D / 2 + o, H + 0.3 + rh)]]
    for f in [(0, 1, 4), (3, 5, 2), (0, 4, 5, 3), (1, 2, 5, 4), (0, 3, 2, 1)]: bm.faces.new([vs[i] for i in f])
    me = bpy.data.meshes.new("roof"); bm.to_mesh(me); bm.free(); ro = bpy.data.objects.new("roof", me); bpy.context.collection.objects.link(ro)
    P.append(finish(ro, roof, 0.05))
    # tile rows (thin battens)
    for k in range(1, 6):
        t = k / 6
        for sgn in (-1, 1):
            P.append(box(0.08, D + 0.8, 0.06, (sgn * (W / 2 + o) * (1 - t), 0, H + 0.3 + rh * t + 0.03), "#6a2a24" if variant % 4 != 1 else "#2f4a46", 0.0, rot=(0, sgn * -math.atan2(rh, W / 2 + o), 0)))
    # chimney and dormer
    P.append(box(0.8, 0.8, 2.2, (W * 0.2, -1.5, H + rh * 0.7), "#8a5a48", 0.04))
    P.append(box(1.0, 1.0, 0.15, (W * 0.2, -1.5, H + rh * 0.7 + 1.15), "#5a3a32", 0.03))
    P.append(box(1.3, 1.4, 1.2, (-W * 0.18, D / 2 - 0.6, H + 1.2), wall, 0.04))
    P.append(box(0.7, 0.1, 0.8, (-W * 0.18, D / 2 + 0.12, H + 1.2), "#2e3a5a", 0.0))
    export(P, "house%d" % variant)


def coffee_filter():
    P = []
    # porcelain funnel with ribs, pleated paper filter inside, glass carafe below with a handle
    funnel = lathe([(0.03, 0.0), (0.035, 0.0), (0.04, 0.02), (0.05, 0.03), (0.13, 0.16), (0.14, 0.17), (0.13, 0.17), (0.045, 0.035), (0.03, 0.035)], "#f4efe6", loc=(0, 0, 0.24), name="funnel")
    P.append(funnel)
    P.append(torus(0.075, 0.01, (0, 0, 0.255), "#d8cfc0", maj=32, mn=8))
    P.append(box(0.04, 0.02, 0.07, (0.15, 0, 0.36), "#f4efe6", 0.008))
    bm = bmesh.new(); steps = 48; prof = [(0.045, 0.04), (0.12, 0.165), (0.128, 0.19)]
    rings = []
    for i in range(steps):
        a = 2 * math.pi * i / steps; k = 1 + 0.06 * math.cos(a * 12)
        rings.append([bm.verts.new((r * k * math.cos(a), r * k * math.sin(a), z + 0.24)) for r, z in prof])
    for i in range(steps):
        A, B = rings[i], rings[(i + 1) % steps]
        for j in range(len(prof) - 1): bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
    me = bpy.data.meshes.new("paper"); bm.to_mesh(me); bm.free(); pa = bpy.data.objects.new("paper", me); bpy.context.collection.objects.link(pa)
    P.append(finish(pa, "#f8f2e2", smooth=True))
    P.append(cyl(0.11, 0.012, (0, 0, 0.405), "#6a4a2a", verts=40))   # coffee-brown water surface in the filter
    carafe = lathe([(0.0, 0.0), (0.09, 0.0), (0.1, 0.03), (0.1, 0.17), (0.07, 0.22), (0.05, 0.235), (0.0, 0.235)], "#e8f4fa", name="carafe")
    clear = lathe([(0.0, 0.004), (0.088, 0.004), (0.092, 0.03), (0.092, 0.09), (0.0, 0.09)], "#cfeaf8", name="clearwater")
    P.append(torus(0.06, 0.012, (0.11, 0, 0.12), "#e0d8cc", rot=(math.radians(90), 0, 0), maj=24, mn=8))
    export(P, "coffee_filter", glass=[carafe, clear])

BUILD = {"microscope": microscope, "tumbler": tumbler, "street_pump": street_pump, "wall_tap": wall_tap, "cannon": cannon, "locomotive": locomotive, "post_wagon": post_wagon, "lab_table": lab_table, "flasks": flasks, "coffee_filter": coffee_filter}
for v in range(4): BUILD["house%d" % v] = (lambda vv: (lambda: house(vv)))(v)
for name, fn in BUILD.items():
    if ONLY and name not in ONLY: continue
    clear(); fn()
