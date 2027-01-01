"""
Draws the villagers who live in our own houses (houses.py): animals in clothes, in the packs' palette but with nothing
copied from them. For each one an idle animation for the map (eight frames of 32x32, looking at us, with a little joke
in it) and four faces for the talks (32x32: calm, happy, sad, surprised). They are saved in the pack folders
(git-ignored, like the packs): the idle ones in "Characters/Villagers/" of the sprites pack (pack.json: the sheets
villager_snail..., and a smaller one of each, villager_snail_small...), the faces, the same for both sizes, one under
another, in "UI Sprites/Dialouge UI/Villagers/" of the UI pack (ui.json: villager_snail/calm...); and both in
assets-src/villagers, which is committed. Run it once after copying the packs, before build_assets.py (it needs numpy):

  python3 tools/assets/villagers.py ["/path/to/sprites pack" "/path/to/UI pack"]
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

from houses import AQUA, BLUE, GREY, LEAF, ROSE, RUST, SAND, STRAW, TEAL, VIOLET, WHITE, WOOD, ramp

ROOT = Path(__file__).resolve().parent
SPRITES_PACK = Path(sys.argv[1]) if len(sys.argv) > 2 else ROOT / "Sprout Lands - Sprites - premium pack"
UI_PACK = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "Sprout Lands - UI Pack - Premium pack"
COMMITTED = ROOT.parents[1] / "assets-src" / "villagers"

SIZE = 32
FRAMES = 8
FACES = ("calm", "happy", "sad", "surprised")
INK, INK_SOFT, LINE = ramp("5b3d4c 80585d 6b4b5b")
SEAL = ramp("4a588e 5f699c 7180b1 8599c7 a3b4cf b9c7da d3dde6 f3f4e7")
CREAM, BLUSH, NIGHT = ramp("f3e5c2 e8b5ac 504086")


class Layer:
    """Pixels to paint on. Boxes are given by their first and last pixels; both() paints a box and its mirror image."""

    def __init__(self):
        self.a = np.zeros((SIZE, SIZE, 4), np.uint8)

    def box(self, x0, y0, x1, y1, colour):
        if x1 >= x0 and y1 >= y0:
            self.a[max(0, y0) : max(0, y1 + 1), max(0, x0) : max(0, x1 + 1)] = (*colour, 255)

    def both(self, x0, y0, x1, y1, colour):
        self.box(x0, y0, x1, y1, colour)
        self.box(SIZE - 1 - x1, y0, SIZE - 1 - x0, y1, colour)

    def blob(self, x0, y0, x1, y1, r, colour, twice=False):
        """A box with round corners; twice: its mirror image too."""
        for y in range(y0, y1 + 1):
            i = min(y - y0, y1 - y)
            cut = r - int((r * r - (r - i - 0.5) ** 2) ** 0.5 + 0.5) if i < r else 0
            (self.both if twice else self.box)(x0 + cut, y, x1 - cut, y, colour)

    def rows(self, y, spans, colour):
        """A shape given row by row, from y down: the first and the last pixel of each."""
        for i, (x0, x1) in enumerate(spans):
            self.box(x0, y + i, x1, y + i, colour)

    def dots(self, colour, *points):
        for x, y in points:
            self.box(x, y, x, y, colour)

    def both_dots(self, colour, *points):
        for x, y in points:
            self.both(x, y, x, y, colour)

    def put(self, layer, dx=0, dy=0, line=None):
        """Lays another layer over this one, moved, with an outline around it."""
        a = layer.a
        if line is not None:
            full = np.pad(a[..., 3] > 0, 1)
            around = (full[:-2, 1:-1] | full[2:, 1:-1] | full[1:-1, :-2] | full[1:-1, 2:]) & ~full[1:-1, 1:-1]
            a = a.copy()
            a[around] = (*line, 255)
        for y, x in zip(*np.nonzero(a[..., 3])):
            if 0 <= y + dy < SIZE and 0 <= x + dx < SIZE:
                self.a[y + dy, x + dx] = a[y, x]


# ---------------------------------------------------------------------------------------------------------------- faces


def zoom(layer, x0, y0):
    """
    A 16x16 part of a map picture twice as big, its steps smoothed (the EPX way): a face that is the same as on the map.
    """
    a = np.pad(layer.a, ((1, 1), (1, 1), (0, 0)))
    out = Layer()
    same = np.array_equal
    for y in range(16):
        for x in range(16):
            cy, cx = y + y0 + 1, x + x0 + 1
            me, up, down, left, right = a[cy, cx], a[cy - 1, cx], a[cy + 1, cx], a[cy, cx - 1], a[cy, cx + 1]
            corners = [me] * 4
            if not same(up, down) and not same(left, right):
                corners = [
                    up if same(up, left) else me,
                    up if same(up, right) else me,
                    down if same(down, left) else me,
                    down if same(down, right) else me,
                ]
            for k, c in enumerate(corners):
                out.a[2 * y + k // 2, 2 * x + k % 2] = c
    return out


def one_eye(p, mood, x, y):
    """The left eye of eyes(), for those seen from the side."""
    both_eyes = Layer()
    eyes(both_eyes, mood, 10, y)
    both_eyes.a[:, 16:] = 0
    p.put(both_eyes, dx=x - 10)


def eyes(p, mood, x=10, y=12):
    if mood == "happy":
        p.both_dots(INK, (x - 1, y + 3), (x - 1, y + 2), (x, y + 1), (x + 1, y + 1), (x + 2, y + 2), (x + 2, y + 3))
        return
    if mood == "sad":
        p.both_dots(INK, (x - 2, y), (x - 1, y - 1), (x, y - 1), (x + 1, y - 2), (x + 2, y - 2))
        p.both(x, y + 1, x + 1, y + 3, INK)
        p.box(x - 1, y + 5, x, y + 7, AQUA[4])
        p.dots(AQUA[7], (x - 1, y + 5))
    else:
        p.both(x, y, x + 1, y + 3, INK)
        if mood == "surprised":
            p.both_dots(INK, (x - 1, y - 3), (x, y - 4), (x + 1, y - 4), (x + 2, y - 3))
            p.dots(WHITE, (x, y), (SIZE - 2 - x, y))
    p.both(x, y + 4, x + 1, y + 4, INK_SOFT)


def mouth(p, mood, y, teeth=False):
    if mood == "calm":
        p.both_dots(INK, (12, y), (13, y + 1), (14, y + 1), (15, y))
    elif mood == "happy":
        p.box(12, y, 19, y, INK)
        p.box(12, y + 1, 19, y + 2, ROSE[1])
        p.box(13, y + 3, 18, y + 3, ROSE[1])
        p.box(14, y + 3, 17, y + 3, ROSE[5])
    elif mood == "sad":
        p.both_dots(INK, (15, y), (14, y), (13, y + 1), (12, y + 2))
    else:
        p.blob(14, y, 17, y + 3, 1, INK)
        p.box(15, y + 1, 16, y + 2, ROSE[3])
    if teeth and mood != "surprised":
        p.box(14, y + 1, 17, y + 3, WHITE)
        p.box(15, y + 1, 15, y + 3, SAND[5])


def cheeks(p, mood, x, y):
    if mood == "happy":
        p.both(x, y, x + 1, y + 1, ROSE[5])


def shirt(p, colours, stripes=None, apron=False, y=26):
    p.blob(5, y, 26, 34, 3, colours[4])
    p.both(5, y + 3, 7, 31, colours[3])
    if stripes:
        for i in range(y + 1, 32, 3):
            p.box(8, i, 23, i, stripes)
    if apron:
        p.box(11, y + 2, 20, 31, WHITE)
        p.both(11, y, 12, y + 2, WHITE)
        p.box(11, 31, 20, 31, SAND[6])
    else:
        p.both(12, y, 14, y + 1, colours[6])
        p.box(15, y, 16, y + 1, colours[5])


def straw_hat(p, y, band):
    p.blob(9, y, 22, y + 8, 4, STRAW[5])
    p.box(9, y + 4, 22, y + 5, band)
    p.blob(3, y + 6, 28, y + 8, 1, STRAW[5])
    p.box(4, y + 8, 27, y + 8, STRAW[3])
    p.dots(STRAW[7], (12, y + 1), (13, y + 1), (6, y + 6), (7, y + 6))


def chef_hat(p, y):
    for x in (7, 18):
        p.blob(x, y + 1, x + 6, y + 6, 3, WHITE)
    p.blob(11, y, 20, y + 6, 3, WHITE)
    p.box(9, y + 5, 22, y + 8, WHITE)
    p.box(9, y + 8, 22, y + 8, SAND[6])
    p.dots(SAND[6], (13, y + 4), (13, y + 5), (18, y + 4), (18, y + 5))


def beret(p, y):
    p.blob(7, y + 1, 25, y + 6, 3, ROSE[4])
    p.box(9, y + 6, 22, y + 7, ROSE[2])
    p.box(16, y - 1, 17, y + 1, ROSE[2])
    p.dots(ROSE[6], (10, y + 2), (11, y + 2), (9, y + 3))


HATS = {"straw": lambda p, y: straw_hat(p, y, LEAF[2]), "chef": chef_hat, "beret": beret}


def beaver_face(mood, clothes, hat=None):
    p = Layer()
    shirt(p, clothes, apron=hat is not None)
    p.blob(4, 5, 9, 10, 2, WOOD[1], twice=True)
    p.both(6, 7, 7, 8, WOOD[3])
    p.blob(5, 6, 26, 26, 6, WOOD[2])
    p.box(11, 6, 20, 7, WOOD[1])
    p.blob(4, 15, 13, 25, 4, WOOD[3], twice=True)
    p.blob(9, 16, 22, 24, 3, WOOD[5])
    p.blob(13, 14, 18, 18, 2, WOOD[0])
    p.dots(WOOD[3], (14, 15), (15, 15))
    eyes(p, mood, 9, 10)
    mouth(p, mood, 20, teeth=True)
    cheeks(p, mood, 5, 18)
    if hat:
        HATS[hat](p, 0)
    return p


def marmot_face(mood, clothes, hat=None):
    p = Layer()
    shirt(p, clothes, apron=hat is not None)
    p.blob(4, 7, 8, 12, 2, SAND[1], twice=True)
    p.both(6, 9, 7, 10, BLUSH)
    p.blob(6, 4, 25, 25, 7, WOOD[4])
    p.blob(3, 14, 13, 26, 5, WOOD[5], twice=True)  # fat cheeks
    p.blob(9, 4, 22, 8, 3, SAND[1])
    p.box(13, 8, 18, 9, SAND[1])
    p.box(14, 10, 17, 13, SAND[1])
    p.blob(10, 15, 21, 25, 4, CREAM)
    p.blob(14, 14, 17, 16, 1, INK)
    p.dots(BLUSH, (15, 14))
    eyes(p, mood, 9, 10)
    mouth(p, mood, 19, teeth=mood != "sad")
    cheeks(p, mood, 5, 17)
    if hat:
        HATS[hat](p, 0)
    return p


def snail_face(mood):
    p = Layer()
    p.blob(13, 6, 33, 30, 10, ROSE[3])  # the shell behind, with its spiral
    p.blob(15, 8, 32, 28, 9, ROSE[5])
    p.blob(18, 11, 32, 25, 6, ROSE[3])
    p.blob(20, 13, 31, 23, 5, ROSE[6])
    p.blob(23, 16, 29, 21, 2, ROSE[3])
    skin, dark = STRAW[6], STRAW[4]
    # the eyes tell its mood: up in surprise, hanging when sad
    up = {"calm": 3, "happy": 2, "sad": 7, "surprised": 0}[mood]
    for x, side in ((5, -1), (15, 1)):
        lean = side * (2 if mood == "sad" else 0)
        p.box(x + 1, up + 4, x + 2, 16, dark)
        p.box(x + 2, up + 4, x + 2, 16, skin)
        x += lean
        p.blob(x - 1, up, x + 4, up + 5, 2, WHITE)
        p.box(x - 1, up + 5, x + 4, up + 5, skin)
        if mood == "happy":
            p.dots(INK, (x, up + 3), (x + 1, up + 2), (x + 2, up + 2), (x + 3, up + 3))
        else:
            p.box(x + 1, up + 2, x + 2, up + 4, INK)
        if mood == "sad":
            p.box(x - 1, up, x + 4, up + 1, skin)
    p.blob(2, 13, 20, 34, 6, skin)
    p.box(18, 20, 20, 31, dark)
    m = Layer()
    mouth(m, mood, 19)
    p.put(m, dx=-5)
    p.box(4, 18, 5, 19, ROSE[5] if mood == "happy" else BLUSH)
    p.box(16, 18, 17, 19, ROSE[5] if mood == "happy" else BLUSH)
    if mood == "sad":
        p.box(3, 14, 4, 16, AQUA[4])
    p.box(2, 26, 21, 28, LEAF[3])  # a scarf
    p.box(3, 26, 20, 26, LEAF[5])
    p.box(5, 28, 8, 31, LEAF[3])
    p.box(5, 31, 8, 31, LEAF[2])
    return p


# -------------------------------------------------------------------------------------------------------------- on the map

BREATH = (0, 0, 0, 1, 1, 1, 1, 0)  # how much lower the head is, frame by frame
BLINK = 5


def small_eyes(p, frame, x=12, y=15):
    if frame == BLINK:
        p.both(x - 1, y + 1, x, y + 1, INK)
    else:
        p.both(x, y, x, y + 1, INK)


def small_body(frame, clothes, fur, belly=None, apron=False, stripes=None, wide=0, wave=False):
    """Clothes, arms and feet; a waving one lifts its arm in the second half."""
    p = Layer()
    squash = BREATH[frame]
    p.both(12 - wide, 27, 14, 28, fur)
    p.blob(11 - wide, 19 + squash, 20 + wide, 27, 2, clothes[4])
    p.both(11 - wide, 24, 11 - wide, 26, clothes[3])
    if stripes:
        for y in range(21, 27, 2):
            p.box(12 - wide, y, 19 + wide, y, stripes)
    if belly:
        p.box(14, 22, 17, 26, belly)
    if apron:
        p.box(13, 22, 18, 27, WHITE)
        p.box(13, 27, 18, 27, SAND[6])
    p.box(9 - wide, 21 + squash, 10 - wide, 23 + squash, clothes[3])
    p.box(9 - wide, 24 + squash, 10 - wide, 24 + squash, fur)
    if wave and frame in (1, 2, 3, 4):
        x = 24 + wide + frame % 2  # beside the head, so that it can be seen
        p.box(21 + wide, 20, 24 + wide, 21, clothes[3])
        p.box(x, 17, x + 1, 20, clothes[3])
        p.box(x, 14, x + 1, 16, fur)
    else:
        p.box(21 + wide, 21 + squash, 22 + wide, 23 + squash, clothes[3])
        p.box(21 + wide, 24 + squash, 22 + wide, 24 + squash, fur)
    return p


def small_hat(p, hat, y=7):
    if hat == "straw":
        p.blob(12, y - 2, 19, y + 2, 2, STRAW[5])
        p.box(12, y + 1, 19, y + 1, LEAF[2])
        p.box(8, y + 2, 23, y + 3, STRAW[5])
        p.box(8, y + 3, 23, y + 3, STRAW[3])
    elif hat == "chef":
        p.blob(10, y - 4, 21, y, 2, WHITE)
        p.box(11, y, 20, y + 2, WHITE)
        p.box(11, y + 2, 20, y + 2, SAND[6])
        p.dots(SAND[6], (14, y - 1), (17, y - 1))
    elif hat == "beret":
        p.blob(10, y, 22, y + 3, 1, ROSE[4])
        p.box(11, y + 3, 20, y + 3, ROSE[2])
        p.dots(ROSE[2], (16, y - 1))
        p.dots(ROSE[6], (12, y + 1), (13, y + 1))


def compose(frame, body, head, behind=None, line=LINE, shadow=8):
    out = Layer()
    for y, inset in ((28, 1), (29, 0), (30, 2)):
        out.a[y, 16 - shadow + inset : 16 + shadow - inset] = (*NIGHT, 30)
    if behind is not None:
        out.put(behind, line=line)
    out.put(body, line=line)
    out.put(head, dy=BREATH[frame], line=line)
    return out


def beaver(frame, clothes, hat=None):
    tail = Layer()  # flat, it slaps the ground
    up = 3 if frame in (2, 3) else 0
    tail.blob(22, 21 - up, 28, 27 - up, 2, WOOD[1])
    tail.dots(WOOD[3], (24, 22 - up), (26, 22 - up), (25, 24 - up), (27, 24 - up), (24, 26 - up), (26, 26 - up))
    head = Layer()
    head.both(8, 8, 10, 11, WOOD[1])
    head.both(9, 9, 9, 10, WOOD[4])
    head.blob(9, 9, 22, 20, 4, WOOD[2])
    head.both(9, 16, 12, 19, WOOD[3])
    head.blob(12, 16, 19, 19, 1, WOOD[5])
    head.box(14, 15, 17, 16, WOOD[0])
    head.box(14, 18, 17, 19, WHITE)
    head.box(15, 18, 15, 19, SAND[5])
    small_eyes(head, frame, 11, 13)
    small_hat(head, hat)
    return compose(frame, small_body(frame, clothes, WOOD[2], apron=hat is not None), head, tail, WOOD[0])


def marmot(frame, clothes, hat=None):
    puff = 1 if frame in (2, 3, 4) else 0  # it chews with fat cheeks
    head = Layer()
    head.both(8, 10, 9, 12, SAND[1])
    head.blob(9, 8, 22, 20, 4, WOOD[4])
    head.blob(8 - puff, 15, 12, 19, 2, WOOD[5], twice=True)
    head.box(12, 8, 19, 9, SAND[1])
    head.box(14, 10, 17, 11, SAND[1])
    head.blob(12, 15, 19, 20, 2, CREAM)
    head.box(15, 15, 16, 15, INK)
    head.box(15, 18 + puff, 16, 19, WHITE)
    head.box(14, 17, 17, 17, INK_SOFT)
    small_eyes(head, frame, 11, 13)
    small_hat(head, hat)
    return compose(frame, small_body(frame, clothes, WOOD[4], apron=hat is not None, wide=1), head, None, SAND[0])


def hedgehog_head(fur):
    head = Layer()
    head.both(9, 11, 11, 13, WOOD[4])
    head.blob(10, 11, 21, 20, 3, CREAM)
    head.box(15, 10, 16, 12, fur[2])
    head.box(14, 16, 17, 17, INK)
    head.both(11, 17, 11, 18, BLUSH)
    return head


def hedgehog(frame, clothes, fur, finds):
    """finds: draws what is stuck on its spines."""
    back = Layer()
    bristle = 1 if frame in (2, 3) else 0  # its spines stand up for a moment
    low = BREATH[frame]
    back.blob(7, 9 + low, 24, 26, 6, fur[2])
    for x in range(9, 23, 3):
        back.box(x, 7 + low - bristle + abs(x - 15) // 5, x, 11 + low, fur[1])
    for y in range(12, 25, 3):
        back.both(6 - bristle, y + low, 8, y + low, fur[1])
    back.both_dots(fur[4], (9, 14), (8, 18), (9, 22), (11, 11), (14, 10))
    head = hedgehog_head(fur)
    head.both(14, 19, 15, 19, INK_SOFT)
    small_eyes(head, frame, 12, 14)
    out = compose(frame, small_body(frame, clothes, CREAM), Layer(), back, WOOD[0])
    out.put(head, dy=low)
    finds(out, low - bristle)
    return out


def small_hedgehog(frame, clothes, fur, finds):
    """Hardly bigger than the player; drawn anew, as leaving pixels out would harm its spines."""
    low = BREATH[frame]
    bristle = 1 if frame in (2, 3) else 0  # its spines stand up for a moment
    back = Layer()
    back.blob(9, 12 + low, 22, 26, 5, fur[2])
    for x in range(11, 22, 3):
        back.box(x, 11 + low - bristle, x, 13 + low, fur[1])
    for y in range(15, 25, 3):
        back.both(8 - bristle, y + low, 9, y + low, fur[1])
    body = Layer()
    body.both(13, 27, 14, 28, CREAM)
    body.box(12, 21 + low, 19, 26, clothes[4])
    body.both(12, 24, 12, 26, clothes[3])
    body.both(11, 22 + low, 11, 24, clothes[3])
    body.both(11, 25, 11, 25, CREAM)
    head = Layer()
    head.blob(11, 14, 20, 21, 2, CREAM)
    head.box(15, 13, 16, 14, fur[2])
    head.box(15, 18, 16, 18, INK)
    head.both(12, 19, 12, 19, BLUSH)
    head.box(15, 20, 16, 20, INK_SOFT)
    small_eyes(head, frame, 12, 16)
    out = compose(frame, body, Layer(), back, WOOD[0], shadow=7)
    out.put(head, dy=low)
    finds(out, low - bristle)
    return out


def apple(p, dy, face=False, tiny=False):
    fruit = Layer()
    if face:
        fruit.blob(20, 0, 27, 7, 2, ROSE[3])
        fruit.box(21, 2, 22, 3, ROSE[6])
        fruit.box(24, 0, 24, 1, WOOD[0])
        fruit.box(25, 0, 27, 0, LEAF[3])
        p.put(fruit)
        return
    if tiny:
        fruit.box(18, 9, 20, 11, ROSE[3])
        fruit.dots(ROSE[6], (18, 9))
        fruit.dots(LEAF[3], (20, 8))
    else:
        fruit.blob(18, 5, 22, 9, 1, ROSE[3])
        fruit.dots(ROSE[6], (19, 6))
        fruit.dots(LEAF[3], (21, 4), (22, 4))
    p.put(fruit, dy=dy, line=ROSE[0])


def fox_figure(swish=0, twitch=False):
    """Sitting, from the side: a pointed snout, big ears, a shawl, and the tail curled up behind it."""
    fur, shade, sock = RUST[4], RUST[3], WOOD[0]
    tail = Layer()
    tail.rows(15, ((26, 26), (25, 27), (24, 27)), WHITE)
    tail.a = np.roll(tail.a, swish, axis=1)  # the end of it sways
    side = swish // 2
    tail.rows(
        18,
        [(24 + side, 28 + side)] * 3
        + [(23 + side, 28 + side)] * 2
        + [(22, 28), (21, 27), (20, 27), (19, 26), (19, 24)],
        fur,
    )
    tail.dots(WHITE, (25 + side, 18), (27 + side, 18))
    tail.rows(
        21, ((27 + side, 28 + side), (27 + side, 28 + side), (26, 28), (25, 27), (24, 27), (22, 26), (20, 24)), shade
    )
    body = Layer()
    body.rows(
        18,
        ((11, 16), (11, 17), (11, 18), (11, 19), (11, 20), (11, 20), (11, 21), (11, 21), (11, 21), (11, 21), (11, 20)),
        fur,
    )
    body.rows(18, ((11, 13), (11, 13), (11, 13), (11, 12), (11, 12)), WHITE)
    body.rows(22, ((17, 18), (16, 16), (15, 15), (15, 15), (15, 15), (15, 15)), shade)  # the bent hind leg
    body.box(10, 25, 12, 28, sock)
    body.box(11, 23, 12, 24, shade)
    body.box(15, 28, 19, 28, sock)
    body.a[26:29, 13:15] = 0
    head = Layer()
    head.rows(5 if twitch else 4, ((16, 16), (15, 17), (15, 17), (14, 17)), shade)  # the far ear, then the near one
    head.rows(4, ((11, 11), (11, 12), (11, 13), (11, 14)), fur)
    head.dots(sock, (11, 4), (11, 5), (16, 5 if twitch else 4), (16, 6 if twitch else 5))
    head.rows(8, ((10, 17), (9, 18), (8, 18), (6, 18), (4, 18), (3, 17), (5, 16), (9, 15)), fur)
    head.rows(12, ((12, 15), (5, 15), (5, 14), (9, 13)), WHITE)  # its cheek and chin
    head.box(3, 12, 4, 13, INK)
    wrap = Layer()  # a shawl over its shoulders, knotted in front, down to a point on its back
    wrap.rows(17, ((11, 16), (10, 18), (10, 19), (11, 20), (13, 21), (15, 21), (17, 21), (19, 21)), TEAL[3])
    wrap.dots(TEAL[6], (12, 20), (14, 21), (16, 22), (18, 23), (20, 24))  # its hem
    wrap.dots(ROSE[5], (14, 18), (17, 20), (19, 22))
    wrap.box(9, 19, 11, 20, TEAL[2])  # the knot
    wrap.dots(TEAL[2], (10, 21), (9, 22))
    return tail, body, wrap, head


def fox(frame):
    tail, body, wrap, head = fox_figure((0, 1, 1, 1, 0, 0, 0, 0)[frame], twitch=frame in (5, 7))
    if frame == BLINK:
        head.box(9, 11, 10, 11, INK)
    else:
        head.box(10, 10, 10, 11, INK)
    out = Layer()
    for y, inset in ((28, 1), (29, 0), (30, 2)):
        out.a[y, 8 + inset : 28 - inset] = (*NIGHT, 30)
    out.put(tail, line=WOOD[0])
    out.put(body, line=WOOD[0])
    out.put(wrap, dy=BREATH[frame], line=WOOD[0])
    out.put(head, dy=2 + BREATH[frame], line=WOOD[0])
    return out


def fox_face(mood):
    head = fox_figure()[-1]
    p = Layer()
    p.blob(11, 23, 33, 40, 6, TEAL[3])
    p.dots(ROSE[5], (21, 27), (27, 26), (24, 30), (29, 30), (19, 31))
    p.blob(12, 26, 17, 30, 1, TEAL[2])  # the knot
    p.box(13, 27, 14, 27, TEAL[5])
    p.box(12, 30, 13, 31, TEAL[2])
    p.put(zoom(head, 3, 3))
    one_eye(p, mood, 14, 13)
    if mood == "calm":
        p.dots(INK, (5, 22), (6, 22), (7, 22), (8, 22), (9, 21), (10, 20))
    elif mood == "happy":
        p.rows(21, ((5, 12), (6, 12), (7, 11)), ROSE[1])
        p.box(8, 23, 11, 23, ROSE[5])
        p.box(18, 19, 20, 20, ROSE[5])
    elif mood == "sad":
        p.dots(INK, (6, 22), (7, 21), (8, 21), (9, 21), (10, 22), (11, 23))
    else:
        p.blob(6, 21, 9, 24, 1, INK)
        p.box(7, 22, 8, 23, ROSE[3])
    return p


def hedgehog_face(mood, clothes, fur, finds):
    p = Layer()
    p.blob(2, 3, 29, 34, 11, fur[2])
    for i, x in enumerate(range(4, 28, 4)):
        p.box(x, 2 + abs(x - 14) // 3, x + 1, 8, fur[1])
    for y in range(9, 28, 4):
        p.both(0 if y < 24 else 1, y, 3, y + 1, fur[1])
    p.both_dots(fur[4], (3, 13), (3, 14), (2, 21), (2, 22), (10, 5), (10, 6), (6, 9), (6, 10))
    finds(p, 0, face=True)
    p.blob(5, 27, 26, 36, 3, clothes[4])
    p.both(5, 29, 7, 31, clothes[3])
    p.put(zoom(hedgehog_head(fur), 8, 6), dy=-1)
    eyes(p, mood, 8, 15)
    if mood == "calm":
        p.box(12, 25, 19, 25, INK_SOFT)
    else:
        mouth(p, mood, 24)
    return p


def otter_figure(clothes, treat, hat=False, painter=False):
    """The long body and the head, without its eyes and mouth; the paws with what they hold."""
    body = Layer()
    body.rows(14, [(11, 20)] * 9 + [(10, 21)] * 5, WOOD[2])
    body.rows(14, [(13, 18)] * 10 + [(12, 19)] * 3, CREAM)
    body.both(10, 27, 14, 28, WOOD[1])
    body.both(11, 15, 13, 22, clothes[4])  # an open waistcoat
    body.both(13, 15, 13, 21, clothes[2])
    head = Layer()
    head.both(8, 7, 9, 8, WOOD[1])
    head.rows(5, ((12, 19), (10, 21), (9, 22), (9, 22), (9, 22), (9, 22), (9, 22), (10, 21), (12, 19)), WOOD[2])
    head.box(12, 5, 17, 5, WOOD[3])
    head.rows(9, ((12, 19), (10, 21), (9, 22), (10, 21), (12, 19)), CREAM)
    head.box(14, 8, 17, 9, INK)
    if hat:
        head.rows(2, ((12, 20), (10, 22), (10, 22), (12, 19)), ROSE[4])
        head.box(12, 5, 19, 5, ROSE[2])
        head.box(16, 1, 16, 1, ROSE[2])
        head.dots(ROSE[6], (12, 3), (13, 3))
    paws = Layer()
    treat(paws, 18)
    if not painter:
        paws.both(12, 19, 13, 20, WOOD[2])
        paws.both(11, 20, 12, 21, WOOD[2])
    return body, head, paws


def shell(p, y):
    p.rows(y - 1, ((15, 16), (14, 17), (14, 17), (15, 16)), ROSE[6])
    p.dots(ROSE[4], (15, y), (16, y + 1), (14, y + 1))


def palette(p, y):
    """Held out to one side, in one paw; the other one has the brush."""
    p.rows(y - 2, ((7, 10), (5, 12), (5, 12), (5, 12), (7, 11)), WOOD[6])
    p.dots(ROSE[3], (7, y - 1), (8, y - 1))
    p.dots(BLUE[3], (6, y), (6, y + 1))
    p.dots(LEAF[3], (8, y + 1), (9, y + 1))
    p.box(10, y, 12, y + 1, WOOD[2])


def brush(p, x, y, angle):
    """A broad one with blue paint on its tip, held at x, y and leaning to the right by so many degrees."""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    lean = np.radians(angle)
    along = (xx - x) * np.sin(lean) - (yy - y) * np.cos(lean)  # from the paw to the tip
    across = np.abs((xx - x) * np.cos(lean) + (yy - y) * np.sin(lean))
    for start, end, half, colour in (
        (0, 6, 0.7, RUST[3]),
        (6, 7.2, 1.6, GREY[5]),
        (7.2, 9.5, 1.7, WOOD[6]),
        (9.5, 12, 1.7, BLUE[3]),
        (12, 13, 0.8, BLUE[3]),
    ):
        p.a[(along >= start) & (along < end) & (across <= half)] = (*colour, 255)


def otter(frame, clothes, treat, hat=False, painter=False):
    body, head, paws = otter_figure(clothes, treat, hat, painter)
    tail = Layer()  # long and thick, thinner to the end, which goes up and down
    tail.rows(23, ((20, 22), (20, 24), (20, 26), (21, 28), (22, 29)), WOOD[2])
    if frame in (2, 3, 4):
        tail.box(28, 25, 29, 26, WOOD[2])
    small_eyes(head, frame, 11, 7)
    head.both(14, 11, 14, 11, INK_SOFT)
    head.box(15, 12, 16, 12, INK_SOFT)
    head.both_dots(WOOD[3], (10, 11), (11, 12))
    out = compose(frame, body, head, tail, WOOD[0], shadow=8)
    out.put(paws, dy=BREATH[frame], line=WOOD[0])
    return out


def paint_brush(out, frame, dx=0, dy=0):
    """The other arm, bent, and the brush, which swings as over a picture."""
    tool = Layer()
    brush(tool, 22, 17, (38, 31, 24, 31, 38, 38, 38, 38)[frame])
    out.put(tool, dx, dy, WOOD[0])
    arm = Layer()
    arm.rows(17, ((18, 18), (18, 19), (19, 21)), WOOD[2])  # thin, down to the elbow and up to the paw
    arm.box(21, 17, 22, 18, WOOD[2])
    out.put(arm, dx, dy, WOOD[0])
    return out


def quiet_painter(frame):
    """A little to the left, to make room for the brush."""
    out = Layer()
    out.put(otter(frame, AQUA, palette, hat=True, painter=True), dx=-3)
    return out


def painter(frame):
    return paint_brush(quiet_painter(frame), frame)


def otter_face(mood, clothes, treat, hat=False, painter=False):
    _, head, _ = otter_figure(clothes, treat, hat)
    p = Layer()
    p.blob(6, 22, 25, 36, 4, clothes[4])
    p.both(6, 27, 8, 31, clothes[3])
    p.rows(22, [(12 + k // 4, 19 - k // 4) for k in range(10)], CREAM)
    top = 1 if hat else 2
    p.put(zoom(head, 8, top))
    down = 2 * (3 - top)
    for y, x in ((16, 0), (18, 1), (20, 0)):
        p.both(x, y + down, x + 5, y + down, WOOD[1])
    p.dots(WOOD[4], (13, 10 + down), (14, 10 + down))
    p.box(15, 14 + down, 16, 15 + down, INK_SOFT)
    eyes(p, mood, 6, 8 + down)
    mouth(p, mood, 16 + down)
    if painter:
        p.box(6, 21, 8, 22, BLUE[3])  # some paint on its cheek
        p.box(7, 23, 8, 23, BLUE[3])
    return p


def bear_figure():
    """A small head on a huge body, a scarf, and a pot of honey."""
    body = Layer()
    body.both(8, 27, 13, 28, WOOD[1])
    shape = [(10, 21), (8, 23), (7, 24), (6, 25), (6, 25)] + [(5, 26)] * 4 + [(6, 25), (6, 25), (7, 24), (8, 23)]
    body.rows(14, shape, WOOD[2])
    body.rows(18, ((12, 19), (11, 20), (10, 21), (10, 21), (10, 21), (10, 21), (10, 21), (11, 20), (12, 19)), WOOD[3])
    body.rows(14, ((10, 21), (9, 22), (10, 21)), BLUE[3])  # the scarf, one end hanging down
    body.rows(16, [(11, 13)] * 5, BLUE[3])
    for x in (12, 16, 20):
        body.box(x, 14, x, 16, BLUE[6])
    body.box(11, 18, 13, 18, BLUE[6])
    body.box(11, 20, 13, 20, BLUE[2])
    arms = Layer()  # they hug a round clay pot, honey runs down it
    arms.rows(18, ((13, 18), (12, 19), (12, 19), (11, 20), (11, 20), (12, 19), (13, 18)), SAND[3])
    arms.box(12, 19, 19, 19, SAND[5])
    arms.rows(21, ((19, 20), (18, 20), (17, 19), (16, 18)), SAND[2])
    arms.box(13, 18, 18, 18, STRAW[5])
    for x0, x1, y in ((13, 14, 21), (16, 17, 20)):
        arms.box(x0, 19, x1, y, STRAW[5])
        arms.box(x0, y, x1, y, STRAW[4])
    around = Layer()
    around.put(arms, line=WOOD[0])
    paws = Layer()
    paws.rows(16, ((6, 8), (5, 8), (5, 7), (5, 7), (5, 7), (5, 8), (6, 11), (7, 11)), WOOD[2])
    paws.rows(16, ((23, 25), (23, 26), (24, 26), (24, 26), (24, 26), (23, 26), (20, 25), (20, 24)), WOOD[2])
    paws.both_dots(SAND[6], (11, 22), (11, 23))
    around.put(paws, line=WOOD[0])
    arms = around
    head = Layer()
    head.both(9, 3, 11, 5, WOOD[2])
    head.both(10, 4, 10, 4, WOOD[4])
    head.rows(
        4, ((12, 19), (11, 20), (10, 21), (10, 21), (10, 21), (9, 22), (9, 22), (9, 22), (10, 21), (11, 20)), WOOD[2]
    )
    head.rows(8, ((14, 17), (13, 18), (13, 18), (13, 18), (13, 18), (14, 17)), WOOD[5])  # a long snout
    head.box(14, 8, 17, 9, INK)
    return body, arms, head


def quiet_bear(frame):
    body, arms, head = bear_figure()
    if frame in (2, 4):  # one ear twitches
        head.box(20, 3, 22, 3, WOOD[2])
        head.a[3, 20:23] = 0
    small_eyes(head, frame, 12, 6)
    head.box(15, 10, 16, 10, INK_SOFT)
    head.box(14, 11, 17, 11, INK)
    out = compose(frame, body, Layer(), None, WOOD[0], shadow=12)
    out.put(arms, dy=BREATH[frame])
    out.put(head, dy=BREATH[frame], line=WOOD[0])
    return out


def bee(out, frame, dx=0, dy=0):
    """It flies around the honey."""
    x, y = ((28, 12), (28, 10), (27, 8), (28, 7), (29, 7), (29, 8), (29, 10), (29, 11))[frame]
    x, y = x + dx, y + dy
    insect = Layer()
    insect.box(x - 1, y, x + 1, y + 1, STRAW[5])
    insect.box(x, y, x, y + 1, INK)
    out.put(insect, line=WOOD[0])
    out.box(x, y - 1 - frame % 2, x + 1, y - 1, WHITE)
    return out


def bear(frame):
    return bee(quiet_bear(frame), frame)


def bear_face(mood):
    body, _, head = bear_figure()
    whole = Layer()
    whole.put(body)
    whole.put(head)
    p = zoom(whole, 8, 2)
    p.dots(BLUSH, (13, 12), (14, 12))
    p.box(15, 16, 16, 17, INK_SOFT)
    eyes(p, mood, 7, 8)
    if mood == "calm":
        p.box(12, 18, 19, 18, INK)
    else:
        mouth(p, mood, 18)
    return p


def seal_figure(slap=False, tail_up=0):
    """From the side: the chest up, the back curved, the tail in the air."""
    tail = Layer()
    tail.rows(20 - tail_up, ((26, 27), (26, 28), (26, 30), (26, 30), (25, 28)), SEAL[2])
    tail.dots(SEAL[1], (29, 21 - tail_up))
    body = Layer()
    shape = (
        (7, 16),
        (7, 17),
        (7, 18),
        (7, 20),
        (7, 22),
        (8, 24),
        (8, 25),
        (8, 26),
        (9, 27),
        (10, 27),
        (11, 27),
        (12, 26),
        (13, 25),
    )
    body.rows(16, shape, SEAL[3])
    body.rows(
        16,
        (
            (7, 11),
            (7, 11),
            (7, 11),
            (7, 12),
            (7, 12),
            (8, 13),
            (8, 14),
            (8, 15),
            (9, 17),
            (10, 20),
            (11, 23),
            (12, 25),
            (13, 24),
        ),
        SEAL[5],
    )
    body.dots(SEAL[1], (15, 18), (18, 20), (17, 22), (21, 21), (22, 23), (20, 24), (24, 24), (14, 20))
    flipper = Layer()
    if slap:
        flipper.rows(20, ((13, 15), (10, 15), (6, 14), (4, 12), (4, 8)), SEAL[2])
    else:
        flipper.rows(21, ((13, 15), (12, 15), (11, 15), (10, 14), (9, 13), (7, 12), (6, 11), (6, 10)), SEAL[2])
    head = Layer()
    head.rows(8, ((8, 13), (6, 14), (5, 15), (4, 15), (3, 15), (3, 15), (4, 15), (6, 15)), SEAL[3])
    head.rows(12, ((3, 7), (3, 8), (4, 8), (6, 8)), SEAL[6])
    head.box(3, 11, 4, 12, INK)
    head.dots(SEAL[1], (13, 11), (14, 13), (12, 14))
    head.box(8, 15, 11, 15, SEAL[5])
    head.rows(5, ((9, 14), (8, 15), (8, 14)), WHITE)  # a sailor's cap, a little askew
    head.box(8, 7, 14, 7, BLUE[2])
    head.box(15, 7, 16, 8, BLUE[2])
    return tail, body, flipper, head


def seal(frame):
    slap = frame in (2, 4)  # it slaps the ground with its flipper
    tail, body, flipper, head = seal_figure(slap, 1 if frame in (2, 3, 4, 5) else 0)
    if frame == BLINK:
        head.box(8, 12, 10, 12, INK)
    else:
        head.box(8, 10, 9, 12, INK)
        head.dots(WHITE, (8, 10))
    head.box(5, 14, 7, 14, INK_SOFT)
    out = Layer()
    for y, inset in ((28, 1), (29, 0), (30, 2)):
        out.a[y, 5 + inset : 29 - inset] = (*NIGHT, 30)
    out.put(tail, line=SEAL[0])
    out.put(body, line=SEAL[0])
    out.put(head, dy=BREATH[frame], line=SEAL[0])
    out.box(8, 16 + BREATH[frame], 11, 16 + BREATH[frame], SEAL[5])  # no line between the head and the neck
    out.box(12, 16 + BREATH[frame], 15, 16 + BREATH[frame], SEAL[3])
    out.put(flipper, line=SEAL[0])
    out.dots(SEAL[1], *((x, y + BREATH[frame]) for x, y in ((1, 13), (0, 14), (1, 15), (2, 15))))
    return out


def seal_face(mood):
    _, body, _, head = seal_figure()
    whole = Layer()
    whole.put(body)
    whole.put(head)
    p = zoom(whole, 1, 4)
    p.dots(SEAL[1], (10, 19), (12, 20), (10, 21))
    for y, x in ((17, 0), (19, 0), (21, 1)):
        p.box(x, y, x + 5, y, SEAL[1])
    one_eye(p, mood, 15, 12)
    if mood == "calm":
        p.dots(INK, (7, 21), (8, 22), (9, 22), (10, 22), (11, 21), (12, 20))
    elif mood == "happy":
        p.rows(20, ((6, 13), (6, 13), (7, 12), (8, 11)), ROSE[1])
        p.box(8, 22, 11, 22, ROSE[5])
        p.box(6, 20, 13, 20, INK)
        p.box(18, 18, 20, 19, ROSE[5])
    elif mood == "sad":
        p.dots(INK, (7, 22), (8, 21), (9, 20), (10, 20), (11, 21), (12, 22))
    else:
        p.blob(7, 20, 10, 23, 1, INK)
        p.box(8, 21, 9, 22, ROSE[3])
    return p


def woodpecker_figure():
    """From the side: a pointed crest, a straight beak, spotted wings, a stiff tail, and a waistcoat."""
    body = Layer()
    body.rows(21, ((21, 23), (21, 24), (22, 24), (22, 25), (23, 25), (23, 26), (24, 26), (25, 26)), GREY[1])
    body.rows(
        16,
        ((13, 20), (12, 21), (12, 22), (12, 22), (12, 22), (12, 22), (12, 22), (12, 22), (13, 21), (14, 20), (15, 19)),
        WHITE,
    )
    body.rows(23, ((13, 20), (13, 20), (14, 19), (15, 18)), ROSE[4])  # red under the tail
    body.rows(16, ((17, 20), (16, 21), (15, 22), (15, 22), (15, 22), (16, 22), (17, 23), (18, 23), (19, 23)), GREY[1])
    body.dots(WHITE, (17, 18), (19, 18), (21, 18), (18, 20), (20, 20), (22, 20), (19, 22), (21, 22))
    waistcoat = ((12, 16), (12, 16), (12, 15), (12, 15), (12, 15), (12, 16), (12, 17), (13, 18))
    body.rows(17, waistcoat, RUST[3])
    body.box(15, 17, 15, 23, RUST[2])
    body.rows(17, ((12, 13), (12, 12)), WHITE)
    body.dots(STRAW[5], (13, 19), (13, 22))
    head = Layer()
    head.rows(9, ((13, 19), (12, 20), (12, 20), (12, 20), (12, 20), (12, 19), (13, 19)), GREY[1])
    head.rows(10, ((12, 16), (12, 17), (12, 17), (13, 18)), WHITE)
    head.box(13, 15, 16, 15, WHITE)
    head.rows(4, ((21, 23), (18, 22), (16, 21), (14, 20), (13, 20), (13, 18)), ROSE[3])
    head.dots(ROSE[5], (18, 5), (16, 6), (14, 7), (15, 7))
    head.rows(11, ((8, 11), (7, 11), (9, 11)), GREY[4])
    head.box(8, 11, 11, 11, GREY[5])
    return body, head


def woodpecker(frame):
    nod = frame in (2, 4)  # it nods, twice, as woodpeckers do
    body, head = woodpecker_figure()
    if frame == 6:
        head.box(13, 12, 14, 12, INK)
    else:
        head.box(14, 11, 14, 12, INK)
    out = Layer()
    for y, inset in ((28, 1), (29, 0), (30, 2)):
        out.a[y, 9 + inset : 27 - inset] = (*NIGHT, 30)
    feet = Layer()
    feet.box(14, 27, 15, 28, GREY[4])
    feet.box(18, 27, 19, 28, GREY[4])
    out.put(feet, line=GREY[0])
    out.put(body, line=GREY[0])
    dx, dy = -1 if nod else 0, BREATH[frame] + (1 if nod else 0)
    out.put(head, dx=dx, dy=dy, line=GREY[0])
    out.box(13 + dx, 16 + dy, 16 + dx, 16 + dy, WHITE)  # no line between the head and the neck
    out.box(17 + dx, 16 + dy, 19 + dx, 16 + dy, GREY[1])
    return out


def woodpecker_face(mood):
    body, head = woodpecker_figure()
    whole = Layer()
    whole.put(body)
    whole.put(head)
    p = zoom(whole, 7, 4)
    one_eye(p, mood, 14, 12)
    gap = {"calm": 0, "happy": 3, "sad": 0, "surprised": 2}[mood]
    if gap:  # the lower half of the beak goes down
        p.box(2, 18, 9, 19, GREY[4])
        p.rows(18, [(3 + k, 9) for k in range(gap)], ROSE[1])
        p.rows(18 + gap, ((3 + gap, 9), (5 + gap, 9)), GREY[3])
        p.box(1, 16, 9, 17, GREY[4])
    if mood == "happy":
        p.box(19, 17, 21, 18, ROSE[5])
    if mood == "sad":
        p.dots(GREY[3], (0, 18), (0, 19), (1, 18))
    return p


def snail(frame):
    skin, dark, line = STRAW[6], STRAW[4], WOOD[0]
    out = Layer()
    for y, inset in ((28, 1), (29, 0), (30, 2)):
        out.a[y, 5 + inset : 28 - inset] = (*NIGHT, 30)
    low = BREATH[frame]
    body = Layer()
    body.blob(6, 25, 27, 28, 2, skin)
    body.box(8, 28, 26, 28, dark)
    out.put(body, line=line)
    shell = Layer()
    shell.blob(13, 13, 26, 26, 6, ROSE[5])
    shell.blob(15, 15, 25, 25, 5, ROSE[3])
    shell.blob(16, 16, 24, 24, 4, ROSE[6])
    shell.blob(18, 18, 23, 23, 2, ROSE[3])
    shell.box(20, 20, 21, 21, ROSE[6])
    out.put(shell, dy=low, line=ROSE[0])
    head = Layer()
    head.blob(5, 14, 14, 26, 3, skin)
    reach = (0, 1, 2, 2, 1, 0, 0, 0)[frame]  # one eye looks around, then the other
    other = (0, 0, 0, 0, 1, 2, 2, 1)[frame]
    for x, up in ((6, reach), (12, other)):
        head.box(x, 9 - up, x + 1, 15, skin)
        head.box(x - 1, 6 - up, x + 2, 9 - up, WHITE)
        head.box(x, 7 - up, x + 1, 8 - up, INK)
    head.dots(BLUSH, (6, 18), (7, 18), (12, 18), (13, 18))
    head.dots(INK, (8, 18), (9, 19), (10, 19), (11, 18))
    head.box(5, 21, 14, 23, LEAF[3])
    head.box(5, 21, 14, 21, LEAF[5])
    head.box(7, 24, 9, 26, LEAF[2])
    out.put(head, dy=low, line=line)
    return out


# who: (on the map, a frame at a time; the face in a mood), each with the house it lives in
VILLAGERS = {
    "snail": (snail, snail_face, "mushroom_house"),
    "seal": (seal, seal_face, "fisher_house"),
    "fox": (fox, fox_face, "burrow_house"),
    "hedgehog_apple": (
        lambda f: hedgehog(f, ROSE, RUST, apple),
        lambda m: hedgehog_face(m, ROSE, RUST, apple),
        "tree_house",
    ),
    "bear": (bear, bear_face, "cave_house"),
    "woodpecker": (woodpecker, woodpecker_face, "stump_house"),
    "beaver": (lambda f: beaver(f, LEAF), lambda m: beaver_face(m, LEAF), "thatched_house"),
    "otter": (lambda f: otter(f, BLUE, shell), lambda m: otter_face(m, BLUE, shell), "thatched_house_2"),
    "marmot": (lambda f: marmot(f, BLUE), lambda m: marmot_face(m, BLUE), "thatched_house_3"),
    "marmot_baker": (lambda f: marmot(f, VIOLET, "chef"), lambda m: marmot_face(m, VIOLET, "chef"), "baker_house"),
    "beaver_grocer": (lambda f: beaver(f, RUST, "straw"), lambda m: beaver_face(m, RUST, "straw"), "baker_house_2"),
    "otter_painter": (
        painter,
        lambda m: otter_face(m, AQUA, palette, hat=True, painter=True),
        "baker_house_3",
    ),
}


def smaller(layer, frame, still, rows, columns):
    """
    The same picture without some of its rows and columns of pixels, chosen where there is little to see (plain fur, a
    shirt), so that eyes and noses stay as they are. still: the first row that doesn't move with its breath.
    """
    low = BREATH[frame]
    a = np.delete(layer.a, [y + low if y < still else y for y in rows], axis=0)
    a = np.delete(a, columns, axis=1)
    left = sum(x < SIZE // 2 for x in columns)
    out = Layer()
    out.a = np.pad(a, ((len(rows), 0), (left, len(columns) - left), (0, 0)))  # its feet and its middle stay in place
    return out


# the small ones: the first still row, the rows and the columns to leave out
SMALL = {
    "snail": (snail, 27, (14, 16, 20, 23, 25), (10, 16, 22, 24)),
    "seal": (seal, 17, (17, 19, 25, 26), (19, 21, 23, 25)),
    "fox": (fox, 20, (8, 11, 21, 23, 25), (6, 13, 18, 21, 25)),
    "bear": (quiet_bear, 26, (5, 17, 20, 22, 25), (7, 11, 20, 24)),
    "woodpecker": (woodpecker, 17, (8, 15, 18, 19, 23), (8, 19, 20, 24)),
    "beaver": (lambda f: beaver(f, LEAF), 20, (10, 12, 17, 22, 24), (10, 13, 18, 21, 25, 27)),
    "otter": (lambda f: otter(f, BLUE, shell), 22, (15, 16, 22, 23, 25), (10, 21, 25, 27)),
    "marmot": (lambda f: marmot(f, BLUE), 20, (12, 22, 25, 26), (13, 18)),
    "marmot_baker": (lambda f: marmot(f, VIOLET, "chef"), 20, (5, 12, 22, 25, 26), (13, 18)),
    "beaver_grocer": (lambda f: beaver(f, RUST, "straw"), 20, (6, 12, 17, 22, 24), (10, 13, 18, 21, 25, 27)),
    "otter_painter": (quiet_painter, 22, (3, 15, 22, 23, 25), (7, 18, 22, 24)),
}


def small(name, frame):
    if name == "hedgehog_apple":
        return small_hedgehog(frame, ROSE, RUST, lambda p, dy: apple(p, dy, tiny=True))
    draw, still, rows, columns = SMALL[name]
    out = smaller(draw(frame), frame, still, rows, columns)
    if name == "bear":
        bee(out, frame, dx=-1, dy=5)
    elif name == "otter_painter":
        paint_brush(out, frame, dx=-1, dy=3)
    elif name in ("beaver", "beaver_grocer"):  # narrower teeth
        y = 20 + BREATH[frame]
        out.box(14, y, 17, y + 1, WOOD[5])
        out.box(15, y, 16, y + 1, WHITE)
    return out


def main():
    for pack in (SPRITES_PACK, UI_PACK):
        if not pack.is_dir():
            sys.exit(f"Not a directory: {pack}. Give both packs' root directories")
    idle_folder, faces_folder = SPRITES_PACK / "Characters/Villagers", UI_PACK / "UI Sprites/Dialouge UI/Villagers"
    for folder in (idle_folder, faces_folder, COMMITTED):
        folder.mkdir(parents=True, exist_ok=True)
    for name, (on_map, face, _) in VILLAGERS.items():
        idle = Image.fromarray(np.hstack([on_map(frame).a for frame in range(FRAMES)]))
        faces = Image.fromarray(np.vstack([face(mood).a for mood in FACES]))
        idle.save(idle_folder / f"{name}.png")
        faces.save(faces_folder / f"{name}.png")
        idle.save(COMMITTED / f"{name}_idle.png")
        idle = Image.fromarray(np.hstack([small(name, frame).a for frame in range(FRAMES)]))
        idle.save(idle_folder / f"{name}_small.png")
        idle.save(COMMITTED / f"{name}_small_idle.png")
        faces.save(COMMITTED / f"{name}_faces.png")
    print(f"{len(VILLAGERS)} villagers saved in {idle_folder}, {faces_folder} and {COMMITTED}")


if __name__ == "__main__":
    main()
