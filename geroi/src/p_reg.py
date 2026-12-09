# ---------- границы одежды, волос, бороды: расстояние до края в каждой вершине ----------
def lerp(a, b, t):
    t = min(1, max(0, t))
    t = t * t * (3 - 2 * t)
    return a + (b - a) * t


hv = [v.co for v in me.vertices if v.co.z > headz + .06]
yf, yb = min(v.y for v in hv), max(v.y for v in hv)
mz = eye["l"][0].z - .080
ez = eye["l"][0].z
SHL, HDL = P("LeftArm"), P("LeftHand")
ARML = (HDL - SHL).length
TOP_, BOT_ = H.get("top", "tank"), H.get("bottom", "shorts")
CUT = {"shorts": knee + .17, "knee": knee + .04, "capri": knee - .20, "long": ankle + .025}.get(BOT_, knee + .17) + H.get("cut_shift", 0)
LOW = hips + H.get("top_low", -.05)
WAIST = hips + H.get("waist", .05)
REG = {k: [] for k in ("sd_tank", "sd_short", "sd_hair", "sd_mouth", "sd_beard", "sd_glove", "sd_sock", "sd_trim", "sd_yoke", "sd_zip",
                       "sd_hem", "sd_stripe", "sd_belt", "sd_band")}
hair, push = REG["sd_hair"], []
OFF = -1.0
for v in me.vertices:
    xs, y, z = v.co.x, v.co.y, v.co.z
    x, sg = abs(xs), (1 if xs >= 0 else -1)
    shp, hdp = Vector((sg * SHL.x, SHL.y, SHL.z)), Vector((sg * HDL.x, HDL.y, HDL.z))
    dr = (hdp - shp).normalized()
    t = (v.co - shp).dot(dr) / ARML
    rad = ((v.co - shp) - dr * t * ARML).length
    isarm = (t > .12 and rad < .11) or (t > 0 and x > SHL.x + .01 and z < sh.z + .1)
    wrist = (1 - t) * ARML                          # до запястья по руке, <0 на кисти
    front = y < P("Neck").y
    nk = (neck - H.get("neck_depth", .125) + 1.15 * x if front else neck - .06 + .55 * x) - z
    hole = lerp(.30, .145, (z - (sh.z - .20)) / .15) - x
    # верх
    if TOP_ == "tank":
        a = OFF if isarm else min(hole, nk, z - LOW)
    elif TOP_ == "one":                             # на одно плечо: закрыто левое (+x)
        k = (neck - sh.z + .17) / .26
        diag = (sh.z - .17 + (xs + .20) * k) - z
        a = OFF if isarm else min(diag, nk, z - LOW, hole if xs > 0 else 1)
    elif TOP_ == "long":
        a = wrist - .012 if isarm else min(nk, z - LOW)
    else:
        a = OFF
    REG["sd_tank"].append(a)
    REG["sd_trim"].append(min(a, .011 - a))
    yk = (.17 - t) * ARML if isarm else z - (sh.z - .085)
    yk = max(yk, (.05 - wrist) if isarm else OFF)
    REG["sd_yoke"].append(min(a, yk))
    REG["sd_zip"].append(min(a, .0035 - x, -1 if not front else 1, (sh.z - .085) - z))
    # низ
    c = OFF if isarm else min(WAIST - z, z - CUT, .33 - x)
    REG["sd_short"].append(c)
    REG["sd_hem"].append(min(c, .016 - (z - CUT)))
    REG["sd_stripe"].append(min(c, v.normal.x * sg - .86, hips - .04 - z))
    REG["sd_belt"].append(OFF if isarm else min(.034 - abs(z - (hips + .075)), .33 - x))
    REG["sd_band"].append(min(wrist - .005, .055 - wrist) if isarm else OFF)
    REG["sd_glove"].append(.005 - wrist if isarm else OFF)
    REG["sd_sock"].append((ankle + H.get("sock_h", .10)) - z)
    # голова
    tt = (y - yf) / (yb - yf)
    hair.append(min(z - (top - lerp(.048, .175, (tt - .12) / .62) - H.get("hair_low", 0)), z - headz))
    REG["sd_mouth"].append(min(.034 - x, .040 - abs(z - mz), y - (yf + .043), yf + .13 - y))
    btop = lerp(mz + .027, ez - .035, (x - .035) / .035)
    REG["sd_beard"].append(min(btop - z, z - (mz - .105), .098 - x, (yf + .115) - y, -.0 + 1) if "beard" in H else OFF)
    bag = H.get("baggy", 1.0)
    pv = max(0, min(1, max(a, 0) / .02)) * .45 + max(0, min(1, max(c, 0) / .02)) * lerp(1.0, .5, (z - knee - .17) / .22) * bag
    if "beard" in H and REG["sd_beard"][-1] > 0:
        pv += .7 * min(1, REG["sd_beard"][-1] / .015)
    if "belt" in H and REG["sd_belt"][-1] > 0:
        pv = max(pv, .95)
    if "bands" in H and REG["sd_band"][-1] > 0:
        pv = max(pv, .55)
    if "socks" in H and REG["sd_sock"][-1] > 0 and z > ankle:
        pv = max(pv, .25)
    push.append(pv)
tank, short, mouth = REG["sd_tank"], REG["sd_short"], REG["sd_mouth"]
for n, d in REG.items():
    me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", d)
