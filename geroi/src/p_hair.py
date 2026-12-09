# ---------- волосы: стиль из scene.json ----------
HS = H.get("hair_style", "spiky")
random.seed(H.get("seed", 4))
hcv = [v.co for v in me.vertices if hair[v.index] > 0]
HC = Vector((0, (yf + yb) / 2, ez + .01))
RH = max(((c - HC).length for c in hcv), default=.11)


def tube(bm, pts, rads, k=8, flat=.75):
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        e1 = d.cross(Vector((0, 0, 1)))
        e1 = e1.normalized() if e1.length > .1 else d.cross(Vector((1, 0, 0))).normalized()
        e2 = d.cross(e1).normalized()
        rings.append([bm.verts.new(p + (e1 * math.cos(a) + e2 * math.sin(a) * flat) * rads[i]) for a in [j * math.tau / k for j in range(k)]])
    for a, b2 in zip(rings, rings[1:]):
        for j in range(k):
            bm.faces.new((a[j], a[(j + 1) % k], b2[(j + 1) % k], b2[j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


def outside(p, gap=.012):
    """Прядь не уходит внутрь головы: сфера сверху, цилиндр ниже глаз."""
    if p.z > HC.z:
        d = p - HC
        return HC + d.normalized() * max(d.length, RH + gap) if d.length > 1e-4 else p
    q = Vector((p.x - HC.x, p.y - HC.y, 0))
    r = (RH + gap) * lerp(1, .72, (HC.z - p.z) / .16)
    return p + q.normalized() * (r - q.length) if q.length < r and q.length > 1e-4 else p


def roots(thr, xmax, gap):
    src = [(v.co.copy(), v.normal.copy()) for v in me.vertices if hair[v.index] > thr and abs(v.co.x) < xmax]
    random.shuffle(src)
    out = []
    for c, n in src:
        if all((c - q[0]).length > gap for q in out):
            out.append((c, n))
    return out


bm = bmesh.new()
if HS in ("spiky", "pomp"):
    for c, n in roots(.004, .095, .026 if HS == "spiky" else .022):
        t = (c.y - yf) / (yb - yf)
        up = max(0, n.z)
        if HS == "spiky":
            d = (n * .55 + Vector((0, .75, .55 * (1 - t))) + Vector((random.uniform(-.2, .2), 0, random.uniform(-.1, .2)))).normalized()
            ln = (.035 + .060 * up * (1.1 - .6 * t)) * random.uniform(.85, 1.2)
            rad = .019 + .006 * up
        else:                                       # кок: спереди вверх и вперёд, сзади зачёсано назад
            d = (n * .45 + Vector((random.uniform(-.08, .08), -.30 + 1.1 * t, 1.0 - .8 * t))).normalized()
            ln = (.035 + .085 * up * (1 - t) ** 1.3) * random.uniform(.9, 1.1)
            rad = .021 + .006 * up
        pts = [c - n * .008 + (n * (1 - q) + d * q).normalized() * ln * q + Vector((0, .012, -.012)) * q * q for q in [i / 6 for i in range(7)]]
        tube(bm, pts, [rad * max(.06, 1 - (i / 6) ** 1.6) for i in range(7)])
elif HS == "flat":                                  # площадка: пряди строго вверх до одной высоты
    ztop = top + H.get("flat_h", .075)
    for c, n in roots(.0, .11, .02):
        p0 = c - n * .01
        side = Vector((n.x, n.y, 0)) * .035
        pts = [p0 + side * (i / 5) ** .5 + Vector((0, 0, (ztop - p0.z) * i / 5)) for i in range(6)]
        tube(bm, pts, [.022] * 6, 8, .95)
elif HS == "long":                                  # длинные пряди до плеч, хвост, чёлка набок
    ln = H.get("hair_len", .26)
    for c, n in roots(.0, .2, .021):
        t = (c.y - yf) / (yb - yf)
        sgx = (1 if c.x > 0 else -1) if abs(c.x) > .008 else random.choice((-1, 1))
        fr = t < .3
        part = c.x > -.02 and fr                    # чёлка падает на правую сторону лица
        L = ln * random.uniform(.8, 1.08) * (.62 if fr else 1)
        pts = []
        for i in range(9):
            q = i / 8
            p = c + n * (.010 + .006 * q) + Vector((0, 0, -L * q))
            if fr:
                p += Vector((sgx * (.07 if not part else -.03) * q ** .7, .05 * q, .02 * q))
            p += Vector((0, .025 * q * (1 - t), 0))
            pts.append(outside(p, .010 + .004 * q))
        tube(bm, pts, [.017 * (1 - .55 * (i / 8)) for i in range(9)], 6, .55)
    pt = [Vector((0, yb + .005, ez + .03)), Vector((0, yb + .035, ez - .06)), Vector((0, yb + .05, neck - .02)), Vector((0, yb + .045, sh.z - .06)), Vector((0, yb + .035, sh.z - .16))]
    tube(bm, pt, [.032, .036, .03, .022, .012], 10, .85)
hr = None
if len(bm.verts):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    hr = mesh_obj("HairMesh", bm, [MHAIR]); to_head(hr)
else:
    bm.free()
print("HAIR", HS)

# ---------- пряжка ремня ----------
buck = []
if "buckle" in H:
    bz = hips + .075
    fy = min((v.co.y for v in me.vertices if abs(v.co.x) < .02 and abs(v.co.z - bz) < .012), default=-.12)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=.034)
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.radians(90), 3, "X"))
    r = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    bmesh.ops.translate(bm, verts=[e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)], vec=(0, .012, 0))
    MBK = toon("Buckle", *pair("buckle", "#E9EEF2", "#8C93A8")[::-1])
    o = mesh_obj("Buckle", bm, [MBK]); o.location = (0, fy - .03, bz)
    bpy.context.view_layer.update()
    gq = o.vertex_groups.new(name="mixamorig:Hips"); gq.add(range(len(o.data.vertices)), 1, "REPLACE")
    o.parent = rig; o.modifiers.new("Arm", "ARMATURE").object = rig
    buck.append(o)
