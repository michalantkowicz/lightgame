#!/usr/bin/env python3
"""A small film of a session: the game played again, the finger, and what the player thinks.

    film.py <run>/<player> [--dir html/build/dist | --url ..] [--out film.mp4]

The same taps with the same seed play out the same way, so nothing has to be recorded while the model plays, and its
thinking time (the game stands still) is cut out. No model is used.
"""

import argparse
import asyncio
import io
import json
import subprocess
import textwrap
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageChops, ImageDraw

from game import WIDTH, Game
from hands import TAP_SECONDS, moments_of
from playtest import serve

STEP = 0.08  # seconds of the game between two pictures: five of its frames
SIZE = (384, 512)
STRIP = 96  # under the game, for the words
LINE, LINES = 46, 4
READING = 0.045  # seconds a letter, while the game stands still
FEELINGS = {"delighted": "#7ed957", "pleased": "#b5e48c", "curious": "#8ecae6", "neutral": "#dddddd",
            "puzzled": "#ffd166", "bored": "#c8b6a6", "annoyed": "#f4845f", "disappointed": "#e5989b"}


class Film:
    def __init__(self, path):
        self.pictures = 0
        self.writer = subprocess.Popen(
            [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
             f"{SIZE[0]}x{SIZE[1] + STRIP}", "-r", str(1 / STEP), "-i", "-", "-c:v", "libx264", "-preset", "veryslow",
             "-crf", "28", "-tune", "animation", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)],
            stdin=subprocess.PIPE)

    def add(self, png, words, color, finger=None, seconds=STEP):
        picture = Image.new("RGB", (SIZE[0], SIZE[1] + STRIP), "#2b2118")
        picture.paste(Image.open(io.BytesIO(png)).convert("RGB").resize(SIZE, Image.Resampling.BOX))
        draw = ImageDraw.Draw(picture)
        if finger:
            x, y = (at * SIZE[0] / WIDTH for at in finger)
            draw.ellipse((x - 14, y - 14, x + 14, y + 14), outline="white", width=4)
            draw.ellipse((x - 11, y - 11, x + 11, y + 11), outline="#d62828", width=3)
        lines = textwrap.shorten(words, LINE * LINES - 10, placeholder="...")
        draw.multiline_text((10, SIZE[1] + 7), textwrap.fill(lines, LINE), fill=color, font_size=15, spacing=4)
        count = max(1, round(seconds / STEP))
        self.writer.stdin.write(picture.tobytes() * count)
        self.pictures += count

    def close(self):
        self.writer.stdin.close()
        if self.writer.wait():
            raise RuntimeError("ffmpeg failed")


async def shoot(url, folder, out, actions=None):
    """Films the session (up to a little after these actions, if given); returns when in the film each of these is."""
    session = json.loads((folder / "session.json").read_text())
    game, film = Game(url, session["seed"]), Film(out)
    await game.start()
    different, times, last_one = 0, [], max(actions) + 1 if actions else None
    try:
        look = game.page.screenshot
        film.add(await look(), f"{folder.name}: a new game", "white", seconds=2)
        for action in session["actions"]:
            if last_one and action["number"] > last_one:
                break
            began = film.pictures
            finger, words = (action.get("x"), action.get("y")), f"I expect: {action['expect']}"

            async def go_on(seconds, shown):
                while seconds > 0.001:
                    step = min(STEP, seconds)
                    await game.wait(step)
                    seconds -= step
                    film.add(await look(), words, "white", shown)

            if action["do"] != "wait":
                film.add(await look(), words, "white", finger, seconds=1)  # where it is going to touch
                await game.page.mouse.move(*finger)
                await game.page.mouse.down()
                await go_on(action.get("seconds", TAP_SECONDS), finger)
                await game.page.mouse.up()
            for seconds in moments_of(action):
                await go_on(seconds, None)
            last = await look()
            recorded = Image.open(folder / action["pictures"][-1]).convert("RGB")
            different += ImageChops.difference(Image.open(io.BytesIO(last)).convert("RGB"), recorded).getbbox() is not None
            if action.get("reaction"):
                film.add(last, action["reaction"], FEELINGS.get(action.get("feeling"), "white"),
                         seconds=min(6, 1 + len(action["reaction"]) * READING))
            if actions and action["number"] in actions:
                times.append((began * STEP, film.pictures * STEP))
        else:
            film.add(await look(), f"The end. {(session.get('end') or {}).get('why', '')}", "white", seconds=4)
    finally:
        await game.stop()
        film.close()
    print(f"{out}: {film.pictures * STEP:.0f} s, {out.stat().st_size / 1024:.0f} KB"
          + (f"; {different} actions went differently than in the session" if different else ", same as the session"), flush=True)
    return times


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("session", type=Path, help="a session's folder (with session.json)")
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--url", help="the same version of the game, deployed")
    where.add_argument("--dir", type=Path, help="the same version of the game, built")
    parser.add_argument("--out", type=Path, help="default: film.mp4 in the session's folder")
    options = parser.parse_args()
    asyncio.run(shoot(options.url or serve(options.dir), options.session, options.out or options.session / "film.mp4"))


if __name__ == "__main__":
    main()
