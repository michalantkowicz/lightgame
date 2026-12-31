"""
Draws the village's own houses, which the Sprout Lands packs don't have: 80x80 each (5x5 tiles), in the packs' palette
but with nothing copied from them. Their doors are in the middle of a tile column. They are saved in the sprites pack
folder (git-ignored, like the pack): "Village pack/own houses/Houses.png", all of them on one sheet, which pack.json
reads as the tileset village_houses, and each one on its own in "Village pack/own houses/single/". The barn, 80x64
(5x4 tiles), is "Village pack/own houses/Barn.png", the tileset village_barn. The barn and the single houses are also
in assets-src/houses, which is committed. Run it once after copying the pack, before build_assets.py (it needs numpy):

  python3 tools/assets/houses.py ["/path/to/Sprout Lands - Sprites - premium pack"]
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
PACK = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Sprout Lands - Sprites - premium pack"
FOLDER = "Village pack/own houses"
COMMITTED = ROOT.parents[1] / "assets-src" / "houses"
COLUMNS = 5

W = H = 80


def ramp(s):
    """A palette ramp, dark to light."""
    return [tuple(int(h[i : i + 2], 16) for i in (0, 2, 4)) for h in s.split()]


ROSE = ramp("713970 8a4a70 a35b70 af6776 bd757e d99a9a e8b5ac f3d8c5")
RUST = ramp("6b4b5b 865161 a16159 ba7c54 d79e61 eeba77 f2cf8c f7ebaa")
STRAW = ramp("795e53 957a4b b09643 bfa954 d4c169 eae178 eeee9b f3f2c0")
LEAF = ramp("566560 67835c 78a158 8db15d a4c263 c0d470 d2e077 e8eeaa")
TEAL = ramp("505e77 5f7a79 6e967c 82a884 97bb8e aed499 c2e09a dff0bb")
AQUA = ramp("4a588e 577297 658ca1 7ba6b4 8cbfc2 9bd4c3 b1e0be d6f1cd")
BLUE = ramp("4c468b 555793 5f699c 7180b1 8599c7 92b2d4 99c5de cbe0de")
VIOLET = ramp("504086 5c4e92 685d9e 766daa 867fb8 a09dd4 bcafde ddd5de")
WOOD = ramp("754c60 90625d aa7959 b68962 c49a6c dcb98a e8cfa6 f3e5c2")
BROWN = ramp("6b4b5b 754c60 865161 90625d aa7959 b68962 c49a6c dcb98a")
OLD_STRAW = ramp("645552 795e53 957a4b b09643 bfa954 d4c169 dfd170 eeee9b")
SAND = ramp("645552 7b6762 8c7369 9d866f b2a486 c4bc93 ded9ab f0efb9")
GREY = ramp("353738 474a4b 545959 6b7470 818b83 9da89a c1c8b9 dce0d2")
WHITE = ramp("f3f4e7")[0]
YY, XX = np.mgrid[0:H, 0:W]


def rnd(*a):
    """0 to 1, always the same for the same numbers."""
    n = 0
    for v in a:
        n = (n * 7919 + int(v) * 104729 + 12345) % 1000003
    return (n * 31337 % 1000003) / 1000003


def poly(*p):
    m = Image.new("1", (W, H))
    ImageDraw.Draw(m).polygon(p, fill=1, outline=1)
    return np.array(m)


def rect(x0, y0, x1, y1):
    return (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)


def ellipse(cx, cy, rx, ry):
    m = ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1
    p = np.pad(m, 1).astype(int)
    return m & ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) > 1)  # no single pixels sticking out


def spot(cx, cy, rx, ry):
    return (np.abs((XX - cx) / rx) ** 2.2 + np.abs((YY - cy) / ry) ** 2.2) <= 1


def arch(x0, y0, x1, y1):
    r = (x1 - x0 + 1) / 2
    return rect(x0, int(y0 + r), x1, y1) | (ellipse((x0 + x1) / 2, y0 + r - 0.5, r, r) & (YY <= y0 + r))


def border(m):
    """The outermost pixels of the mask."""
    p = np.pad(m, 1)
    return m & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])


class Canvas:
    def __init__(self):
        self.a = np.zeros((H, W, 4), np.uint8)

    def fill(self, m, c):
        """Fills the mask with a colour."""
        self.a[m] = (*c, 255)
        return self

    def outline(self, m, c):
        """Draws the mask's outline."""
        return self.fill(border(m), c)

    def px(self, c, *p):
        for x, y in p:
            if 0 <= x < W and 0 <= y < H:
                self.a[y, x] = (*c, 255)

    def box(self, m, c, o):
        self.fill(m, c)
        self.outline(m, o)

    def stamp(self, x, y, rows, cols):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch in cols:
                    self.px(cols[ch], (x + i, y + j))

    def shingles(self, m, ramp, bottom, rh=5, tw=6, curve=lambda x: 0, seed=0, hi=0):
        rows = (bottom - YY[m].min()) // rh + 1
        for y, x in zip(*np.nonzero(m)):
            d = bottom - y - int(round(curve(x)))
            r, q = divmod(d, rh)  # q: 0 = the lower edge of a tile
            k, t = divmod(x + (tw // 2 if r % 2 else 0), tw)
            b = 5 if r < rows * 0.45 else 4
            if rnd(seed, r, k) > 0.8:
                b += 1
            elif rnd(seed, r, k, 3) > 0.86:
                b -= 1
            c = ramp[b + hi]
            if q == 0:
                c = ramp[2 + hi]
            elif q == 1 and t in (0, tw - 1):
                c = ramp[2 + hi]
            elif t == 0 and q < rh - 1:
                c = ramp[3 + hi]
            elif q == rh - 1:
                c = ramp[3 + hi]
            elif q == 1:
                c = ramp[min(7, b + 1 + hi)]
            self.px(c, (x, y))

    def planks(self, m, cols, gap=4, y0=0, seed=0):  # cols: base, line, light
        for y, x in zip(*np.nonzero(m)):
            r, q = divmod(y - y0, gap)
            c = cols[0]
            if q == gap - 1:
                c = cols[1] if rnd(seed, r, (x + r * 5) // 7) > 0.12 else cols[0]
            elif q == 0 and rnd(seed, r, (x + r * 3) // 6, 1) > 0.55:
                c = cols[2]
            self.px(c, (x, y))

    def vplanks(self, m, cols, gap=5, x0=0, seed=0):
        for y, x in zip(*np.nonzero(m)):
            r, q = divmod(x - x0, gap)
            c = cols[0]
            if q == gap - 1:
                c = cols[1]
            elif q == 0:
                c = cols[2]
            elif rnd(seed, r, y // 4, x) > 0.93:
                c = cols[1]
            self.px(c, (x, y))

    def stones(self, m, cols, rh=5, tw=8, y0=0, seed=0):  # base, line, light, dark
        for y, x in zip(*np.nonzero(m)):
            r, q = divmod(y - y0, rh)
            k, t = divmod(x + (tw // 2 if r % 2 else 0) + int(rnd(seed, r) * 3), tw)
            z = rnd(seed, r, k)
            c = cols[0] if z > 0.3 else cols[3]
            if z > 0.75:
                c = cols[2]
            if q == rh - 1 or t == 0:
                c = cols[1]
            elif q == 0 and t < tw - 2:
                c = cols[2]
            self.px(c, (x, y))

    def plaster(self, m, cols, seed=0):  # base, shade
        self.fill(m, cols[0])
        for y, x in zip(*np.nonzero(m)):
            if rnd(seed, x // 3, y // 2) > 0.9:
                self.px(cols[1], (x, y))

    def beam(self, x0, y0, x1, y1):
        m = rect(x0, y0, x1, y1)
        self.box(m, WOOD[5], WOOD[1])
        if x1 - x0 > y1 - y0:
            self.fill(rect(x0 + 1, y0 + 1, x1 - 1, y0 + 1), WOOD[6])
        else:
            self.fill(rect(x0 + 1, y0 + 1, x0 + 1, y1 - 1), WOOD[6])
            self.fill(rect(x1 - 1, y0 + 1, x1 - 1, y1 - 1) & (x1 - x0 > 3), WOOD[4])

    def door(self, x0, y0, x1, y1, ramp=WOOD, frame=WOOD):
        o = arch(x0 - 3, y0 - 3, x1 + 3, y1)
        self.box(o, frame[5], frame[0])
        self.fill(border(arch(x0 - 2, y0 - 2, x1 + 2, y1 + 2)) & (XX < (x0 + x1) / 2) & (YY <= y1), frame[6])
        d = arch(x0 - 1, y0 - 1, x1 + 1, y1)
        self.fill(d, frame[1] if frame is WOOD else frame[1])
        d = arch(x0, y0, x1, y1)
        self.fill(d, ramp[4])
        self.fill(d & ((XX - x0) % 3 == 2), ramp[2])
        self.fill(d & (YY == y0), ramp[3])
        self.fill(d & (YY == y0 + 5), ramp[5])
        self.fill(d & (YY == y0 + 6), ramp[2])
        self.fill(d & (YY == y1 - 3), ramp[5])
        self.fill(d & (YY == y1 - 2), ramp[2])
        self.px(STRAW[5], (x1 - 2, y0 + 9), (x1 - 2, y0 + 8))
        self.px(STRAW[1], (x1 - 1, y0 + 9))

    def glass(self, m, top):
        self.fill(m, AQUA[3])
        self.fill(m & (((XX + YY) % 7) < 2), AQUA[5])
        self.fill(m & (YY == top), AQUA[2])

    def window(self, x0, y0, x1, y1, box=None, frame=WOOD, cross=True, round_=False, shutters=None):
        if shutters:
            for a, b in ((x0 - 5, x0 - 2), (x1 + 2, x1 + 5)):
                m = rect(a, y0 - 1, b, y1 + 1)
                self.box(m, shutters[5], shutters[1])
                self.fill(rect(a + 1, y0 + 1, b - 1, y0 + 1) | rect(a + 1, y0 + 4, b - 1, y0 + 4), shutters[3])
        g = arch if round_ else rect
        self.box(g(x0 - 2, y0 - 2, x1 + 2, y1 + 2), frame[5], frame[0])
        self.fill(g(x0 - 1, y0 - 1, x1 + 1, y1 + 1) & (YY == y0 - 1), frame[6])
        m = g(x0, y0, x1, y1)
        self.glass(m, y0)
        if cross:
            self.fill(m & ((XX == (x0 + x1) // 2) | (YY == (y0 + y1) // 2)), frame[5])
        if box:
            self.flowers(x0 - 2, y1 + 2, x1 + 2, box)

    def flowers(self, x0, y, x1, c):
        self.box(rect(x0 - 1, y, x1 + 1, y + 3), WOOD[4], WOOD[0])
        self.fill(rect(x0, y + 1, x1, y + 1), WOOD[5])
        for x in range(x0 - 1, x1 + 2):
            z = rnd(x, y)
            self.px(LEAF[2] if z < 0.4 else LEAF[4], (x, y), (x, y - 1))
            if z > 0.6:
                self.px(LEAF[5], (x, y - 2))
            if z > 0.75:
                self.px(LEAF[3], (x, y + 1))
        for i, x in enumerate(range(x0, x1 + 1, 4)):
            yy = y - 1 - (i % 2)
            self.px(c[5], (x, yy - 1), (x - 1, yy), (x + 1, yy), (x, yy + 1))
            self.px(STRAW[6], (x, yy))

    def tuft(self, x, y, big=False):
        self.px(LEAF[2], (x - 1, y), (x + 1, y), (x, y))
        self.px(LEAF[5], (x - 2, y - 1), (x, y - 1), (x + 2, y - 1))
        self.px(LEAF[6], (x - 2, y - 2), (x + 2, y - 2))
        if big:
            self.px(LEAF[4], (x, y - 2), (x + 1, y - 1))
            self.px(LEAF[6], (x, y - 3))

    def chimney(self, x0, y0, x1, y1, ramp=GREY):
        m = rect(x0, y0 + 3, x1, y1)
        self.stones(m, (ramp[5], ramp[3], ramp[6], ramp[4]), 4, 5, y0 + 3)
        self.outline(m, ramp[2])
        t = rect(x0 - 1, y0, x1 + 1, y0 + 3)
        self.box(t, ramp[6], ramp[2])
        self.fill(rect(x0, y0 + 1, x1, y0 + 1), ramp[7])
        self.fill(rect(x0 + 2, y0 + 1, x1 - 2, y0 + 1), ramp[1])


HEART = [".aa.aa.", "abaaaaa", "aaaaaaa", ".aaaaa.", "..aaa..", "...a..."]
G = 76  # the ground line


def rabbit():
    """The player's: ears on a brown roof, a porch, a heart in the door, a stone base."""
    c = Canvas()
    c.chimney(58, 20, 64, 36)
    wall = rect(9, 48, 70, G)
    c.plaster(wall, (WOOD[7], WOOD[6]), 1)
    c.fill(rect(9, 48, 70, 54), WOOD[5])
    c.stones(rect(9, 70, 70, G), (GREY[5], GREY[3], GREY[6], GREY[4]), 4, 7, 70, 2)
    c.fill(rect(9, 69, 70, 69), WOOD[2])
    c.outline(wall, WOOD[0])
    c.beam(9, 50, 12, G)
    c.beam(67, 50, 70, G)
    roof = poly((15, 27), (64, 27), (70, 38), (76, 50), (3, 50), (9, 38))
    c.shingles(roof, BROWN, 49, 5, 6, seed=4)
    c.outline(roof, BROWN[0])
    ridge = rect(13, 25, 66, 29)
    c.box(ridge, BROWN[6], BROWN[0])
    c.fill(rect(14, 26, 65, 26), BROWN[7])
    for x in range(20, 64, 7):
        c.fill(rect(x, 26, x, 28), BROWN[3])
    for x in (18, 58):
        c.window(x, 58, x + 3, 64, box=ROSE, shutters=ROSE)
    # the ears lean outwards a little, the porch hides where they start
    for side in (-1, 1):
        cx = 39.5 + side * (5 + (34 - YY) * 0.15)
        c.box(((XX - cx) / 4.0) ** 2 + ((YY - 27) / 12.0) ** 2 <= 1, WOOD[7], WOOD[1])
        inside = ((XX - cx) / 2.0) ** 2 + ((YY - 28) / 8.5) ** 2 <= 1
        c.fill(inside, ROSE[5])
        c.fill(inside & (YY > 28), ROSE[4])
    # the porch
    front = poly((39, 36), (40, 36), (52, 49), (52, G), (27, G), (27, 49))
    c.plaster(front, (WOOD[7], WOOD[6]), 7)
    c.outline(front, WOOD[0])
    c.beam(27, 52, 30, G)
    c.beam(49, 52, 52, G)
    layers = (BROWN[0], BROWN[6], BROWN[7], BROWN[3], BROWN[0])
    for x in range(23, 40):
        for k, col in enumerate(layers):
            y = 32 + k + int(round((39 - x) * 1.08))
            c.px(col, (x, y), (79 - x, y))
    c.box(ellipse(39.5, 49, 5.3, 5.3), WOOD[5], WOOD[0])
    pane = ellipse(39.5, 49, 3.4, 3.4)
    c.glass(pane, 46)
    c.fill(pane & ((XX == 39) | (XX == 40) | (YY == 49)), WOOD[6])
    c.door(34, 60, 45, G)
    c.stamp(37, 64, ["aa.aa", "aaaaa", ".aaa.", "..a.."], {"a": ROSE[5]})
    c.box(rect(30, G, 49, G + 2), GREY[6], GREY[2])
    c.tuft(7, G, 1)
    c.tuft(22, G + 1)
    c.tuft(59, G + 1, 1)
    c.tuft(73, G)
    return c


def mushroom():
    c = Canvas()
    # the chimney is a bent pipe
    c.box(rect(57, 8, 62, 26), GREY[5], GREY[1])
    c.fill(rect(58, 9, 58, 25), GREY[6])
    c.box(rect(55, 5, 64, 9), GREY[6], GREY[1])
    c.fill(rect(56, 6, 63, 6), GREY[7])
    stem = (np.abs(XX - 39.5) <= 22 + 4 * ((YY - 46) / 30.0) ** 2 * 1.6) & (YY >= 42) & (YY <= G)
    c.plaster(stem, (WOOD[7], WOOD[6]), 5)
    for x in range(14, 68, 6):
        c.fill(stem & (XX == x + ((YY - 46) // 14) * (1 if x > 40 else -1)) & ((YY + x * 3) % 17 < 11), WOOD[6])
    c.fill(stem & (XX > 60), WOOD[6])
    c.outline(stem, WOOD[1])
    cap = ((XX - 39.5) / 38.0) ** 2 + ((YY - 47) / 38.0) ** 2 <= 1
    cap &= YY <= 47 + 3 * np.cos((XX - 39.5) / 38 * 1.5)
    under = ellipse(39.5, 48, 33, 7) & (YY >= 46)
    c.fill(under, WOOD[5])
    for x in range(8, 73, 4):
        c.fill(under & (XX == x), WOOD[3])
    c.outline(under, WOOD[1])
    c.fill(cap, ROSE[4])
    c.fill(cap & ~ellipse(37, 40, 36, 33), ROSE[3])
    c.fill(cap & ellipse(32, 30, 24, 18), ROSE[5])
    c.fill(cap & ellipse(32, 30, 24, 18) & ~ellipse(33, 32, 24, 17.5), ROSE[6])
    low = cap & (YY > 47 + 3 * np.cos((XX - 39.5) / 38 * 1.5) - 3)
    c.fill(low, ROSE[2])
    c.outline(cap, ROSE[0])
    for x, y, a, b in (
        (39, 19, 7, 5),
        (20, 29, 5, 5),
        (58, 30, 6, 5.5),
        (39, 37, 5, 4),
        (11, 41, 3, 4),
        (69, 42, 3, 3.5),
        (27, 44, 2.5, 2),
        (52, 43, 2.5, 2),
    ):
        m = spot(x + 0.5, y + 0.5, a, b) & cap & ~border(cap)
        c.fill(m, WOOD[7])
        c.fill(m & ~spot(x - 0.5, y - 0.5, a, b), WOOD[5])
    c.door(34, 60, 45, G, ramp=RUST)
    for x in (24, 56):
        m = ellipse(x - 0.5, 62, 5.5, 5.5)
        c.box(m, WOOD[5], WOOD[0])
        g = ellipse(x - 0.5, 62, 3.3, 3.3)
        c.glass(g, 59)
        c.fill(g & ((XX == x) | (YY == 62)), WOOD[5])
    # small mushrooms beside it
    for x, y, s in ((9, G, 1), (70, G, 0)):
        c.box(rect(x - 1, y - 4, x + 2, y), WOOD[7], WOOD[1])
        m = ellipse(x + 0.5, y - 5, 5, 4) & (YY <= y - 4)
        c.box(m, ROSE[5] if s else RUST[4], ROSE[0] if s else RUST[1])
        c.px(WOOD[7], (x - 1, y - 7), (x + 2, y - 6))
    c.tuft(16, G + 1, 1)
    c.tuft(62, G + 1)
    c.box(rect(30, G, 49, G + 2), GREY[6], GREY[2])
    return c


FISH = [
    "....aaaaa....aa.",
    "..aabbbbbaa.aba.",
    ".abbbbbbbbbaaba.",
    "abcabbbbbbbbbba.",
    "abbabbbbbbbbbba.",
    ".abbbbbbbbbaaba.",
    "..aabbbbbaa.aba.",
    "....aaaaa....aa.",
]


def fisher():
    c = Canvas()
    c.chimney(59, 16, 66, 40)
    body = poly((39, 17), (40, 17), (68, 42), (68, 70), (11, 70), (11, 42))
    c.planks(body, (BLUE[7], BLUE[5], WHITE), 4, 18, 3)
    c.fill(body & (YY < 27 + np.abs(XX - 39.5) * 0.9), BLUE[5])
    c.outline(body, BLUE[1])
    c.beam(11, 44, 14, 70)
    c.beam(65, 44, 68, 70)
    c.beam(14, 49, 65, 52)
    # the roof boards along the gable, thick with shingles
    for x in range(1, 40):
        t = 6 + (39 - x) * 0.93
        for d in range(0, 15):
            y = int(round(t)) + d
            k = (39 - x) // 5
            q = (39 - x) % 5
            col = BLUE[4 if k % 2 else 5] if d < 9 else None
            if d == 0:
                col = BLUE[0]
            elif d == 1:
                col = BLUE[6]
            elif q == 0 and d < 9:
                col = BLUE[2]
            elif d in (5,):
                col = BLUE[3]
            elif d == 9:
                col = BLUE[0]
            elif d == 10:
                col = WOOD[6]
            elif d in (11, 12):
                col = WOOD[5]
            elif d == 13:
                col = WOOD[1]
            if col and y < 58 and x >= 2:
                c.px(col, (x, y), (79 - x, y))
            if x == 2 and d < 14:
                c.px(BLUE[0] if d < 10 else WOOD[1], (2, y), (77, y))
    c.beam(37, 9, 42, 21)
    c.stamp(32, 0, FISH, {"a": RUST[2], "b": RUST[5], "c": WHITE})
    # a round window and the fish sign
    c.box(ellipse(39.5, 34, 8.4, 8.4), WOOD[5], WOOD[0])
    g = ellipse(39.5, 34, 5.6, 5.6)
    c.glass(g, 29)
    c.fill(g & ((XX == 39) | (XX == 40) | (YY == 34)), WOOD[5])
    c.door(34, 55, 45, 70, ramp=AQUA)
    c.window(20, 57, 26, 63, shutters=None)
    # the life ring
    r = ellipse(56.5, 60, 6.4, 6.4) & ~ellipse(56.5, 60, 2.7, 2.7)
    c.fill(r, WHITE)
    c.fill(r & ((np.abs(XX - 56.5) < 1.6) | (np.abs(YY - 60) < 1.6)), ROSE[4])
    c.outline(ellipse(56.5, 60, 6.4, 6.4), ROSE[2])
    c.fill(border(ellipse(56.5, 60, 3.4, 3.4)) & r, ROSE[2])
    # the deck on posts
    for x in (9, 24, 53, 67):
        c.box(rect(x, 73, x + 3, 78), WOOD[3], WOOD[0])
    d = rect(6, 69, 73, 74)
    c.vplanks(d, (WOOD[5], WOOD[3], WOOD[6]), 5, 6)
    c.fill(rect(6, 73, 73, 73), WOOD[2])
    c.outline(d, WOOD[0])
    s = rect(32, 72, 47, 78)
    c.fill(s, WOOD[5])
    c.fill(s & (YY % 3 == 0), WOOD[2])
    c.fill(s & (YY % 3 == 1), WOOD[6])
    c.outline(s, WOOD[0])
    # a barrel of water
    c.box(rect(8, 60, 17, 70), WOOD[4], WOOD[0])
    c.fill(rect(9, 63, 16, 63) | rect(9, 68, 16, 68), GREY[4])
    c.fill(rect(9, 61, 9, 69), WOOD[5])
    c.box(rect(8, 59, 17, 61), WOOD[1], WOOD[0])
    c.fill(rect(9, 60, 16, 60), AQUA[4])
    c.tuft(4, G + 1, 1)
    c.tuft(74, G + 1, 1)
    return c


def burrow():
    c = Canvas()
    c.chimney(55, 8, 62, 34, ramp=RUST)
    big = ellipse(39.5, 78, 38.5, 60) & (YY <= G)
    c.fill(big, TEAL[4])
    c.fill(big & ~ellipse(37, 80, 36, 58), TEAL[3])
    c.fill(big & ellipse(34, 48, 25, 24), TEAL[5])
    c.fill(big & ellipse(32, 38, 15, 12), TEAL[6])
    for y in range(20, G, 4):  # tufts of grass on the roof
        for x in range(2 + (y // 4 % 2) * 3, 78, 6):
            xx = x + int(rnd(x, y) * 3)
            if big[y, min(79, xx)] and rnd(y, x, 2) > 0.25:
                r = int(np.argmin([abs(int(c.a[y, xx, 0]) - t[0]) for t in TEAL]))
                lo, hi = TEAL[max(2, r - 1)], TEAL[min(7, r + 1)]
                c.px(lo, (xx, y), (xx + 1, y + 1), (xx + 2, y))
                c.px(hi, (xx, y - 1), (xx + 2, y - 1))
    c.a[~big & (YY > 34)] = 0
    c.outline(big, TEAL[0])
    # the stone front
    fr = ellipse(39.5, 71, 27, 27) & (YY <= G)
    c.stones(fr, (GREY[5], GREY[3], GREY[6], GREY[4]), 5, 8, 44, 8)
    c.outline(fr, GREY[2])
    inn = ellipse(39.5, 71, 22.5, 22.5) & (YY <= G)
    c.vplanks(inn, (WOOD[4], WOOD[2], WOOD[5]), 5, 2)
    c.fill(inn & ~ellipse(39.5, 74, 22.5, 22.5), WOOD[1])
    c.outline(inn, WOOD[0])
    # the round door
    d = ellipse(39.5, 65, 12.4, 12.4) & (YY <= G)
    c.box(d, WOOD[5], WOOD[0])
    c.fill(d & ~ellipse(40, 65.6, 11.6, 11.6) & ~border(d), WOOD[6])
    g = ellipse(39.5, 65, 9.6, 10.6) & (YY <= G)
    c.fill(g, LEAF[3])
    c.fill(g & ((XX - 30) % 4 == 0), LEAF[1])
    c.fill(g & (XX < 34) & ((XX - 30) % 4 != 0), LEAF[4])
    c.outline(g, LEAF[0])
    w = ellipse(39.5, 61, 3.6, 3.6)
    c.box(w, WOOD[5], LEAF[0])
    c.glass(ellipse(39.5, 61, 2.2, 2.2), 59)
    c.box(ellipse(45.2, 67.5, 1.4, 1.4), STRAW[5], STRAW[2])
    for x in (23, 56):
        m = ellipse(x, 66, 4.4, 4.4)
        c.box(m, WOOD[5], WOOD[0])
        c.glass(ellipse(x, 66, 2.6, 2.6), 64)
    for x, y, p in (
        (14, 52, ROSE),
        (24, 34, RUST),
        (37, 25, ROSE),
        (47, 37, STRAW),
        (66, 50, ROSE),
        (8, 66, RUST),
        (70, 64, STRAW),
        (30, 42, STRAW),
        (56, 39, RUST),
        (17, 42, VIOLET),
        (46, 23, VIOLET),
    ):
        c.px(TEAL[1], (x + 1, y + 2), (x, y + 2))
        c.px(p[5] if p is not STRAW else WHITE, (x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1))
        c.px(STRAW[5] if p is not RUST else WOOD[7], (x, y))
    c.box(rect(29, G, 50, G + 2), GREY[6], GREY[2])
    c.tuft(4, G + 1, 1)
    c.tuft(22, G + 1)
    c.tuft(57, G + 1, 1)
    c.tuft(76, G + 1)
    return c


def thatch(
    straw=STRAW,
    door=TEAL,
    door_x=39.5,
    dormers=(39.5,),
    windows=(20, 60),
    flowers=RUST,
    chimney=(12, GREY),
    wall=WOOD,
    posts=(8, 28, 48, 68),
):
    c = Canvas()
    c.chimney(chimney[0], 6, chimney[0] + 7, 30, ramp=chimney[1])
    body = rect(8, 42, 71, G)
    if wall is WOOD:
        c.plaster(body, (WOOD[7], WOOD[6]), 3)
        c.fill(rect(8, 42, 71, 52), WOOD[5])
    else:
        c.stones(body, (wall[5], wall[3], wall[6], wall[4]), 5, 8, 42, 3)
        c.fill(rect(8, 42, 71, 52), wall[3])
    c.outline(body, WOOD[0] if wall is WOOD else wall[1])
    c.stones(rect(9, 71, 70, G), (SAND[4], SAND[2], SAND[5], SAND[3]), 3, 6, 71)
    for x in posts:
        c.beam(x, 42, x + 3, G)
    if wall is WOOD:
        c.beam(8, 68, int(door_x) - 8, 71)
        c.beam(int(door_x) + 9, 68, 71, 71)
    # the straw hangs lower between the dormers
    lift = lambda x: sum(np.exp(-(((x - d) / 11.0) ** 2)) for d in (dormers or (door_x,)))
    eave = lambda x: 50 + 1.6 * np.sin(x / 5.2) - 6 * lift(x)
    left = np.maximum(np.where(YY < 14, 14 - (YY - 11), 12 - (YY - 14) * 0.33), 1)
    m = (YY >= 11) & (XX >= left) & (XX <= 79 - left) & (YY <= eave(XX))
    for y, x in zip(*np.nonzero(m)):
        fan = int(x + (x - 39.5) * (30 - y) * 0.006)
        z = rnd(fan, (y + int(rnd(fan) * 9)) // 7)
        col = straw[5] if z > 0.55 else straw[4] if z > 0.25 else straw[3]
        if y > eave(x) - 3:
            col = straw[2] if fan % 3 else straw[1]
        elif abs(y - (31 + 1.2 * np.sin(x / 5.2) - 3 * lift(x))) < 1:
            col = straw[2]
        c.px(col, (x, y))
    c.outline(m, straw[0])
    ridge = (YY >= 9) & (YY <= 14 + (np.abs((XX % 10) - 5) < 3) * 2) & (XX >= 11) & (XX <= 68)
    c.fill(ridge, straw[5])
    c.fill(ridge & (YY == 10), straw[6])
    c.fill(ridge & (((XX + YY) % 6 == 0) | ((XX - YY) % 6 == 0)), straw[3])
    c.outline(ridge, straw[0])
    for d in dormers:
        c.window(int(d - 4), 31, int(d + 5), 40, round_=True)
        brow = (np.abs(YY - (27 + ((XX - d) / 9.0) ** 2 * 7)) < 2.2) & (np.abs(XX - d) <= 11)
        c.fill(brow, straw[5])
        c.fill(brow & (XX % 4 == 0), straw[3])
        c.outline(brow, straw[0])
    x = int(door_x - 5.5)
    c.door(x, 60, x + 11, G, ramp=door)
    for w in windows:
        c.window(w - 3, 56, w + 2, 63, box=flowers)
    c.box(rect(x - 4, G, x + 15, G + 2), SAND[5], SAND[1])
    c.tuft(5, G, 1)
    c.tuft(x - 9 if x > 20 else 40, G + 1)
    c.tuft(x + 21 if x < 48 else 28, G + 1, 1)
    c.tuft(75, G)
    return c


def loaf(c, x):
    m = ellipse(x + 1.5, 66, 2.6, 2.3)
    c.fill(m, RUST[4])
    c.fill(m & (YY <= 65), RUST[6])
    c.px(RUST[2], (x + 1, 65), (x + 2, 66))


def carrot(c, x):
    c.stamp(x, 64, ["gGg.", ".g..", "oOo.", "oOo.", ".o.."], {"g": LEAF[3], "G": LEAF[5], "o": RUST[4], "O": RUST[5]})


def cake(c, x):
    c.stamp(
        x - 1, 64, ["..r..", ".www.", "wwwww", "pwpwp", "bbbbb"], {"r": ROSE[3], "w": WHITE, "p": ROSE[6], "b": ROSE[4]}
    )


def shop(
    roof_ramp=VIOLET,
    awning=ROSE,
    goods=loaf,
    door=VIOLET,
    mirrored=False,
    dormers=(39.5,),
    stone=SAND,
    flowers=VIOLET,
    tall=True,
):
    """Drawn with the door on the left; mirrored moves the door, the shop window and the chimney to the other side."""
    side = lambda a, b: (79 - b, 79 - a) if mirrored else (a, b)
    c = Canvas()
    top = 0 if tall else 4  # a lower house: its roof starts lower and is flatter
    a, b = side(56, 63)
    c.chimney(a, 3 + top, b, 24 + top, ramp=stone)
    low = rect(13, 50, 66, G)
    c.stones(low, (stone[5], stone[3], stone[6], stone[4]), 5, 8, 51, 3)
    c.outline(low, stone[0])
    up = rect(10, 28, 69, 52)
    c.plaster(up, (WOOD[7], WOOD[6]), 2)
    c.fill(rect(10, 28, 69, 35), WOOD[5])
    c.outline(up, WOOD[0])
    for x in (10, 29, 47, 66):
        c.beam(x, 32, x + 3, 51)
    c.beam(8, 49, 71, 53)
    w = 0 if tall else 8  # and its ridge is longer
    roof = poly((22 - w, 8 + top), (57 + w, 8 + top), (66 + w // 3, 21), (76, 33), (3, 33), (13 - w // 3, 21))
    c.shingles(roof, roof_ramp, 32, 5, 6, seed=9)
    c.outline(roof, roof_ramp[0])
    c.box(rect(20 - w, 6 + top, 59 + w, 9 + top), roof_ramp[6], roof_ramp[0])
    c.fill(rect(21 - w, 7 + top, 58 + w, 7 + top), roof_ramp[7])
    big = len(dormers) == 1
    for d in dormers:
        d0 = int(d)
        half, y0 = (8, 11) if big else (6, 15)
        front = poly(
            (d0, y0),
            (d0 + 1, y0),
            (d0 + 1 + half, y0 + half),
            (d0 + 1 + half, 31),
            (d0 - half, 31),
            (d0 - half, y0 + half),
        )
        c.plaster(front, (WOOD[7], WOOD[6]))
        c.outline(front, WOOD[0])
        if big:
            c.window(d0 - 2, 20, d0 + 3, 27)
        else:
            c.window(d0 - 1, 22, d0 + 2, 27, cross=False)
        for i in range(half + 5):
            for k, col in enumerate((roof_ramp[0], roof_ramp[6], roof_ramp[4], roof_ramp[0])):
                y = y0 - 3 + k + i
                c.px(col, (d0 - i, y), (d0 + 1 + i, y))
    for x in (21, 58):
        c.window(x - 3, 38, x + 2, 45, box=flowers)
    c.window(37, 38, 42, 45, box=flowers)
    a, b = side(18, 29)
    c.door(a, 59, b, G, ramp=door)
    step = rect(a - 3, G, b + 3, G + 2)
    # the shop window under its awning
    a, b = side(41, 62)
    c.box(rect(a, 60, b, 71), WOOD[5], WOOD[0])
    c.fill(rect(a + 2, 62, b - 2, 69), WOOD[1])
    c.fill(rect(a + 2, 68, b - 2, 69), WOOD[3])
    for i in range(3):
        goods(c, a + 3 + i * 6)
    c.fill(rect(a - 1, 72, b + 1, 73), WOOD[6])
    c.fill(rect(a - 1, 74, b + 1, 74), WOOD[1])
    a, b = a - 3, b + 3
    for x in range(a, b + 1):
        k, t = divmod(x - a, 4)
        n = 61 + (0 if t in (0, 3) else 1)
        for y in range(54, n + 1):
            c.px((awning[5 if y < 58 else 4]) if k % 2 else (WHITE if y < 58 else WOOD[7]), (x, y))
        c.px(awning[1], (x, n + 1), (x, 53))
    c.fill((rect(a, 53, a, 61) | rect(b, 53, b, 61)), awning[1])
    c.box(step, stone[6], stone[1])
    for x in side(10, 69):
        c.tuft(x, G, 1)
    c.tuft(side(43, 43)[0], G + 1)
    return c


def bark(c, m, seed):
    c.fill(m, WOOD[4])
    for y, x in zip(*np.nonzero(m)):
        z = rnd(seed, x + int(1.4 * np.sin(y / 6.0 + x)), y // 9)
        if z > 0.8:
            c.px(WOOD[2], (x, y))
        elif z > 0.62:
            c.px(WOOD[3], (x, y))
        elif z < 0.16:
            c.px(WOOD[5], (x, y))
    c.outline(m, WOOD[0])


def round_window(c, x, y, r=4.5):
    c.box(ellipse(x, y, r, r), WOOD[5], WOOD[0])
    c.glass(ellipse(x, y, r - 2, r - 2), int(y - r + 2.5))


def lantern(c, x, y):
    c.box(rect(x - 2, y, x + 2, y + 5), STRAW[6], WOOD[0])
    c.px(WOOD[0], (x, y - 1), (x, y - 2))
    c.px(RUST[5], (x, y + 3), (x, y + 4))


def leaves(c, cx, cy, rx, ry, seed):
    """One bunch of leaves of a tree's crown, lit from the top left."""
    m = spot(cx, cy, rx, ry)
    c.fill(m, TEAL[3])
    c.fill(m & spot(cx - 1.5, cy - 2, rx, ry), TEAL[4])
    c.fill(m & spot(cx - 2.5, cy - 4.5, rx * 0.85, ry * 0.8), TEAL[5])
    c.fill(m & spot(cx - 3.5, cy - 6.5, rx * 0.55, ry * 0.45), TEAL[6])
    for y in range(int(cy - ry), int(cy + ry), 4):
        for x in range(int(cx - rx) + (y // 4 % 2) * 3, int(cx + rx), 6):
            x += int(rnd(seed, x, y) * 3)
            if 0 <= y < H - 1 and 0 < x < W - 2 and m[y, x] and m[y + 1, x + 1] and rnd(seed, y, x, 2) > 0.35:
                here = min(range(8), key=lambda i: abs(int(c.a[y, x, 0]) - TEAL[i][0]))
                c.px(TEAL[max(2, here - 1)], (x, y), (x + 1, y + 1), (x + 2, y))
    c.fill(border(m) & (YY > cy - ry * 0.3), TEAL[2])
    return m


def tree():
    c = Canvas()
    half = 16 + 13 * (np.clip(YY - 56, 0, 99) / 20.0) ** 2.2
    bark(c, (np.abs(XX - 39.5) <= half) & (YY >= 36) & (YY <= G), 3)
    for x in (18, 27, 52, 60):  # the roots part at the ground
        c.fill(rect(x, G - 2, x + 1, G), WOOD[1])
    crown = np.zeros((H, W), bool)
    for i, (x, y, rx, ry) in enumerate(
        (
            (28, 13, 12, 10),
            (51, 12, 12, 10),
            (39.5, 10, 12, 9),
            (15, 22, 11, 10),
            (64, 22, 11, 10),
            (39.5, 21, 14, 11),
            (12, 35, 10.5, 9.5),
            (67, 35, 10.5, 9.5),
            (26, 29, 13, 11),
            (53, 29, 13, 11),
            (24, 41, 10, 7),
            (55, 41, 10, 7),
            (39.5, 37, 12, 9),
        )
    ):
        crown |= leaves(c, x, y, rx, ry, i)
    c.outline(crown, TEAL[0])
    for x, y in ((11, 34), (25, 15), (55, 13), (67, 33), (28, 37), (50, 33), (40, 21)):
        c.box(ellipse(x + 0.5, y + 0.5, 2.6, 2.6), ROSE[4], ROSE[1])
        c.px(ROSE[6], (x, y))
        c.px(LEAF[2], (x + 1, y - 2), (x + 1, y - 3))
    round_window(c, 39.5, 51.5, 4.6)
    c.door(34, 62, 45, G, ramp=LEAF)
    lantern(c, 28, 60)
    c.box(rect(30, G, 49, G + 2), GREY[6], GREY[2])
    c.tuft(8, G + 1, 1)
    c.tuft(22, G + 1)
    c.tuft(57, G + 1, 1)
    c.tuft(72, G + 1)
    return c


def stump():
    c = Canvas()
    c.box(rect(51, 4, 56, 22), GREY[5], GREY[1])  # a bent tin pipe
    c.fill(rect(52, 5, 52, 21), GREY[6])
    c.box(rect(49, 2, 58, 5), GREY[6], GREY[1])
    half = 27 + 10 * (np.clip(YY - 54, 0, 99) / 22.0) ** 2 + 2 * (np.clip(36 - YY, 0, 99) / 12.0)
    bark(c, (np.abs(XX - 39.5) <= half) & (YY >= 26) & (YY <= G), 8)
    # a branch with young leaves
    twig = poly((14, 50), (6, 38), (6, 32), (9, 32), (10, 37), (16, 43))
    c.box(twig, WOOD[4], WOOD[0])
    for x, y in ((5, 30), (11, 29), (7, 25)):
        c.box(spot(x, y, 4.6, 3.6), LEAF[4], LEAF[1])
        c.px(LEAF[6], (x - 2, y - 1), (x - 1, y - 1), (x - 1, y))
    # the cut top with its rings
    cut = ellipse(39.5, 25, 29, 10)
    c.fill(cut, WOOD[2])
    inner = ellipse(39.5, 24.4, 27, 8.4)
    c.fill(inner, WOOD[6])
    for r in (0.76, 0.5, 0.24):
        c.fill(border(ellipse(39.5, 24.4, 27 * r, 8.4 * r)), WOOD[4])
    c.fill(inner & (np.abs(XX - 30 - (YY - 24) * 1.5) < 0.8) & (YY < 24), WOOD[4])
    c.outline(cut, WOOD[0])
    c.box(rect(51, 12, 56, 22), GREY[5], GREY[1])
    c.fill(rect(52, 11, 52, 21), GREY[6])
    c.fill(rect(52, 11, 55, 12), GREY[5])
    # moss hangs over the edge
    for x in range(12, 68):
        y = int(25 + 10 * np.sqrt(max(0, 1 - ((x - 39.5) / 29.0) ** 2)))
        n = int(2 + 4 * rnd(x // 3, 5)) if rnd(x // 9, 2) > 0.3 else 0
        for d in range(n):
            c.px(LEAF[5] if d == 0 else LEAF[4] if d < n - 1 else LEAF[2], (x, y + d - 1))
    for x in (22, 57):
        round_window(c, x, 56, 5.4)
        c.fill(rect(x, 53, x, 59) | rect(x - 3, 56, x + 3, 56), WOOD[5])
    # shelf mushrooms up the side
    for x, y in ((66, 43), (69, 50), (65, 65)):
        c.box(spot(x, y, 5, 2.8), RUST[5], RUST[1])
        c.fill(rect(x - 2, y - 1, x + 1, y - 1), RUST[7])
    c.door(34, 60, 45, G, ramp=ROSE)
    c.stamp(36, 46, HEART, {"a": WOOD[1], "b": WOOD[1]})
    c.box(rect(30, G, 49, G + 2), GREY[6], GREY[2])
    c.tuft(5, G + 1, 1)
    c.tuft(20, G + 1)
    c.tuft(58, G + 1, 1)
    c.tuft(75, G + 1)
    return c


PAW = [".aa.aa.", ".aa.aa.", "a.....a", "a.aaa.a", ".aaaaa.", ".aaaaa.", "..a.a.."]


def cave():
    c = Canvas()
    rocks = np.zeros((H, W), bool)
    for i, (x, y, rx, ry, moss) in enumerate(
        (
            (24, 30, 17, 17, 1),
            (58, 33, 15, 15, 1),
            (42, 21, 18, 17, 1),
            (12, 49, 10.5, 12, 1),
            (68, 51, 10, 12, 1),
            (15, 67, 13.5, 13, 0),
            (65, 68, 13.5, 11, 0),
            (39.5, 48, 23, 20, 0),
        )
    ):
        m = spot(x, y, rx, ry) & (YY <= G)
        m &= ~(border(m) & ((np.abs(XX - x) > rx - 0.8) | (np.abs(YY - y) > ry - 0.8)))
        # flat faces: the light one looks up to the left, the dark one down to the right
        u, v = (XX - x) / rx, (YY - y) / ry
        c.fill(m, GREY[5])
        c.fill(m & (u * 0.45 + v < -0.15), GREY[6])
        c.fill(m & (u * 0.45 + v < -0.8), GREY[7])
        c.fill(m & (u + v * 0.55 > 0.55), GREY[4])
        c.fill(m & (u + v * 0.9 > 1.05), GREY[3])
        for k, (a, b) in enumerate(((-0.5, 0.2), (0.15, 0.55))):  # two cracks
            px, py = int(x + a * rx), int(y + b * ry)
            c.fill(m & (rect(px, py, px + 3, py) | rect(px + 3, py + 1, px + 4 + k, py + 1)), GREY[3])
        if moss:
            for px in range(int(x - rx), int(x + rx) + 1):
                ys = np.nonzero(m[:, px])[0] if 0 <= px < W else []
                if len(ys):
                    n = int(3 + 4 * rnd(px // 3, i))
                    for d in range(n):
                        c.px(LEAF[5] if d < 2 else LEAF[4] if d < n - 1 else LEAF[2], (px, ys[0] + d))
        c.outline(m, GREY[2])
        rocks |= m
    c.outline(rocks, GREY[1])
    # the way in, dark, with a warm light at the back
    hole = arch(28, 50, 51, G)
    c.fill(hole, WOOD[0])
    c.fill(hole & ellipse(39.5, 70, 9, 10), WOOD[1])
    c.fill(hole & ellipse(39.5, 73, 6, 7), RUST[3])
    c.fill(hole & ellipse(39.5, 75, 3.6, 4.5), RUST[5])
    for x in (25, 50):
        c.beam(x, 50, x + 4, G)
    c.beam(22, 46, 57, 51)
    for x in range(29, 50):  # ivy over the way in
        n = (3, 5, 4, 2, 6, 3, 1, 2, 1, 3, 5)[(x - 29) // 2]
        for d in range(n):
            c.px(LEAF[2] if d == n - 1 else LEAF[4 + (x + d // 2) % 2], (x, 52 + d))
    c.box(rect(33, 35, 46, 45), WOOD[5], WOOD[0])  # a bear's paw on the sign
    c.fill(rect(34, 36, 45, 36), WOOD[6])
    c.stamp(36, 37, PAW, {"a": WOOD[1]})
    lantern(c, 21, 57)
    lantern(c, 58, 57)
    for x, y, p in ((22, 17, ROSE), (48, 9, VIOLET), (61, 22, RUST), (11, 41, VIOLET)):
        c.px(p[5], (x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1))
        c.px(STRAW[6], (x, y))
    c.tuft(5, G + 1, 1)
    c.tuft(20, G + 1)
    c.tuft(60, G + 1, 1)
    c.tuft(75, G + 1)
    return c


def barn():
    """In size between the coop and the pack's brick barn, whose shape it has; the door is one tile wide."""
    c = Canvas()
    middle = 39.5
    # the walls: the coop's boards between posts
    wall = rect(14, 48, 65, G)
    c.planks(wall, (WOOD[4], WOOD[2], WOOD[5]), 5, 50, 6)
    c.fill(rect(14, 48, 65, 55), WOOD[2])
    c.fill(rect(14, 56, 65, 56), WOOD[3])
    c.outline(wall, WOOD[0])
    for x in (13, 63):
        c.beam(x, 50, x + 3, G)
    for x in (24, 54):
        c.box(arch(x - 3, 58, x + 4, 68), WOOD[6], WOOD[1])
        hole = arch(x - 1, 60, x + 2, 67)
        c.fill(hole, WOOD[0])
        c.fill(hole & (YY >= 65), STRAW[4])
        c.px(STRAW[5], (x - 1, 65), (x + 1, 64), (x + 2, 65))
        c.box(rect(x - 4, 67, x + 5, 69), WOOD[7], WOOD[1])
    # the cream board under the roof, as on the coop
    c.box(rect(11, 49, 68, 53), WOOD[6], WOOD[2])
    c.fill(rect(12, 50, 67, 50), WOOD[7])
    for x in range(18, 68, 9):
        c.fill(rect(x, 51, x, 52), WOOD[4])
    # the straw roof, layer over layer from the bottom up, a little narrower towards the ridge
    c.fill(rect(12, 22, 67, 47), STRAW[2])
    for i, (y0, y1, inset) in enumerate(((41, 50, 0), (32, 42, 1), (26, 33, 3), (19, 27, 1))):
        low = y1 + 1.2 * np.sin(XX / 5.2 + i * 2)
        m = (YY >= y0) & (YY <= low) & (XX >= 9 + inset + (YY < y1 - 3)) & (XX <= 70 - inset - (YY < y1 - 3))
        for y, x in zip(*np.nonzero(m)):
            z = rnd(x + i * 5, (y + int(rnd(x + i * 5) * 9)) // 7)
            col = STRAW[5] if z > 0.5 else STRAW[4] if z > 0.2 else STRAW[3]
            if y > low[y, x] - 2:
                col = STRAW[3] if x % 3 else STRAW[2]
            c.px(col, (x, y))
        c.fill(border(m) & (YY > y1 - 3), STRAW[1])
        c.fill(border(m) & ((XX < 14) | (XX > 65) | (YY == 19) | (i == 0)), STRAW[0])
    # the ridge pole with its two clamps, as on the brick barn
    c.beam(11, 26, 68, 31)
    c.fill(rect(12, 29, 67, 30), WOOD[4])
    for x in (18, 58):
        c.beam(x, 24, x + 3, 33)
    # the hayloft, open and full of hay
    c.box(arch(33, 31, 46, 46), WOOD[5], WOOD[0])
    c.fill(arch(35, 33, 44, 44), WOOD[0])
    for x in range(35, 45):
        top = int(40 - 2.2 * np.sin((x - 35) / 9 * np.pi) - 1.6 * rnd(x, 9))
        c.fill(rect(x, top, x, 44), STRAW[4])
        c.px(STRAW[6], (x, top))
        if x % 3 == 0:
            c.px(STRAW[2], (x, 42))
    c.box(rect(32, 44, 47, 47), WOOD[6], WOOD[0])
    for x, n in ((36, 3), (38, 5), (39, 4), (43, 4)):
        c.fill(rect(x, 44, x, 44 + n), STRAW[5])
        c.px(STRAW[2], (x, 45 + n))
    brow = (np.abs(YY - (28.5 + ((XX - middle) / 9.0) ** 2 * 7.5)) < 2.2) & (np.abs(XX - middle) <= 10)
    c.fill(brow, STRAW[5])
    c.fill(brow & (XX % 4 == 0), STRAW[3])
    c.outline(brow, STRAW[0])
    # the door, boards in a cream frame: 16 wide, one tile
    c.box(arch(32, 56, 47, G), WOOD[6], WOOD[0])
    door = arch(34, 58, 45, G)
    c.vplanks(door, (WOOD[4], WOOD[2], WOOD[4]), 4, 34)
    for y in (64, 74):
        c.fill(door & rect(34, y, 45, y + 1), WOOD[6])
    c.fill(door & (YY == 66), WOOD[1])
    slope = YY - (73 - (XX - 34) * 6 / 11)
    c.fill(door & (np.abs(slope) < 1.1) & (YY > 66) & (YY < 74), WOOD[6])
    c.fill(door & (slope >= 1.1) & (slope < 2.1) & (YY < 74), WOOD[1])
    c.outline(door, WOOD[1])
    c.px(STRAW[5], (43, 69), (43, 70))
    c.tuft(11, G, 1)
    c.tuft(29, G + 1)
    c.tuft(52, G + 1, 1)
    c.tuft(68, G)
    return c


# name: how to draw it. On the sheet in this order, COLUMNS a row: add new ones at the end, maps remember the places
HOUSES = {
    "rabbit_house": rabbit,
    "mushroom_house": mushroom,
    "fisher_house": fisher,
    "burrow_house": burrow,
    "tree_house": tree,
    "stump_house": stump,
    "cave_house": cave,
    "thatched_house": thatch,
    "thatched_house_2": lambda: thatch(
        straw=OLD_STRAW,
        door=ROSE,
        door_x=23.5,
        dormers=(),
        windows=(43, 60),
        flowers=ROSE,
        chimney=(57, RUST),
        wall=SAND,
        posts=(8, 68),
    ),
    "thatched_house_3": lambda: thatch(straw=RUST, door=BLUE, dormers=(24, 55), flowers=BLUE, chimney=(36, SAND)),
    "baker_house": shop,
    "baker_house_2": lambda: shop(
        roof_ramp=TEAL,
        awning=LEAF,
        goods=carrot,
        door=RUST,
        mirrored=True,
        dormers=(24, 54),
        stone=GREY,
        flowers=RUST,
        tall=False,
    ),
    "baker_house_3": lambda: shop(
        roof_ramp=ROSE, awning=AQUA, goods=cake, door=AQUA, dormers=(), flowers=ROSE, stone=RUST
    ),
}


def main():
    if not PACK.is_dir():
        sys.exit(f"Not a directory: {PACK}. Give the pack's root directory")
    singles = PACK / FOLDER / "single"
    for folder in (singles, COMMITTED):
        folder.mkdir(parents=True, exist_ok=True)
    rows = -(-len(HOUSES) // COLUMNS)
    sheet = Image.new("RGBA", (COLUMNS * W, rows * H))
    for i, (name, draw) in enumerate(HOUSES.items()):
        house = Image.fromarray(draw().a)
        house.save(singles / f"{name}.png")
        house.save(COMMITTED / f"{name}.png")
        sheet.paste(house, (i % COLUMNS * W, i // COLUMNS * H))
    sheet.save(PACK / FOLDER / "Houses.png")
    big = Image.fromarray(barn().a[16:])  # a tile lower than the houses
    big.save(PACK / FOLDER / "Barn.png")
    big.save(COMMITTED / "barn.png")
    print(f"{len(HOUSES)} houses and the barn saved in {PACK / FOLDER} and {COMMITTED}")


if __name__ == "__main__":
    main()
