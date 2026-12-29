"""
Draws a waving hand, the goodbye of the talks in pictures (ui.hud.DialogView): the Sprout Lands UI pack has thumbs up and
down only. 32x32, in the colours and outline of the pack's thumbs; saved as "emojis/Wave hand.png" in the UI pack folder
(ui.json: emojis/bye; git-ignored, like the pack). Run it once after copying the UI pack, before build_assets.py:

  python3 tools/assets/wave_hand.py ["/path/to/Sprout Lands - UI Pack - Premium pack"]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
PACK = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Sprout Lands - UI Pack - Premium pack"

SKIN, SHADE, OUTLINE, MOVEMENT = "#ece26b", "#d4c169", "#a8843f", "#6b4b5b"
FINGERS = [(9, 8, 11, 18), (13, 5, 15, 18), (17, 5, 19, 18), (21, 8, 23, 18)]
PALM_AND_THUMB = [(9, 16, 23, 26), (11, 26, 21, 28), (4, 15, 6, 19), (6, 18, 9, 22)]
MOVEMENT_LINES = [(26, 5), (27, 6), (28, 7), (28, 8), (27, 2), (28, 2), (29, 3), (30, 4), (3, 8), (3, 7), (4, 6), (5, 5)]


def main():
    image = Image.new("RGBA", (32, 32))
    draw = ImageDraw.Draw(image)
    parts = FINGERS + PALM_AND_THUMB
    for x0, y0, x1, y1 in parts:
        draw.rectangle((x0 - 1, y0, x1 + 1, y1), fill=OUTLINE)
        draw.rectangle((x0, y0 - 1, x1, y1 + 1), fill=OUTLINE)
    for part in parts:
        draw.rectangle(part, fill=SKIN)
    for x in (12, 16, 20):  # between the fingers
        draw.rectangle((x, 9, x, 17), fill=OUTLINE)
    draw.rectangle((11, 27, 21, 28), fill=SHADE)
    draw.rectangle((22, 18, 23, 25), fill=SHADE)
    draw.line((12, 21, 18, 21), fill=SHADE)
    draw.point(MOVEMENT_LINES, fill=MOVEMENT)
    target = PACK / "emojis/Wave hand.png"
    image.save(target)
    print("saved", target)


if __name__ == "__main__":
    main()
