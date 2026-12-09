# Заготовка: замени на свою историю. Функции: references/api.md, большой образец: example/story.py
mood(0, "day")
ground(); hills(45); mountains(62); clouds(); castle(-9, 38, 1.2); tree(-3.2, 5, 1.5); tree(3.6, 7, 1.8); tufts(40, (-4, 4), (-2.5, 4))
box(1.1, 1.0, 0, 1.2, .2, 2.2, surf("#9A7BB0", "planks", .6, "xz"), .02)

king = Actor(-1.6, 0, {"shirt": "#C73E36", "kind": "robe", "hat": "crown", "cape": "#8C2A30", "beard": "goatee"}, dir=1)
t = king.walk(0, .15, dur=1.2)
king.face(W("door"), "think").hand(W("door"), "r", .52, 1.05, .3).face(W("nobody"), "angry").jump(W("open"))
mark("?", W("open"), king)

cam(0, -.6, 1.5, 4.4, yaw=8)
cam(W("door"), .4, 1.4, 3.2)
cam(DUR, .4, 1.5, 2.9, yaw=-5)
