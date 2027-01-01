# Asset pipeline

`build_assets.py` turns the **Sprout Lands** packs (sprites and UI) into Tiled tilesets, game atlases and fonts. Run it whenever the pack
changes, or after editing a level in Tiled.

```sh
pip3 install pillow                                   # once
python3 tools/assets/scythe_animation.py               # once per pack copy: the rabbit's scythe swing (see below)
python3 tools/assets/net_icon.py                       # once per pack copy: the fishing net's icon (see below)
python3 tools/assets/houses.py                         # once per pack copy: our own village houses (see below; needs numpy)
python3 tools/assets/player.py                         # once per copy of both packs, after scythe_animation.py: the player (see below; needs numpy)
python3 tools/assets/villagers.py                      # once per copy of both packs: the villagers (see below; needs numpy)
python3 tools/assets/hand_pointer.py                   # once per UI pack copy: the hand pointer (see below)
python3 tools/assets/swap_icon.py                      # once per UI pack copy: the swap icon (see below)
python3 tools/assets/day_clock_arrows.py               # once per UI pack copy: the day clock's steepest arrows (see below)
python3 tools/assets/dream_bubble.py                   # once per UI pack copy: the dream bubble (see below)
python3 tools/assets/portraits.py                      # once per UI pack copy: the talking animals' faces (see below)
python3 tools/assets/wave_hand.py                      # once per UI pack copy: the waving hand (see below)
python3 tools/assets/quest_icons.py                    # once per UI pack copy: the quest row's red X and arrow (see below)
python3 tools/assets/build_assets.py "tools/assets/Sprout Lands - Sprites - premium pack"   # first run
python3 tools/assets/build_assets.py                  # same packs as last time
python3 tools/assets/build_assets.py --ui "/path/to/Sprout Lands - UI Pack - Premium pack"   # if it isn't in tools/assets
```

The tool isn't part of the Gradle build: the game uses its committed output, so building never needs the pack or
Python.

**Village houses** come from the early-access Village pack, copied into the sprites pack folder as
`Village pack/houses/`: a tileset per sheet for Tiled (`small_house`, `small_huts`, `brick_houses`, each also
`_with_door`, `_with_grass`, `_with_door_grass`; the small house also in a `_light` version; their `_shadow`s; and
`wooden_door`). Each house sheet holds nine houses (64×64, 4×4 tiles), the brick one three (96×80, 6×5 tiles). The
door's opening (8 frames of 48×48) is also a sprite sheet, `wooden_door` (row `open`), not packed for the game until
the `Sprite` enum lists it.

**Our own houses** aren't in any pack: `houses.py` draws thirteen, 80×80 each (5×5 tiles), in the packs' palette (none of
their pixels, so these may be committed): a rabbit's, a mushroom, a fisher's, a burrow, a tree, a stump, a cave, three
thatched ones and three shops (bread, carrots, cakes). It saves them in the sprites pack folder as `Village pack/own
houses/Houses.png`, five in a row, which `pack.json` reads as the tileset `village_houses`, and each on its own in
`single/` there and in `assets-src/houses/` (committed). A new house goes at the end of `HOUSES`: maps remember the
tiles by their place on the sheet. The script also draws a **barn**, 80×64 (5×4 tiles, `Barn.png`, the tileset
`village_barn`), its door in the middle column.

**The villagers** who live in our own houses aren't in any pack either: `villagers.py` draws twelve animals in clothes
(`VILLAGERS` lists them, each with its house), also only in the packs' palette. Each has a sheet `villager_<name>` with
the row `idle` (8 frames of 32×32), a smaller one, `villager_<name>_small` (the same pictures without some rows and
columns of pixels, `SMALL`; only the hedgehog's is drawn anew), and the UI pieces `villager_<name>/calm`, `/happy`,
`/sad` and `/surprised` (32×32). The small ones are for the game, the big ones are kept for story pictures. They are
saved in both pack folders and in `assets-src/villagers/` (committed), and aren't packed for the game until the `Sprite`
and `UiImage` enums list them.

**The frog** comes from the early-access "Plant update 2" (Sprout Sorry pack), its two sheets copied into the sprites
pack folder as `Sprout Sorry pack/Plant update 2/frog/` (`frog_spritesheet.png` green, `frog_spritesheet2.png` pale
green): the sheets `frog` and `frog_pale`, rows `idle`, `blink`, `croak`, `hop`, `tongue` and `swim`, 16×16. Its
rows play at speeds of their own (`pack.json`'s `durations`: the hop and the tongue quick, the blink and the swim
slow).

**Fishing** uses the Ocean Pack, copied into the sprites pack folder as `Ocean Pack/`: the rabbit fishing (`fishing
animation side.png`, its rows 1-4 as `cast_left`, `wait_left`, `bite_left`, `pull_left`; a sheet of its own,
`rabbit_fishing`, because its frames are cut to another box than the rabbit's), the bobber and its splashes
(`fishing_bobber`), the rod's icon (`fishing_rod_2.png`), the leaping fish (`mediuml fish.png`, unused since the fishing game changed) and the fish
(`Fish Sprites.png`: its first row, `caught`, the caught fish and some in the fishing game; its fourth, `swim`, for the
clownfish). The other Ocean Pack files are ignored for now.

**The player** is the packs' rabbit, a little bigger and richer, to fit the villagers. `player.py` makes it from the packs'
sheets, every frame: on the map each gets three more rows and two more columns (one from the side), then details (a
nose, a mouth, cheeks, shade on the fur, folds on the kerchief, a shiny bell); tools keep their size and move with the
paw. The face's emotes keep their size (32×32) and get the same details. Saved as `Characters/Player.png`,
`Ocean Pack/Player fishing.png` and `Emotes/Player emotes.png` in the pack folders only, never committed: they are made
from the packs' pictures.

**The scythe swing** isn't in the pack. `scythe_animation.py` makes it from the rabbit's `chop_down` row: the axe taken
out (its four colours appear nowhere else on the rabbit) and a scythe drawn where it was held, a longer handle and a
curved blade hooking the way each frame needs. It saves a copy of `Characters/Premium Charakter Spritesheet.png` with
that row added (`scythe_down`, row 24) as `... with scythe.png` in the pack folder, which `pack.json` reads for the
rabbit (the original is ignored). It also draws the scythe's item icon, `Objects/Items/scythe icon.png` (16x16, the
upright handle on the right and a long blade sweeping left and down from its top, in the palette and light outline of
`tools and meterials.png`), read as
the sheet `scythe_icon`. Like the pack, neither file is committed: only the atlas made from them.

**The fishing net's icon** (on the fishing game's lane buttons) isn't in the pack either. `net_icon.py` draws it,
16x16 in the same palette and outline: a long handle from the bottom left, the hoop at its top right seen a little
from the side, and the net's bag hanging from it, its mesh see-through. It saves `Objects/Items/fishing net icon.png` in the pack folder, read as
the sheet `fishing_net_icon` (not committed either).

**The hand pointer** (the bite's "tap now!") isn't in the UI pack either, which has only arrows and cat paws for
cursors. `hand_pointer.py` draws one, 16x16 in the palette and dark outline of the pack's mouse cursors: the index
finger straight up, three folded fingers, the thumb out to the left. It saves `UI Sprites/Mouse sprites/Hand pointing
Mouse icon.png` in the UI pack folder, where `ui.json`'s mouse cursors entry picks it up as
`mouse_hand_pointing_mouse_icon` (`UiImage.HAND_POINTING`; not committed either).

**The swap icon** (between the two items on the wide tool button) isn't in the UI pack either: its icons have single
arrows only. `swap_icon.py` draws one, 16x16 in the white and light brown outline of the pack's icons (like the
question mark): an arrow to the right over an arrow to the left. It saves `UI Sprites/Icons/Swap icon.png` in the UI
pack folder, which `ui.json` reads as `icons_swap` (`UiImage.SWAP_ICON`; not committed either).

**The dream bubble** (what a sleeping animal dreams about) isn't in the UI pack either: its bubbles are for talking,
with a pointer. `dream_bubble.py` draws a cloud (overlapping circles) with two little circles trailing down to the
sleeper's head, 40x34, in the grey speech bubble's palette (outline, light rim, fill, shadow). It saves
`UI Sprites/Dialouge UI/Dream bubble.png` in the UI pack folder, which `ui.json` reads as `dream_bubble`
(`UiImage.DREAM_BUBBLE`; not committed either).

**The quest row's red X and arrow** (`ui.hud.QuestPanel`) aren't in the UI pack either: its X comes in white, beige
and brown, and its arrows have a gap between shaft and head. `quest_icons.py` recolours the pack's X (icon 197) red
with a dark red outline, and draws an arrow to the right in one piece, white with the pack's beige outline. It saves
`UI Sprites/Icons/Red close.png` and `UI Sprites/Icons/Quest arrow.png` in the UI pack folder, which `ui.json` reads
as `close_red` and `quest_arrow` (`UiImage.RED_CLOSE_ICON`, `QUEST_ARROW`; not committed either).

**The faces of the animals that talk** (`ui.hud.DialogView`) aren't in the UI pack either, which has portraits of Teemo
only. `portraits.py` draws a cow, a chicken and a chick, 32x32 each, in the way of Teemo's emotes. It saves
`UI Sprites/Dialouge UI/Portraits.png` in the UI pack folder, which `ui.json` reads as `portraits/cow`,
`portraits/chicken` and `portraits/chick` (`UiImage.COW_PORTRAIT`...; not committed either).

**The waving hand**, the goodbye of the talks in pictures, isn't in the UI pack either (it has thumbs up and down).
`wave_hand.py` draws it, 32x32, in the colours of the pack's thumbs. It saves `emojis/Wave hand.png` in the UI pack
folder, which `ui.json` reads as `emojis/bye` (`UiImage.EMOJI_BYE`; not committed either).

**The day clock's steepest arrows** (nearly straight up and down, 80°) aren't in the UI pack either: the arrows next to
its weather frame go from about 50° up to 50° down. `day_clock_arrows.py` turns the pack's straight-right arrow up (and
down) and shears it, each row of pixels a little to the right towards the tip (3 pixels over 16 rows, about 10°), so
its pixels stay crisp. It saves `Day clock arrow up.png` and `Day clock arrow down.png` next to `Weather_UI.png` in the
UI pack folder, which `ui.json` reads as `day_clock_arrow_up` and `day_clock_arrow_down` (not committed either).

If you forget to run the tool after saving a level or editing `pack.json`, `./gradlew e2e:test` fails
(`AssetsUpToDateTest`): the generated files record the SHA-1 of their sources.

## What it makes

| Where | What | Git |
|---|---|---|
| `assets-src/tilesets/*.tsx` | One Tiled tileset per sheet, 16×16, with terrains (Wang sets) and animated tiles | committed |
| `assets-src/tilesets/images/` | Copies of the pack's sheets (Tiled shows them) | **ignored** (license) |
| `assets-src/maps/*.tmx` | Your levels. `level1.tmx` is created once if there's no level yet | committed |
| `assets-src/lightgame.tiled-project` | Tiled project with the maps and tilesets folders | committed |
| `android/assets/maps/` | Game copies of the levels + `tiles.atlas`: **only the tiles the levels use** | committed |
| `android/assets/sprites/` | `sprites.atlas` with **only the sheets in the game's `Sprite` enum**, `animations.json` | committed |
| `android/assets/ui-pack/` | `ui.atlas` with **only the UI pieces in the game's `UiImage` enum**, bitmap fonts of `UiFont`, `ui.json` | committed |
| `core/.../resources/Action.java` | Enum of the actions named in `pack.json` (`WALK`, `IDLE`, `OPEN`...) | committed |
| `build/assets-preview/` | `index.html` (open in a browser): every animation of the pack playing, every UI piece and font, the levels, terrain overlays, warnings | ignored |

Generated files are rewritten only when they change. Don't edit `.tsx` files by hand; change `pack.json` and run the
tool again.

## Making levels in Tiled

1. In Tiled: *File → Open Project* → `assets-src/lightgame.tiled-project` (the Project panel lists all maps and
   tilesets), then open `maps/level1.tmx`, or create a new map there (orthogonal, 16×16 tiles, fixed size).
   Edit the maps in `assets-src/maps/`, never the generated copies in `android/assets/maps/`.
2. Add tilesets from `assets-src/tilesets/` (*Map → Add External Tileset*).
3. Paint with the **Terrain Brush** (the Terrains panel): grass, soil, stone, bushes, tilled dirt... pick the right
   edges and corners by themselves. Plain fill tiles come with rare variations (flowers, tufts).
4. Layers, from the bottom: any number of tile layers (water, ground, decorations...) are drawn on top of each other.
   Two layer names mean something to the game:
   - `collision`: cells with any tile here can't be walked on (the layer is never drawn: keep it hidden);
   - `walls`: like `collision`, and it also blocks light. It is drawn if visible.
5. The `objects` layer holds the player and other objects: an **ellipse** with a string property `objectClass`
   (`PLAYER`, `CHEST`, `COW`, `FIELD`, `CHICKEN`, `CHICKEN_BABY`, `GRASS`, `DOOR`, `FISHING_SPOT`, `LIGHT`, `DOG`, `SPRITE`), as in `android/assets/map.tmx`. A `COW` may have a string
   property `favouriteDish`: its favourite crop (one of `CORN`, `CARROT`, `TOMATO`, `PUMPKIN`, `CUCUMBER`; of a list,
   the first), a carrot without it; chickens like corn. A `COW`, `CHICKEN` or `CHICKEN_BABY` may have a string property
   `quests`: the names of its quests in `QuestBook`, comma-separated (e.g. `giveMilk`). A `CHEST` holds one crop, picked at random. A `FIELD` grows one crop, its string property `cropType` (one
   of the names above; `CARROT` without it). A `GRASS` puts grass on its tile, grown as far as its property `phase`
   says: `1` a tuft, `2` two tufts, `3` a bush, `4` a big bush (`1` without it); it blocks nothing and grows on from
   there, and there is none while growing grass is switched off (`FeatureFlag.GROWING_GRASS`).
   A `DOOR` (on a walkable tile) leads to another map: string properties `door` (its name, the same on both maps),
   `targetMap` (e.g. `maps/coop.tmx`) and optionally `passes`: who may go through, comma-separated (`PLAYER`, `COW`,
   `CHICKEN` for chickens and chicks), everyone without it, and `bedtime`: who goes through it to sleep (`CHICKEN` on
   the farm's door to the coop: at night they walk in and sleep at least two tiles from the coop's entrance, in the
   morning they walk back out and at least two tiles away from the door), nobody without it. Whoever ends its walk on the door goes through and comes
   out of the door with the same name on the other map. Only the map the game starts on has a `PLAYER`: on the others
   the rabbit comes out of a door. Draw the door itself on the map (e.g. the coop's ramp); the object draws nothing.
   A `FISHING_SPOT` is a place to fish from: the rabbit casts into the water two tiles to its left, so put water
   there. No grass grows on it.
6. Map property `ambientLight` (float, 0 = dark … 1 = daylight). Without it the level is dark, like the house.
   Map property `featuresOff` (string): features switched off on this map, comma-separated names of
   `FeatureFlag`s, e.g. `GROWING_GRASS` inside the coop (no grass grows there) or `FISHING`; none without it.
7. Save, run `python3 tools/assets/build_assets.py` (under a second), and start the game (`Main.DEFAULT_MAP`).

Mirrored (X, Y) and rotated (Z) tiles, layer opacity and layer offsets look in the game as in Tiled. Maps must have a
fixed size (not infinite) and 16 px tiles; the tool or the game says so otherwise. Tile layer format must be CSV or
Base64 (uncompressed, zlib or gzip). libGDX can't read zstd.
The tool deletes game copies in `android/assets/maps/` whose level was removed from `assets-src/maps/`, so never put
hand-made maps there.

## pack.json

It describes what's in the pack, so the tool doesn't need to be told again:

- **tilesets**: sheets you can paint with. `terrain` turns on terrain detection. Detection reads the tiles'
  transparency. Sheets that draw outlines into their inner corners borrow the layout of a clean cut-out sheet
  instead (`layoutFrom`). `wang` sets pieces by hand. `animations` makes animated tiles (the water).
- **sprites**: animation sheets cut into frames. `frame` is the frame size, `offset` where the grid starts, `rows`
  names the rows: `"auto"` gives `row_00`, `row_01`...; a list names them in order (an empty name skips a row); a
  dict such as `{"0": "idle"}` packs only the rows it names. `duration` is ms per frame, `playMode` is `LOOP` or `NORMAL`
  (play once). `variants` lists colours with the same layout. Empty frames are skipped. `anchor: [x, y]` is the
  frame's pixel (from its top left) drawn on the tile's middle, for sheets that draw their character away from the
  frame's middle: the cow stands low in its 32x32 frame, so `[16, 21]` (its body's middle). Default: the frame's middle. Name rows `action` or
  `action_direction` (`open`, `walk_left`): every action becomes a constant of the generated `Action` enum.
- **ignore**: previews and duplicates.

The rabbit's rows and most of the cow's have real names. The other animals and objects use `row_NN` for now: check the preview page and name rows in
`pack.json` when you need them.

## Sprites in the game

Only the sheets listed in `core/src/com/mantkowicz/light/resources/Sprite.java` are packed (the license allows what the
game uses, not the whole pack). To use another sheet, e.g. the brown cow:

1. Add `COW_BROWN("cow_brown")` to `Sprite` (a typo stops the tool with a "did you mean" hint).
2. Name the rows you need in `pack.json` (e.g. `walk_down`...) and run the tool.
3. In the code: `resourcesService.getAnimation(Sprite.COW_BROWN, Action.WALK, Direction.DOWN)`, or without a direction
   for rows like `open`. No animation names are typed in Java.

A sheet in `Sprite` that wasn't packed, or a missing animation, stops the game at start with a message saying what to
do, and `AssetsUpToDateTest` fails.

**When the pack changes:** run the tool. Images that `pack.json` doesn't mention are listed as warnings, along with
missing files, empty named rows and terrains that can't be detected reliably. The same list is in
`build/assets-preview/report.txt`.

## UI pack

The Sprout Lands UI pack (buttons, dialog boxes, icons, emotes, fonts) is a second pack. The tool finds it in
`tools/assets/` (a folder with "UI Pack" in its name) or takes it once with `--ui "/path/to/pack"`, and remembers it in
`tools/assets/.ui-pack-path`. `tools/assets/ui.json` says how its sheets are cut; every image of the pack is either in
it or ignored on purpose (others are listed as warnings).

- **images**: one entry per sheet. `file` is a path in the pack, or a glob: then every matching file is a piece of its
  own, named `prefix` + its file name (`backdrops_a1`, `mouse_catpaw_mouse_icon`).
  - nothing more: the whole image is one piece, named `name` (`dialog_box`);
  - `"frame": [w, h]`: a grid, pieces `name/000`, `name/001`... row by row (empty cells skipped, numbers kept).
    `"offset": [x, y]` is where it starts; `"columns"` and `"rowCount"` limit it to a few cells of a big sheet (the
    stamina bar's segments, found only on `ALL UI ASSETS on one sheet.png`);
  - `"pieces": "auto"`: every separate shape is a piece, numbered in reading order. `"gap": n` joins shapes closer
    than n px (the letters of a word). Shapes that touch come out as one piece: use a grid then;
  - `"names": {"17": "heart"}` renames pieces (`icons/heart`), so code doesn't depend on numbers;
  - `"split": [left, right, top, bottom]`: a nine-patch. The borders keep their size, the middle stretches. For every
    piece of the entry, or `{"piece": [...]}` for some. The preview shows it stretched to twice its size;
  - `"rotate": 90` turns the image counter-clockwise (90, 180 or 270) before cutting it, e.g. the dialog box with its
    pointer at the bottom (`dialog_box_down`);
  - `"animation": {"duration": ms, "playMode": "LOOP" or "NORMAL"}` with a `frame` grid: every row is an animation,
    `name` itself when there's one row, else `name/row_00`... (or name them with `rows`, as in `pack.json`).
  Pieces are trimmed to their visible pixels; an animation's frames share one box, so they don't jump.
- **fonts**: TTF fonts turned into libGDX bitmap fonts (`.fnt` + `.png`) at their pixel size: the smallest size with
  sharp edges (8 or 9 px for the small ones, 18 for the 8x14 one); `size` forces one. The pack's fonts
  are ASCII only (lower case letters are drawn as capitals); `"polish": true` adds the Polish letters, the pack's
  letters with a mark (`POLISH_MARKS` in `build_assets.py`, drawn for the 7x7 font). Glyphs are white, so labels can tint them. Scale them
  by whole numbers to keep them sharp.
- **ignore**: previews, examples, and sheets that only repeat single files kept as pieces (e.g. `Selectorst.png`).

Only what the game lists is packed: pieces in `core/.../resources/UiImage.java` (`DIALOG_BOX("dialog_box")`) go into
`android/assets/ui-pack/ui.atlas`, fonts in `UiFont.java` (`PIXEL_8X14("pixel_8x14")`) into `android/assets/ui-pack/fonts/`.
`android/assets/ui-pack/ui.json` records frames, frame durations, nine-patch borders and fonts for the game, and the SHA-1 of
`tools/assets/ui.json` (`AssetsUpToDateTest` checks it). In the game: `resourcesService.getUiImage`,
`getUiNinePatch`, `getUiAnimation`, `getFont(UiFont)`. A name that isn't in ui.json stops the tool with a "did you mean"
hint; a piece the game lists but wasn't packed stops the game at start.

## License

Both Sprout Lands packs (sprites, UI) are by Cup Nooble, under the same terms. The packs themselves may not be
redistributed, so their sheets and TTF fonts never go into git (see `.gitignore`); the preview page stays in `build/`.
What the game uses is allowed in the repo, with credit and the license terms: the packed atlases and the bitmap fonts
made from the TTF fonts. Keep it that way: pack only the sheets, pieces and fonts the game uses (the `Sprite`, `UiImage` and
`UiFont` enums; a sheet in `Sprite` is packed with all its rows), never sheets for later. See `CREDITS.md`.
