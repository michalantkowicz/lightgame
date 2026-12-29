"""
Draws the faces of the animals that talk (ui.hud.DialogView): the Sprout Lands UI pack has portraits of its Teemo only.
Three busts looking at us, 32x32 each, one under another (a cow, a chicken, a chick), in the colours of the game's
animals, with the eyes and the thick shapes of the pack's Teemo emotes; saved as "UI Sprites/Dialouge UI/Portraits.png"
in the UI pack folder (ui.json: portraits/cow, portraits/chicken, portraits/chick; git-ignored, like the pack). Run it
once after copying the UI pack, before build_assets.py:

  python3 tools/assets/portraits.py ["/path/to/Sprout Lands - UI Pack - Premium pack"]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
PACK = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Sprout Lands - UI Pack - Premium pack"
SIZE = 32

EYE, EYE_FOOT = "#5b3d4c", "#80585d"
BROWN, DARK_BROWN, PINK, NOSTRIL, HORN = "#c49a6c", "#aa7959", "#e8b5ac", "#d99a9a", "#f3e6c5"
COLLAR, COLLAR_SHADE, BELL, BELL_SHADE, SHINE = "#766daa", "#90628f", "#ece26b", "#d4c169", "#f3f2c0"
CREAM, CREAM_SHADE, COMB, COMB_SHADE, BEAK, BEAK_SHADE = "#f3f2c0", "#ddd3a4", "#e0a2a2", "#c17a83", "#e0b24e", "#b98a45"
YELLOW, YELLOW_SHADE = "#ece26b", "#d4c169"


class Bust:
    """Boxes given by their first and last pixels; `both` draws a box and its mirror image."""

    def __init__(self):
        self.image = Image.new("RGBA", (SIZE, SIZE))
        self.draw = ImageDraw.Draw(self.image)

    def box(self, x0, y0, x1, y1, colour):
        self.draw.rectangle((x0, y0, x1, y1), fill=colour)

    def both(self, x0, y0, x1, y1, colour):
        self.box(x0, y0, x1, y1, colour)
        self.box(SIZE - 1 - x1, y0, SIZE - 1 - x0, y1, colour)

    def eyes(self, x, y):
        self.both(x, y, x + 1, y + 3, EYE)
        self.both(x, y + 4, x + 1, y + 4, EYE_FOOT)


def cow():
    bust = Bust()
    bust.both(7, 2, 8, 5, HORN)
    bust.both(8, 4, 10, 7, HORN)
    bust.both(1, 9, 1, 11, DARK_BROWN)  # ears, hanging sideways
    bust.both(2, 8, 7, 12, DARK_BROWN)
    bust.both(3, 9, 6, 11, PINK)
    bust.box(6, 7, 25, 23, BROWN)  # head, darker at the crown and over one eye
    bust.box(7, 6, 24, 24, BROWN)
    bust.box(9, 6, 22, 8, DARK_BROWN)
    bust.box(18, 6, 24, 16, DARK_BROWN)
    bust.box(25, 7, 25, 16, DARK_BROWN)
    bust.box(17, 8, 17, 14, DARK_BROWN)
    bust.eyes(10, 12)
    bust.box(7, 18, 24, 24, PINK)  # muzzle
    bust.box(8, 17, 23, 25, PINK)
    bust.both(11, 19, 12, 20, NOSTRIL)
    mouth(bust, 22)
    bust.box(10, 26, 21, 31, DARK_BROWN)  # neck, collar, bell
    bust.box(9, 26, 22, 28, COLLAR)
    bust.box(10, 29, 21, 29, COLLAR_SHADE)
    bust.box(14, 27, 17, 30, BELL)
    bust.box(13, 29, 18, 30, BELL)
    bust.box(13, 30, 15, 30, BELL_SHADE)
    bust.box(17, 27, 17, 27, SHINE)
    bust.box(15, 31, 16, 31, BELL_SHADE)
    return bust.image


def mouth(bust, y):
    """A smile, w-shaped."""
    bust.both(12, y, 12, y, EYE)
    bust.both(13, y + 1, 14, y + 1, EYE)
    bust.both(15, y, 15, y, EYE)


def bird(colour, shade):
    """The round head on a round body with wings, eyes and a beak: what a chicken and a chick share."""
    bust = Bust()
    bust.box(4, 25, 27, 31, colour)  # body
    bust.box(6, 23, 25, 25, colour)
    bust.both(1, 26, 4, 31, shade)  # wings
    bust.both(2, 25, 5, 27, shade)
    bust.box(7, 7, 24, 22, colour)  # head
    bust.box(9, 5, 22, 24, colour)
    bust.box(6, 10, 25, 20, colour)
    bust.both(6, 20, 6, 20, shade)
    bust.both(7, 21, 7, 22, shade)
    bust.box(9, 24, 22, 24, shade)
    bust.eyes(9, 11)
    bust.box(13, 16, 18, 18, BEAK)
    bust.box(14, 15, 17, 15, BEAK)
    bust.box(14, 19, 17, 19, BEAK_SHADE)
    return bust


def chicken():
    bust = bird(CREAM, CREAM_SHADE)
    bust.box(11, 2, 13, 5, COMB)  # comb
    bust.box(14, 0, 17, 5, COMB)
    bust.box(18, 2, 20, 5, COMB)
    bust.box(11, 5, 20, 5, COMB_SHADE)
    bust.both(13, 20, 14, 22, COMB)  # wattles
    bust.both(13, 23, 14, 23, COMB_SHADE)
    return bust.image


def chick():
    bust = bird(YELLOW, YELLOW_SHADE)
    bust.box(15, 2, 16, 5, YELLOW)  # a tuft
    bust.box(13, 2, 14, 3, YELLOW)
    bust.box(17, 1, 18, 2, YELLOW)
    bust.both(7, 17, 8, 18, PINK)  # cheeks
    return bust.image


def main():
    busts = [cow(), chicken(), chick()]
    sheet = Image.new("RGBA", (SIZE, SIZE * len(busts)))
    for row, bust in enumerate(busts):
        sheet.paste(bust, (0, row * SIZE))
    target = PACK / "UI Sprites/Dialouge UI/Portraits.png"
    sheet.save(target)
    print("saved", target)


if __name__ == "__main__":
    main()
