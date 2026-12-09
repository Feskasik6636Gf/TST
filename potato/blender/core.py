# Ricks Clips Blender core: render settings, materials, helpers, character cards, ink layer, compositor, camera, render.
# A shot script does: exec(core.py), exec(set_*.py), places cards and props, then camera(...), ink_and_comp(), render(frames).
# usage: blender -b -P shots/<shot>.py -- OUT_PREFIX anim F0 F1 | still N
import bpy, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "//lab_"
MODE = argv[1] if len(argv) > 1 else "still"
FRAME = int(argv[2]) if len(argv) > 2 else 1
ROOT = os.path.dirname(B) if "B" in globals() else os.getcwd()   # project root (rshot.sh / tstill.sh run from it)
BL = os.path.join(ROOT, "blender")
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
sc.view_settings.view_transform = "Khronos PBR Neutral"   # v6: rolls off highlights (Standard clipped 8-25 % of the cake and lamp frames to white)
sc.view_settings.look = "None"
sc.view_settings.exposure = 0.0
sc.render.film_transparent = False

def hexc(h, a=1.0):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)

def mat(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs[0]); bsdf.inputs["Roughness"].default_value = 0.7
    build(nt, bsdf)
    if name.startswith("glass"): m.surface_render_method = "BLENDED"
    return m

def flat(color, rough=0.7, emit=0.0):
    def b(nt, bsdf):
        bsdf.inputs["Base Color"].default_value = hexc(color); bsdf.inputs["Roughness"].default_value = rough
        if emit: bsdf.inputs["Emission Color"].default_value = hexc(color); bsdf.inputs["Emission Strength"].default_value = emit
    return mat(color, b)

def tex_mat(name, fn):
    return mat(name, fn)

# ---- procedural materials ----
PAL = dict(wall_a="#c96a3a", wall_b="#f6c867", rug_a="#9a2f34", rug_b="#e8b84a", wain="#1f6f64", curtain="#f2b51c")
PAL.update(globals().get("PAL_OVERRIDE", {}))
CARD_TINT = globals().get("CARD_TINT", (1.0, 1.0, 1.0))   # per-set colour of the light on the 2D cards (heads take the scene colour)
CONTACT_SHADOW = "#3a2a3a"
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
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.16; ramp.color_ramp.elements[0].color = hexc(PAL["wall_a"]); ramp.color_ramp.elements[1].position = 0.2; ramp.color_ramp.elements[1].color = hexc(PAL["wall_b"])
    nt.links.new(vr.outputs["Distance"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.85
def rug_image(a_hex, b_hex, W=1024, H=692):
    """Persian-style rug drawn with numpy (v6: the concentric spiral read as a target / hypnosis)."""
    import numpy as np
    A = np.array(hexc(a_hex)[:3]); Bc = np.array(hexc(b_hex)[:3]); NAVY = np.array(hexc("#24315e")[:3]); CREAM = np.array(hexc("#efdcb4")[:3])
    y, x = np.mgrid[0:H, 0:W]; u = (x + 0.5) / W * 2 - 1; v = (y + 0.5) / H * 2 - 1
    d = np.maximum(np.abs(u), np.abs(v) * 1.0)
    img = np.zeros((H, W, 3)); img[:] = A
    lat = ((np.abs(u) * 6.5 + np.abs(v) * 4.4) % 1.0 < 0.09) | ((np.abs(u) * 6.5 - np.abs(v) * 4.4) % 1.0 < 0.09)
    img[lat] = Bc * 0.9
    dots = (((u * 6.5 * 2) % 2 - 1) ** 2 + ((v * 4.4 * 2) % 2 - 1) ** 2) < 0.06
    img[dots] = CREAM
    med = (np.abs(u) / 0.42 + np.abs(v) / 0.62) < 1.0; img[med] = NAVY
    med2 = (np.abs(u) / 0.30 + np.abs(v) / 0.44) < 1.0; img[med2] = A * 1.05
    med3 = (np.abs(u) / 0.12 + np.abs(v) / 0.18) < 1.0; img[med3] = Bc
    ring = (np.abs(np.abs(u) / 0.42 + np.abs(v) / 0.62 - 1.0) < 0.035); img[ring] = Bc
    for lo, hi, col in [(0.93, 1.01, NAVY), (0.88, 0.93, Bc), (0.80, 0.88, NAVY), (0.77, 0.80, Bc)]:
        m = (d >= lo) & (d < hi); img[m] = col
    zig = (d >= 0.80) & (d < 0.88) & ((((u + v) * 14) % 1.0) < 0.25); img[zig] = CREAM * 0.95
    fringe = (np.abs(u) > 0.985); img[fringe] = CREAM
    rng = np.random.default_rng(3); img *= (0.9 + 0.1 * rng.random((H, W, 1)))
    im = bpy.data.images.new("rug_%s_%s" % (a_hex, b_hex), W, H); px = np.ones((H, W, 4)); px[..., :3] = img; im.pixels.foreach_set(px[::-1].astype(np.float32).ravel()); im.pack(); return im
def rug(nt, bsdf):
    tc = nt.nodes.new("ShaderNodeTexCoord"); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = rug_image(PAL["rug_a"], PAL["rug_b"]); tx.interpolation = "Cubic"
    nt.links.new(tc.outputs["UV"], tx.inputs[0]); nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
def glassm(nt, bsdf):
    bsdf.inputs["Base Color"].default_value = hexc("#eaf6ff"); bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Alpha"].default_value = 0.13; bsdf.inputs["Coat Weight"].default_value = 0.3  # see-through (EEVEE transmission renders milky)
def liquid(color, clear=False):
    """Coloured liquid. clear=True: see-through tinted water (blended); else opaque, slightly glowing murky liquid."""
    def b(nt, bsdf):
        bsdf.inputs["Base Color"].default_value = hexc(color); bsdf.inputs["Roughness"].default_value = 0.1
        if clear: bsdf.inputs["Alpha"].default_value = 0.3; bsdf.inputs["Coat Weight"].default_value = 0.5
        else: bsdf.inputs["Emission Color"].default_value = hexc(color); bsdf.inputs["Emission Strength"].default_value = 0.12
    return mat(("glassliq" if clear else "liq") + color, b)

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

# ---- characters: high-res cards that receive the scene light ----
def card(png, loc, height=1.85, name="card"):
    img = bpy.data.images.load(png if os.path.isabs(png) else os.path.join(CH, png))
    # sprite canvases: 700x1280 units (feet at 1235); padded sequences are 940x1440 (120 each side, 160 on top).
    # `height` is always the 1280-unit body canvas height in metres, so padded cards keep the same character size.
    # wide sequences (fallen bodies) add extra px on both sides; anything that is not a 700x1280 sprite is a padded sequence
    units = 1280 if abs(img.size[1] / img.size[0] - 1280 / 700) < 0.02 else 1440
    ph = height * units / 1280; w = ph * img.size[0] / img.size[1]
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); o = bpy.context.object; o.name = name
    o.scale = (w, ph, 1); bpy.ops.object.transform_apply(scale=True)
    for v in o.data.vertices: v.co.y += ph / 2 - 45 / units * ph
    o.rotation_euler = (math.radians(90), 0, 0); bpy.ops.object.transform_apply(rotation=True)
    o.location = loc
    m = bpy.data.materials.new(png); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Cubic"
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 0.22
    add_ = nt.nodes.new("ShaderNodeAddShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    # bounded cartoon lighting: scene light (white diffuse -> RGB) mapped to 0.62..1.12, times the texture, emitted
    dif.inputs["Color"].default_value = (1, 1, 1, 1); s2r = nt.nodes.new("ShaderNodeShaderToRGB"); nt.links.new(dif.outputs[0], s2r.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.data_type = "FLOAT_VECTOR"; mr.clamp = True
    mr.inputs[7].default_value = (0, 0, 0); mr.inputs[8].default_value = (2.5, 2.5, 2.5); mr.inputs[9].default_value = tuple(0.74 * t for t in CARD_TINT); mr.inputs[10].default_value = tuple(1.14 * t for t in CARD_TINT)   # v6: brighter, tinted by the set (heads were grey #E1D8D3)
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
def contact_shadow(o, height):
    """Soft dark ellipse on the floor under a card's feet (cards only cast long sun shadows, never a contact blob)."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); b = bpy.context.object; b.name = o.name + "_cs"
    b.scale = (0.62 * height / 1.8, 0.34 * height / 1.8, 1); bpy.ops.object.transform_apply(scale=True)
    m = bpy.data.materials.new("cshadow"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); tc = nt.nodes.new("ShaderNodeTexCoord"); gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.0, 2.0, 1); nt.links.new(tc.outputs["UV"], mp.inputs[0]); mp.inputs["Location"].default_value = (-1.0, -1.0, 0)
    nt.links.new(mp.outputs[0], gr.inputs[0]); rp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(gr.outputs["Fac"], rp.inputs[0])
    rp.color_ramp.elements[0].position = 0.0; rp.color_ramp.elements[0].color = (1, 1, 1, 1); rp.color_ramp.elements[1].position = 0.75; rp.color_ramp.elements[1].color = (0.42, 0.42, 0.42, 1)   # fac = transparency: edge clear, centre 58 % dark
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = hexc(CONTACT_SHADOW)
    mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(rp.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(em.outputs[0], mx.inputs[1])
    nt.links.new(mx.outputs[0], out.inputs[0]); m.surface_render_method = "BLENDED"; b.data.materials.append(m); b.visible_shadow = False
    b.parent = o; b.location = (0, 0.06, 0.012); to_cards(b); return b

cardcol = bpy.data.collections.new("cards"); sc.collection.children.link(cardcol)
def seqcard(track, loc, height, frames=132):
    import glob
    first = sorted(glob.glob(os.path.join(SEQ, track, "element-*.png")))[0]  # remotion pads to 2 digits under 100 frames
    o = card(first, loc, height, track)
    img = o.data.materials[0].node_tree.nodes["Image Texture"].image if "Image Texture" in o.data.materials[0].node_tree.nodes else [n for n in o.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE"][0].image
    img.source = "SEQUENCE"
    tx = [n for n in o.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE"][0]
    n_ = len(glob.glob(os.path.join(SEQ, track, "element-*.png")))   # a shorter track (extras borrowed from another shot) loops
    tx.image_user.frame_duration = min(frames, n_); tx.image_user.frame_start = 1; tx.image_user.frame_offset = -1; tx.image_user.use_auto_refresh = True; tx.image_user.use_cyclic = n_ < frames
    for c in list(o.users_collection): c.objects.unlink(o)
    cardcol.objects.link(o); o["face_cam"] = 1
    if globals().get("CONTACT", True) and loc[2] < 0.6: contact_shadow(o, height)   # floor-standing cards only
    return o

def light(kind, loc, energy, color=(1, 1, 1), size=1.0, rot=(0, 0, 0), target=None):
    bpy.ops.object.light_add(type=kind, location=loc); o = bpy.context.object; o.data.energy = energy; o.data.color = color
    if kind == "AREA": o.data.size = size
    if kind in ("POINT", "SPOT"): o.data.shadow_soft_size = size
    o.rotation_euler = rot
    if target is not None:
        t = bpy.data.objects.new("lt", None); sc.collection.objects.link(t); t.location = target
        c = o.constraints.new("TRACK_TO"); c.target = t; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    return o

def set_world(color="#f2e2cc", strength=0.3):
    world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True; wn = world.node_tree
    wn.nodes["Background"].inputs[0].default_value = hexc(color); wn.nodes["Background"].inputs[1].default_value = strength
    return world

def sky_gradient(world, stops, strength=1.0):
    """World colour by view elevation (style guide sunset: #4465b1 -> #9298b5 -> #e4ab77 -> #feb958 at the horizon)."""
    wn = world.node_tree; bg = wn.nodes["Background"]
    tc = wn.nodes.new("ShaderNodeTexCoord"); sp = wn.nodes.new("ShaderNodeSeparateXYZ"); wn.links.new(tc.outputs["Generated"], sp.inputs[0])
    rp = wn.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = stops[0][0]; rp.color_ramp.elements[0].color = hexc(stops[0][1])
    rp.color_ramp.elements[1].position = stops[-1][0]; rp.color_ramp.elements[1].color = hexc(stops[-1][1])
    for pos, col in stops[1:-1]: e = rp.color_ramp.elements.new(pos); e.color = hexc(col)
    wn.links.new(sp.outputs["Z"], rp.inputs[0]); wn.links.new(rp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength

def to_cards(o):
    """Move a helper object into the 'cards' collection (excluded from the ink layer)."""
    for c in list(o.users_collection): c.objects.unlink(o)
    cardcol.objects.link(o); return o

def shaft_volume(loc, scale, density=0.08, color=(1.0, 0.9, 0.75)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); sh = bpy.context.object; sh.scale = scale; sh.display_type = "BOUNDS"
    sm = bpy.data.materials.new("shaftvol"); sm.use_nodes = True; nt = sm.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    vs = nt.nodes.new("ShaderNodeVolumeScatter"); vs.inputs["Density"].default_value = density; vs.inputs["Anisotropy"].default_value = 0.6; vs.inputs["Color"].default_value = tuple(color) + (1,)
    nt.links.new(vs.outputs[0], nt.nodes["Material Output"].inputs["Volume"]); sh.data.materials.append(sm); return to_cards(sh)

def ink_and_comp(thickness=3.6, crease=140, fade=(2.5, 10.0, 0.7), bloom_threshold=1.6, bloom_strength=0.45, saturation=1.33, value=1.03, ink_color=(0.022, 0.017, 0.019)):
    """Freestyle in its own view layer without the cards, masked by the cards' AOV alpha, then bloom and saturation."""
    sc.render.use_freestyle = True; sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = 1.0
    vl = sc.view_layers[0]; vl.use_freestyle = False
    if not any(a.name == "cardmask" for a in vl.aovs):
        av = vl.aovs.add(); av.name = "cardmask"; av.type = "VALUE"
    ink = sc.view_layers.new("ink"); ink.use_freestyle = True
    fs2 = ink.freestyle_settings; fs2.as_render_pass = True; fs2.crease_angle = math.radians(crease)
    ls2 = fs2.linesets[0] if fs2.linesets else fs2.linesets.new("ink")
    lst = ls2.linestyle; lst.color = ink_color; lst.thickness = thickness
    if fade:
        am = lst.alpha_modifiers.new("fade", "DISTANCE_FROM_CAMERA"); am.range_min, am.range_max = fade[0], fade[1]; am.invert = True; am.influence = fade[2]
    ls2.select_by_visibility = True; ls2.select_silhouette = True; ls2.select_border = False; ls2.select_crease = True; ls2.select_by_collection = False
    ink.layer_collection.children["cards"].exclude = True
    sc.use_nodes = True
    try: ct = sc.compositing_node_group
    except Exception: ct = None
    if ct is None:
        ct = bpy.data.node_groups.new("comp", "CompositorNodeTree"); sc.compositing_node_group = ct
    for n in list(ct.nodes): ct.nodes.remove(n)
    rl = ct.nodes.new("CompositorNodeRLayers"); rl.layer = vl.name
    rl2 = ct.nodes.new("CompositorNodeRLayers"); rl2.layer = "ink"
    gl = ct.nodes.new("CompositorNodeGlare")
    for inp in gl.inputs:
        if inp.name == "Type":
            try: inp.default_value = "Bloom"
            except Exception: pass
        if inp.name == "Threshold": inp.default_value = bloom_threshold
        if inp.name == "Strength": inp.default_value = bloom_strength
        if inp.name == "Size": inp.default_value = 0.6
    outn = ct.nodes.new("NodeGroupOutput")
    try: ct.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    except Exception: pass
    hs = ct.nodes.new("CompositorNodeHueSat")
    for inp in hs.inputs:
        if inp.name == "Saturation": inp.default_value = saturation
        if inp.name == "Value": inp.default_value = value
    inv = ct.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; inv.use_clamp = True
    ct.links.new(rl.outputs["cardmask"], inv.inputs[1])
    msk = ct.nodes.new("CompositorNodeSetAlpha")
    for i in msk.inputs:
        if i.name == "Type":
            try: i.default_value = "Apply Mask"
            except Exception: pass
    ct.links.new(rl2.outputs["Freestyle"], msk.inputs["Image"]); ct.links.new(inv.outputs[0], msk.inputs["Alpha"])
    ov = ct.nodes.new("CompositorNodeAlphaOver"); ct.links.new(rl.outputs["Image"], ov.inputs["Background"]); ct.links.new(msk.outputs[0], ov.inputs["Foreground"])
    ct.links.new(ov.outputs[0], gl.inputs[0])
    ct.links.new(gl.outputs[0], [i for i in hs.inputs if i.name == "Image"][0])
    ct.links.new(hs.outputs[0], outn.inputs[0])

DEFER = []  # callables run in camera() after all cards exist (volumes must be created after the cards)
CLIP = (0.1, 100.0)  # EEVEE spreads volume froxels between clip start/end: a tiny clip start smears the light-shaft fog onto the cards
def camera(keys, fstop=5.6, focus=None, interp="BEZIER"):
    """keys: [(frame, cam_loc, target_loc, lens), ...]. Cards marked face_cam turn to the camera (LOCKED_TRACK, Z locked)."""
    bpy.ops.object.camera_add(location=keys[0][1]); cam = bpy.context.object; sc.camera = cam; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24
    tgt = bpy.data.objects.new("tgt", None); sc.collection.objects.link(tgt)
    c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    cam.data.clip_start = CLIP[0]; cam.data.clip_end = CLIP[1]
    if fstop:
        cam.data.dof.use_dof = True; cam.data.dof.focus_object = focus or tgt; cam.data.dof.aperture_fstop = fstop
    for k in keys:
        f, loc, tl, lens = k[:4]
        cam.location = loc; cam.keyframe_insert("location", frame=f); tgt.location = tl; tgt.keyframe_insert("location", frame=f)
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)
    for fn in DEFER: fn()
    DEFER.clear()
    for o in cardcol.objects:
        if o.get("face_cam"):
            tc = o.constraints.new("LOCKED_TRACK"); tc.target = cam; tc.track_axis = "TRACK_NEGATIVE_Y"; tc.lock_axis = "LOCK_Z"
    return cam, tgt

# ---------------- props shared by the shots ----------------
TEX = os.path.join(ROOT, "public", "tex")

def picture(src, loc, size, rot=(math.radians(90), 0, math.radians(180)), frames=None, emit=0.25, name="pic", rough=0.6):
    """Flat painted texture on a plane. src = png path (still) or a folder of element-*.png (sequence, `frames` long)."""
    import glob
    path = src if src.endswith(".png") else sorted(glob.glob(os.path.join(src, "element-*.png")))[0]
    img = bpy.data.images.load(path)
    if frames: img.source = "SEQUENCE"
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Cubic"
    if frames:
        tx.image_user.frame_duration = frames; tx.image_user.frame_start = 1; tx.image_user.frame_offset = -1; tx.image_user.use_auto_refresh = True
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    o.data.materials.append(m); return o

def text3d(txt, loc, size, color, rot=(math.radians(90), 0, math.radians(180)), depth=0.02, emit=0.0, name="txt"):
    bpy.ops.object.text_add(location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.data.body = txt; o.data.size = size; o.data.extrude = depth; o.data.align_x = "CENTER"; o.data.align_y = "CENTER"
    o.data.bevel_depth = depth * 0.25; o.data.bevel_resolution = 2
    o.data.materials.append(flat(color, 0.4, emit)); return o

def glass_cyl(r, h, loc, liquid_color=None, level=0.8, wall=0.006, name="glass", clear=False):
    """Open glass vessel (tumbler / jar body) with an optional liquid core."""
    g = cylo(r, h, (loc[0], loc[1], loc[2] + h / 2), tex_mat("glass", glassm)); g.name = name
    if liquid_color:
        lq = cylo(r - wall, h * level, (loc[0], loc[1], loc[2] + h * level / 2 + 0.004), liquid(liquid_color, clear)); lq.name = name + "_liq"
    return g

def soil_jar(loc, scale=1.0, label=True):
    """Glass jar with dark soil, pebbles, a worm and a paper label 'ЗЕМЛЯ'."""
    s = scale; x, y, z = loc
    glass_cyl(0.09 * s, 0.2 * s, (x, y, z))
    soil = cylo(0.084 * s, 0.13 * s, (x, y, z + 0.068 * s), flat("#4a2e1a", 0.95))
    for i in range(6):
        a = i * 1.9; bpy.ops.mesh.primitive_ico_sphere_add(radius=0.011 * s, subdivisions=1, location=(x + math.cos(a) * 0.07 * s, y + math.sin(a) * 0.07 * s, z + (0.05 + 0.02 * (i % 3)) * s))
        bpy.context.object.data.materials.append(flat("#87787d", 0.8))
    cylo(0.094 * s, 0.03 * s, (x, y, z + 0.215 * s), flat("#efe2c4", 0.7))  # cloth cover
    if label:
        picture(os.path.join(TEX, "soil.png"), (x, y + 0.0905 * s, z + 0.15 * s), (0.11 * s, 0.042 * s), name="soil_label", emit=0.15)

def tumbler(loc, liquid_color, level=0.75, scale=1.0, name="tumbler", clear=False):
    return glass_cyl(0.035 * scale, 0.1 * scale, loc, liquid_color, level, name=name, clear=clear)

def easel(loc, rotz, board_src, frames=None):
    """Wooden easel with a chart board (texture or sequence)."""
    W_ = flat("#6a4224", 0.6); parts = []
    for dx in (-0.42, 0.42):
        parts.append(boxo((0.04, 0.04, 1.9), (dx, 0, 0.95), W_, rot=(0, math.copysign(0.06, -dx), 0)))
    parts.append(boxo((0.04, 0.04, 1.8), (0, -0.33, 0.9), W_, rot=(0.2, 0, 0)))
    parts.append(boxo((0.96, 0.08, 0.04), (0, 0.04, 0.8), W_, bevel=0.005))
    pic = picture(board_src, (0, 0.035, 1.42), (0.9, 1.2), frames=frames, name="chart", emit=0.2)
    par = bpy.data.objects.new("easel", None); sc.collection.objects.link(par)
    for p in parts + [pic]: p.parent = par
    par.location = loc; par.rotation_euler = (0, 0, rotz); return par

def flag_tricolor(loc, rotz=0.0, size=(0.8, 0.5)):
    """Black-white-red flag on a pole, gently waved by a wave modifier."""
    pole = cylo(0.02, 2.3, (loc[0], loc[1], 1.15), flat("#5a3a22", 0.5))
    cols = ["#2c2a33", "#f4f0e6", "#c0392b"]; parts = [pole]
    for i, c in enumerate(cols):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(loc[0] + size[0] / 2 + 0.02, loc[1], 2.2 - size[1] / 6 - i * size[1] / 3), rotation=(math.radians(90), 0, rotz))
        p = bpy.context.object; p.scale = (size[0], size[1] / 3, 1); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        p.data.materials.append(flat(c, 0.7)); sb = p.modifiers.new("s", "SUBSURF"); sb.levels = 3; sb.subdivision_type = "SIMPLE"
        wv = p.modifiers.new("w", "WAVE"); wv.height = 0.03; wv.width = 0.35; wv.speed = 0.03; wv.use_normal = True; parts.append(p)
    return parts

def cake73(loc):
    """Birthday cake: two pink tiers, cream piping, seven candles with glowing flames and a gold '73'."""
    x, y, z = loc
    cylo(0.2, 0.12, (x, y, z + 0.06), flat("#f2d6e0", 0.6), verts=48)
    cylo(0.205, 0.025, (x, y, z + 0.125), flat("#c94a6a", 0.45), verts=48)
    cylo(0.13, 0.08, (x, y, z + 0.17), flat("#f7e6ec", 0.6), verts=48)
    for i in range(16):
        a = i / 16 * math.tau; bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, location=(x + math.cos(a) * 0.2, y + math.sin(a) * 0.2, z + 0.13))
        bpy.context.object.data.materials.append(flat("#fff6ee", 0.5)); bpy.ops.object.shade_smooth()
    for i in range(7):
        a = i / 7 * math.tau; cx_, cy_ = x + math.cos(a) * 0.09, y + math.sin(a) * 0.09
        cylo(0.007, 0.07, (cx_, cy_, z + 0.245), flat(["#f4efe2", "#7ec8e3", "#f2b51c"][i % 3], 0.5), verts=10)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, location=(cx_, cy_, z + 0.29)); fl = bpy.context.object; fl.scale = (1, 1, 1.7)
        fl.data.materials.append(flat("#ffd27a", 0.5, emit=6)); bpy.ops.object.shade_smooth()   # v6: 18 blew 25 % of the frame
    light("POINT", (x, y, z + 0.34), 6, (1.0, 0.72, 0.4), 0.05)
    text3d("73", (x, y + 0.05, z + 0.44), 0.17, "#ffd84a", depth=0.018, emit=0.6, name="cake73")

def petri(loc, r=0.17):
    cylo(r, 0.025, (loc[0], loc[1], loc[2] + 0.0125), tex_mat("glass", glassm))
    pic = picture(os.path.join(TEX, "dish.png"), (loc[0], loc[1], loc[2] + 0.016), (r * 2 - 0.01, r * 2 - 0.01), rot=(0, 0, 0), name="agar", emit=0.3)
    return pic

def find(name):
    return [o for o in bpy.data.objects if o.name.split(".")[0] == name]

def keyed(obj, path, frames_values, interp="BEZIER"):
    """Animate obj.<path> (or obj.data.<path> with 'data.' prefix): [(frame, value), ...]."""
    tgt = obj.data if path.startswith("data.") else obj; attr = path.split(".")[-1]
    for f, v in frames_values:
        setattr(tgt, attr, v); tgt.keyframe_insert(attr, frame=f)
    for fc in fcurves_of(tgt):
        if fc.data_path == attr:
            for kp in fc.keyframe_points: kp.interpolation = interp

def fcurves_of(idb):
    """All F-curves of an ID's action (Blender 5 layered actions keep them in layers/strips/channelbags)."""
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action: return []
    act = ad.action
    try:
        fcs = list(act.fcurves)
        if fcs: return fcs
    except Exception: pass
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []): out += list(cb.fcurves)
    return out


def render(frames):
    sc.frame_start, sc.frame_end = 1, frames
    sc.render.image_settings.file_format = "PNG"
    if MODE == "still":
        sc.frame_set(FRAME); sc.render.filepath = OUT + "%04d.png" % FRAME; bpy.ops.render.render(write_still=True)
    elif MODE == "anim":
        if len(argv) > 3: sc.frame_start, sc.frame_end = int(argv[2]), int(argv[3])
        sc.render.filepath = OUT; bpy.ops.render.render(animation=True)

def comma(loc, s=0.03, rotz=0.0, color="#2f9ca2", emit=1.2, tilt=0.0):
    """Cholera vibrio: a curled comma with a fat round head and a thin tail (bezier with per-point radius)."""
    cu = bpy.data.curves.new("comma", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = s * 0.3; cu.bevel_resolution = 5; cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER"); pts = [(-s * 0.95, -0.1 * s, 1.0), (-s * 0.35, s * 0.55, 0.85), (s * 0.45, s * 0.55, 0.55), (s * 0.95, -0.05 * s, 0.18)]
    sp.bezier_points.add(len(pts) - 1)
    for i, (px, pz, r) in enumerate(pts):
        bp = sp.bezier_points[i]; bp.co = (px, 0, pz); bp.handle_left_type = bp.handle_right_type = "AUTO"; bp.radius = r
    o = bpy.data.objects.new("comma", cu); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (tilt, 0, rotz)
    m = flat(color, 0.35, emit); o.data.materials.append(m)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=s * 0.31, location=(0, 0, 0)); hd = bpy.context.object; hd.data.materials.append(m); bpy.ops.object.shade_smooth()
    hd.parent = o; hd.location = (-s * 0.95, 0, -0.1 * s)   # round head
    return o

def mask_aov(o, value=1.0):
    """Make an object hide the ink lines behind/over it (writes the 'cardmask' AOV like the character cards)."""
    for m in o.data.materials:
        m.use_nodes = True; nt = m.node_tree; a = nt.nodes.new("ShaderNodeOutputAOV"); a.aov_name = "cardmask"; a.inputs["Value"].default_value = value
    return o

def move_root(name, loc=None, rotz=None, hide=False):
    """Move/hide an imported GLB (root of the object named `name`)."""
    for o in find(name):
        r = o
        while r.parent: r = r.parent
        if hide:
            for c in [r] + list(r.children_recursive): c.hide_render = True; c.hide_viewport = True
            continue
        if loc is not None: r.location = loc
        if rotz is not None: r.rotation_euler[2] = rotz

def top_point(name):
    """World-space highest vertex of the named object (e.g. the microscope eyepiece)."""
    best = None
    for o in find(name):
        dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update()
        for v in o.evaluated_get(dg).data.vertices:
            w = o.matrix_world @ v.co
            if best is None or w.z > best.z: best = w
    return best

def daynight(keys):
    """keys: [(frame, night 0..1)]: sun, window spot, world, fill and lamp animated between day and night."""
    W = sc.world.node_tree.nodes["Background"]
    for f, n in keys:
        for o in bpy.data.objects:
            if o.type != "LIGHT": continue
            nm = o.name.split(".")[0]
            if nm in ("Sun",): o.data.energy = 16 * (1 - n); o.data.keyframe_insert("energy", frame=f)
            if nm in ("Spot",) and o.data.energy > 1000 or nm == "Spot": o.data.energy = 9000 * (1 - n); o.data.keyframe_insert("energy", frame=f)
            if o.name == "Area.001": o.data.energy = 160 * (1 - n) + 50 * n; o.data.color = (0.82 - 0.4 * n, 0.8 - 0.3 * n, 1.0); o.data.keyframe_insert("energy", frame=f); o.data.keyframe_insert("color", frame=f)
        W.inputs[1].default_value = 0.3 * (1 - n) + 0.06 * n; W.inputs[1].keyframe_insert("default_value", frame=f)
        c = hexc("#f2e2cc"); d = hexc("#2a3a78"); W.inputs[0].default_value = tuple(c[i] * (1 - n) + d[i] * n for i in range(3)) + (1,); W.inputs[0].keyframe_insert("default_value", frame=f)
