"""
Makes the player's pictures a little bigger and richer, to fit the villagers (villagers.py): from the packs' rabbit,
every frame of every animation, so that all its moves stay as they are.

On the map it grows from 14x16 to 16x19 pixels: each frame gets a few rows and columns more, where they do good (the
row with the eyes, so these become as tall as the villagers'), and then details: a nose and a mouth, rosy cheeks, shade
on its fur, folds on its kerchief, a shiny bell. What it holds (a tool, the rod, the can) keeps its size and moves along
with the paw. Its face in the HUD and in the talks (32x32, all the emotes of the sheet) keeps its size and gets the same
details.

Saved next to the originals in the pack folders (git-ignored: they are made from the packs' pictures), where pack.json
and ui.json read them. Run it once after copying the packs, after scythe_animation.py and before build_assets.py (it
needs numpy):

  python3 tools/assets/player.py ["/path/to/sprites pack" "/path/to/UI pack"]
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
SPRITES = Path(sys.argv[1]) if len(sys.argv) > 2 else ROOT / "Sprout Lands - Sprites - premium pack"
UI = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "Sprout Lands - UI Pack - Premium pack"
SHEET = ("Characters/Premium Charakter Spritesheet with scythe.png", "Characters/Player.png")
FISHING = ("Ocean Pack/fishing animation side.png", "Ocean Pack/Player fishing.png")
EMOTES = (
    "UI Sprites/Dialouge UI/Emotes/Teemo premium emote animations sprite sheet-export.png",
    "UI Sprites/Dialouge UI/Emotes/Player emotes.png",
)
FRAME, FACE = 48, 32


def rgb(text):
    return tuple(int(text[i : i + 2], 16) for i in (0, 2, 4))


# the rabbit's own colours in the packs
FUR, LINE, PATCH, SCARF = rgb("f3f2c0"), rgb("5c4e92"), rgb("ddd5de"), rgb("766daa")
EAR, CHEEK, BELL = rgb("e8b5ac"), rgb("f3d8c5"), rgb("eae178")
OWN = (FUR, LINE, PATCH, SCARF, EAR, CHEEK, BELL)
# and the new ones
FUR_LIGHT, FUR_SHADE, PATCH_SHADE = rgb("fbfae0"), rgb("e0d7a2"), rgb("c6bbd2")
SCARF_LIGHT, SCARF_DARK = rgb("9a92cc"), rgb("655a9e")
NOSE, MOUTH, ROSY, EAR_DARK = rgb("d99a9a"), rgb("9a7f9f"), rgb("efc0b2"), rgb("d99a9a")
GOLD, GOLD_LIGHT, GOLD_DARK = rgb("eae178"), rgb("fbf7d0"), rgb("c9a94f")


def is_colour(a, *colours):
    """Where the picture has one of these colours."""
    found = np.zeros(a.shape[:2], bool)
    for colour in colours:
        found |= (a[..., :3] == colour).all(-1)
    return found & (a[..., 3] > 0)


def moved(mask, dx, dy):
    """The mask moved by so many pixels (nothing comes back in on the other side)."""
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(dy, 0) : h + min(dy, 0), max(dx, 0) : w + min(dx, 0)] = mask[
        max(-dy, 0) : h + min(-dy, 0), max(-dx, 0) : w + min(-dx, 0)
    ]
    return out


def pieces(mask):
    """The separate pieces of a mask (touching by a corner is together), the biggest first."""
    left, found = mask.copy(), []
    while left.any():
        piece = np.zeros_like(mask)
        piece[tuple(np.argwhere(left)[0])] = True
        while True:
            grown = piece.copy()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    grown |= moved(piece, dx, dy)
            grown &= left
            if (grown == piece).all():
                break
            piece = grown
        found.append(piece)
        left &= ~piece
    return sorted(found, key=lambda p: -p.sum())


def paint(a, mask, colour):
    a[mask] = (*colour, 255)


# ---------------------------------------------------------------------------------------------------------- on the map


class Growth:
    """Which rows and columns of a frame are doubled, and where each pixel goes."""

    def __init__(self, rows, columns, both_sides):
        self.rows, self.columns, self.both_sides = sorted(rows), sorted(columns), both_sides

    def shift(self, x, y):
        """How far a pixel moves: up for each doubled row below it (the feet stay), and away from the doubled columns."""
        dy = -sum(y < row for row in self.rows)
        dx = sum(x > column for column in self.columns)
        return dx - (len(self.columns) // 2 if self.both_sides else 0), dy

    def grow(self, a):
        rows = np.sort(np.concatenate([np.arange(FRAME), self.rows]).astype(int))[len(self.rows) :]
        columns = np.sort(np.concatenate([np.arange(FRAME), self.columns]).astype(int))
        start = len(self.columns) // 2 if self.both_sides else 0
        return a[rows][:, columns[start : start + FRAME]]


def split(frame):
    """The rabbit itself, and the things apart from it: what it holds with a paw stretched out, the arc of a swing."""
    own = is_colour(frame, *OWN)
    body = pieces(own)[0]
    things = [piece for piece in pieces((frame[..., 3] > 0) & ~body)]
    rabbit = np.where(body[..., None], frame, 0)
    return rabbit, [np.where(piece[..., None], frame, 0) for piece in things]


def scarf_row(rabbit, things):
    """The first row of its kerchief, right under the head: everything else is measured from it."""
    wide = [y for y in range(FRAME) if is_colour(rabbit, SCARF)[y].sum() >= 4]
    if wide:
        return wide[0]
    return int(np.nonzero(is_colour(rabbit, CHEEK).any(1))[0].max()) + 1


def fill_behind(rabbit, centre):
    """What a tool in front of it hides, taken from its other side (seen from the front or the back it is the same)."""
    out = rabbit.copy()
    for y in range(FRAME):
        for x in range(FRAME):
            other = int(2 * centre - x)
            if out[y, x, 3] == 0 and 0 <= other < FRAME and rabbit[y, other, 3]:
                out[y, x] = rabbit[y, other]
    return out


def eyes_open(rabbit, neck):
    """Each eye is one pixel then, with fur all around (from the back there are none, which is the same here)."""
    line = is_colour(rabbit, LINE)
    fur = is_colour(rabbit, FUR, PATCH, CHEEK, EAR)
    inside = line & (moved(fur, 1, 0) | moved(fur, -1, 0)) & (moved(fur, 2, 0) | moved(fur, -2, 0))
    for y in (neck - 4, neck - 3, neck - 2):
        xs = np.nonzero(rabbit[y, :, 3])[0]
        eyes = inside[y].copy()
        eyes[: xs.min() + 2] = eyes[xs.max() - 1 :] = False
        if y != neck - 3 and eyes.any() or (eyes[1:] & eyes[:-1]).any():
            return False
    return True


def grown_frame(frame, view):
    """One frame, bigger and with its details. view: down, up or left (right is left mirrored)."""
    if not frame[..., 3].any():
        return frame
    rabbit, things = split(frame)
    neck = scarf_row(rabbit, things)
    head_columns = np.nonzero(rabbit[neck - 5, :, 3])[0] if view == "left" else np.nonzero(rabbit[neck - 2, :, 3])[0]
    bottom = int(np.nonzero(rabbit[..., 3].any(1))[0].max())
    belly = min(neck + 3, bottom - 2)
    # the eyes get taller when open; shut or screwed up they stay as they are, and its forehead gets higher instead
    rows = (neck - 5, neck - 3 if eyes_open(rabbit, neck) else neck - 5, belly)
    if view == "left":
        front = int(np.nonzero(rabbit[neck - 2, :, 3])[0].min())
        growth = Growth(rows, (front + 5,), False)
        centre = None
    else:
        right = int(head_columns.max())
        centre = right - 6.5  # the head is 14 wide, and its right side is never hidden
        growth = Growth(rows, (int(centre), int(centre) + 1), True)
        covered = np.zeros((FRAME, FRAME), bool)
        for thing in things:
            covered |= thing[..., 3] > 0
        whole = fill_behind(rabbit, centre)
        rabbit = np.where(((rabbit[..., 3] == 0) & covered)[..., None], whole, rabbit)
    out = growth.grow(rabbit)
    neck_now = neck - 1  # one doubled row is under it
    if view == "left":
        details_from_the_side(out, neck_now, front)
    else:
        details(out, neck_now, int(centre), view)
    middle = np.argwhere(rabbit[..., 3] > 0).mean(0)
    for thing in things:
        at = np.argwhere(thing[..., 3] > 0)
        y, x = at[np.abs(at - middle).sum(1).argmin()]  # where it is held
        dx, dy = growth.shift(x, y)
        if not is_colour(thing, LINE).any():  # no paw: something in the air, which has to stay in the picture
            dy = max(dy, -int(at[:, 0].min()))
        there = np.roll(thing, (dy, dx), (0, 1))
        out = np.where(there[..., 3:] > 0, there, out)
    return out


def shade(a, neck):
    """Light on the left of its fur and shade on the right and under the chin."""
    fur, line = is_colour(a, FUR), is_colour(a, LINE)
    empty = a[..., 3] == 0
    outside = line & (moved(empty, -1, 0) | moved(empty, -2, 0))  # the outline on its right, not an eye
    paint(a, fur & moved(outside, -1, 0), FUR_SHADE)
    top = line & moved(empty, 0, 1)
    paint(a, fur & moved(top, 0, 1) & ~is_colour(a, FUR_SHADE), FUR_LIGHT)
    chin = np.zeros_like(fur)
    chin[neck - 1] = True
    paint(a, is_colour(a, FUR) & chin, FUR_SHADE)
    paint(a, is_colour(a, CHEEK), ROSY)


def kerchief(a):
    scarf = is_colour(a, SCARF)
    above = moved(scarf, 0, 1)
    paint(a, scarf & ~above, SCARF_LIGHT)
    paint(a, scarf & above & ~moved(scarf, 0, -1), SCARF_DARK)


def details(a, neck, left, view):
    """Seen from the front or the back; left, left + 1: its middle columns."""
    shade(a, neck)
    kerchief(a)
    patch = is_colour(a, PATCH)
    patch[neck - 4 :] = False  # the paws have this colour too
    paint(a, patch & ~moved(patch, 0, -1), PATCH_SHADE)
    if view == "up":
        tail(a, neck, left)
        return
    ears = is_colour(a, EAR)
    paint(a, ears & ~moved(ears, 0, 1), EAR_DARK)
    a[neck - 3, left : left + 2] = (*NOSE, 255)
    a[neck - 1, left : left + 2] = (*MOUTH, 255)
    bell = is_colour(a, BELL)
    if bell.any():
        ys = np.nonzero(bell.any(1))[0]
        y = int(ys.min())
        for dy, x0, colours in (
            (0, 0, (GOLD_LIGHT, GOLD)),
            (1, -1, (GOLD, GOLD, GOLD, GOLD_DARK)),
            (2, 0, (GOLD_DARK, GOLD_DARK)),
        ):
            for k, colour in enumerate(colours):
                a[y + dy, left + x0 + k] = (*colour, 255)


def tail(a, neck, left):
    """Round and fluffy, instead of the lines the pack has there."""
    bottom = int(np.nonzero(a[..., 3].any(1))[0].max())
    for y in range(neck + 2, min(neck + 6, bottom - 1)):
        for x in range(left - 2, left + 4):
            if a[y, x, 3] and is_colour(a, LINE)[y, x]:
                a[y, x] = (*FUR, 255)
    y = neck + 2
    paint_rows = ((0, 0, 1, FUR_LIGHT), (1, -1, 2, FUR_LIGHT), (2, -1, 2, PATCH), (3, 0, 1, PATCH_SHADE))
    for dy, x0, x1, colour in paint_rows[: max(2, bottom - y - 1)]:
        a[y + dy, left + x0 : left + x1 + 1] = (*colour, 255)


def details_from_the_side(a, neck, front):
    """Seen from its left side; front: the first column of its head."""
    shade(a, neck)
    kerchief(a)
    ears = is_colour(a, EAR)
    paint(a, ears & ~moved(ears, 0, 1), EAR_DARK)
    a[neck - 2, front + 1] = (*NOSE, 255)
    a[neck - 1, front + 2] = (*MOUTH, 255)
    bell = is_colour(a, BELL)
    paint(a, bell & ~moved(bell, 0, -1), GOLD_DARK)


VIEWS = ("down", "up", "right", "left")


def player_sheet(sheet):
    out = np.zeros_like(sheet)
    for row in range(sheet.shape[0] // FRAME):
        view = VIEWS[row % 4]
        for column in range(sheet.shape[1] // FRAME):
            at = (slice(row * FRAME, (row + 1) * FRAME), slice(column * FRAME, (column + 1) * FRAME))
            if view == "right":
                out[at] = grown_frame(sheet[at][:, ::-1], "left")[:, ::-1]
            else:
                out[at] = grown_frame(sheet[at], view)
    return out


def fishing_sheet(sheet):
    """Rows 1 to 4: it fishes facing left. The rest (not in the game) stays as it is."""
    out = sheet.copy()
    for row in range(1, 5):
        for column in range(sheet.shape[1] // FRAME):
            at = (slice(row * FRAME, (row + 1) * FRAME), slice(column * FRAME, (column + 1) * FRAME))
            out[at] = grown_frame(sheet[at], "left")
    return out


# ------------------------------------------------------------------------------------------------------------- the face


def face(frame):
    """One frame of an emote, with the villagers' kind of details; what it does stays as it is."""
    a = frame.copy()
    found = pieces(a[..., 3] > 0)
    if not found or not is_colour(a, FUR).any():
        return a
    bust = found[0]  # not the "z"s, the sparks and the lines of a move next to it
    empty = ~bust
    fur = is_colour(a, FUR) & bust
    edge = moved(empty, -1, 0) | moved(empty, -2, 0) & moved(empty, -1, -1)
    right = np.arange(FACE)[None, :] > np.argwhere(bust)[:, 1].mean()
    paint(a, fur & edge & right, FUR_SHADE)
    paint(a, fur & (moved(empty, 0, 1) | moved(empty, 1, 0) & ~right & moved(empty, 1, 1)), FUR_LIGHT)
    paint(a, is_colour(a, CHEEK), ROSY)
    for piece in pieces(is_colour(a, PATCH) & bust):
        if np.argwhere(piece)[0][0] < 20:  # the patch on its forehead
            paint(a, piece & ~moved(piece, 0, -1), PATCH_SHADE)
        else:  # a paw
            paint(a, piece & ~moved(piece, 0, 1), FUR_LIGHT)

    scarf = is_colour(a, SCARF) & bust
    rows = np.nonzero(scarf.sum(1) >= 8)[0]
    if len(rows):
        neck = int(rows[0])
        scarf[:neck] = False
        paint(a, scarf & ~moved(scarf, 0, 1), SCARF_LIGHT)
        paint(a, scarf & moved(scarf, 0, 1) & ~moved(scarf, 0, -1), SCARF_DARK)
        under = np.zeros_like(fur)
        under[neck - 1] = True
        paint(a, is_colour(a, FUR) & under & bust, FUR_SHADE)
        bell = is_colour(a, rgb("ece26b"))
        if bell.sum() > 6:
            y, x = np.argwhere(bell)[0]
            a[y + 1, x : x + 2] = (*GOLD_LIGHT, 255)
            a[y + 3, x + 1] = (*GOLD_DARK, 255)
        eyes_and_nose(a, neck)
    return a


def eyes_and_nose(a, neck):
    """Open eyes get a softer lower end, as the villagers'; over the mouth there is a nose."""
    line = is_colour(a, LINE)
    scarf = np.nonzero(is_colour(a, SCARF_LIGHT)[neck])[0]
    middle = (int(scarf.min()) + int(scarf.max())) / 2
    line[neck:] = False
    for piece in pieces(line):
        ys, xs = np.nonzero(piece)
        high, wide = int(ys.max() - ys.min()) + 1, int(xs.max() - xs.min()) + 1
        if wide == 2 and 3 <= high <= 6:
            a[ys.max(), xs.min() : xs.max() + 1] = (*SCARF, 255)
        elif wide <= 9 and abs((xs.min() + xs.max()) / 2 - middle) <= 2.5 and ys.max() >= neck - 6:
            x = int(round((xs.min() + xs.max()) / 2))
            y = int(ys[xs == x].min()) - 1 if (xs == x).any() else int(ys.min()) - 1
            if wide <= 3 and is_colour(a, EAR_DARK)[ys.max() + 1, xs.min() : xs.max() + 1].any():
                continue  # a small open mouth: with a nose right over it they would be one blot
            nose = is_colour(a, FUR)[y, x - 1 : x + 2]
            a[y, x - 1 : x + 2][nose] = (*NOSE, 255)


def emotes_sheet(sheet):
    out = np.zeros_like(sheet)
    for row in range(sheet.shape[0] // FACE):
        for column in range(sheet.shape[1] // FACE):
            at = (slice(row * FACE, (row + 1) * FACE), slice(column * FACE, (column + 1) * FACE))
            out[at] = face(sheet[at])
    return out


def load(folder, name):
    return np.array(Image.open(folder / name).convert("RGBA"))


def main():
    Image.fromarray(player_sheet(load(SPRITES, SHEET[0]))).save(SPRITES / SHEET[1])
    Image.fromarray(fishing_sheet(load(SPRITES, FISHING[0]))).save(SPRITES / FISHING[1])
    Image.fromarray(emotes_sheet(load(UI, EMOTES[0]))).save(UI / EMOTES[1])
    print("the player saved in", SPRITES, "and", UI)


if __name__ == "__main__":
    main()
