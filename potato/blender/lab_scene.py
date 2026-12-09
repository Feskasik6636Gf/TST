# Blender 5 / EEVEE prototype of the opening shot: Munich lab, 1892, sun shafts, warm lamp, bloom, freestyle ink,
# high-res 2D character cards lit by the scene. usage: blender -b --factory-startup -P lab_scene.py -- OUT_PREFIX [frames|still N]
import bpy, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "//lab_"
MODE = argv[1] if len(argv) > 1 else "still"
FRAME = int(argv[2]) if len(argv) > 2 else 1
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CH = os.path.join(ROOT, "public", "chars")
MD = os.path.join(ROOT, "public", "models")

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.fps = 30
sc.eevee.taa_render_samples = 24
sc.eevee.use_raytracing = True
sc.eevee.use_shadows = True
sc.eevee.volumetric_tile_size = "4"
sc.eevee.volumetric_samples = 96
sc.eevee.use_volumetric_shadows = True
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.view_settings.exposure = 0.0
sc.render.film_transparent = False

def hexc(h, a=1.0):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)

def mat(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs[0]); bsdf.inputs["Roughness"].default_value = 0.7
    build(nt, bsdf); return m

def flat(color, rough=0.7, emit=0.0):
    def b(nt, bsdf):
        bsdf.inputs["Base Color"].default_value = hexc(color); bsdf.inputs["Roughness"].default_value = rough
        if emit: bsdf.inputs["Emission Color"].default_value = hexc(color); bsdf.inputs["Emission Strength"].default_value = emit
    return mat(color, b)

def tex_mat(name, fn):
    return mat(name, fn)

# ---- procedural materials ----
def wood_floor(nt, bsdf):
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (3.2, 0.35, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    br = nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0; br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Color1"].default_value = hexc("#c98a4e"); br.inputs["Color2"].default_value = hexc("#a86a36"); br.inputs["Mortar"].default_value = hexc("#5a3420")
    br.offset = 0.37; nt.links.new(mp.outputs[0], br.inputs[0])
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 6; wv.inputs["Distortion"].default_value = 8; wv.inputs["Detail"].default_value = 3
    nt.links.new(mp.outputs[0], wv.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 0.25
    nt.links.new(br.outputs["Color"], mix.inputs[6]); nt.links.new(wv.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.35
def wallpaper(nt, bsdf):
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.4, 2.4, 2.4)
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    vr = nt.nodes.new("ShaderNodeTexVoronoi"); vr.feature = "F1"; vr.inputs["Scale"].default_value = 3.6; vr.inputs["Randomness"].default_value = 0.0
    nt.links.new(mp.outputs[0], vr.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.16; ramp.color_ramp.elements[0].color = hexc("#c96a3a"); ramp.color_ramp.elements[1].position = 0.2; ramp.color_ramp.elements[1].color = hexc("#f6c867")
    nt.links.new(vr.outputs["Distance"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.85
def rug(nt, bsdf):
    tc = nt.nodes.new("ShaderNodeTexCoord"); gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.55, 0.9, 1); nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], gr.inputs[0])
    mt = nt.nodes.new("ShaderNodeMath"); mt.operation = "MULTIPLY"; mt.inputs[1].default_value = 6; nt.links.new(gr.outputs[1], mt.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"; nt.links.new(mt.outputs[0], fr.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"; ramp.color_ramp.elements[0].color = hexc("#9a2f34"); ramp.color_ramp.elements[1].position = 0.6; ramp.color_ramp.elements[1].color = hexc("#e8b84a")
    nt.links.new(fr.outputs[0], ramp.inputs[0])
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 180
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 0.2
    nt.links.new(ramp.outputs[0], mix.inputs[6]); nt.links.new(ns.outputs["Color"], mix.inputs[7]); nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
def glassm(nt, bsdf):
    bsdf.inputs["Base Color"].default_value = hexc("#eaf6ff"); bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Transmission Weight"].default_value = 1.0; bsdf.inputs["IOR"].default_value = 1.3
def liquid(color):
    def b(nt, bsdf):
        bsdf.inputs["Base Color"].default_value = hexc(color); bsdf.inputs["Roughness"].default_value = 0.1
        bsdf.inputs["Emission Color"].default_value = hexc(color); bsdf.inputs["Emission Strength"].default_value = 0.35
    return mat("liq" + color, b)

def add(obj_fn, mat_, **kw):
    obj_fn(**kw); o = bpy.context.object
    if mat_: o.data.materials.append(mat_)
    return o
def boxo(size, loc, m, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel: mo = o.modifiers.new("b", "BEVEL"); mo.width = bevel; mo.segments = 3
    o.data.materials.append(m); return o
def cylo(r, h, loc, m, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts); o = bpy.context.object
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o

# ---- room ----
FLOOR = tex_mat("floor", wood_floor); WALL = tex_mat("wall", wallpaper)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); fl = bpy.context.object; fl.scale = (9, 8, 1); bpy.ops.object.transform_apply(scale=True); fl.data.materials.append(FLOOR)
for (sx, loc, rot) in [((9, 4.4, 1), (0, -4, 2.2), (math.radians(90), 0, 0)), ((8, 4.4, 1), (-4.5, 0, 2.2), (math.radians(90), 0, math.radians(90))), ((8, 4.4, 1), (4.5, 0, 2.2), (math.radians(90), 0, math.radians(-90)))]:
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); w = bpy.context.object; w.scale = sx; bpy.ops.object.transform_apply(scale=True); w.data.materials.append(WALL)
WAIN = flat("#1f6f64", 0.5); TRIM = flat("#f2e6cf", 0.5); BEAM = flat("#6e4628", 0.6); CEIL = flat("#fbf4e6", 0.9)
boxo((9, 0.06, 1.1), (0, -3.96, 0.55), WAIN); boxo((0.06, 8, 1.1), (-4.46, 0, 0.55), WAIN); boxo((0.06, 8, 1.1), (4.46, 0, 0.55), WAIN)
boxo((9, 0.1, 0.08), (0, -3.92, 1.12), TRIM, bevel=0.01)
boxo((9, 8, 0.05), (0, 0, 4.42), CEIL)
for i in range(-3, 4): boxo((0.2, 8, 0.24), (i * 1.3, 0, 4.28), BEAM, bevel=0.02)
# window on the left wall: emissive sky + frame; the sun shines in through it
SKY = flat("#cfe8ff", 0.5, emit=2.5)
for z in (-2.2, 0.8):
    boxo((0.04, 1.4, 2.2), (-4.49, z, 2.3), SKY)
    for dz in (-0.7, 0, 0.7): boxo((0.1, 0.07, 2.3), (-4.44, z + dz, 2.3), TRIM)
    for dy in (-1.1, 0.0, 1.1): boxo((0.1, 1.5, 0.07), (-4.44, z, 2.3 + dy), TRIM)
    boxo((0.35, 1.7, 0.08), (-4.3, z, 1.17), TRIM, bevel=0.01)
# curtains, framed pictures, plants, side table + lamp
WOOD = flat("#6e4628", 0.55)
CURT = flat("#f2b51c", 0.8)
for z in (-2.2, 0.8):
    for dz in (-0.85, 0.85):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(-4.38, z + dz, 2.35), rotation=(math.radians(90), 0, math.radians(90))); cu = bpy.context.object; cu.scale = (0.42, 2.7, 1); bpy.ops.object.transform_apply(scale=True)
        wv = cu.modifiers.new("w", "WAVE"); wv.use_x = False; wv.height = 0.05; wv.width = 0.2; wv.narrowness = 1.5; wv.speed = 0; cu.data.materials.append(CURT)
        sb = cu.modifiers.new("s", "SUBSURF"); sb.levels = 3
PIC = [("#3a78c8", "#f2d24a"), ("#c84a3a", "#f4efe6"), ("#3f8f6a", "#f6c867"), ("#7a4a9a", "#ffd0a0")]
for i, (x, z, w, h) in enumerate([(-3.2, 3.0, 0.5, 0.62), (-0.9, 3.15, 0.7, 0.5), (1.9, 3.05, 0.45, 0.6), (3.4, 2.9, 0.6, 0.45)]):
    boxo((w + 0.08, 0.04, h + 0.08), (x, -3.95, z), flat("#c9a24a", 0.4), bevel=0.01)
    boxo((w, 0.03, h), (x, -3.92, z), flat(PIC[i][0], 0.6))
    boxo((w * 0.5, 0.02, h * 0.4), (x, -3.9, z - h * 0.1), flat(PIC[i][1], 0.6))
def plant(x, y, s):
    cylo(0.16 * s, 0.32 * s, (x, y, 0.16 * s), flat("#c8603e", 0.6))
    for k in range(9):
        a = k * 2.4; bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14 * s, location=(x + math.cos(a) * 0.15 * s, y + math.sin(a) * 0.15 * s, (0.45 + (k % 3) * 0.14) * s))
        lf = bpy.context.object; lf.scale = (0.55, 0.55, 1.4); lf.rotation_euler = (math.cos(a) * 0.5, math.sin(a) * 0.5, 0); lf.data.materials.append(flat("#3f9a40" if k % 2 else "#57b84a", 0.6)); bpy.ops.object.shade_smooth()
plant(-3.7, -3.2, 2.0); plant(3.8, -1.2, 1.6)
boxo((0.6, 0.5, 0.05), (3.4, -2.9, 0.72), WOOD, bevel=0.01)
for dx in (-0.25, 0.25):
    for dy in (-0.2, 0.2): boxo((0.04, 0.04, 0.7), (3.4 + dx, -2.9 + dy, 0.35), WOOD)
cylo(0.09, 0.4, (3.4, -2.9, 0.95), flat("#2f7a9a", 0.3)); bpy.ops.mesh.primitive_cone_add(radius1=0.22, radius2=0.12, depth=0.24, location=(3.4, -2.9, 1.28)); bpy.context.object.data.materials.append(flat("#f4efe6", 0.6, emit=1.5))
bpy.ops.object.light_add(type="POINT", location=(3.4, -2.9, 1.2)); bpy.context.object.data.energy = 60; bpy.context.object.data.color = (1, 0.8, 0.5)
# rug
bpy.ops.mesh.primitive_plane_add(size=1, location=(0.3, 0.6, 0.006)); rg = bpy.context.object; rg.scale = (3.4, 2.3, 1); bpy.ops.object.transform_apply(scale=True); rg.data.materials.append(tex_mat("rug", rug))
# shelves full of bottles and books on the back wall
WOOD = flat("#6e4628", 0.55); import random; random.seed(4)
BOOKC = ["#9a2f34", "#2f5a7a", "#3f7f6a", "#c9a24a", "#5a3a5a", "#8a5a32", "#2c3e6e", "#b8603e"]
for sx0, sw in ((-2.2, 2.8), (2.4, 2.4)):
    for lv in range(5):
        y = 0.42 + lv * 0.5
        boxo((sw, 0.32, 0.04), (sx0, -3.78, y), WOOD, bevel=0.008)
        x = sx0 - sw / 2 + 0.08
        while x < sx0 + sw / 2 - 0.12:
            if random.random() < 0.55:
                n = random.randint(3, 7)
                for k in range(n):
                    hgt = 0.26 + random.random() * 0.14; wd = 0.035 + random.random() * 0.03
                    boxo((wd, 0.22, hgt), (x + wd / 2, -3.76, y + 0.02 + hgt / 2), flat(random.choice(BOOKC), 0.6), rot=(0, (random.random() - 0.5) * 0.08, 0), bevel=0.004); x += wd + 0.004
                x += 0.05
            else:
                col = random.choice(["#2f9ca2", "#d9a441", "#a84a4a", "#7ab158", "#e6e0c8", "#5aa0d0"])
                r = 0.05 + random.random() * 0.03; h = 0.16 + random.random() * 0.16
                g = cylo(r, h, (x + r, -3.76, y + 0.02 + h / 2), tex_mat("glass", glassm))
                cylo(r * 0.85, h * 0.6, (x + r, -3.76, y + 0.02 + h * 0.3), liquid(col))
                cylo(r * 0.35, 0.06, (x + r, -3.76, y + 0.05 + h), flat("#e8dcc4", 0.5))
                x += r * 2 + 0.04
    for xx in (sx0 - sw / 2, sx0 + sw / 2): boxo((0.05, 0.34, 2.6), (xx, -3.78, 1.3), WOOD, bevel=0.01)
# clock and a portrait
cylo(0.3, 0.05, (0.6, -3.95, 3.3), flat("#f3ead6", 0.5), rot=(math.radians(90), 0, 0)); cylo(0.33, 0.04, (0.6, -3.96, 3.3), flat("#5a3a22", 0.5), rot=(math.radians(90), 0, 0))
boxo((0.02, 0.22, 0.012), (0.6, -3.91, 3.36), flat("#141017", 0.5))
# hanging lamp with a warm bulb
cylo(0.012, 1.2, (0.2, -0.6, 3.8), flat("#2b2a33", 0.5))
bpy.ops.mesh.primitive_cone_add(radius1=0.32, radius2=0.08, depth=0.24, location=(0.2, -0.6, 3.12)); bpy.context.object.data.materials.append(flat("#2f7a5a", 0.4))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.08, location=(0.2, -0.6, 3.0)); bpy.context.object.data.materials.append(flat("#fff2c8", 0.4, emit=25))
bpy.ops.object.light_add(type="POINT", location=(0.2, -0.6, 2.9)); lp = bpy.context.object; lp.data.energy = 260; lp.data.color = (1.0, 0.82, 0.55); lp.data.shadow_soft_size = 0.15

# imported Blender props (lab table, flasks, microscope)
def imp(name, loc, rotz=0.0, scale=1.0):
    bpy.ops.import_scene.gltf(filepath=os.path.join(MD, name + ".glb"))
    objs = bpy.context.selected_objects
    root = [o for o in objs if o.parent is None][0]
    root.location = loc; root.rotation_euler = (math.radians(90), 0, rotz); root.scale = (scale, scale, scale)
    for o in objs:
        if o.type != "MESH": continue
        for i, ms in enumerate(o.data.materials):
            if ms is None: continue
            if "glass" in o.name.lower(): o.data.materials[i] = tex_mat("glass", glassm); continue
            ms.use_nodes = True; nt = ms.node_tree
            bs = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]
            if bs:
                at = nt.nodes.new("ShaderNodeVertexColor"); at.layer_name = o.data.color_attributes[0].name if len(o.data.color_attributes) else ""; nt.links.new(at.outputs[0], bs[0].inputs["Base Color"]); bs[0].inputs["Roughness"].default_value = 0.5
    return root
imp("lab_table", (0.2, -0.6, 0)); imp("flasks", (0.85, -0.72, 0.86), 0.3, 1.25); imp("microscope", (-0.55, -0.85, 0.86), -0.4, 1.25)

# ---- characters: high-res cards that receive the scene light ----
def card(png, loc, height=1.85, name="card"):
    img = bpy.data.images.load(png if os.path.isabs(png) else os.path.join(CH, png)); w = height * img.size[0] / img.size[1]
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); o = bpy.context.object; o.name = name
    o.scale = (w, height, 1); bpy.ops.object.transform_apply(scale=True)
    for v in o.data.vertices: v.co.y += height / 2 - (1280 - 1235) / 1280 * height
    o.rotation_euler = (math.radians(90), 0, 0); bpy.ops.object.transform_apply(rotation=True)
    o.location = loc
    m = bpy.data.materials.new(png); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Cubic"
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 0.22
    add_ = nt.nodes.new("ShaderNodeAddShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    # bounded cartoon lighting: scene light (white diffuse -> RGB) mapped to 0.62..1.12, times the texture, emitted
    dif.inputs["Color"].default_value = (1, 1, 1, 1); s2r = nt.nodes.new("ShaderNodeShaderToRGB"); nt.links.new(dif.outputs[0], s2r.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.data_type = "FLOAT_VECTOR"; mr.clamp = True
    mr.inputs[7].default_value = (0, 0, 0); mr.inputs[8].default_value = (2.5, 2.5, 2.5); mr.inputs[9].default_value = (0.62, 0.6, 0.66); mr.inputs[10].default_value = (1.12, 1.08, 1.0)
    nt.links.new(s2r.outputs[0], mr.inputs[6])
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
    nt.links.new(tx.outputs["Color"], mul.inputs[6]); nt.links.new(mr.outputs[1], mul.inputs[7])
    nt.links.new(mul.outputs[2], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
    add_ = em
    nt.links.new(tx.outputs["Alpha"], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    aovn = nt.nodes.new("ShaderNodeOutputAOV"); aovn.aov_name = "cardmask"; nt.links.new(tx.outputs["Alpha"], aovn.inputs["Value"])
    m.surface_render_method = "DITHERED"
    o.data.materials.append(m)
    o.visible_shadow = True
    return o
SEQ = os.path.join(ROOT, "public", "seq")
cardcol = bpy.data.collections.new("cards"); sc.collection.children.link(cardcol)
def seqcard(track, loc, height, frames=132):
    first = os.path.join(SEQ, track, "element-000.png")
    o = card(first, loc, height, track)
    img = o.data.materials[0].node_tree.nodes["Image Texture"].image if "Image Texture" in o.data.materials[0].node_tree.nodes else [n for n in o.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE"][0].image
    img.source = "SEQUENCE"
    tx = [n for n in o.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE"][0]
    tx.image_user.frame_duration = frames; tx.image_user.frame_start = 1; tx.image_user.frame_offset = -1; tx.image_user.use_auto_refresh = True
    for c in list(o.users_collection): c.objects.unlink(o)
    cardcol.objects.link(o)
    return o
cards = {}
cards["pett"] = seqcard("hook_pett", (0.3, 0.8, 0.012), 1.85)
cards["studA"] = seqcard("hook_studA", (-0.8, 0.35, 0.012), 1.78)
cards["studB"] = seqcard("hook_studB", (1.4, 0.3, 0.012), 1.75)

# ---- lights: sun through the window (shafts in light volume fog), warm fill, cool bounce ----
bpy.ops.object.light_add(type="SUN", location=(-8, 2, 7)); sun = bpy.context.object; sun.data.energy = 16.0; sun.data.color = (1.0, 0.86, 0.62); sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(55), 0, math.radians(-112))
bpy.ops.object.light_add(type="AREA", location=(0.5, 3.0, 4.2)); top = bpy.context.object; top.data.energy = 90; top.data.size = 5; top.data.color = (1.0, 0.95, 0.88); top.rotation_euler = (math.radians(20), 0, 0)
bpy.ops.object.light_add(type="AREA", location=(2.5, 4.5, 3.2)); fill = bpy.context.object; fill.data.energy = 160; fill.data.size = 6; fill.data.color = (0.82, 0.8, 1.0); fill.rotation_euler = (math.radians(70), 0, math.radians(150))
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True; wn = world.node_tree
wn.nodes["Background"].inputs[0].default_value = hexc("#f2e2cc"); wn.nodes["Background"].inputs[1].default_value = 0.3
vol = wn.nodes.new("ShaderNodeVolumeScatter"); vol.inputs["Density"].default_value = 0.0; vol.inputs["Anisotropy"].default_value = 0.55
wn.links.new(vol.outputs[0], wn.nodes["World Output"].inputs["Volume"])

bpy.ops.mesh.primitive_cube_add(size=1, location=(-2.2, -0.6, 2.0)); shaft = bpy.context.object; shaft.scale = (4.6, 6.5, 4.0); shaft.display_type = "BOUNDS"
sm = bpy.data.materials.new("shaftvol"); sm.use_nodes = True; nt = sm.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"]); vs = nt.nodes.new("ShaderNodeVolumeScatter"); vs.inputs["Density"].default_value = 0.08; vs.inputs["Anisotropy"].default_value = 0.6; vs.inputs["Color"].default_value = (1.0, 0.9, 0.75, 1)
nt.links.new(vs.outputs[0], nt.nodes["Material Output"].inputs["Volume"]); shaft.data.materials.append(sm); [c.objects.unlink(shaft) for c in list(shaft.users_collection)]; cardcol.objects.link(shaft)
bpy.ops.object.light_add(type="SPOT", location=(-6.8, 1.6, 3.9)); beam = bpy.context.object; beam.data.energy = 9000; beam.data.color = (1.0, 0.8, 0.55)
beam.data.spot_size = math.radians(28); beam.data.spot_blend = 0.35; beam.data.shadow_soft_size = 0.05
bt = bpy.data.objects.new("beamtgt", None); sc.collection.objects.link(bt); bt.location = (0.2, 0.7, 0.0)
cc = beam.constraints.new("TRACK_TO"); cc.target = bt; cc.track_axis = "TRACK_NEGATIVE_Z"; cc.up_axis = "UP_Y"
# window light: the left wall itself casts no shadow; a hidden occluder with two window holes does (mullions + curtains still cast)
def wcenter(o): return sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8
for o in list(bpy.data.objects):
    if o.type == "MESH" and abs(wcenter(o).x + 4.5) < 0.08 and max(o.dimensions) > 4: o.visible_shadow = False
    if o.type == "MESH" and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith("#cfe8ff"): o.visible_shadow = False
OCC = flat("#000000", 1.0)
for (ys, zs) in [((-4.2, 4.2), (-0.5, 1.2)), ((-4.2, 4.2), (3.4, 4.6)), ((-4.2, -2.9), (1.2, 3.4)), ((-1.5, 0.1), (1.2, 3.4)), ((1.5, 4.2), (1.2, 3.4))]:
    oc = boxo((0.05, ys[1] - ys[0], zs[1] - zs[0]), (-4.8, (ys[0] + ys[1]) / 2, (zs[0] + zs[1]) / 2), OCC); oc.visible_camera = False; [c.objects.unlink(oc) for c in list(oc.users_collection)]; cardcol.objects.link(oc)
sun.constraints.new("TRACK_TO").target = bt; sun.constraints[-1].track_axis = "TRACK_NEGATIVE_Z"; sun.constraints[-1].up_axis = "UP_Y"
sun.location = (-6.8, 1.6, 3.9)
# ---- freestyle ink on the set ----
sc.render.use_freestyle = True; sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = 1.6
vl = sc.view_layers[0]; ls = vl.freestyle_settings.linesets[0] if vl.freestyle_settings.linesets else vl.freestyle_settings.linesets.new("ink")
ls.linestyle.color = (0.09, 0.06, 0.09); ls.linestyle.thickness = 2.8; ls.select_by_visibility = True; ls.select_silhouette = True; ls.select_border = False; ls.select_crease = True
vl.freestyle_settings.crease_angle = math.radians(140)
ls.select_by_collection = True; ls.collection = None

# ---- camera: macro slide on the glass, low push during the gulps, fast crane-out reveal of the students, slow arc ----
bpy.ops.object.camera_add(location=(1.2, 1.4, 1.5)); cam = bpy.context.object; sc.camera = cam; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24
tgt = bpy.data.objects.new("tgt", None); sc.collection.objects.link(tgt)
c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 5.6
KEYS = [
    (1, (0.75, 2.5, 1.42), (0.17, 0.8, 1.33), 32, 0),
    (28, (0.45, 2.25, 1.2), (0.3, 0.8, 1.36), 32, 0),
    (46, (0.3, 2.55, 0.85), (0.3, 0.8, 1.22), 30, 0),
    (58, (2.0, 4.6, 2.1), (0.25, 0.1, 1.05), 24, 0),
    (95, (0.5, 5.0, 1.65), (0.3, 0.35, 1.2), 23, 0),
    (132, (-1.0, 4.9, 1.5), (0.3, 0.35, 1.2), 22, 0),
]
for f, loc, tl, lens, roll in KEYS:
    cam.location = loc; cam.keyframe_insert("location", frame=f); tgt.location = tl; tgt.keyframe_insert("location", frame=f)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)
    tgt.rotation_euler = (0, 0, 0)
    c.influence = 1
for fc in (cam.animation_data.action.fcurves if cam.animation_data and cam.animation_data.action and hasattr(cam.animation_data.action, "fcurves") else []):
    for kp in fc.keyframe_points: kp.interpolation = "BEZIER"; kp.easing = "AUTO"
for card_o in cards.values():
    tc = card_o.constraints.new("LOCKED_TRACK"); tc.target = cam; tc.track_axis = "TRACK_NEGATIVE_Y"; tc.lock_axis = "LOCK_Z"


# ink is computed in a separate view layer WITHOUT the character cards: freestyle treats each card as an opaque
# rectangle, which hid most set lines behind them; the main layer masks the lines where a card is really opaque
lst = ls.linestyle; lst.color = (0.022, 0.017, 0.019); lst.thickness = 3.6
am = lst.alpha_modifiers.new("fade", "DISTANCE_FROM_CAMERA"); am.range_min = 2.5; am.range_max = 10.0; am.invert = True; am.influence = 0.7
ink = sc.view_layers.new("ink"); ink.use_freestyle = True
fs2 = ink.freestyle_settings; fs2.as_render_pass = True; fs2.crease_angle = math.radians(140)
ls2 = fs2.linesets[0] if fs2.linesets else fs2.linesets.new("ink")
ls2.linestyle = lst; ls2.select_by_visibility = True; ls2.select_silhouette = True; ls2.select_border = False; ls2.select_crease = True; ls2.select_by_collection = False
ink.layer_collection.children["cards"].exclude = True
vl.use_freestyle = False
vl.freestyle_settings.as_render_pass = True
if not any(a.name == "cardmask" for a in vl.aovs): av = vl.aovs.add(); av.name = "cardmask"; av.type = "VALUE"
# ---- compositor: bloom + slight warm grade ----
sc.use_nodes = True
try:
    ct = sc.compositing_node_group
except Exception:
    ct = None
if ct is None:
    ct = bpy.data.node_groups.new("comp", "CompositorNodeTree"); sc.compositing_node_group = ct
for n in list(ct.nodes): ct.nodes.remove(n)
rl = ct.nodes.new("CompositorNodeRLayers")
gl = ct.nodes.new("CompositorNodeGlare")
for inp in gl.inputs:
    if inp.name == "Type":
        try: inp.default_value = "Bloom"
        except Exception: pass
for k, v in (("threshold", 0.85), ("size", 7), ("mix", 0.0)):
    if hasattr(gl, k): setattr(gl, k, v)
for inp in gl.inputs:
    if inp.name == "Threshold": inp.default_value = 1.6
    if inp.name == "Strength": inp.default_value = 0.45
    if inp.name == "Size": inp.default_value = 0.6
outn = ct.nodes.new("NodeGroupOutput") if hasattr(ct, "interface") else ct.nodes.new("CompositorNodeComposite")
try:
    ct.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
except Exception:
    pass
hs = ct.nodes.new("CompositorNodeHueSat")
for inp in hs.inputs:
    if inp.name == "Saturation": inp.default_value = 1.22
    if inp.name == "Value": inp.default_value = 1.03
# freestyle as its own pass, erased wherever a character card is in front (freestyle samples visibility per edge
# chain, so long set edges leak across the transparent cards)
inv = ct.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; inv.use_clamp = True
ct.links.new(rl.outputs["cardmask"], inv.inputs[1])
msk = ct.nodes.new("CompositorNodeSetAlpha")
for i in msk.inputs:
    if i.name == "Type":
        try: i.default_value = "Apply Mask"
        except Exception: pass
rl2 = ct.nodes.new("CompositorNodeRLayers"); rl2.layer = "ink"; rl.layer = vl.name
ct.links.new(rl2.outputs["Freestyle"], msk.inputs["Image"]); ct.links.new(inv.outputs[0], msk.inputs["Alpha"])
ov = ct.nodes.new("CompositorNodeAlphaOver"); ct.links.new(rl.outputs["Image"], ov.inputs["Background"]); ct.links.new(msk.outputs[0], ov.inputs["Foreground"])
ct.links.new(ov.outputs[0], gl.inputs[0])
ct.links.new(gl.outputs[0], hs.inputs[0] if hs.inputs[0].name == "Image" else [i for i in hs.inputs if i.name == "Image"][0])
ct.links.new(hs.outputs[0], outn.inputs[0])

ls.collection = cardcol; ls.collection_negation = "EXCLUSIVE"
sc.frame_start, sc.frame_end = 1, 132
sc.render.image_settings.file_format = "PNG"
if MODE == "still":
    sc.frame_set(FRAME); sc.render.filepath = OUT + "%03d.png" % FRAME; bpy.ops.render.render(write_still=True)
else:
    if len(argv) > 3: sc.frame_start, sc.frame_end = int(argv[2]), int(argv[3])
    sc.render.filepath = OUT; bpy.ops.render.render(animation=True)
print("DONE")
