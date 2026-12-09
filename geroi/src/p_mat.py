b = N("Body")
L = b.light()
INK = "#1A1020"


def tone(k, light, shade=None):
    v = pair(k, light, shade or light) if isinstance(H.get(k, light), (str, list)) else [light, shade or light]
    return b.mix(L, v[1], v[0])


def layer(col, attr, k, edge=False, lo=0):
    col = b.mix(b.attr(attr, lo), col, tone(k, "#FFFFFF"))
    if edge:
        col = b.mix(b.attr(attr, -.0035, .0015), col, INK)
    return col


col = b.mix(L, SKIN[1], SKIN[0])
if H.get("hair_style", "spiky") != "bald":
    col = b.mix(b.attr("sd_hair", 0), col, b.mix(L, HAIR[1], HAIR[0]))
for a, k, e in (("sd_beard", "beard", False), ("sd_glove", "gloves", True), ("sd_sock", "socks", True)):
    if k in H:
        col = layer(col, a, k, e)
if H.get("top", "tank") != "none":
    col = layer(col, "sd_tank", "shirt", True)
    for a, k in (("sd_trim", "trim"), ("sd_yoke", "yoke"), ("sd_zip", "zip")):
        if k in H:
            col = layer(col, a, k)
if H.get("bottom", "shorts") != "none":
    col = layer(col, "sd_short", "shorts", True)
    for a, k in (("sd_hem", "hem"), ("sd_stripe", "stripe")):
        if k in H:
            col = layer(col, a, k)
for a, k in (("sd_belt", "belt"), ("sd_band", "bands")):
    if k in H:
        col = layer(col, a, k, True)
col = b.mix(b.attr("sd_mouth", 0), col, "#3A1020")
MBODY, MTEETH, MTONG, MLINE = b.out(col), N("Teeth").out("#F6F1E6"), N("Tongue").out("#A8404A"), line_mat()
MHAIR, MSHOE, MSOLE = toon("Hair", HAIR[1], HAIR[0]), toon("Shoe", SHOES[1], SHOES[0]), toon("Sole", *pair("sole", "#F7F3EA", "#A79FB5")[::-1])
