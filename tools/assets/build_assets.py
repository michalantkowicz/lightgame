#!/usr/bin/env python3
"""
Turns a sprite pack (Sprout Lands) into everything the project needs:

  assets-src/tilesets/*.tsx           Tiled tilesets with terrains (Wang sets) and tile animations  (committed)
  assets-src/tilesets/images/*.png    copies of the pack's sheets, used by Tiled                      (git-ignored)
  assets-src/maps/*.tmx               your levels, edited in Tiled (a starter level is created once)  (committed)

  android/assets/maps/*.tmx           game copies of the levels, pointing at the tiles atlas          (generated)
  android/assets/maps/tiles.atlas     ONLY the tiles the levels use, in one texture                   (generated)
  android/assets/sprites/sprites.atlas  the sprite sheets listed in the game's Sprite enum, in one texture (generated)
  android/assets/sprites/animations.json  animation names, frame counts, durations                     (generated)
  core/src/.../resources/Action.java  enum of the animation actions named in pack.json                 (generated)

  android/assets/ui-pack/ui.atlas          the UI pieces listed in the game's UiImage enum, in one texture   (generated)
  android/assets/ui-pack/ui.json           UI piece names, animations, fonts                                (generated)
  android/assets/ui-pack/fonts/*.fnt       bitmap fonts made from the UI pack's TTF fonts (UiFont enum)     (generated)

  build/assets-preview/               animated GIF of every animation, terrain overlays, report        (git-ignored)

A second pack, the Sprout Lands UI pack (buttons, dialog boxes, icons, fonts), is described in tools/assets/ui.json.

What is in the pack is described in tools/assets/pack.json (which sheet is a tileset, which one has terrains,
how animation sheets are cut). Terrains are detected from the tiles' transparency, empty animation frames are skipped,
so a changed pack usually needs no change in pack.json. Files that pack.json doesn't mention are reported.

Usage:
  python3 tools/assets/build_assets.py "/path/to/Sprout Lands - Sprites - premium pack"
  python3 tools/assets/build_assets.py            # same packs as last time
  python3 tools/assets/build_assets.py --ui "/path/to/Sprout Lands - UI Pack - Premium pack"   # the UI pack, once

Needs Pillow (pip3 install pillow).
"""
import argparse
import base64
import difflib
import gzip
import hashlib
import json
import math
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow is missing: pip3 install pillow")

ROOT = Path(__file__).resolve().parents[2]
TOOL_DIR = Path(__file__).resolve().parent
CONFIG_FILE = TOOL_DIR / "pack.json"
PACK_PATH_FILE = TOOL_DIR / ".pack-path"  # remembers the last pack directory (git-ignored)
UI_CONFIG_FILE = TOOL_DIR / "ui.json"
UI_PACK_PATH_FILE = TOOL_DIR / ".ui-pack-path"  # remembers the UI pack's directory (git-ignored)

SRC_DIR = ROOT / "assets-src"
TILESETS_DIR = SRC_DIR / "tilesets"
TILESET_IMAGES_DIR = TILESETS_DIR / "images"
SRC_MAPS_DIR = SRC_DIR / "maps"

GAME_ASSETS = ROOT / "android" / "assets"
GAME_MAPS_DIR = GAME_ASSETS / "maps"
GAME_SPRITES_DIR = GAME_ASSETS / "sprites"
GAME_RESOURCES_SRC = ROOT / "core" / "src" / "com" / "mantkowicz" / "light" / "resources"
SPRITE_ENUM = GAME_RESOURCES_SRC / "Sprite.java"  # written by hand: the sheets the game uses
ACTION_ENUM = GAME_RESOURCES_SRC / "Action.java"  # generated from the row names in pack.json
DIRECTIONS = ("down", "up", "left", "right")  # the game's Direction enum
TILES_ATLAS = "tiles"
SPRITES_ATLAS = "sprites"
GAME_UI_DIR = GAME_ASSETS / "ui-pack"  # not "ui": that holds an old, unused libGDX skin
UI_ATLAS = "ui"
UI_IMAGE_ENUM = GAME_RESOURCES_SRC / "UiImage.java"  # written by hand: the UI pieces the game uses
UI_FONT_ENUM = GAME_RESOURCES_SRC / "UiFont.java"  # written by hand: the fonts the game uses
FONT_CHARS = [chr(c) for c in range(32, 127)]  # ASCII: the pack's fonts have no other letters
# Polish letters of a font with "polish" in ui.json: the pack's letter and a mark drawn on it (POLISH_MARKS)
POLISH_LETTERS = {**dict.fromkeys("ąęĄĘ", "ogonek"), **dict.fromkeys("ćńóśźĆŃÓŚŹ", "acute"), **dict.fromkeys("żŻ", "dot"),
                  **dict.fromkeys("łŁ", "stroke")}
POLISH_BASES = dict(zip("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ"))
# Each mark: from which corner of the letter it is measured (x: 0 left, 0.5 middle, 1 right; y: 0 top, 1 bottom), its pixels
POLISH_MARKS = {"ogonek": ((1, 1), [(-2, 0), (-3, 0), (-2, 1), (-1, 1)]),
                "acute": ((0.5, 0), [(0, -2), (1, -2), (1, -3), (2, -3)]),
                "dot": ((0.5, 0), [(0, -3), (-1, -3), (0, -2), (-1, -2)]),
                "stroke": ((0, 0), [(3, 1), (2, 2), (3, 2), (2, 3)])}

PREVIEW_DIR = ROOT / "build" / "assets-preview"

FLIP_FLAGS = 0xF0000000
MAX_PAGE = 4096
TILED_VERSION = "1.10.2"

warnings = []


def warn(message):
    warnings.append(message)
    print("  ! " + message)


# ----------------------------------------------------------------------------------------------------------------------
# names and images
# ----------------------------------------------------------------------------------------------------------------------

def slug(text):
    """'Grass_tiles_v2.png' -> 'grass_tiles_v2'; used for tileset names, atlas regions and file names."""
    text = re.sub(r"\.[a-zA-Z]+$", "", Path(text).name)
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def load_image(pack, relative):
    path = pack / relative
    if not path.exists():
        raise SystemExit(f"Missing in the pack: {relative} (fix tools/assets/pack.json)")
    try:
        return Image.open(path).convert("RGBA")
    except PermissionError:
        raise SystemExit(f"Not allowed to read {path}. macOS protects Downloads, Desktop and Documents: give this "
                         "terminal access in System Settings → Privacy & Security → Files and Folders, or move the pack "
                         "elsewhere (e.g. next to the repo).")


def is_empty(image):
    return image.getchannel("A").getbbox() is None


def source_hash(path):
    """
    SHA-1 of a source file's text with \\n line ends. Generated files record the hash of what they were made from, so
    e2e's AssetsUpToDateTest can tell when a source changed and the tool wasn't run (git checkouts don't keep times).
    """
    text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def save_if_changed(path, data):
    """Writes text or bytes only when they differ, so unchanged outputs keep their timestamps (and git stays quiet)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode("utf-8")
    if path.exists() and path.read_bytes() == data:
        return False
    path.write_bytes(data)
    return True


def png_bytes(image):
    from io import BytesIO
    out = BytesIO()
    image.save(out, "PNG", optimize=True)
    return out.getvalue()


def save_png_if_changed(path, image):
    if path.exists():
        try:
            old = Image.open(path).convert("RGBA")
            if old.size == image.size and old.tobytes() == image.tobytes():
                return False
        except OSError:
            pass
    return save_if_changed(path, png_bytes(image))


# ----------------------------------------------------------------------------------------------------------------------
# terrain detection (Tiled "mixed" Wang sets: 4 edges + 4 corners)
# ----------------------------------------------------------------------------------------------------------------------

# Wang id order used by Tiled: top, top-right, right, bottom-right, bottom, bottom-left, left, top-left
def detect_wang_id(tile):
    """
    Which of the 8 border zones of a terrain tile are covered by the terrain, judged by opacity right at the border.
    An edge zone counts when most of the middle of that edge is opaque; a corner counts only when the corner pixels are
    opaque and both neighbouring edges count (that is how blob terrains are drawn).
    """
    alpha = tile.getchannel("A")
    w, h = tile.size

    def opaque_fraction(box):
        region = alpha.crop(box)
        pixels = region.getdata()
        return sum(1 for a in pixels if a > 0) / max(1, len(pixels))

    m0, m1 = w // 2 - 3, w // 2 + 3
    n0, n1 = h // 2 - 3, h // 2 + 3
    top = opaque_fraction((m0, 0, m1, 1)) > 0.5
    bottom = opaque_fraction((m0, h - 1, m1, h)) > 0.5
    left = opaque_fraction((0, n0, 1, n1)) > 0.5
    right = opaque_fraction((w - 1, n0, w, n1)) > 0.5

    def corner(box, edge_a, edge_b):
        return edge_a and edge_b and opaque_fraction(box) > 0.5

    top_left = corner((0, 0, 2, 2), top, left)
    top_right = corner((w - 2, 0, w, 2), top, right)
    bottom_right = corner((w - 2, h - 2, w, h), bottom, right)
    bottom_left = corner((0, h - 2, 2, h), bottom, left)
    return [int(v) for v in (top, top_right, right, bottom_right, bottom, bottom_left, left, top_left)]


def is_opaque(image):
    return image.getchannel("A").getextrema()[0] > 0


def terrain_regions(entry, rows):
    """
    pack.json 'terrain' is a name (whole sheet) or a list of {name, rows: [first, last]}. 'layoutFrom', 'wang' and
    'terrainExclude' next to a name apply to the whole sheet; inside a list each region has its own.
    """
    terrain = entry.get("terrain")
    if not terrain:
        return []
    if isinstance(terrain, str):
        return [{"name": terrain, "rows": [0, rows - 1], "exclude": entry.get("terrainExclude", []),
                 "layoutFrom": entry.get("layoutFrom"), "wang": entry.get("wang", {})}]
    return [dict(region, exclude=region.get("exclude", [])) for region in terrain]


_layouts = {}


def region_layout(pack, tile_size, reference):
    """
    Wang ids detected on a reference sheet, by (row, column). Sheets that draw outlines into their inner corners can't be
    detected reliably, but they share the layout of a clean cut-out sheet - which is detected instead.
    """
    if not reference:
        return None
    if reference not in _layouts:
        image = load_image(pack, reference)
        layout = {}
        for row in range(image.height // tile_size):
            for column in range(image.width // tile_size):
                x, y = column * tile_size, row * tile_size
                tile = image.crop((x, y, x + tile_size, y + tile_size))
                if not is_empty(tile):
                    wang = detect_wang_id(tile)
                    if any(wang):
                        layout[(row, column)] = wang
        _layouts[reference] = layout
    return _layouts[reference]


# ----------------------------------------------------------------------------------------------------------------------
# tilesets
# ----------------------------------------------------------------------------------------------------------------------

class Tileset:
    def __init__(self, entry, pack, tile_size):
        self.file = entry["file"]
        self.name = entry.get("name") or slug(self.file)
        self.image = load_image(pack, self.file)
        self.tile = tile_size
        self.columns = self.image.width // tile_size
        self.rows = self.image.height // tile_size
        if self.image.width % tile_size or self.image.height % tile_size:
            warn(f"{self.file}: {self.image.size} is not a multiple of {tile_size}px, the remainder is ignored")
        self.count = self.columns * self.rows
        self.animations = {}  # tile id -> [(frame tile id, duration ms)]
        for animation in entry.get("animations", []):
            frames = animation["frames"]
            self.animations[animation["tile"]] = [(f, animation["duration"]) for f in frames]
        self.wangsets = []  # (name, [(tile id, wang id)], fill tiles)
        for region in terrain_regions(entry, self.rows):
            first, last = region["rows"]
            layout = region_layout(pack, tile_size, region.get("layoutFrom"))
            overrides = {int(k): [int(v) for v in w.split(",")] for k, w in region.get("wang", {}).items()}
            tiles, fills = [], []
            for tile_id in range(first * self.columns, (last + 1) * self.columns):
                if tile_id in region["exclude"]:
                    continue
                tile = self.tile_image(tile_id)
                if is_empty(tile):
                    continue
                if tile_id in overrides:
                    wang = overrides[tile_id]
                elif layout is not None:
                    # same layout as a clean reference sheet: take its piece at the same place
                    wang = layout.get((tile_id // self.columns - first, tile_id % self.columns))
                    if wang is None or (all(wang) and not is_opaque(tile)):
                        continue  # not a terrain piece here (e.g. an overlay where the reference has a fill tile)
                else:
                    wang = detect_wang_id(tile)
                if not any(wang):
                    continue  # a loose decoration inside the sheet, not part of the terrain
                tiles.append((tile_id, wang))
                if all(wang):
                    fills.append(tile_id)
            if not fills:
                warn(f"{self.file}: terrain '{region['name']}' has no fully covered tile, check its rows in pack.json")
                continue
            pieces = [tuple(w) for _, w in tiles if not all(w)]
            if layout is None and len(pieces) - len(set(pieces)) > 4:
                warn(f"{self.file}: terrain '{region['name']}' detection looks unreliable ({len(set(pieces))} different "
                     f"pieces for {len(pieces)} tiles) - give it a 'layoutFrom' sheet with the same layout in pack.json")
            self.wangsets.append((region["name"], tiles, fills))

    def tile_image(self, tile_id):
        x, y = (tile_id % self.columns) * self.tile, (tile_id // self.columns) * self.tile
        return self.image.crop((x, y, x + self.tile, y + self.tile))

    def image_name(self):
        return self.name + ".png"

    def tsx(self):
        root = ET.Element("tileset", {
            "version": "1.10", "tiledversion": TILED_VERSION, "name": self.name,
            "tilewidth": str(self.tile), "tileheight": str(self.tile),
            "tilecount": str(self.count), "columns": str(self.columns),
        })
        ET.SubElement(root, "image", {"source": "images/" + self.image_name(),
                                      "width": str(self.columns * self.tile), "height": str(self.rows * self.tile)})
        # fill tiles: the first one is the plain one, the others are variations Tiled sprinkles in now and then
        probabilities = {}
        for _, _, fills in self.wangsets:
            for index, tile_id in enumerate(fills):
                if index > 0:
                    probabilities[tile_id] = "0.1"
        for tile_id in sorted(set(self.animations) | set(probabilities)):
            attributes = {"id": str(tile_id)}
            if tile_id in probabilities:
                attributes["probability"] = probabilities[tile_id]
            tile = ET.SubElement(root, "tile", attributes)
            if tile_id in self.animations:
                animation = ET.SubElement(tile, "animation")
                for frame, duration in self.animations[tile_id]:
                    ET.SubElement(animation, "frame", {"tileid": str(frame), "duration": str(duration)})
        if self.wangsets:
            wangsets = ET.SubElement(root, "wangsets")
            for index, (name, tiles, fills) in enumerate(self.wangsets):
                wangset = ET.SubElement(wangsets, "wangset", {"name": name, "type": "mixed", "tile": str(fills[0])})
                ET.SubElement(wangset, "wangcolor", {"name": name, "color": COLORS[index % len(COLORS)],
                                                     "tile": str(fills[0]), "probability": "1"})
                for tile_id, wang in tiles:
                    ET.SubElement(wangset, "wangtile", {"tileid": str(tile_id), "wangid": ",".join(map(str, wang))})
        return xml_text(root)

    def terrain_preview(self, scale=4):
        """The sheet with the detected terrain corners/edges drawn over it, to check the detection by eye."""
        from PIL import ImageDraw
        big = self.image.resize((self.image.width * scale, self.image.height * scale), Image.NEAREST)
        canvas = Image.new("RGBA", big.size, (40, 40, 50, 255))
        canvas.alpha_composite(big)
        draw = ImageDraw.Draw(canvas)
        size = self.tile * scale
        spots = [(0.5, 0.08), (0.92, 0.08), (0.92, 0.5), (0.92, 0.92), (0.5, 0.92), (0.08, 0.92), (0.08, 0.5), (0.08, 0.08)]
        for _, tiles, fills in self.wangsets:
            for tile_id, wang in tiles:
                x0, y0 = (tile_id % self.columns) * size, (tile_id // self.columns) * size
                draw.rectangle([x0, y0, x0 + size - 1, y0 + size - 1], outline=(255, 255, 255, 60))
                for (fx, fy), bit in zip(spots, wang):
                    cx, cy, r = x0 + fx * size, y0 + fy * size, max(2, scale // 2 + 1)
                    color = (60, 220, 90, 255) if bit else (230, 60, 60, 255)
                    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
                if tile_id in fills:
                    draw.text((x0 + 3, y0 + size // 2 - 5), "fill", fill=(255, 255, 0, 255))
        return canvas


COLORS = ["#ff0000", "#00ff00", "#0000ff", "#ff7700", "#00e9ff", "#ff00d8"]


def xml_text(root):
    ET.indent(root, space=" ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def build_tilesets(config, pack):
    print("Tilesets")
    tilesets = [Tileset(entry, pack, config["tileSize"]) for entry in config["tilesets"]]
    names = [t.name for t in tilesets]
    duplicates = {n for n in names if names.count(n) > 1}
    if duplicates:
        raise SystemExit(f"Two tilesets share a name: {sorted(duplicates)} (give one a 'name' in pack.json)")
    written = 0
    for tileset in tilesets:
        written += save_png_if_changed(TILESET_IMAGES_DIR / tileset.image_name(), tileset.image)
        written += save_if_changed(TILESETS_DIR / (tileset.name + ".tsx"), tileset.tsx())
        if tileset.wangsets:
            save_png_if_changed(PREVIEW_DIR / "terrains" / (tileset.name + ".png"), tileset.terrain_preview())
    terrains = sum(len(t.wangsets) for t in tilesets)
    print(f"  {len(tilesets)} tilesets ({terrains} terrains), {written} files updated")
    return {t.name: t for t in tilesets}


# ----------------------------------------------------------------------------------------------------------------------
# texture packing (one page; shelf packing is plenty for pixel-art sheets)
# ----------------------------------------------------------------------------------------------------------------------

def pack_regions(regions, padding=2, extrude=0):
    """
    regions: list of dicts with 'image' (and anything else); sets 'x', 'y'. Returns the page image.
    extrude copies the border pixels into the padding so scaled tiles never show seams.
    """
    order = sorted(regions, key=lambda r: (-r["image"].height, -r["image"].width))
    area = sum((r["image"].width + padding) * (r["image"].height + padding) for r in regions)
    width = 64
    while width * width < area and width < MAX_PAGE:
        width *= 2
    while True:
        x = y = shelf = 0
        fits = True
        for region in order:
            w, h = region["image"].size
            if x + w + 2 * padding > width:  # the region, its padding and its extruded border must fit
                x, y, shelf = 0, y + shelf, 0
            if w + 2 * padding > width:
                fits = False
                break
            region["x"], region["y"] = x + padding, y + padding
            x += w + padding
            shelf = max(shelf, h + padding)
        height = 1
        while height < y + shelf + padding:
            height *= 2
        if fits and height <= width:
            break
        if width >= MAX_PAGE:
            raise SystemExit("Everything doesn't fit into one 4096x4096 page")
        width *= 2

    page = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for region in regions:
        image, px, py = region["image"], region["x"], region["y"]
        if extrude:
            w, h = image.size
            for e in range(1, extrude + 1):
                page.paste(image.crop((0, 0, w, 1)), (px, py - e))
                page.paste(image.crop((0, h - 1, w, h)), (px, py + h - 1 + e))
                page.paste(image.crop((0, 0, 1, h)), (px - e, py))
                page.paste(image.crop((w - 1, 0, w, h)), (px + w - 1 + e, py))
                for cx, cy, sx, sy in ((0, 0, -e, -e), (w - 1, 0, e, -e), (0, h - 1, -e, e), (w - 1, h - 1, e, e)):
                    page.putpixel((px + cx + sx, py + cy + sy), image.getpixel((cx, cy)))
        page.paste(image, (px, py))
    return page


def atlas_text(page_name, page, regions):
    """libGDX TextureAtlas format. Regions sharing a name are told apart by 'index' (atlas.findRegions(name))."""
    lines = [page_name, f"size:{page.width},{page.height}", "filter:Nearest,Nearest", "repeat:none"]
    for region in sorted(regions, key=lambda r: (r["name"], r["index"])):
        w, h = region["image"].size
        lines.append(region["name"])
        lines.append(f"  bounds:{region['x']},{region['y']},{w},{h}")
        if region.get("split"):
            lines.append("  split:" + ",".join(str(v) for v in region["split"]))  # nine-patch: atlas.createPatch
        lines.append(f"  index:{region['index']}")
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------------------------------------------------
# sprites / animations
# ----------------------------------------------------------------------------------------------------------------------

def sprite_sources(entry):
    """One entry may cover several colour variants that share a layout: {"variants": {"chicken_blue": "...png"}}."""
    if "variants" in entry:
        return list(entry["variants"].items())
    return [(entry["name"], entry["file"])]


def row_names(entry, rows):
    names = entry.get("rows", "auto")
    if names == "auto":
        return {r: f"row_{r:02d}" for r in range(rows)}
    if isinstance(names, list):
        return {r: n for r, n in enumerate(names) if n}
    return {int(r): n for r, n in names.items()}


def cut_frames(image, entry):
    """{row name: [frame images]} for one sheet. Frames that are completely transparent are skipped."""
    fw, fh = entry["frame"]
    ox, oy = entry.get("offset", [0, 0])
    columns = entry.get("columns") or max(1, math.ceil((image.width - ox) / fw))
    rows = max(1, math.ceil((image.height - oy) / fh))
    rows = min(rows, entry.get("rowCount", rows))  # a sheet may switch to another grid further down
    result = {}
    for row, name in row_names(entry, rows).items():
        frames = []
        for column in range(columns):
            x, y = ox + column * fw, oy + row * fh
            if x >= image.width or y >= image.height:
                continue
            frame = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
            frame.paste(image.crop((x, y, min(x + fw, image.width), min(y + fh, image.height))), (0, 0))
            if not is_empty(frame):
                frames.append(frame)
        if frames:
            result[name] = frames
        elif entry.get("rows", "auto") != "auto":
            warn(f"{entry.get('file') or entry['name']}: row {row} ('{name}') is empty")
    return result


def used_sprites(all_sheets):
    """
    {sheet name: enum constant} from the game's Sprite enum, e.g. {"rabbit": "RABBIT"}. Only these sheets are packed,
    so the committed atlas holds what the game uses and not the whole pack.
    """
    if not SPRITE_ENUM.exists():
        raise SystemExit(f"Missing {SPRITE_ENUM.relative_to(ROOT)}: the enum of the sprite sheets the game uses")
    code = re.sub(r"//[^\n]*|/\*.*?\*/", "", SPRITE_ENUM.read_text(encoding="utf-8"), flags=re.S)
    used = {}
    for constant, sheet in re.findall(r"\b([A-Z][A-Z0-9_]*)\s*\(\s*\"([^\"]*)\"\s*\)", code):
        if sheet not in all_sheets:
            close = difflib.get_close_matches(sheet, all_sheets, n=1)
            hint = f", did you mean '{close[0]}'?" if close else " (see build/assets-preview/index.html)"
            raise SystemExit(f"{SPRITE_ENUM.name}: {constant} names sheet '{sheet}', which isn't in pack.json{hint}")
        if sheet in used:
            raise SystemExit(f"{SPRITE_ENUM.name}: sheet '{sheet}' is listed twice ({used[sheet]} and {constant})")
        used[sheet] = constant
    return used


def split_row(row):
    """'walk_left' -> ('walk', 'left'), 'open' -> ('open', None); unnamed rows ('row_03') -> (None, None)."""
    if re.fullmatch(r"row_\d+", row):
        return None, None
    for direction in DIRECTIONS:
        if row.endswith("_" + direction):
            return row[:-len(direction) - 1], direction
    return row, None


def write_action_enum(animations):
    """core/.../Action.java: one constant per action named in pack.json, so the game never types animation names."""
    actions = set()
    for name in animations:
        action, _ = split_row(name.split("/", 1)[1])
        if action is None:
            continue
        if not re.fullmatch(r"[a-z][a-z0-9_]*", action):
            warn(f"pack.json: row '{name}' can't become an Action (use lower_case letters, digits and _)")
            continue
        actions.add(action)
    constants = ",\n".join(f'    {action.upper()}("{action}")' for action in sorted(actions))
    code = f"""// Generated by tools/assets/build_assets.py from the row names in tools/assets/pack.json: don't edit, rename rows there.
package com.mantkowicz.light.resources;

/**
 * What an animation shows. A sheet's row in pack.json is named "action" or "action_direction" (e.g. "open",
 * "walk_left"); rows still called row_00, row_01... aren't actions yet. Which sheet has which action: see
 * build/assets-preview/index.html.
 */
public enum Action {{
{constants};

    private final String row;

    Action(String row) {{
        this.row = row;
    }}

    /**
     * The row name in pack.json without the direction, e.g. "walk".
     */
    public String getRow() {{
        return row;
    }}
}}
"""
    return save_if_changed(ACTION_ENUM, code)


def build_sprites(config, pack):
    """
    Cuts every sheet in pack.json (all of them get a preview), packs the ones in the Sprite enum into sprites.atlas and
    writes the Action enum. Returns (all animations, {sheet: Sprite constant}) for the preview page.
    """
    print("Sprites")
    regions, animations, sheets = [], {}, {}
    for entry in config["sprites"]:
        duration = entry.get("duration", 100) / 1000
        play_mode = entry.get("playMode", "LOOP")
        for sheet_name, file in sprite_sources(entry):
            rows = cut_frames(load_image(pack, file), entry)
            # trim all frames of the sheet to one common box: smaller atlas, and every animation keeps the same anchor
            box = None
            for frames in rows.values():
                for frame in frames:
                    b = frame.getchannel("A").getbbox()
                    box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
            if box is None:
                warn(f"{file}: no visible frames for sheet '{sheet_name}' (check frame, offset and rowCount in pack.json)")
                continue
            fw, fh = entry["frame"]
            if sheet_name in sheets:
                raise SystemExit(f"Sheet '{sheet_name}' is defined twice in pack.json")
            # the frame's point that stands on the tile's middle: the frame's middle unless the sheet draws its
            # character elsewhere in the frame (e.g. low, the cow)
            anchor_x, anchor_y = entry.get("anchor", [fw / 2 if fw % 2 else fw // 2, fh / 2 if fh % 2 else fh // 2])
            sheets[sheet_name] = {"frameWidth": fw, "frameHeight": fh,
                                  "trimX": box[0], "trimY": fh - box[3],  # from the bottom-left, like libGDX
                                  "width": box[2] - box[0], "height": box[3] - box[1],
                                  "anchorX": anchor_x, "anchorY": fh - anchor_y}
            for row, frames in rows.items():
                name = f"{sheet_name}/{row}"
                if name in animations:
                    raise SystemExit(f"Animation '{name}' is defined twice in pack.json")
                for index, frame in enumerate(frames):
                    regions.append({"name": name, "index": index, "image": frame.crop(box)})
                row_duration = entry.get("durations", {}).get(row)  # a row slower or faster than the rest
                animations[name] = {"sheet": sheet_name, "frames": len(frames),
                                    "frameDuration": duration if row_duration is None else row_duration / 1000,
                                    "playMode": play_mode}

    used = used_sprites(sheets)
    packed_regions = [r for r in regions if animations[r["name"]]["sheet"] in used]
    packed = {name: a for name, a in animations.items() if a["sheet"] in used}
    page = pack_regions(packed_regions)
    changed = save_png_if_changed(GAME_SPRITES_DIR / (SPRITES_ATLAS + ".png"), page)
    changed += save_if_changed(GAME_SPRITES_DIR / (SPRITES_ATLAS + ".atlas"),
                               atlas_text(SPRITES_ATLAS + ".png", page, packed_regions))
    description = {"atlas": SPRITES_ATLAS + ".atlas", "packJsonSha1": source_hash(CONFIG_FILE),
                   "sheets": {name: sheets[name] for name in sorted(used)},
                   "animations": dict(sorted(packed.items()))}
    changed += save_if_changed(GAME_SPRITES_DIR / "animations.json", json.dumps(description, indent=2) + "\n")
    changed += write_action_enum(animations)
    print(f"  {len(sheets)} sheets, {len(animations)} animations in pack.json")
    print(f"  packed for the game (Sprite enum): {', '.join(sorted(used)) or 'nothing'} -> {len(packed)} animations, "
          f"{len(packed_regions)} frames, page {page.width}x{page.height}{'' if changed else ' (unchanged)'}")
    write_animation_previews(regions, animations, sheets)
    return animations, used


def write_preview_index(animations, used, ui):
    """
    build/assets-preview/index.html: every animation of the pack playing (the ones in the game marked), the UI pack's
    pieces and fonts, the levels, the terrain overlays and the warnings.
    """
    from html import escape
    by_sheet = {}
    for name, animation in animations.items():
        by_sheet.setdefault(animation["sheet"], []).append((name, animation))

    def images(folder):
        return sorted((PREVIEW_DIR / folder).glob("*.png")) if (PREVIEW_DIR / folder).exists() else []

    parts = ["<!doctype html><meta charset='utf-8'><title>Asset preview</title><style>",
             "body{font:14px system-ui,sans-serif;margin:16px;background:#b4b4b4;color:#111}",
             "a{color:#123c7a}code{background:#d6d6d6;padding:0 3px;border-radius:3px}",
             "h2{margin-top:32px}h3{margin:20px 0 6px;font-size:15px}",
             "img{image-rendering:pixelated;display:block}",
             ".grid{display:flex;flex-wrap:wrap;gap:10px}",
             ".card{background:#8fb07f;border-radius:6px;padding:6px;font-size:12px}",
             ".card span{display:block;color:#fff;margin-top:4px}",
             "nav a{margin-right:12px}pre{background:#d6d6d6;padding:8px;white-space:pre-wrap}",
             "</style><h1>Asset preview</h1>",
             "<nav><a href='#animations'>Animations</a><a href='#ui'>UI</a><a href='#maps'>Levels</a>",
             "<a href='#terrains'>Terrains</a><a href='#warnings'>Warnings</a></nav>",
             f"<h2 id='animations'>Animations ({len(animations)})</h2>",
             "<p>Every sheet in the pack. Only the ones listed in the game's <code>Sprite</code> enum "
             "(<code>core/.../resources/Sprite.java</code>) are packed for the game; add a line there to use another "
             "one. In the game: <code>resourcesService.getAnimation(Sprite.RABBIT, Action.WALK, Direction.LEFT)</code> "
             "for the row <code>walk_left</code>. Name rows (<code>row_03</code> → <code>eat</code>) in "
             "<code>tools/assets/pack.json</code>.</p>"]
    for sheet in sorted(by_sheet, key=lambda name: (name not in used, name)):
        status = (f" <small>in the game: <code>Sprite.{used[sheet]}</code></small>" if sheet in used
                  else " <small>(not in the game)</small>")
        parts.append(f"<h3>{escape(sheet)}{status}</h3><div class='grid'>")
        for name, animation in sorted(by_sheet[sheet]):
            gif = "animations/" + name.replace("/", "__") + ".gif"
            info = f"{animation['frames']} × {int(animation['frameDuration'] * 1000)} ms, {animation['playMode'].lower()}"
            parts.append(f"<div class='card'><img src='{gif}' alt=''><span>{escape(name)}<br>{info}</span></div>")
        parts.append("</div>")
    parts += ui_preview_html(ui)
    parts.append("<h2 id='maps'>Levels</h2>")
    for image in images("maps"):
        parts.append(f"<h3>{escape(image.stem)}</h3><img src='maps/{image.name}' alt=''>")
    parts.append("<h2 id='terrains'>Terrains</h2><p>Green dot: that edge/corner is covered by the terrain, red: it "
                 "isn't. 'fill' marks the plain tiles.</p>")
    for image in images("terrains"):
        parts.append(f"<h3>{escape(image.stem)}</h3><img src='terrains/{image.name}' alt=''>")
    parts.append(f"<h2 id='warnings'>Warnings ({len(warnings)})</h2>"
                 f"<pre>{escape(chr(10).join(warnings)) or 'none'}</pre>")
    (PREVIEW_DIR / "index.html").write_text("\n".join(parts) + "\n", encoding="utf-8")


def write_animation_previews(regions, animations, sheets, scale=4):
    by_name = {}
    for region in regions:
        by_name.setdefault(region["name"], []).append(region)
    folder = PREVIEW_DIR / "animations"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    for name, animation in animations.items():
        frames = [r["image"] for r in sorted(by_name[name], key=lambda r: r["index"])]
        w, h = frames[0].size
        images = []
        for frame in frames:
            background = Image.new("RGBA", (w, h), (120, 170, 110, 255))
            background.alpha_composite(frame)
            images.append(background.resize((w * scale, h * scale), Image.NEAREST).convert("P", palette=Image.ADAPTIVE))
        target = folder / (name.replace("/", "__") + ".gif")
        images[0].save(target, save_all=True, append_images=images[1:], loop=0,
                       duration=int(animation["frameDuration"] * 1000), disposal=2)


# ----------------------------------------------------------------------------------------------------------------------
# maps
# ----------------------------------------------------------------------------------------------------------------------

def layer_gids(data):
    """All gids of a tile layer's <data> (csv, base64, base64+zlib/gzip; also infinite maps' chunks)."""
    encoding, compression = data.get("encoding"), data.get("compression")
    parts = data.findall("chunk") or [data]
    gids = []
    for part in parts:
        if encoding == "csv":
            gids += [int(v) for v in part.text.replace("\n", "").split(",") if v.strip()]
        elif encoding == "base64":
            raw = base64.b64decode(part.text.strip())
            if compression == "zlib":
                raw = zlib.decompress(raw)
            elif compression == "gzip":
                raw = gzip.decompress(raw)
            elif compression:
                raise SystemExit(f"Layer compression '{compression}' isn't supported by libGDX: in Tiled use "
                                 f"Map > Map Properties > Tile Layer Format: CSV or Base64 (zlib)")
            gids += [int.from_bytes(raw[i:i + 4], "little") for i in range(0, len(raw), 4)]
        else:
            gids += [int(tile.get("gid", 0)) for tile in part.findall("tile")]
    return gids


def map_tilesets(map_path, root):
    """[(firstgid, tileset element from the .tsx)] in gid order."""
    result = []
    for element in root.findall("tileset"):
        firstgid = int(element.get("firstgid"))
        source = element.get("source")
        if source:
            tsx = (map_path.parent / source).resolve()
            if not tsx.exists():
                raise SystemExit(f"{map_path.name}: tileset {source} not found")
            result.append((firstgid, ET.parse(tsx).getroot()))
        else:
            raise SystemExit(f"{map_path.name}: tileset '{element.get('name')}' is embedded in the map. In Tiled, use the "
                             f"tilesets from assets-src/tilesets (Map → Add External Tileset) and remove this one.")
    return sorted(result, key=lambda t: t[0])


def used_tiles(map_path, root, tilesets):
    """{tileset name: set of local tile ids} used by the map, including all frames of animated tiles."""
    gids = []
    for layer in root.iter("layer"):
        gids += layer_gids(layer.find("data"))
    for obj in root.iter("object"):
        if obj.get("gid"):
            gids.append(int(obj.get("gid")))
    used = {}
    for gid in gids:
        gid &= ~FLIP_FLAGS
        if gid == 0:
            continue
        owner = None
        for firstgid, tileset in tilesets:
            if gid >= firstgid:
                owner = (firstgid, tileset)
        if owner is None:
            raise SystemExit(f"{map_path.name}: tile gid {gid} belongs to no tileset")
        firstgid, tileset = owner
        used.setdefault(tileset.get("name"), set()).add(gid - firstgid)
    for firstgid, tileset in tilesets:
        ids = used.get(tileset.get("name"))
        if not ids:
            continue
        for tile in tileset.findall("tile"):
            if int(tile.get("id")) in ids and tile.find("animation") is not None:
                ids.update(int(f.get("tileid")) for f in tile.find("animation").findall("frame"))
    return used


def game_map(map_path, root, tilesets, atlas_path):
    """
    A copy of the map for the game: tilesets embedded (no .tsx needed), without Wang sets, and with the 'atlas'
    property that libGDX's AtlasTmxMapLoader reads.
    """
    game_root = ET.fromstring(ET.tostring(root))
    properties = game_root.find("properties")
    if properties is None:
        properties = ET.Element("properties")
        game_root.insert(0, properties)
    for prop in properties.findall("property"):
        if prop.get("name") == "atlas":
            properties.remove(prop)
    ET.SubElement(properties, "property", {"name": "atlas", "value": atlas_path})
    for element in game_root.findall("tileset"):
        game_root.remove(element)
    position = list(game_root).index(properties) + 1
    for firstgid, tileset in tilesets:
        embedded = ET.Element("tileset", {k: v for k, v in tileset.attrib.items() if k not in ("version", "tiledversion")})
        embedded.set("firstgid", str(firstgid))
        for child in tileset:
            if child.tag == "image":
                # the game takes the pixels from the atlas; the path is for Tiled, if someone opens this copy
                image = ET.SubElement(embedded, "image", dict(child.attrib))
                sheet = TILESET_IMAGES_DIR / Path(child.get("source")).name
                image.set("source", os.path.relpath(sheet, GAME_MAPS_DIR).replace(os.sep, "/"))
            elif child.tag != "wangsets":
                embedded.append(child)
        game_root.insert(position, embedded)
        position += 1
    note = (f" Generated by tools/assets/build_assets.py from assets-src/maps/{map_path.name}: edit that one in Tiled."
            f" source-sha1: {source_hash(map_path)} ")
    return xml_text(game_root).replace("?>\n", "?>\n<!--" + note + "-->\n", 1)


def render_map(root, tilesets, tile_images, scale=2):
    """The visible tile layers drawn in order (first frame of animated tiles), as a quick look without Tiled."""
    width, height = int(root.get("width")), int(root.get("height"))
    tile_w, tile_h = int(root.get("tilewidth")), int(root.get("tileheight"))
    canvas = Image.new("RGBA", (width * tile_w, height * tile_h), (30, 30, 40, 255))
    for layer in root.iter("layer"):
        if layer.get("visible") == "0":
            continue
        for index, gid in enumerate(layer_gids(layer.find("data"))[:width * height]):
            gid &= ~FLIP_FLAGS
            if not gid:
                continue
            firstgid, tileset = max((t for t in tilesets if t[0] <= gid), key=lambda t: t[0])
            image = tile_images.get((tileset.get("name"), gid - firstgid))
            if image is not None:
                canvas.alpha_composite(image, ((index % width) * tile_w, (index // width) * tile_h))
    return canvas.resize((canvas.width * scale, canvas.height * scale), Image.NEAREST)


def build_maps(tilesets_by_name, pack_available):
    print("Maps")
    maps = sorted(SRC_MAPS_DIR.glob("*.tmx"))
    if not maps:
        print("  no maps in assets-src/maps")
        return
    regions, used_total = [], {}
    parsed = []
    for map_path in maps:
        root = ET.parse(map_path).getroot()
        if root.get("infinite") == "1":
            raise SystemExit(f"{map_path.name} is an infinite map; the game needs a fixed size. In Tiled: Map → Map "
                             f"Properties → untick Infinite.")
        tilesets = map_tilesets(map_path, root)
        for name, ids in used_tiles(map_path, root, tilesets).items():
            used_total.setdefault(name, set()).update(ids)
        parsed.append((map_path, root, tilesets))
    for name, ids in sorted(used_total.items()):
        image_path = TILESET_IMAGES_DIR / (name + ".png")
        if name in tilesets_by_name:
            tileset = tilesets_by_name[name]
            sheet, columns, size = tileset.image, tileset.columns, tileset.tile
        elif image_path.exists():
            tsx = ET.parse(TILESETS_DIR / (name + ".tsx")).getroot()
            sheet, columns, size = Image.open(image_path).convert("RGBA"), int(tsx.get("columns")), int(tsx.get("tilewidth"))
        else:
            raise SystemExit(f"The image of tileset '{name}' is missing: run the tool with the pack directory first")
        for tile_id in sorted(ids):
            x, y = (tile_id % columns) * size, (tile_id // columns) * size
            regions.append({"name": name, "index": tile_id, "image": sheet.crop((x, y, x + size, y + size))})
    page = pack_regions(regions, padding=2, extrude=1)
    save_png_if_changed(GAME_MAPS_DIR / (TILES_ATLAS + ".png"), page)
    save_if_changed(GAME_MAPS_DIR / (TILES_ATLAS + ".atlas"), atlas_text(TILES_ATLAS + ".png", page, regions))
    tile_images = {(r["name"], r["index"]): r["image"] for r in regions}
    for map_path, root, tilesets in parsed:
        save_if_changed(GAME_MAPS_DIR / map_path.name, game_map(map_path, root, tilesets, TILES_ATLAS + ".atlas"))
        save_png_if_changed(PREVIEW_DIR / "maps" / (map_path.stem + ".png"), render_map(root, tilesets, tile_images))
    stale = {p.name for p in GAME_MAPS_DIR.glob("*.tmx")} - {p.name for p in maps}
    for name in stale:
        (GAME_MAPS_DIR / name).unlink()
    print(f"  {len(maps)} maps, {len(regions)} different tiles used, page {page.width}x{page.height}"
          + (f", removed stale {sorted(stale)}" if stale else ""))


# ----------------------------------------------------------------------------------------------------------------------
# starter map
# ----------------------------------------------------------------------------------------------------------------------

def autotile(tileset, wangset_index, filled, width, height):
    """Picks, for every filled cell, the tile whose Wang id matches its 8 neighbours (what Tiled's terrain brush does)."""
    _, tiles, fills = tileset.wangsets[wangset_index]
    by_wang = {}
    for tile_id, wang in tiles:
        by_wang.setdefault(tuple(wang), tile_id)

    def at(x, y):
        return 0 <= x < width and 0 <= y < height and filled[y][x]

    grid = [[0] * width for _ in range(height)]
    for y in range(height):
        for x in range(width):
            if not filled[y][x]:
                continue
            t, b, l, r = at(x, y - 1), at(x, y + 1), at(x - 1, y), at(x + 1, y)
            wang = (t, t and r and at(x + 1, y - 1), r, b and r and at(x + 1, y + 1),
                    b, b and l and at(x - 1, y + 1), l, t and l and at(x - 1, y - 1))
            wang = tuple(int(v) for v in wang)
            grid[y][x] = by_wang.get(wang, fills[0]) + 1  # +1: local id -> gid with firstgid 1 (fixed below)
    return grid


def create_tiled_project():
    """assets-src/lightgame.tiled-project: open it in Tiled (File > Open Project) to see all maps and tilesets."""
    project = {"automappingRulesFile": "", "commands": [], "compatibilityVersion": 1100, "extensionsPath": "extensions",
               "folders": ["maps", "tilesets"], "properties": [], "propertyTypes": []}
    save_if_changed(SRC_DIR / "lightgame.tiled-project", json.dumps(project, indent=4) + "\n")


def create_starter_map(tilesets_by_name, config):
    """level1.tmx: a grass island in animated water, with a collision layer and the player's start. Only if no map exists."""
    if list(SRC_MAPS_DIR.glob("*.tmx")):
        return
    starter = config.get("starterMap")
    if not starter:
        return
    print("Starter map")
    width, height = 24, 16
    water = tilesets_by_name[starter["water"]]
    grass = tilesets_by_name[starter["grass"]]
    # island: a rounded rectangle with a bay
    filled = [[0] * width for _ in range(height)]
    for y in range(2, height - 2):
        for x in range(3, width - 3):
            corner = (x in (3, width - 4)) and (y in (2, height - 3))
            bay = 14 <= x <= 17 and y >= height - 6
            filled[y][x] = 0 if corner or bay else 1
    grass_first = 1 + water.count
    grass_cells = autotile(grass, 0, filled, width, height)
    ground = [[(gid - 1 + grass_first) if gid else 0 for gid in row] for row in grass_cells]
    water_gid = 1 + next(iter(water.animations), 0)
    collision_gid = water_gid
    layers = [
        ("water", [[water_gid] * width for _ in range(height)], {}),
        ("ground", ground, {}),
        ("collision", [[0 if filled[y][x] else collision_gid for x in range(width)] for y in range(height)],
         {"visible": "0", "opacity": "0.4"}),
    ]
    root = ET.Element("map", {"version": "1.10", "tiledversion": TILED_VERSION, "orientation": "orthogonal",
                              "renderorder": "right-down", "width": str(width), "height": str(height),
                              "tilewidth": str(config["tileSize"]), "tileheight": str(config["tileSize"]),
                              "infinite": "0", "nextlayerid": str(len(layers) + 2), "nextobjectid": "2"})
    properties = ET.SubElement(root, "properties")
    ET.SubElement(properties, "property", {"name": "ambientLight", "type": "float", "value": "1"})  # daylight
    ET.SubElement(root, "tileset", {"firstgid": "1", "source": f"../tilesets/{water.name}.tsx"})
    ET.SubElement(root, "tileset", {"firstgid": str(grass_first), "source": f"../tilesets/{grass.name}.tsx"})
    for index, (name, cells, extra) in enumerate(layers):
        layer = ET.SubElement(root, "layer", dict({"id": str(index + 1), "name": name,
                                                   "width": str(width), "height": str(height)}, **extra))
        data = ET.SubElement(layer, "data", {"encoding": "csv"})
        data.text = "\n" + ",\n".join(",".join(str(v) for v in row) for row in cells) + "\n"
    objects = ET.SubElement(root, "objectgroup", {"id": str(len(layers) + 1), "name": "objects"})
    tile = config["tileSize"]
    player = ET.SubElement(objects, "object", {"id": "1", "name": "PLAYER", "x": str(6 * tile + 4),
                                               "y": str(10 * tile + 4), "width": "8", "height": "8"})
    ET.SubElement(player, "ellipse")
    props = ET.SubElement(player, "properties")
    ET.SubElement(props, "property", {"name": "objectClass", "value": "PLAYER"})
    save_if_changed(SRC_MAPS_DIR / "level1.tmx", xml_text(root))
    print("  created assets-src/maps/level1.tmx")


# ----------------------------------------------------------------------------------------------------------------------
# UI pack (ui.json)
# ----------------------------------------------------------------------------------------------------------------------

def java_enum_values(path):
    """{value: constant} of an enum written like Sprite, CONSTANT("value"), e.g. {"dialog_box": "DIALOG_BOX"}."""
    if not path.exists():
        raise SystemExit(f"Missing {path.relative_to(ROOT)}")
    code = re.sub(r"//[^\n]*|/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
    values = {}
    for constant, value in re.findall(r"\b([A-Z][A-Z0-9_]*)\s*\(\s*\"([^\"]*)\"\s*\)", code):
        if value in values:
            raise SystemExit(f"{path.name}: '{value}' is listed twice ({values[value]} and {constant})")
        values[value] = constant
    return values


def unknown_name(enum_path, constant, name, names, what):
    close = difflib.get_close_matches(name, names, n=1)
    hint = f", did you mean '{close[0]}'?" if close else " (see build/assets-preview/index.html#ui)"
    return SystemExit(f"{enum_path.name}: {constant} names '{name}', which isn't {what} in ui.json{hint}")


def ui_sources(pack, entry):
    """[(sheet name, file)] of a ui.json entry: one file, or every file matching a glob (each named after its file)."""
    pattern = entry["file"]
    if not any(c in pattern for c in "*?["):
        return [(entry.get("name") or slug(pattern), pattern)]
    files = sorted(path.relative_to(pack).as_posix() for path in pack.glob(pattern))
    if not files:
        raise SystemExit(f"ui.json: nothing in the UI pack matches '{pattern}'")
    return [(entry.get("prefix", "") + slug(file), file) for file in files]


def shapes(image, gap=0):
    """
    Boxes of the separate shapes of an image (touching visible pixels, diagonals too), in reading order: top to bottom
    by line, left to right in a line. Shapes whose boxes overlap, or are closer than gap px, are one piece.
    """
    width, height = image.size
    alpha = image.getchannel("A").tobytes()
    seen = bytearray(width * height)
    boxes = []
    for start in range(width * height):
        if not alpha[start] or seen[start]:
            continue
        seen[start] = 1
        stack, x0, y0, x1, y1 = [start], width, height, 0, 0
        while stack:
            at = stack.pop()
            x, y = at % width, at // width
            x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x + 1), max(y1, y + 1)
            for ny in (y - 1, y, y + 1):
                for nx in (x - 1, x, x + 1):
                    if 0 <= nx < width and 0 <= ny < height:
                        n = ny * width + nx
                        if alpha[n] and not seen[n]:
                            seen[n] = 1
                            stack.append(n)
        boxes.append((x0, y0, x1, y1))
    joined = True
    while joined:
        joined = False
        for i, a in enumerate(boxes):
            for j in range(i + 1, len(boxes)):
                b = boxes[j]
                if a[0] - gap < b[2] and b[0] - gap < a[2] and a[1] - gap < b[3] and b[1] - gap < a[3]:
                    boxes[i] = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
                    del boxes[j]
                    joined = True
                    break
            if joined:
                break
    lines = []
    for box in sorted(boxes, key=lambda b: b[1]):
        if lines and box[1] < lines[-1][0]:
            lines[-1][1].append(box)
        else:
            lines.append([box[3], [box]])
    return [box for _, line in lines for box in sorted(line)]


def nine_patch_split(entry, short_name, piece, where):
    """[left, right, top, bottom] borders of a nine-patch piece, or None."""
    split = entry.get("split")
    if isinstance(split, dict):
        split = split.get(short_name)
    if split is None:
        return None
    left, right, top, bottom = split
    if left + right >= piece.width or top + bottom >= piece.height:
        raise SystemExit(f"ui.json: {where}: split {split} leaves nothing to stretch in a {piece.width}x{piece.height} piece")
    return split


def cut_ui(pack, entry):
    """
    Pieces of one ui.json entry, as atlas regions ({"name", "index", "image", "sheet", "split"}), and its animations
    ({name: {"frames", "frameDuration", "playMode"}}). Animation frames share one trim box, so they don't jump.
    """
    pieces, animations = [], {}
    for sheet, file in ui_sources(pack, entry):
        image = load_image(pack, file)
        if entry.get("rotate"):
            image = image.rotate(entry["rotate"], expand=True)  # counter-clockwise, before cutting
        if "animation" in entry:
            if "frame" not in entry:
                raise SystemExit(f"ui.json: {file}: an animation needs a 'frame' grid")
            rows = cut_frames(image, dict(entry, file=file))
            box = None
            for frame in (f for frames in rows.values() for f in frames):
                b = frame.getchannel("A").getbbox()
                box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
            one_row = len(rows) == 1 and entry.get("rows", "auto") == "auto"
            for row, frames in rows.items():
                name = sheet if one_row else f"{sheet}/{row}"
                for index, frame in enumerate(frames):
                    pieces.append({"name": name, "index": index, "image": frame.crop(box), "sheet": sheet})
                animations[name] = {"frames": len(frames),
                                    "frameDuration": entry["animation"].get("duration", 100) / 1000,
                                    "playMode": entry["animation"].get("playMode", "LOOP")}
            continue
        if "frame" in entry:
            fw, fh = entry["frame"]
            ox, oy = entry.get("offset", [0, 0])
            columns, rows = (image.width - ox) // fw, (image.height - oy) // fh
            # a few cells of a big sheet: 'columns' and 'rowCount' limit the grid, as for animations
            columns, rows = min(columns, entry.get("columns", columns)), min(rows, entry.get("rowCount", rows))
            boxes = [(ox + c * fw, oy + r * fh, ox + (c + 1) * fw, oy + (r + 1) * fh)
                     for r in range(rows) for c in range(columns)]
        elif entry.get("pieces") == "auto":
            boxes = shapes(image, entry.get("gap", 0))
        else:
            boxes = None  # the whole image is one piece
        names = {int(number): name for number, name in entry.get("names", {}).items()}
        for number, box in enumerate(boxes or [(0, 0, image.width, image.height)]):
            visible = image.crop(box)
            trim = visible.getchannel("A").getbbox()
            if trim is None:
                continue  # an empty grid cell
            piece = visible.crop(trim)
            short = names.get(number, f"{number:0{len(str(len(boxes) - 1))}d}" if boxes else "")
            name = f"{sheet}/{short}" if boxes else sheet
            pieces.append({"name": name, "index": 0, "image": piece, "sheet": sheet,
                           "split": nine_patch_split(entry, short or sheet, piece, f"{file} ({name})")})
        for number in names:
            if not boxes or number >= len(boxes):
                warn(f"ui.json: {file}: 'names' has {number}, but there's no such piece")
    return pieces, animations


def native_font_size(path):
    """The smallest size at which a pixel font's edges are sharp (no grey pixels): one font pixel per screen pixel."""
    for size in range(4, 65):
        mask = ImageFont.truetype(str(path), size).getmask("Hello ABC xyz 0123", mode="L")
        if set(bytes(mask)) <= {0, 255}:
            return size
    raise SystemExit(f"{path.name}: no size draws it with sharp edges; give it a 'size' in ui.json")


def polish_glyph(char, base):
    """The Polish letter: the glyph of the pack's letter with its mark, as wide as that letter for the ones after it."""
    (corner_x, corner_y), pixels = POLISH_MARKS[POLISH_LETTERS[char]]
    width, height = base["width"], base["height"]
    ink = {(x, y) for x in range(width) for y in range(height) if base["image"].getpixel((x, y))[3]}
    ink |= {(int(width * corner_x) + x, height * corner_y + y) for x, y in pixels}
    left, top = min(x for x, _ in ink), min(y for _, y in ink)
    size = (max(x for x, _ in ink) - left + 1, max(y for _, y in ink) - top + 1)
    image = Image.new("RGBA", size, (255, 255, 255, 0))
    for x, y in ink:
        image.putpixel((x - left, y - top), (255, 255, 255, 255))
    return {**base, "name": char, "char": char, "image": image, "width": size[0], "height": size[1],
            "xoffset": base["xoffset"] + left, "yoffset": base["yoffset"] + top}


def build_font(pack, entry):
    """
    A libGDX bitmap font (AngelCode .fnt text + one page) from a TTF of the UI pack, at its pixel size. Glyphs are white
    (libGDX tints them with the label's colour). Returns (fnt text, page, size, glyph regions).
    """
    path = pack / entry["file"]
    if not path.exists():
        raise SystemExit(f"Missing in the UI pack: {entry['file']} (fix tools/assets/ui.json)")
    size = entry.get("size") or native_font_size(path)
    font = ImageFont.truetype(str(path), size)
    ascent, descent = font.getmetrics()
    missing = bytes(font.getmask("", mode="L"))  # what the font draws for a letter it doesn't have
    glyphs = []
    for char in FONT_CHARS:
        mask = font.getmask(char, mode="L")
        if char != " " and bytes(mask) == missing:
            continue
        x0, y0, _, _ = font.getbbox(char)
        width, height = mask.size
        image = Image.new("RGBA", (max(width, 1), max(height, 1)), (255, 255, 255, 0))
        if width and height:
            image.putalpha(Image.frombytes("L", (width, height), bytes(mask)).point(lambda v: 255 if v >= 128 else 0))
        glyphs.append({"name": char, "index": 0, "image": image, "char": char, "width": width, "height": height,
                       "xoffset": x0, "yoffset": y0, "advance": round(font.getlength(char))})
    if entry.get("polish"):
        by_char = {g["char"]: g for g in glyphs}
        glyphs += [polish_glyph(char, by_char[base]) for char, base in POLISH_BASES.items()]
    page = pack_regions(glyphs, padding=1)
    name = entry["name"]
    lines = [f'info face="{name}" size={size} bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=0 aa=1 '
             f'padding=0,0,0,0 spacing=1,1',
             f"common lineHeight={ascent + descent} base={ascent} scaleW={page.width} scaleH={page.height} pages=1 "
             f"packed=0",
             f'page id=0 file="{name}.png"',
             f"chars count={len(glyphs)}"]
    for g in glyphs:
        lines.append(f"char id={ord(g['char'])} x={g['x']} y={g['y']} width={g['width']} height={g['height']} "
                     f"xoffset={g['xoffset']} yoffset={g['yoffset']} xadvance={g['advance']} page=0 chnl=15")
    if entry.get("polish"):
        # libGDX's own sums of the letters (ascent, descent, down, cap height, line height, space, x height), but without
        # the Polish marks: else every text in the game would move up for the tails of ą and ę
        cap, line_height = by_char["H"]["height"], ascent + descent
        below = min(ascent - g["yoffset"] - g["height"] for g in by_char.values() if g["width"])
        lines.append("kernings count=0")  # libGDX looks for the metrics only after this
        lines.append(f"metrics ascent={ascent - cap} descent={below} down={-line_height} capHeight={cap} "
                     f"lineHeight={line_height} spaceXAdvance={by_char[' ']['advance']} xHeight={by_char['x']['height']}")
    note = f"generated by tools/assets/build_assets.py from the Sprout Lands UI pack: {entry['file']}"
    return "\n".join(lines) + "\n", page, size, glyphs, note


def font_sample(glyphs, text, scale=3):
    """The text drawn with the generated glyphs (what the game will show), for the preview page."""
    by_char = {g["char"]: g for g in glyphs}
    height = max(g["yoffset"] + g["height"] for g in glyphs) + 2
    width = sum(by_char[c]["advance"] for c in text if c in by_char) + 4
    canvas = Image.new("RGBA", (width, height), (240, 236, 220, 255))
    x = 2
    for char in text:
        g = by_char.get(char)
        if g is None:
            continue
        if g["width"]:
            ink = Image.new("RGBA", g["image"].size, (60, 40, 30, 255))
            canvas.paste(ink, (x + g["xoffset"], 1 + g["yoffset"]), g["image"])
        x += g["advance"]
    return canvas.resize((width * scale, height * scale), Image.NEAREST)


def stretched(piece, split, scale=3):
    """A nine-patch piece stretched to about twice its size, as the game draws it (borders keep their size)."""
    left, right, top, bottom = split
    w, h = piece.size
    tw, th = w * 2, h * 2
    out = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    xs = [(0, left, 0, left), (left, w - right, left, tw - right), (w - right, w, tw - right, tw)]
    ys = [(0, top, 0, top), (top, h - bottom, top, th - bottom), (h - bottom, h, th - bottom, th)]
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in ys:
            if sx1 > sx0 and sy1 > sy0 and dx1 > dx0 and dy1 > dy0:
                out.paste(piece.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.NEAREST), (dx0, dy0))
    return out.resize((tw * scale, th * scale), Image.NEAREST)


def build_ui(pack):
    """
    Cuts every sheet of ui.json (all of them get a preview), packs the pieces listed in the UiImage enum into ui.atlas
    and makes the fonts listed in the UiFont enum. Returns what the preview page shows.
    """
    print("UI")
    config = json.loads(UI_CONFIG_FILE.read_text(encoding="utf-8"))
    pieces, animations, known = [], {}, set()
    for entry in config["images"]:
        known.update(file for _, file in ui_sources(pack, entry))
        entry_pieces, entry_animations = cut_ui(pack, entry)
        pieces += entry_pieces
        animations.update(entry_animations)
    by_name = {}
    for piece in pieces:
        by_name.setdefault(piece["name"], []).append(piece)
    for name, group in by_name.items():
        if len(group) > 1 and name not in animations or len({p["sheet"] for p in group}) > 1:
            raise SystemExit(f"ui.json: two pieces are called '{name}' (give one of the sheets another 'name')")
    known.update(font["file"] for font in config["fonts"])
    for relative in unknown_files(pack, known, config.get("ignore", []), (".png", ".ttf")):
        warn(f"not in ui.json (add it to 'images', 'fonts' or 'ignore'): {relative}")

    used = java_enum_values(UI_IMAGE_ENUM)
    for name, constant in used.items():
        if name not in by_name:
            raise unknown_name(UI_IMAGE_ENUM, constant, name, by_name, "a piece")
    packed = [piece for piece in pieces if piece["name"] in used]
    page = pack_regions(packed)
    save_png_if_changed(GAME_UI_DIR / (UI_ATLAS + ".png"), page)
    save_if_changed(GAME_UI_DIR / (UI_ATLAS + ".atlas"), atlas_text(UI_ATLAS + ".png", page, packed))
    images = {}
    for name in sorted(used):
        images[name] = dict(animations.get(name, {"frames": 1}))
        if by_name[name][0].get("split"):
            images[name]["split"] = by_name[name][0]["split"]

    fonts_used = java_enum_values(UI_FONT_ENUM)
    font_names = [font["name"] for font in config["fonts"]]
    for name, constant in fonts_used.items():
        if name not in font_names:
            raise unknown_name(UI_FONT_ENUM, constant, name, font_names, "a font")
    fonts, samples = {}, {}
    fonts_dir = GAME_UI_DIR / "fonts"
    for entry in config["fonts"]:
        fnt, font_page, size, glyphs, note = build_font(pack, entry)
        samples[entry["name"]] = (font_sample(glyphs, "The quick brown fox jumps over the lazy dog. 0123456789!?"), size)
        if entry["name"] in fonts_used:
            save_if_changed(fonts_dir / (entry["name"] + ".fnt"), fnt)
            save_png_if_changed(fonts_dir / (entry["name"] + ".png"), font_page)
            fonts[entry["name"]] = {"file": f"fonts/{entry['name']}.fnt", "size": size, "source": note}
    for stale in fonts_dir.glob("*") if fonts_dir.exists() else []:
        if stale.stem not in fonts:
            stale.unlink()
    description = {"atlas": UI_ATLAS + ".atlas", "uiJsonSha1": source_hash(UI_CONFIG_FILE), "images": images,
                   "fonts": dict(sorted(fonts.items()))}
    save_if_changed(GAME_UI_DIR / "ui.json", json.dumps(description, indent=2) + "\n")
    print(f"  {len(by_name)} pieces and animations in ui.json, {len(config['fonts'])} fonts")
    print(f"  packed for the game (UiImage, UiFont): {len(used)} pieces, page {page.width}x{page.height}; "
          f"fonts: {', '.join(sorted(fonts)) or 'none'}")
    write_ui_previews(by_name, animations, samples)
    return {"by_name": by_name, "animations": animations, "used": used, "fonts_used": fonts_used, "samples": samples}


def write_ui_previews(by_name, animations, samples, scale=2):
    """build/assets-preview/ui: every UI piece (nine-patches also stretched), animation and font sample."""
    folder = PREVIEW_DIR / "ui"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    for name, group in by_name.items():
        file = folder / name.replace("/", "__")
        frames = [p["image"] for p in sorted(group, key=lambda p: p["index"])]
        w, h = frames[0].size
        if name in animations:
            gif = [Image.new("RGBA", (w, h), (232, 222, 196, 255)) for _ in frames]
            for background, frame in zip(gif, frames):
                background.alpha_composite(frame)
            gif = [g.resize((w * scale, h * scale), Image.NEAREST).convert("P", palette=Image.ADAPTIVE) for g in gif]
            gif[0].save(file.with_suffix(".gif"), save_all=True, append_images=gif[1:], loop=0,
                        duration=int(animations[name]["frameDuration"] * 1000), disposal=2)
            continue
        frames[0].resize((w * scale, h * scale), Image.NEAREST).save(file.with_suffix(".png"))
        if group[0].get("split"):
            stretched(frames[0], group[0]["split"], scale).save(folder / (file.name + "__stretched.png"))
    for name, (sample, _) in samples.items():
        sample.save(folder / f"font__{name}.png")


def ui_preview_html(ui):
    """The UI section of the preview page."""
    from html import escape
    by_sheet = {}
    for name, group in ui["by_name"].items():
        by_sheet.setdefault(group[0]["sheet"], []).append(name)
    parts = [f"<h2 id='ui'>UI pack ({len(ui['by_name'])} pieces and animations)</h2>",
             "<p>Everything in <code>tools/assets/ui.json</code> (the UI pack), by sheet. Only what the game's "
             "<code>UiImage</code> enum (<code>core/.../resources/UiImage.java</code>) lists is packed: add a line "
             "with a piece's name, e.g. <code>DIALOG_BOX(\"dialog_box\")</code>, and run the tool. In the game: "
             "<code>resourcesService.getUiImage(UiImage.X)</code>, <code>getUiNinePatch</code> for nine-patches "
             "(shown stretched), <code>getUiAnimation</code> for animations. Rename pieces with <code>names</code> in "
             "ui.json.</p>",
             "<h3>Fonts</h3><p>Listed in <code>UiFont</code> → <code>resourcesService.getFont(UiFont.X)</code>.</p>"]
    for name, (_, size) in sorted(ui["samples"].items()):
        status = f"in the game: <code>UiFont.{ui['fonts_used'][name]}</code>" if name in ui["fonts_used"] else "not in the game"
        parts.append(f"<div class='card'><img src='ui/font__{name}.png' alt=''><span>{escape(name)} ({size} px) "
                     f"<small>{status}</small></span></div>")
    for sheet in sorted(by_sheet):
        parts.append(f"<h3>{escape(sheet)}</h3><div class='grid'>")
        for name in sorted(by_sheet[sheet]):
            file = name.replace("/", "__")
            group = ui["by_name"][name]
            image = f"ui/{file}.gif" if name in ui["animations"] else f"ui/{file}.png"
            extra = f"<img src='ui/{file}__stretched.png' alt=''>" if group[0].get("split") else ""
            info = (f"<br>{len(group)} frames" if name in ui["animations"] else "") + \
                   (f"<br>nine-patch {group[0]['split']}" if group[0].get("split") else "")
            used = f"<br><b>UiImage.{ui['used'][name]}</b>" if name in ui["used"] else ""
            parts.append(f"<div class='card'><img src='{image}' alt=''>{extra}<span>{escape(name)}{info}{used}</span></div>")
        parts.append("</div>")
    return parts


# ----------------------------------------------------------------------------------------------------------------------
# pack check
# ----------------------------------------------------------------------------------------------------------------------

def check_pack_coverage(config, pack):
    """Every image in the pack should be a tileset, a sprite sheet, or ignored on purpose."""
    known = {e["file"] for e in config["tilesets"]}
    for entry in config["sprites"]:
        known.update(file for _, file in sprite_sources(entry))
    for relative in unknown_files(pack, known, config.get("ignore", []), (".png",)):
        warn(f"not in pack.json (add it as a tileset, a sprite sheet or to 'ignore'): {relative}")


def unknown_files(pack, known, ignored, suffixes):
    """Files of the pack (with these suffixes) that the config neither uses nor ignores."""
    unknown = []
    for path in sorted(pack.rglob("*")):
        if path.suffix.lower() not in suffixes:
            continue
        relative = path.relative_to(pack).as_posix()
        if relative in known or any(Path(relative).match(pattern) or relative.startswith(pattern) for pattern in ignored):
            continue
        unknown.append(relative)
    return unknown


# ----------------------------------------------------------------------------------------------------------------------

def find_ui_pack(given):
    """The UI pack: given, remembered from the last run, or next to this tool (tools/assets/*UI Pack*)."""
    usage = 'python3 tools/assets/build_assets.py --ui "/path/to/Sprout Lands - UI Pack - Premium pack"'
    if given:
        pack = Path(given)
    elif UI_PACK_PATH_FILE.exists():
        pack = Path(UI_PACK_PATH_FILE.read_text(encoding="utf-8").strip())
        if not pack.is_dir():
            sys.exit(f"The UI pack isn't at {pack} any more (remembered from the last run). Give its directory: {usage}")
    else:
        found = sorted(path for path in TOOL_DIR.glob("*UI Pack*") if path.is_dir())
        if not found:
            sys.exit(f"Where is the Sprout Lands UI pack? Give its directory once (it's remembered): {usage}")
        pack = found[0]
    if not pack.is_dir():
        sys.exit(f"Not a directory: {pack}. Give the UI pack's root directory: {usage}")
    UI_PACK_PATH_FILE.write_text(str(pack.resolve()) + "\n", encoding="utf-8")
    return pack


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pack", nargs="?", help="the pack's root directory (remembered for next time)")
    parser.add_argument("--ui", help="the UI pack's root directory (remembered for next time)")
    args = parser.parse_args()

    config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    usage = 'python3 tools/assets/build_assets.py "/path/to/pack"'
    pack = Path(args.pack) if args.pack else None
    if pack is None and PACK_PATH_FILE.exists():
        pack = Path(PACK_PATH_FILE.read_text(encoding="utf-8").strip())
        if not pack.is_dir():
            sys.exit(f"The pack isn't at {pack} any more (remembered from the last run). Give its directory: {usage}")
    if pack is None:
        sys.exit(f"Where is the Sprout Lands pack? Give its directory once (it's remembered): {usage}")
    if not pack.is_dir():
        sys.exit(f"Not a directory: {pack}. Give the pack's root directory: {usage}")
    PACK_PATH_FILE.write_text(str(pack.resolve()) + "\n", encoding="utf-8")
    print(f"Pack: {pack}")
    ui_pack = find_ui_pack(args.ui)
    print(f"UI pack: {ui_pack}")
    check_pack_coverage(config, pack)
    tilesets = build_tilesets(config, pack)
    animations, used = build_sprites(config, pack)
    ui = build_ui(ui_pack)
    create_tiled_project()
    create_starter_map(tilesets, config)
    build_maps(tilesets, pack_available=True)

    report = PREVIEW_DIR / "report.txt"
    report.write_text("\n".join(warnings) + "\n" if warnings else "no warnings\n", encoding="utf-8")
    write_preview_index(animations, used, ui)
    print(f"Done. {len(warnings)} warnings. Open {(PREVIEW_DIR / 'index.html').relative_to(ROOT)} in a browser.")


if __name__ == "__main__":
    main()
