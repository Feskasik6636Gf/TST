# Функции для story.py

`story.py` обычный Python, всё ниже уже доступно, вместе с `math`, `random`, `DUR` (длина ролика), `FPS`.
X вправо, Y вглубь от камеры, Z вверх, метры. Герой ростом около 1,75 без шапки. Время в секундах. Цвета `"#RRGGBB"`.

## video.json
`name`, `format` (`9:16` или `16:9`), `lang` (`en`, `es`, `ru`), `script` (текст), `voice`, `music` (пути от папки ролика), `duration` (если нет текста), `tail` (сколько держать после последнего слова).
Необязательно: `captions` {`on`, `words` 2, `chars` 13, `y` 0.70, `size` 66, `font`}, `music_db` -13, `sfx_db`, `font_file` (шрифт надписей в мире), `sounds` {"pop": "мой.wav"} вместо встроенных звуков.

## Время, свет, камера
- `W("слово", n=1, end=False)`: когда звучит n-е такое слово, `end=True`: когда кончается.
- `mood(t, имя, fade=0)`: `day morning sunset night indoor`. Первую ставь в 0.
- `cam(t, x, z, w, y=0, dist=8, yaw=0, pitch=6, roll=0, cut=False)`: смотреть в точку, где видно `w` метров в ширину. Между точками плавный полёт. Первая точка в 0.
- `shake(t, сила=.06, dur=.35)`, `sfx(t, имя, громкость)`: `pop thud whoosh step ding knock creak splash`.

## Герой
`a = Actor(x, y, {вид}, size=1, dir=0, z=0)`. Вид: `skin`, `shirt`, `kind` (`tunic robe apron coat`), `accent` (пояс, фартук, шапка, пуговицы), `cape`, `pants`, `hat` (`none crown captain cap hood helmet bandana`), `hair` (`none short long curly bun`), `hair_color`, `beard` (`none mustache goatee full long`).
- `a.walk(t, x, y=None, dur=None, speed=1.5)`: идёт, сам поворачивается, возвращает время прихода. Быстрее 4,5 м/с не надо.
- `a.turn(t, -1|0|1)`: влево, на зрителя, вправо.
- `a.face(t, имя)`: `neutral happy laugh sad angry shock think smug worried sleepy teeth`.
- `a.hand(t, "l"|"r", x, z, dur=.28, ease="smooth", rot=None)`: `l` слева на экране. x от середины тела, z от земли. Плечо на 1,08, рука 0,68 м. `a.rest(t, "r")` опустить.
- `a.hold(t, "r", вещь, rot=0)`, `a.hold(t, "r", None)` отпустить. Вещи: `hold_plank hold_hammer hold_saw hold_sword hold_spear hold_shield hold_scroll hold_coin hold_lantern hold_book` или своя `def вещь(p)`, точка 0,0 в кисти.
- `a.hit(t, "r", x, z, n=3, gap=.32)`: n ударов инструментом, первый ровно в t.
- `a.say(t0, t1)` рот под голос, `a.jump(t)`, `a.sweating(t)`, `a.show(t, True|False)`.
- `mark("?", t, a, size=.5, until=None)`: знак над головой. `crowd([вид, вид], x=(от, до), y=(от, до), n=40, hold=None, dir=0)`.

## Предметы
Все возвращают вещь с командами: `.move(t, x, y, z, dur, ease)`, `.turn(t, rx, ry, rz, dur)` (градусы, `ry` крутит в плоскости кадра), `.size(t, k)`, `.pop(t)` появиться с пружинкой, `.show(t, on)`. `ease`: `smooth linear in out back bounce`.
- `box(x, y, z, ширина, глубина, высота, mat)`, `cyl(x, y, z, r, h, mat, r2=None)`: z это НИЗ. `prism([(x, z), ...], y, глубина, mat, x, z)`: фигура, вытянутая в глубину.
- `surf(цвет, узор, масштаб, плоскость, второй_цвет)`: узоры `tiles bricks planks grass wood water`, плоскость `"xy"` пол, `"xz"` стена.
- `barrel crate(x, y, z, размер) table(x, y) candle(x, y, z) fire(x, y, s) glow(x, y, z, r, цвет, power)`.
- `доска, надпись = sign("DAY 1", x, y, w=1.5, h=.75, post=.8)`, `set_text(надпись, t, "DAY 2")`, `text("...", x, y, z, size, цвет)`.
- `banner(x, y, h, цвет, icon=None, flip=1)`: живой флаг.
- `fx("poof"|"spark"|"lines"|"stars", t, x, y, z, размер, dur)`.

## Место действия
`ground(mat)`, `water(z, y)`, `hills(y, цвет, h)`, `mountains(y, цвет, h)`, `clouds(n, y, z=(от, до), spread, size)`, `tree(x, y, s)`, `bush(x, y)`, `tufts(n, x=(), y=())`, `house(x, y, w, h, цвет, roof, lit=True)`, `castle(x, y, s)`, `room(w, d, h, wall, floor)` (комната без передней стены: рядом не ставь `ground`).
Второе место делай в стороне, например на x=60, и переходи `cam(..., cut=True)`.

## Рисовать своё
`flat(draw, x, y, z, live=False, face_cam=False, shadow=False)`. `draw(p)` рисует один раз, с `live=True` `draw(p, t)` каждый кадр.
- `p.shape(точки, цвет, line=.013, form="band")`: фигура с контуром. `form`: `band` тень полосой, `ball` для круглого, `flat` без тени.
- `p.line(точки, толщина, цвет, taper=0)`, `p.push(x, z, поворот, масштаб)` ... `p.pop()`.
- Точки: `oval(x, z, rx, rz, a0, a1)`, `rect(x, z, w, h, скругление)`, `smooth([...], closed=True)`. Цвета: `light(c)`, `dark(c)`, `mixhex(a, b, k)`.
- Что рисуется позже, то ближе к зрителю.
- В цикле закрепляй переменные: `def d(p, k=k): ...`.
