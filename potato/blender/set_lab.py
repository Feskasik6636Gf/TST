# Munich lab set (1892): room, shelves, window sun with shafts, practical lamp, table and props. Exec'd after core.py.
CARD_TINT = globals().get("CARD_TINT_SET", (1.08, 0.95, 0.83))   # warm lab light on the cards (guide: head #fdd1aa in warm light)
# ---- room ----
FLOOR = tex_mat("floor", wood_floor); WALL = tex_mat("wall", wallpaper)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); fl = bpy.context.object; fl.scale = (9, 8, 1); bpy.ops.object.transform_apply(scale=True); fl.data.materials.append(FLOOR)
for (sx, loc, rot) in [((9, 4.4, 1), (0, -4, 2.2), (math.radians(90), 0, 0)), ((8, 4.4, 1), (-4.5, 0, 2.2), (math.radians(90), 0, math.radians(90))), ((8, 4.4, 1), (4.5, 0, 2.2), (math.radians(90), 0, math.radians(-90)))]:
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); w = bpy.context.object; w.scale = sx; bpy.ops.object.transform_apply(scale=True); w.data.materials.append(WALL)
WAIN = flat(PAL["wain"], 0.5); TRIM = flat("#f2e6cf", 0.5); BEAM = flat("#6e4628", 0.6); CEIL = flat("#fbf4e6", 0.9)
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
CURT = flat(PAL["curtain"], 0.8)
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
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.08, location=(0.2, -0.6, 3.0)); bpy.context.object.data.materials.append(flat("#fff2c8", 0.4, emit=8))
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
if globals().get("LAB_PROPS", True):   # bedroom / lecture hall reuse the room without the lab table
    imp("lab_table", (0.2, -0.6, 0)); imp("flasks", (0.85, -0.72, 0.86), 0.3, 1.25); imp("microscope", (-0.55, -0.85, 0.86), -0.4, 1.25)
# ---- lights: sun through the window (shafts in light volume fog), warm fill, cool bounce ----
bpy.ops.object.light_add(type="SUN", location=(-8, 2, 7)); sun = bpy.context.object; sun.data.energy = 16.0; sun.data.color = (1.0, 0.86, 0.62); sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(55), 0, math.radians(-112))
bpy.ops.object.light_add(type="AREA", location=(0.5, 3.0, 4.2)); top = bpy.context.object; top.data.energy = 90; top.data.size = 5; top.data.color = (1.0, 0.95, 0.88); top.rotation_euler = (math.radians(20), 0, 0)
bpy.ops.object.light_add(type="AREA", location=(2.5, 4.5, 3.2)); fill = bpy.context.object; fill.data.energy = 160; fill.data.size = 6; fill.data.color = (0.82, 0.8, 1.0); fill.rotation_euler = (math.radians(70), 0, math.radians(150))
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True; wn = world.node_tree
wn.nodes["Background"].inputs[0].default_value = hexc("#f2e2cc"); wn.nodes["Background"].inputs[1].default_value = 0.3
vol = wn.nodes.new("ShaderNodeVolumeScatter"); vol.inputs["Density"].default_value = 0.0; vol.inputs["Anisotropy"].default_value = 0.55
wn.links.new(vol.outputs[0], wn.nodes["World Output"].inputs["Volume"])

DEFER.append(lambda: shaft_volume((-2.2, -0.6, 2.0), (4.6, 6.5, 4.0), 0.08))  # created after the cards (see PITFALLS: volume before cards ghosts them)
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