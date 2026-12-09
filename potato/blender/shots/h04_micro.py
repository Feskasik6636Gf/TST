# 9.90-12.20 s: inside Koch's eyepiece: "...микроба-запятую. Нет микроба — нет болезни."
# The iris opens on a teal liquid world with glowing, wriggling commas; on "нет микроба" they pop one by one; the field clears.
import os, random; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
import bmesh
N = 69; rnd = random.Random(3)
w = set_world("#0e4a50", 1.0)
wn = w.node_tree; vol = wn.nodes.new("ShaderNodeVolumeScatter"); vol.inputs["Density"].default_value = 0.035; vol.inputs["Color"].default_value = hexc("#6fd6d0")
wn.links.new(vol.outputs[0], wn.nodes["World Output"].inputs["Volume"])
keyed(wn.nodes["Background"].inputs[1], "default_value", [(44, 1.0), (60, 2.2)])
light("AREA", (0, 0, 6), 900, (0.75, 1.0, 0.95), 8, rot=(0, 0, 0))
light("POINT", (1.5, -1.5, 1.5), 300, (0.4, 1.0, 0.9), 0.5)
light("POINT", (-2, 1, -1.5), 250, (0.3, 0.7, 1.0), 0.5)
# soft bokeh particles (kept out of the ink layer)
for i in range(28):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.02, 0.07), location=(rnd.uniform(-3, 3), rnd.uniform(-3, 6), rnd.uniform(-4, 4)))
    o = bpy.context.object; o.data.materials.append(flat("#9fe3da", 0.3, emit=rnd.uniform(0.2, 0.7))); bpy.ops.object.shade_smooth(); to_cards(o)
# the commas: drift, wriggle, then pop on "нет микроба"
pops = [17 + int(i * 1.6) for i in range(20)]; rnd.shuffle(pops)
for i in range(20):
    x, y, z = rnd.uniform(-1.6, 1.6), rnd.uniform(-1.5, 2.5), rnd.uniform(-2.6, 2.6)
    c = comma((x, y, z), rnd.uniform(0.3, 0.46), rnd.uniform(-0.6, 0.6), color=rnd.choice(["#2fb8b0", "#38c7d8", "#7fe0c0", "#57d39a"]), emit=1.1, tilt=rnd.uniform(-0.35, 0.35))
    c.rotation_mode = "XYZ"
    dx, dz = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.4, 0.4)
    keyed(c, "location", [(1, (x, y, z)), (69, (x + dx, y, z + dz))], interp="LINEAR")
    ph = rnd.uniform(0, 6)
    keyed(c, "rotation_euler", [(f, (c.rotation_euler[0], math.sin(f * 0.6 + ph) * 0.35, c.rotation_euler[2] + 0.004 * f)) for f in range(1, 70, 5)])
    p = pops[i]
    keyed(c, "scale", [(1, (1, 1, 1)), (p, (1, 1, 1)), (p + 2, (1.3, 1.3, 1.3)), (p + 5, (0.0, 0.0, 0.0))])
    for j in range(3):   # pop: three little bubbles fly out
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(x, y, z)); b = bpy.context.object; b.data.materials.append(flat("#e8fffb", 0.2, emit=2.0)); bpy.ops.object.shade_smooth()
        a = j * 2.1 + i
        keyed(b, "location", [(p + 2, (x, y, z)), (p + 12, (x + math.cos(a) * 0.6, y, z + math.sin(a) * 0.6))])
        keyed(b, "scale", [(1, (0, 0, 0)), (p + 2, (0, 0, 0)), (p + 4, (1, 1, 1)), (p + 12, (0, 0, 0))])
# camera with the eyepiece iris (black annulus right in front of the lens) opening at the start
cam, tgt = camera([(1, (0, -6.5, 0), (0, 0, 0), 30), (69, (0.5, -4.1, 0.35), (0.12, 0, 0.12), 33)], fstop=2.0, focus=None)   # v6: a steady push (was nearly static for 2.3 s)
cam.data.dof.focus_object = None; cam.data.dof.focus_distance = 6.0
me = bpy.data.meshes.new("iris"); bm = bmesh.new(); K = 96
inner = [bm.verts.new((math.cos(t * math.tau / K) * 0.046, math.sin(t * math.tau / K) * 0.046, 0)) for t in range(K)]
outer = [bm.verts.new((math.cos(t * math.tau / K) * 60.0, math.sin(t * math.tau / K) * 60.0, 0)) for t in range(K)]
for t in range(K): bm.faces.new([inner[t], inner[(t + 1) % K], outer[(t + 1) % K], outer[t]])
bm.to_mesh(me); bm.free()
iris = bpy.data.objects.new("iris", me); sc.collection.objects.link(iris); iris.parent = cam; iris.location = (0, 0, -0.2)
iris.data.materials.append(flat("#000000", 1.0)); to_cards(iris); mask_aov(iris)
keyed(iris, "scale", [(1, (0.04, 0.04, 1)), (11, (1.0, 1.0, 1)), (69, (1.0, 1.0, 1))])
ink_and_comp(thickness=3.0, fade=None, bloom_threshold=1.1, bloom_strength=0.8, saturation=1.15)
render(N)
