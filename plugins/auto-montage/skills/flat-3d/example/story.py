# Два корабля: плотник меняет все доски, а потом собирает из старых второй корабль.
OLD, NEW = ["#8C6A55", "#7E5D4B", "#967562"], ["#E2A556", "#D9984A", "#EBB267"]
R = random.Random(4)

# ---------- мир: набережная, море, город вдали ----------
mood(0, "day")
water(-.75, 62, 300, 124)
mountains(105, "#93A9D2", 15, 110)
hills(92, "#8DBB7A", 5, 110, z=-.8)
castle(-13, 88, 1.5, z=1.5); castle(22, 90, 1.2, "#CFE0E4", "#3C8F9C", z=1.2)
clouds(12, 112, (20, 48), 80, 5)
box(5, -9.5, -.9, 70, 20, .9, surf("#D9BD93", "tiles", .9, "xy", "#E7D1AC"), .02)                  # набережная, край y=0.5
for i in range(-6, 15):
    cyl(i * 1.9 + 1.0, .40, 0, .08, .26, "#7A4B32")
barrel(-2.75, .0); barrel(-3.25, .1); barrel(10.2, -.1); barrel(1.75, -2.4, r=.26, h=.68)
for i in range(7):                                                                                  # новые доски на переднем плане
    box(-.55 + R.uniform(-.06, .06), -2.75 + .30 * (i % 3) - .1, .10 * (i // 3), 1.5, .26, .09, surf(R.choice(NEW), "wood", .4, "xy")).turn(-1, rz=R.uniform(-4, 4), dur=.01)
crate(7.6, -2.6, 0, .75); crate(7.7, -2.6, .75, .48, "#C98F5C"); crate(2.0, -3.2, 0, .6)
house(-8.5, 8, 4, 2.6, z=-.9); banner(-3.1, -.1, 3.2, "#C73E36"); banner(9.4, -.1, 3.2, "#2E8C9C", flip=-1)


# ---------- корабль из отдельных досок ----------
def ship(cx, cols, sail, stripe):
    """Корпус рядами досок. Возвращает доски слева направо, снизу вверх."""
    Y, rows, n = 1.6, 5, 5; L = lambda v: -1.45 - .62 * v ** 1.5; Rr = lambda v: 1.35 + 1.0 * v ** 1.3; H = lambda u, v: -.75 + 1.75 * v + .34 * v * abs(u - .45) ** 1.8 * 2.6
    prism([(L(v) * .96, H(0, v) - .02) for v in (0, .25, .5, .75, .97)] + [(Rr(v) * .96, H(1, v) - .02) for v in (.97, .75, .5, .25, 0)], Y + .35, 1.1, "#4A3230", cx, 0, .02)
    out = []
    for r in range(rows):
        for k in range(n):
            o = .5 / n * (r % 2); a, b = max(0, k / n - o), min(1, (k + 1) / n - o) if k < n - 1 else 1.; v0, v1 = r / rows, (r + 1) / rows
            q = [(L(v) + (Rr(v) - L(v)) * u, H(u, v)) for u, v in ((a, v0), (b, v0), (b, v1), (a, v1))]; mx, mz = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
            t = prism([(p[0] - mx, p[1] - mz) for p in q], Y - .27, .10, surf(R.choice(cols), "wood", .35, "xz"), cx + mx, mz, .013); t.home = (cx + mx, mz); out.append(t)
    cyl(cx - .1, Y + .3, .9, .075, 4.3, "#7A4B32"); cyl(cx + 1.5, Y + .3, 1.0, .06, 3.0, "#7A4B32")

    def cloth(w, h):
        def d(p, t):
            b = .10 + .03 * math.sin(t * 1.7 + cx)
            p.line([(-w * .56, h), (w * .56, h)], .10, "#6A4030")
            p.shape(smooth([(-w / 2, h), (0, h - .02), (w / 2, h), (w / 2 + b, h * .5), (w / 2 - .04, 0), (0, b), (-w / 2 + .04, 0), (-w / 2 + b * .6, h * .5)], n=8), sail, .02)
            p.shape(smooth([(-w * .5 + b * .5, h * .62), (0, h * .60), (w * .5 + b * .8, h * .62), (w * .5 + b * .8, h * .40), (0, h * .40), (-w * .5 + b * .5, h * .40)], n=5), stripe, 0)
        return d
    flat(cloth(2.5, 2.1), cx - .1, Y + .18, 2.55, live=True, shadow=True); flat(cloth(1.5, 1.4), cx + 1.5, Y - .10, 2.1, live=True, shadow=True)
    flat(lambda p, t: p.shape([(0, 0), (.75, .16 + .05 * math.sin(t * 5)), (0, .34)], stripe, .014), cx - .1, Y + .2, 5.1, live=True)
    return out


S1 = ship(0, OLD, "#FFF6E2", "#D9564A")
S2X = 6.3
S2 = ship(S2X, OLD, "#EADFC8", "#8C6A86")

# ---------- герои ----------
carp = Actor(-.75, -.15, {"shirt": "#4C8FBF", "kind": "apron", "accent": "#B9713C", "hat": "bandana", "hair": "none", "beard": "mustache", "hair_color": "#5A3524", "skin": "#FBE3CC"}, dir=1)
capt = Actor(1.05, -.45, {"shirt": "#2C4272", "kind": "coat", "accent": "#F2C14E", "hat": "captain", "beard": "full", "hair_color": "#C4CAD6", "skin": "#F9DCC6"}, 1.04, dir=-1)
carp.hold(-1, "r", hold_hammer); carp.hold(-1, "l", hold_plank, 12); carp.hand(-1, "l", -.34, .74, .01)

# ---------- 1. доска отваливается, плотник прибивает новую ----------
t_loose, t_nail = W("loses"), W("nails")
def renew(a, t0, sound=None):
    """На месте старой доски новая."""
    hx, hz = a.home; m = a.o.data.copy(); m.materials[0] = surf(R.choice(NEW), "wood", .35, "xz"); o = link("New", m, (hx, 1.33, hz))
    ln = a.o.children[0].copy(); ln.data = ln.data.copy(); sc.collection.objects.link(ln); ln.parent = o
    return Thing(o).pop(t0, .22, sound)


p0 = S1[17]; x, z = p0.home
p0.turn(t_loose - .1, ry=24, dur=.25, ease="back"); p0.move(t_loose + .28, x - .05, 1.0, -1.4, .6, "in"); p0.turn(t_loose + .3, ry=100, dur=.6); sfx(t_loose, "creak", .8); sfx(t_loose + .8, "splash", .7)
fx("spark", t_loose, x, 1.1, z, .5, color="#E9D3B4")
capt.face(0, "smug").face(t_loose + .1, "shock").face(W("every"), "worried").hand(t_loose, "l", -.50, 1.10, .2).hand(t_loose + .9, "l", -.36, .60)
carp.face(0, "neutral").face(W("every"), "happy")
renew(p0, t_nail - .5, "pop")
carp.hold(t_nail - .52, "l", None).rest(t_nail - .5, "l"); carp.hit(t_nail, "r", .52, .80, 4, .30)
for i in range(4):
    fx("lines", t_nail + i * .30, .10, -.35, 1.02, .32, .22, "#FFF3B8")

# ---------- 2. год за секунду: доски меняются волной ----------
ty, tl = W("year"), W("left")
b, s_day = sign("DAY 1", -1.80, -.75, w=1.2, h=.5, post=1.0, size=.24)
day = 0
for i in range(26):
    tt = ty - .25 + (tl - ty) * EASE["smooth"](i / 25); set_text(s_day, tt, f"DAY {round(1 + 364 * i / 25)}")
order = sorted([k for k in range(25) if k != 17], key=lambda k: (S1[k].home[0] + S1[k].home[1] * .4))
for i, k in enumerate(order):
    t0 = ty + (tl - ty - .1) * i / len(order); a = S1[k]; a.show(t0, False); renew(a, t0, "knock" if i % 3 == 0 else None)
carp.hit(ty + .1, "r", .52, .80, 5, .30, sound="step"); carp.rest(tl, "r")
capt.face(ty + .1, "happy").face(tl - .2, "smug"); fx("stars", tl, 1.0, 2.0, 1.5, 1.2, .6); sfx(tl, "ding", .5)

# ---------- 3. плотник уводит капитана ко второму кораблю ----------
tb, tk, tbu, tag = W("but"), W("kept"), W("built"), W("again")
go = max(tl + .25, tbu - 2.0); e1 = carp.walk(go, S2X - .95, dur=1.75); capt.walk(go + .08, S2X + .95, -.45, dur=1.75)
capt.face(tb, "think"); carp.face(tb, "smug"); sfx(tb, "whoosh", .6)
for i, a in enumerate(S2):                                        # доски слетаются из кучи на берегу
    hx, hz = a.home; q = (S2X - 2.42 + (i % 2) * .62, -2.1 + (i // 2 % 2) * .42, .06 + (i // 4) * .11); a.p.v0 = q; a.r.v0 = (90., 0., 0.)
    t0 = tbu - .1 + 1.0 * i / len(S2); a.move(t0, q[0] + (hx - q[0]) * .45, .7, 2.9, .28, "out"); a.move(t0 + .26, hx, 1.33, hz, .30); a.turn(t0, 0, ry=360 * (1 if i % 2 else -1), dur=.54, ease="out")
    if i % 3 == 0:
        sfx(t0 + .52, "knock", .45)
carp.turn(e1, 0).face(tbu, "happy").hand(tbu, "l", -.52, 1.42, .22, "back")
capt.turn(tbu, -1).face(tbu, "shock").jump(tbu + .1, .22)
tp = tbu + 1.45; fx("poof", tp, S2X, .9, .2, 2.4, .7); shake(tp, .04); sfx(tp, "thud", .7)

# ---------- 4. так какой настоящий ----------
tq = W("which")
capt.walk(W("so") - .25, 3.75, -.45, dur=1.1); carp.walk(W("so") - .35, 2.45, dur=1.15)
capt.turn(tq + .25, 0).face(tq, "worried").sweating(tq).hand(tq + .1, "l", -.55, 1.30, .3, "back").hand(tq + .1, "r", .58, 1.30, .3, "back")
carp.turn(tq + .25, 0).face(tq + .1, "laugh").rest(tag + .2, "l")
mark("?", W("real"), capt, size=.75)

# ---------- камера: один полёт без склеек ----------
cam(0, .10, 1.45, 3.7, dist=7, yaw=10, pitch=6)
cam(t_loose, .10, 1.35, 3.4, dist=7, yaw=5)
cam(t_nail, -.15, 1.20, 2.5, dist=6, yaw=-5)
cam(ty, -.45, 1.75, 4.5, dist=8, yaw=0, pitch=5)
cam(tl, -.35, 1.85, 4.6, dist=8, yaw=5, pitch=5)
cam(go + .95, S2X * .45, 1.6, 4.2, dist=7.5, yaw=6)
cam(go + 1.75, S2X - .65, 1.6, 4.4, dist=7.5, yaw=0)
cam(tag + .1, S2X - .2, 1.75, 4.6, dist=8, yaw=-6)
cam(tq + .25, 3.15, 2.4, 7.4, dist=12, yaw=0, pitch=6)
cam(W("real") + .35, 3.15, 2.0, 4.8, dist=10, yaw=0, pitch=5)
cam(DUR, 3.15, 1.95, 4.2, dist=10, yaw=0, pitch=5)
