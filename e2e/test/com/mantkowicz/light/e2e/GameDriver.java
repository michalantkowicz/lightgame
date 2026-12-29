package com.mantkowicz.light.e2e;

import box2dLight.Light;
import box2dLight.PointLight;
import box2dLight.RayHandler;
import com.badlogic.gdx.Game;
import com.badlogic.gdx.Input.Buttons;
import com.badlogic.gdx.InputProcessor;
import com.badlogic.gdx.graphics.Camera;
import com.badlogic.gdx.graphics.Color;
import com.badlogic.gdx.graphics.OrthographicCamera;
import com.badlogic.gdx.graphics.Texture;
import com.badlogic.gdx.graphics.g2d.Animation;
import com.badlogic.gdx.graphics.g2d.BitmapFont;
import com.badlogic.gdx.graphics.g2d.GlyphLayout;
import com.badlogic.gdx.graphics.g2d.NinePatch;
import com.badlogic.gdx.graphics.g2d.SpriteBatch;
import com.badlogic.gdx.graphics.g2d.TextureAtlas.AtlasRegion;
import com.badlogic.gdx.graphics.g2d.TextureRegion;
import com.badlogic.gdx.graphics.glutils.ShaderProgram;
import com.badlogic.gdx.math.MathUtils;
import com.badlogic.gdx.math.Vector2;
import com.badlogic.gdx.physics.box2d.World;
import com.badlogic.gdx.scenes.scene2d.Actor;
import com.badlogic.gdx.scenes.scene2d.Group;
import com.badlogic.gdx.scenes.scene2d.Stage;
import com.badlogic.gdx.scenes.scene2d.ui.Image;
import com.badlogic.gdx.scenes.scene2d.ui.Label;
import com.badlogic.gdx.scenes.scene2d.ui.TextButton;
import com.badlogic.gdx.scenes.scene2d.utils.TextureRegionDrawable;
import com.badlogic.gdx.utils.Array;
import com.mantkowicz.light.actor.Bobber;
import com.mantkowicz.light.actor.Crop;
import com.mantkowicz.light.actor.CropType;
import com.mantkowicz.light.actor.FloatingPicture;
import com.mantkowicz.light.actor.GameBoardActor;
import com.mantkowicz.light.actor.Grass;
import com.mantkowicz.light.actor.Inventory;
import com.mantkowicz.light.actor.Item;
import com.mantkowicz.light.actor.ItemOnGround;
import com.mantkowicz.light.actor.PictureBubble;
import com.mantkowicz.light.actor.ProduceType;
import com.mantkowicz.light.actor.TileSelector;
import com.mantkowicz.light.board.Board;
import com.mantkowicz.light.board.BoardService;
import com.mantkowicz.light.board.Tile;
import com.mantkowicz.light.board.WallTile;
import com.mantkowicz.light.character.Chest;
import com.mantkowicz.light.character.Chicken;
import com.mantkowicz.light.character.ChickenType;
import com.mantkowicz.light.character.Cow;
import com.mantkowicz.light.character.Dog;
import com.mantkowicz.light.character.FarmAnimal;
import com.mantkowicz.light.character.Frog;
import com.mantkowicz.light.character.Player;
import com.mantkowicz.light.character.SpriteActor;
import com.mantkowicz.light.context.GameContext;
import com.mantkowicz.light.debug.Debug;
import com.mantkowicz.light.debug.FeatureFlag;
import com.mantkowicz.light.e2e.headless.HeadlessGame;
import com.mantkowicz.light.event.GameEventService;
import com.mantkowicz.light.feature.CreatureFeature;
import com.mantkowicz.light.feature.Feature;
import com.mantkowicz.light.feature.FishingFeature;
import com.mantkowicz.light.feature.Giving;
import com.mantkowicz.light.feature.GrassFeature;
import com.mantkowicz.light.game.Main;
import com.mantkowicz.light.light.DayClock;
import com.mantkowicz.light.light.DayNightSettings;
import com.mantkowicz.light.map.TileDog;
import com.mantkowicz.light.map.TileDoor;
import com.mantkowicz.light.map.TileFishingSpot;
import com.mantkowicz.light.map.TileGrass;
import com.mantkowicz.light.map.TileLight;
import com.mantkowicz.light.map.TileObject;
import com.mantkowicz.light.map.TilePlayer;
import com.mantkowicz.light.map.TileSprite;
import com.mantkowicz.light.map.TileSpriteActor;
import com.mantkowicz.light.quest.Quest;
import com.mantkowicz.light.quest.QuestBook;
import com.mantkowicz.light.quest.QuestJournal;
import com.mantkowicz.light.quest.QuestRun;
import com.mantkowicz.light.quest.QuestWorld;
import com.mantkowicz.light.resources.Language;
import com.mantkowicz.light.resources.ResourcesService;
import com.mantkowicz.light.resources.Sprite;
import com.mantkowicz.light.resources.SpriteSheet;
import com.mantkowicz.light.resources.UiFont;
import com.mantkowicz.light.resources.UiImage;
import com.mantkowicz.light.ui.fishing.BitePrompt;
import com.mantkowicz.light.ui.fishing.RhythmGame;
import com.mantkowicz.light.ui.fishing.RhythmRound;
import com.mantkowicz.light.ui.hud.ActionButton;
import com.mantkowicz.light.ui.hud.DialogView;
import com.mantkowicz.light.ui.hud.Hud;
import com.mantkowicz.light.ui.hud.Portrait;
import com.mantkowicz.light.ui.hud.QuestPanel;
import com.mantkowicz.light.ui.hud.SettingsPanel;
import com.mantkowicz.light.ui.hud.SpeechBubble;
import com.mantkowicz.light.ui.hud.StaminaBar;
import com.mantkowicz.light.ui.hud.TimeOfDay;

import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

/**
 * Plays the game like a player would: clicks tiles and actors, holds, drags, presses keys, waits.
 * Observes only what a player could see. This is the ONLY test class that knows the game's classes;
 * when the game is refactored, only this class may need (mechanical) changes - scenarios and goldens must not.
 */
public final class GameDriver {
    /** Geometry of every map: a square grid of 128 px cells. */
    private static final float CELL_SIZE = 128;
    private static final int START_FRAMES = 30;
    private static final long RANDOM_SEED = 7;
    private static final int FRAMES_PER_SECOND = 60;
    /**
     * Day and night in the tests unless one sets its own ({@link #dayAndNight}): an hour of day, so no other test sees a
     * night, whatever the game's settings (as with the camera zoom: changing the game's doesn't affect them).
     */
    private static final DayNightSettings TEST_DAYS = new DayNightSettings(3600, 8, 40, 8, 0.25f);

    static {
        DayNightSettings.use(TEST_DAYS);
    }

    public enum Kind {
        PLAYER, DOG, CHEST, COW, FIELD, CHICKEN, CHICKEN_BABY, FROG
    }

    /** What each map has of its own ({@code game.Area}); the rest is the game screen's. */
    private static final Set<String> AREA_FIELDS = Set.of("board", "gameStage", "menuStage", "notificationStage",
            "rayHandler", "world", "gameEventService", "features");

    private final HeadlessGame game;
    private final StringBuilder timeline = new StringBuilder();
    private String crash;
    private Vector2 pointer = new Vector2();

    private GameDriver(String mapName, float cameraZoom) {
        game = new HeadlessGame(mapName, cameraZoom);
    }

    /** Starts the game on the original house map (map.tmx) and lets it settle for half a second. Tests use a {@link TestMap} instead. */
    public static GameDriver start() {
        return start(HeadlessGame.TEST_MAP);
    }

    /** The map the real game starts with (Main.DEFAULT_MAP). */
    public static String defaultMap() {
        return Main.DEFAULT_MAP;
    }

    /** Starts the game on a map (a {@link TestMap}, or a shipped one like "maps/level1.tmx") and lets it settle for half a second. */
    public static GameDriver start(String mapName) {
        return start(mapName, HeadlessGame.TEST_CAMERA_ZOOM);
    }

    /** Starts the game on the test map with another camera zoom (0.5 = everything in the world twice as big). */
    public static GameDriver startZoomed(float cameraZoom) {
        return start(HeadlessGame.TEST_MAP, cameraZoom);
    }

    /** Starts the game on a map (e.g. a {@link TestMap}) with another camera zoom. */
    public static GameDriver startZoomed(String mapName, float cameraZoom) {
        return start(mapName, cameraZoom);
    }

    private static GameDriver start(String mapName, float cameraZoom) {
        MathUtils.random.setSeed(RANDOM_SEED); // the game's random choices (where a thrown item lands) repeat every run
        GameDriver driver = new GameDriver(mapName, cameraZoom);
        Language.use(Language.ENGLISH); // whatever this computer's language is, or the last test chose
        driver.frames(START_FRAMES);
        return driver;
    }

    // ---------------------------------------------------------------------------------------------- time

    public void frames(int count) {
        for (int i = 0; i < count && crash == null; i++) {
            try {
                game.frame();
            } catch (RuntimeException e) {
                crash = e.getClass().getName() + ": " + e.getMessage();
            }
        }
    }

    public void seconds(float seconds) {
        frames(Math.round(seconds * FRAMES_PER_SECOND));
    }

    // ---------------------------------------------------------------------------------------------- actions

    /** Short click (press, one frame, release) on the centre of a cell - with or without a tile on it. */
    public void click(Cell cell) {
        tap(gameScreenPosition(cellCenter(cell)));
    }

    /** Short click with the right mouse button (libGDX's {@code Buttons}) on the centre of a cell. */
    public void rightClick(Cell cell) {
        tap(gameScreenPosition(cellCenter(cell)), Buttons.RIGHT);
    }

    /** Short click with the right mouse button on a UI button by its text (see {@link #clickButton}). */
    public void rightClickButton(String text) {
        for (Actor actor : uiActors()) {
            if (isButton(actor, text)) {
                tap(uiScreenPosition(actor), Buttons.RIGHT);
                return;
            }
        }
        throw new IllegalStateException("No \"" + text + "\" button on screen");
    }

    /** Short click with the right mouse button on the tool button (the hint). */
    public void rightClickHint() {
        tap(uiScreenPosition(hud().getToolButton()), Buttons.RIGHT);
    }

    /**
     * Presses the left mouse button on a UI button, presses the right one too, then lets go of the left one and the
     * right one: one press, which should give one click.
     */
    public void clickButtonWithBothButtons(String text) {
        for (Actor actor : uiActors()) {
            if (isButton(actor, text)) {
                movePointer(uiScreenPosition(actor));
                int x = (int) pointer.x, y = (int) pointer.y;
                inputProcessor().touchDown(x, y, 0, Buttons.LEFT);
                frames(1);
                inputProcessor().touchDown(x, y, 0, Buttons.RIGHT);
                frames(1);
                inputProcessor().touchUp(x, y, 0, Buttons.LEFT);
                frames(1);
                inputProcessor().touchUp(x, y, 0, Buttons.RIGHT);
                frames(1);
                return;
            }
        }
        throw new IllegalStateException("No \"" + text + "\" button on screen");
    }

    /** Short click on the centre of an actor. */
    public void click(Kind kind) {
        tap(gameScreenPosition(actor(kind).getCenter()));
    }

    /** Presses on an actor and keeps holding; follow with {@link #seconds} and a release. */
    public void press(Kind kind) {
        movePointer(gameScreenPosition(actor(kind).getCenter()));
        inputProcessor().touchDown((int) pointer.x, (int) pointer.y, 0, 0);
    }

    /** Presses on the centre of a cell and keeps holding; follow with {@link #dragTo} and {@link #release}. */
    public void press(Cell cell) {
        movePointer(gameScreenPosition(cellCenter(cell)));
        inputProcessor().touchDown((int) pointer.x, (int) pointer.y, 0, 0);
        frames(1);
    }

    /** While holding, drags the pointer onto a radial menu button. */
    public void dragToMenuButton(int index) {
        dragTo(menuScreenPosition(menuButtons().get(index)));
    }

    /** While holding, drags the pointer onto a tile. */
    public void dragTo(Cell cell) {
        dragTo(gameScreenPosition(cellCenter(cell)));
    }

    /** Short click on a UI button (COLLECT, OK, CANCEL, ...) by its text. */
    public void clickButton(String text) {
        for (Actor actor : uiActors()) {
            if (isButton(actor, text)) {
                tap(uiScreenPosition(actor));
                return;
            }
        }
        throw new IllegalStateException("No \"" + text + "\" button on screen");
    }

    /** A button with this text, or the action button (a picture, no text) named so, e.g. "COLLECT". */
    private static boolean isButton(Actor actor, String text) {
        return actor instanceof TextButton button && text.contentEquals(button.getText())
                || actor instanceof ActionButton && text.equals(actor.getName());
    }

    // ---------------------------------------------------------------------------------------------- the HUD

    /**
     * What the HUD shows, one line each, positions in UI pixels (800 wide, y up): the face, the backpack, the
     * stamina bar, the tool button, the bubble over the face, the gear and how full its hold circle is, whether the
     * settings window is open.
     */
    public String describeHud() {
        Hud hud = hud();
        Snapshot snapshot = new Snapshot();
        Portrait face = hud.getFace();
        snapshot.line("face: %s %s %s%s", face.getPictureName(), uiBox(face), face.getIdle().name(),
                face.getReaction() == null ? "" : " playing " + face.getReaction());
        List<String> backpack = new ArrayList<>();
        for (Item item : hud.getBackpack()) {
            backpack.add(item == null ? "-" : itemName(item));
        }
        snapshot.line("backpack: %s %s", backpack, uiBox(hud.getRow().getChildren().get(1)));
        StaminaBar stamina = hud.getStamina();
        snapshot.line("stamina: %d of %d segments, face %s %s", stamina.getFullSegments(), stamina.getSegments(),
                stamina.getMood(), uiBox(stamina));
        snapshot.line("tool button: %s %s", hud.getToolButton().getToolName(), uiBox(hud.getToolButton()));
        SpeechBubble bubble = hud.getBubble();
        snapshot.line("bubble: %s", bubble == null
                ? "none"
                : "\"" + bubble.getText() + "\" " + uiBox(bubble)
                        + " alpha=" + Snapshot.number(bubble.getColor().a));
        snapshot.line("gear: %s held=%d%%", uiBox(hud.getGear()), Math.round(hud.getGear().getProgress() * 100));
        snapshot.line("settings: %s", hud.getSettings() == null ? "closed" : "open");
        TimeOfDay clock = dayClock();
        snapshot.line("day clock: %s arrow=%d %s", clock.getShownPart(), clock.getShownArrow(), uiBox(clock));
        return snapshot.toString();
    }

    /** Presses the settings gear and keeps holding; follow with {@link #seconds} and {@link #release}. */
    public void pressGear() {
        movePointer(uiScreenPosition(hud().getGear()));
        inputProcessor().touchDown((int) pointer.x, (int) pointer.y, 0, 0);
    }

    /**
     * Makes the HUD's face play an animation for a while instead of its idle, as game code does (e.g. cheering while it
     * says something); null seconds: once.
     *
     * @param animation a {@code UiImage} name, e.g. "TEEMO_CHEER"
     */
    public void faceReacts(String animation, Float seconds) {
        if (seconds == null) {
            hud().getFace().play(UiImage.valueOf(animation));
        } else {
            hud().getFace().play(UiImage.valueOf(animation), seconds);
        }
    }

    /** What the HUD's face plays instead of its idle ("TEEMO_CHEER"), or "idle". */
    public String faceReaction() {
        UiImage reaction = hud().getFace().getReaction();
        return reaction == null ? "idle" : reaction.name();
    }

    /** Takes some of the player's stamina away, as time passing or hard work does (0..1, 1 = all of it). */
    public void useStamina(float amount) {
        ((Player) actor(Kind.PLAYER)).getStamina().use(amount);
    }

    /** Fills the player's stamina again, as sleeping does. */
    public void fillStamina() {
        ((Player) actor(Kind.PLAYER)).getStamina().fill();
    }

    /** Short tap on the tool button (the big round button right of the face): its tool, or the hint without one. */
    public void tapToolButton() {
        tap(uiScreenPosition(hud().getToolButton()));
    }

    /** What the tool button shows: its tool, e.g. "scythe", or "hint" (the question mark). */
    public String toolButton() {
        return hud().getToolButton().getToolName();
    }

    /** Short tap on the tool button while it shows the hint (the question mark right of the face). */
    public void tapHint() {
        tap(uiScreenPosition(hud().getToolButton()));
    }

    /**
     * Short tap on the screen between the right backpack slot and the face, at the face's middle height: on the map
     * behind the HUD's bottom row, not on one of its pieces.
     */
    public void tapBetweenBackpackAndFace() {
        Actor slot = hud().getSlots().get(hud().getSlots().size() - 1);
        Actor face = hud().getFace();
        Vector2 right = slot.localToStageCoordinates(new Vector2(slot.getWidth(), 0));
        Vector2 left = face.localToStageCoordinates(new Vector2(0, face.getHeight() / 2f));
        tap(uiStage().stageToScreenCoordinates(new Vector2((right.x + left.x) / 2f, left.y)));
    }

    /** Short tap on the player's face in the HUD. */
    public void tapFace() {
        tap(uiScreenPosition(hud().getFace()));
    }

    /** Short tap on the stamina bar under the face. */
    public void tapStaminaBar() {
        tap(uiScreenPosition(hud().getStamina()));
    }

    /** Taps the button of a language ("en", "pl", "pictures") in the open settings window. */
    public void chooseLanguage(String folder) {
        for (Language language : Language.values()) {
            if (language.getFolder().equals(folder)) {
                tap(uiScreenPosition(hud().getSettings().getLanguageButton(language)));
            }
        }
    }

    /** The language marked as chosen in the open settings window. */
    public String markedLanguage() {
        for (Language language : Language.values()) {
            if (hud().getSettings().getLanguageButton(language).isChecked()) {
                return language.getFolder();
            }
        }
        throw new IllegalStateException("No language is marked");
    }

    /** Taps the check mark of the open settings window. */
    public void closeSettings() {
        SettingsPanel settings = hud().getSettings();
        if (settings == null) {
            throw new IllegalStateException("The settings window isn't open");
        }
        tap(uiScreenPosition(settings.getCloseButton()));
    }

    private Hud hud() {
        for (Actor actor : uiActors()) {
            if (actor instanceof Hud hud) {
                return hud;
            }
        }
        throw new IllegalStateException("No HUD on screen");
    }

    /** "at=(x,y) size=WxH" of a UI actor, in UI stage coordinates. */
    private static String uiBox(Actor actor) {
        Vector2 corner = actor.localToStageCoordinates(new Vector2());
        return "at=" + Snapshot.point(corner.x, corner.y) + " size=" + Snapshot.number(actor.getWidth()) + "x"
                + Snapshot.number(actor.getHeight());
    }

    /** The effective alpha of every UI button with this text, e.g. [1.0] for one fully shown COLLECT button. */
    public List<Float> buttonAlphas(String text) {
        List<Float> alphas = new ArrayList<>();
        for (Actor actor : uiActors()) {
            if (isButton(actor, text)) {
                alphas.add(effectiveAlpha(actor));
            }
        }
        return alphas;
    }

    /** Puts a wall tile on a cell, as if the map had one there (the map has no walls; WallTile only builds its physics body). */
    public void addWall(Cell cell) {
        ResourcesService resources = screenField("resourcesService");
        World world = screenField("world");
        WallTile wall = new WallTile(resources);
        wall.setPosition(cell.col() * CELL_SIZE, cell.row() * CELL_SIZE);
        wall.prepare(world);
        frames(1);
    }

    /** Would a light standing on one cell reach the centre of another? (A temporary light, removed afterwards.) */
    public boolean lightReaches(Cell from, Cell to) {
        Vector2 source = cellCenter(from);
        Vector2 target = cellCenter(to);
        PointLight light = new PointLight(screenField("rayHandler"), 128, Color.WHITE, source.dst(target) * 2, source.x,
                source.y);
        try {
            light.update();
            return light.contains(target.x, target.y);
        } finally {
            light.remove();
        }
    }

    /** Releases the pointer where it currently is. */
    public void release() {
        inputProcessor().touchUp((int) pointer.x, (int) pointer.y, 0, 0);
        frames(1);
    }

    /** Presses and releases a key; the game sees it as "just pressed" during the next frame. */
    public void pressKey(int key) {
        game.pressKey(key);
        frames(1);
    }

    /** Like resizing the desktop window. */
    public void resize(int width, int height) {
        game.resize(width, height);
        frames(1);
    }

    /** Closes the game; records a crash if disposing fails. */
    public void stop() {
        try {
            game.dispose();
        } catch (RuntimeException e) {
            crash = "on dispose: " + e.getClass().getName() + ": " + e.getMessage();
        }
    }

    private void tap(Vector2 screenPosition) {
        tap(screenPosition, Buttons.LEFT);
    }

    private void tap(Vector2 screenPosition, int button) {
        movePointer(screenPosition);
        inputProcessor().touchDown((int) pointer.x, (int) pointer.y, 0, button);
        frames(1);
        inputProcessor().touchUp((int) pointer.x, (int) pointer.y, 0, button);
        frames(1);
    }

    private void dragTo(Vector2 screenPosition) {
        movePointer(screenPosition);
        inputProcessor().touchDragged((int) pointer.x, (int) pointer.y, 0);
        frames(1);
    }

    /** The game also polls the pointer position (the menu checks what is under it on release). */
    private void movePointer(Vector2 screenPosition) {
        pointer = screenPosition;
        game.movePointer((int) pointer.x, (int) pointer.y);
    }

    // ---------------------------------------------------------------------------------------------- observations

    /** Records everything a player could see right now under the given name and returns it. */
    public String snapshot(String moment) {
        Snapshot snapshot = new Snapshot();
        snapshot.line("crash: %s", crash == null ? "none" : crash);
        if (crash == null) {
            describeScene(snapshot);
        }
        note("## " + moment + "\n" + snapshot);
        return snapshot.toString();
    }

    /** Adds a free-form line to the timeline (for per-frame traces). */
    public void note(String line) {
        timeline.append(line).append(line.endsWith("\n") ? "" : "\n");
    }

    /** All snapshots and notes so far, in order: this is what golden files contain. */
    public String timeline() {
        return timeline.toString();
    }

    /** What the player and the chest carry, slot by slot ("-" is an empty slot). */
    public String inventories() {
        Player player = (Player) actor(Kind.PLAYER);
        Chest chest = (Chest) actor(Kind.CHEST);
        return "player=" + describe(player.getInventory()) + " chest=" + describe(chest.getInventory());
    }

    /** What every chest on the map holds, in the order they are on the stage, e.g. ["[Corn, -]", "[Carrot, -]"]. */
    public List<String> chestContents() {
        List<String> chests = new ArrayList<>();
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof Chest chest) {
                chests.add(describe(chest.getInventory()));
            }
        }
        return chests;
    }

    /** Items lying on the ground, e.g. ["Carrot cell=(3,5)"], or "flying" while thrown; in the order they were thrown. */
    public List<String> itemsOnGround() {
        List<String> items = new ArrayList<>();
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof ItemOnGround lying) {
                items.add(itemName(lying.getItem())
                        + (lying.isLanded() ? " cell=" + cellOf(lying.getTile()) : " flying"));
            }
        }
        return items;
    }

    /**
     * A crop, e.g. "carrot", lands on a cell as if it was thrown there (it drops from the cell's middle: it lies there
     * after {@code ItemOnGround}'s short flight, 0.6 s).
     */
    public void dropCrop(String crop, Cell cell) {
        GameContext context = null;
        for (Feature feature : this.<List<Feature>>screenField("features")) {
            if (feature instanceof CreatureFeature creatures) {
                context = field(creatures, CreatureFeature.class, "context");
            }
        }
        if (context == null) {
            throw new IllegalStateException("No game context (no player on the map?)");
        }
        ItemOnGround lying = new ItemOnGround(context, new Crop(cropType(crop), context.getResourcesService()));
        context.getGameStage().addActor(lying);
        lying.flyOnto(tile(cell).getCenter(), tile(cell), () -> {
        });
    }

    /** The first crop lying on the ground: "pecked" while a chicken pecks at it (it pulses), else "lying". */
    public String cropOnGround() {
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof ItemOnGround lying && lying.isLanded()) {
                return lying.isPecked() ? "pecked" : "lying";
            }
        }
        return "none";
    }

    /** How big the first crop lying on the ground is drawn (1 its size; it pulses while pecked at). */
    public float cropOnGroundScale() {
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof ItemOnGround lying && lying.isLanded()) {
                return lying.getPictureScale();
            }
        }
        throw new IllegalStateException("No crop lying on the ground");
    }

    /** Puts a new carrot into the player's backpack (its first free slot), as if picked up somewhere. */
    public void putCarrotIntoBackpack() {
        putIntoBackpack("carrot");
    }

    /** Puts a new crop, e.g. "corn", into the player's backpack (its first free slot), as if picked up somewhere. */
    public void putIntoBackpack(String crop) {
        ResourcesService resources = screenField("resourcesService");
        if (!((Player) actor(Kind.PLAYER)).getInventory().add(new Crop(cropType(crop), resources))) {
            throw new IllegalStateException("The backpack is full");
        }
    }

    private static CropType cropType(String name) {
        for (CropType type : CropType.values()) {
            if (type.getName().equals(name)) {
                return type;
            }
        }
        throw new IllegalArgumentException("No crop called " + name);
    }

    /** How an item is listed: a crop by its kind, e.g. "Carrot", "Corn"; anything else by its class. */
    private static String itemName(Item item) {
        if (item instanceof Crop crop) {
            String name = crop.getType().getName();
            return Character.toUpperCase(name.charAt(0)) + name.substring(1);
        }
        if (item instanceof com.mantkowicz.light.actor.Produce produce) {
            String name = produce.getType().getName();
            return Character.toUpperCase(name.charAt(0)) + name.substring(1);
        }
        if (item instanceof com.mantkowicz.light.actor.Fish fish) {
            return "Fish(" + fish.getType().name().toLowerCase() + ")";
        }
        return item.getClass().getSimpleName();
    }

    /** The backpack's items themselves (null for a free slot), to tell which one went where. */
    public List<Object> backpackItems() {
        return new ArrayList<>(((Player) actor(Kind.PLAYER)).getInventory().getItems());
    }

    /** The items lying on the ground (or flying) themselves, in the order they were thrown. */
    public List<Object> itemsOnGroundThemselves() {
        List<Object> items = new ArrayList<>();
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof ItemOnGround lying) {
                items.add(lying.getItem());
            }
        }
        return items;
    }

    /** Where the first item lying on the ground is (it must have landed). */
    public Cell itemCell() {
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof ItemOnGround lying && lying.isLanded()) {
                return cellOf(lying.getTile());
            }
        }
        throw new IllegalStateException("No item lying on the ground");
    }

    /** How many stars (popping out of an opened chest) are on screen. */
    public int starsOnScreen() {
        int stars = 0;
        TextureRegion star = ((ResourcesService) screenField("resourcesService")).getUiImage(UiImage.SPARKLE);
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof Image image && image.getDrawable() instanceof TextureRegionDrawable drawable
                    && drawable.getRegion().getTexture() == star.getTexture()
                    && drawable.getRegion().getRegionX() == star.getRegionX()
                    && drawable.getRegion().getRegionY() == star.getRegionY()) {
                stars++;
            }
        }
        return stars;
    }

    /** Is a backpack slot of the HUD shaking (its item jumped out by itself)? */
    public boolean backpackSlotShaking(int slot) {
        return hud().getSlots().get(slot).hasActions();
    }

    /**
     * The chest's button by its picture: "treasure" (a gold star: something inside, the button opens it); "none"
     * without a button.
     */
    public String chestButton() {
        Chest chest = (Chest) actor(Kind.CHEST);
        for (Actor actor : uiActors()) {
            if (actor instanceof ActionButton button && "COLLECT".equals(button.getName())) {
                return button.getPicture() == chest.getActionIcon() ? "treasure" : "other";
            }
        }
        return "none";
    }

    /**
     * The field: its crop (or "weed" while one grows instead) and how far it has grown, e.g. "carrot 1/4" (4/4 is
     * ripe), "+ water" while water falls, "growing" while it grows by itself.
     */
    public String field() {
        com.mantkowicz.light.character.Field field = (com.mantkowicz.light.character.Field) actor(Kind.FIELD);
        return (field.isWeed() ? "weed" : field.getCrop().getName()) + " " + field.getGrowthPhase() + "/"
                + field.getRipePhase()
                + (field.isBeingWatered() ? " + water" : "") + (field.isGrowing() ? " growing" : "");
    }

    /** How likely the field grows a weed instead of its crop (Tiled's weedChance, 0.4 without it). */
    public float fieldWeedChance() {
        return ((com.mantkowicz.light.character.Field) actor(Kind.FIELD)).getWeedChance();
    }

    /** Is a weed pulled out of the field still fading out? */
    public boolean fieldWeedFadingOut() {
        return ((com.mantkowicz.light.character.Field) actor(Kind.FIELD)).isWeedFadingOut();
    }

    /** How high the field's button sits: the top it is placed over, in tiles (1 = the tile's top, ripe corn higher). */
    public float fieldTopInTiles() {
        com.mantkowicz.light.character.Field field = (com.mantkowicz.light.character.Field) actor(Kind.FIELD);
        return field.getTopY() / field.getHeight();
    }

    /** What the bubble over the HUD's face says, or null when there is none. */
    public String faceSays() {
        SpeechBubble bubble = hud().getBubble();
        return bubble == null || bubble.getStage() == null ? null : bubble.getText();
    }

    /** What the field's sign shows: its crop's name, or "?" while the field is empty. */
    public String fieldSign() {
        com.mantkowicz.light.character.Field field = (com.mantkowicz.light.character.Field) actor(Kind.FIELD);
        return field.isCropOnSign() ? field.getCrop().getName() : "?";
    }

    /** The field's plant scale "x/y" rounded to hundredths, e.g. "1.0/1.0" standing still, "1.03/0.97" squashed. */
    public String fieldPlantScale() {
        Actor plant = ((com.mantkowicz.light.character.Field) actor(Kind.FIELD)).getAvatar();
        return Math.round(plant.getScaleX() * 100) / 100f + "/" + Math.round(plant.getScaleY() * 100) / 100f;
    }

    /** What the field's button shows: "crop" (picks it), "water" (the watering can), or "none" (no button). */
    public String fieldButton() {
        com.mantkowicz.light.character.Field field = (com.mantkowicz.light.character.Field) actor(Kind.FIELD);
        for (Actor actor : uiActors()) {
            if (actor instanceof ActionButton button && "COLLECT".equals(button.getName())) {
                return button.getPicture() == field.getWateringCanIcon() ? "water" : "crop";
            }
        }
        return "none";
    }

    /** Is the action button with this name shaking (tapped when there was nothing it could do)? */
    public boolean actionButtonShaking(String name) {
        for (Actor actor : uiActors()) {
            if (actor instanceof ActionButton button && name.equals(button.getName())) {
                return button.isShaking();
            }
        }
        throw new IllegalStateException("No \"" + name + "\" button on screen");
    }

    /**
     * What the tool button offers to swap while it is wide: what would go (a backpack item) and what would come (the
     * item the player stands on), e.g. [Carrot, Tomato]; empty while it is round.
     */
    public List<String> toolButtonSwap() {
        TextureRegion[] pictures = hud().getToolButton().getSwapPictures();
        List<String> names = new ArrayList<>();
        if (pictures == null) {
            return names;
        }
        List<Item> known = new ArrayList<>();
        for (Item item : ((Player) actor(Kind.PLAYER)).getInventory().getItems()) {
            if (item != null) {
                known.add(item);
            }
        }
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof ItemOnGround lying) {
                known.add(lying.getItem());
            }
        }
        for (TextureRegion picture : pictures) {
            names.add(known.stream().filter(item -> item.getPicture() == picture).map(GameDriver::itemName)
                    .findFirst().orElse("?"));
        }
        return names;
    }

    /** The backpack slot whose item would go in the swap on offer (it pulses), or -1 with no swap on offer. */
    public int swapSlot() {
        return hud().getBackpackSlots().getSwapSlot();
    }

    /** How the picture in a backpack slot is tinted now: "ffffffff" in its own colours. */
    public String backpackItemTint(int slot) {
        return hud().getBackpackSlots().getSlotItems().get(slot).getColor().toString();
    }

    /** How the backpack item on the wide tool button (what would go) is tinted now: "ffffffff" in its own colours. */
    public String toolButtonGoingTint() {
        return hud().getToolButton().getGoingTint();
    }

    /** Where the tool button is and how big, in UI pixels: "at=(x,y) size=WxH". */
    public String toolButtonBox() {
        return uiBox(hud().getToolButton());
    }

    /** Short tap on a backpack slot of the HUD (0 = the left one). */
    public void tapBackpackSlot(int slot) {
        tap(uiScreenPosition(hud().getSlots().get(slot)));
    }

    /** Does any actor on the UI stage draw scene2d debug lines? */
    public boolean uiDebugLinesShown() {
        for (Actor actor : uiActors()) {
            if (actor.getDebug()) {
                return true;
            }
        }
        return false;
    }

    private static String describe(Inventory inventory) {
        List<String> slots = new ArrayList<>();
        for (Item item : inventory.getItems()) {
            slots.add(item == null ? "-" : itemName(item));
        }
        return slots.toString();
    }

    /** Everything the board draws in one frame, in drawing order: picture name and position. */
    public String describeBoardDrawing() {
        Snapshot snapshot = new Snapshot();
        SpriteBatch recorder = new SpriteBatch() {
            @Override
            public void draw(TextureRegion region, float x, float y) {
                snapshot.line("%s at=%s", regionName(region), Snapshot.point(x, y));
            }

            @Override
            public void draw(TextureRegion region, float x, float y, float width, float height) {
                draw(region, x, y);
            }

            @Override
            public void draw(TextureRegion region, float x, float y, float originX, float originY, float width,
                    float height, float scaleX, float scaleY, float rotation) {
                draw(region, x, y);
            }
        };
        try {
            board().draw(recorder, 1);
        } finally {
            recorder.dispose();
        }
        return snapshot.toString();
    }

    /**
     * What a cell draws, bottom layer first: the map tile of each layer as "tileset#id", then which corner of that
     * tile's picture lands on the cell's bottom-left, top-left, top-right and bottom-right corners (BL,TL,TR,BR when
     * drawn as it is; mirrored or rotated tiles show it), and the opacity.
     */
    public List<String> cellDrawing(Cell cell) {
        List<String> drawn = new ArrayList<>();
        SpriteBatch recorder = new SpriteBatch() {
            @Override
            public void draw(TextureRegion region, float x, float y, float width, float height) {
                record(region, 0, 0, 1, 1, 0);
            }

            @Override
            public void draw(TextureRegion region, float x, float y, float originX, float originY, float width,
                    float height, float scaleX, float scaleY, float rotation) {
                record(region, originX - width / 2f, originY - height / 2f, scaleX, scaleY, rotation);
            }

            private void record(TextureRegion region, float originOffsetX, float originOffsetY, float scaleX,
                    float scaleY,
                    float rotation) {
                if (originOffsetX != 0 || originOffsetY != 0) {
                    throw new IllegalStateException("map tiles should turn around their centre");
                }
                AtlasRegion atlasRegion = (AtlasRegion) region;
                drawn.add(String.format("%s#%d %s alpha=%s", atlasRegion.name, atlasRegion.index,
                        landedCorners(scaleX, scaleY, rotation), Snapshot.number(getColor().a)));
            }
        };
        try {
            tile(cell).draw(recorder, 1);
        } finally {
            recorder.dispose();
        }
        return drawn;
    }

    /**
     * Scales and turns (around the centre, like the batch) each corner of a picture and says which picture corner ends
     * up on the cell's BL, TL, TR and BR corners.
     */
    private static String landedCorners(float scaleX, float scaleY, float rotation) {
        String[] names = {"BL", "TL", "TR", "BR"};
        float[][] corners = {{-1, -1}, {-1, 1}, {1, 1}, {1, -1}};
        String[] landed = new String[4];
        double cos = Math.cos(Math.toRadians(rotation)), sin = Math.sin(Math.toRadians(rotation));
        for (int i = 0; i < 4; i++) {
            double x = corners[i][0] * scaleX, y = corners[i][1] * scaleY;
            double turnedX = x * cos - y * sin, turnedY = x * sin + y * cos;
            int target = turnedX < 0 ? (turnedY < 0 ? 0 : 1) : (turnedY < 0 ? 3 : 2);
            landed[target] = names[i];
        }
        return String.join(",", landed);
    }

    /** How bright unlit places are, as box2dlights' ambient colour "r,g,b,a" (a = brightness, 1 = daylight). */
    public String ambientLight() {
        RayHandler rayHandler = screenField("rayHandler");
        Color ambient = field(rayHandler, RayHandler.class, "ambientLight");
        return String.format(java.util.Locale.ROOT, "%.2f,%.2f,%.2f,%.2f", ambient.r, ambient.g, ambient.b, ambient.a);
    }

    /**
     * Where the anchor of the player's sprite frame (the middle of the 48x48 picture before trimming, unless pack.json
     * moves it) is, relative to the player's bottom-left corner. It is drawn on the player's tile's centre.
     */
    public float[] playerFrameCentre() {
        Player player = (Player) actor(Kind.PLAYER);
        ResourcesService resources = screenField("resourcesService");
        SpriteSheet sheet = resources.getSpriteSheet(Sprite.RABBIT);
        TextureRegion picture = ((TextureRegionDrawable) player.getAvatar().getDrawable()).getRegion();
        float scale = player.getAvatar().getWidth() / picture.getRegionWidth();
        return new float[]{
                player.getAvatar().getX() + (sheet.anchorX() - sheet.trimX()) * scale,
                player.getAvatarRestY() + (sheet.anchorY() - sheet.trimY()) * scale};
    }

    /**
     * Where a pixel of the cow's sprite frame (art pixels from the 32x32 frame's top left) is drawn, relative to the
     * cow's bottom-left corner (its tile's corner).
     */
    public float[] cowFramePixel(int x, int y) {
        SpriteActor cow = (SpriteActor) actor(Kind.COW);
        ResourcesService resources = screenField("resourcesService");
        SpriteSheet sheet = resources.getSpriteSheet(cow.getSprite());
        TextureRegion picture = ((TextureRegionDrawable) cow.getAvatar().getDrawable()).getRegion();
        float scale = cow.getAvatar().getWidth() / picture.getRegionWidth();
        return new float[]{
                cow.getAvatar().getX() + (x - sheet.trimX()) * scale,
                cow.getAvatarRestY() + (sheet.frameHeight() - y - sheet.trimY()) * scale};
    }

    /**
     * Every UI piece and font the game lists (UiImage, UiFont) as the game loads it, one line each, e.g.
     * "DIALOG_BOX 30x28, nine-patch, borders 15x12" (the
     * smallest it can be drawn), "CONTINUE_INDICATOR 7x6, animation of 7 frames, 0.7 s", "PIXEL_7X7 line height 24, 'HELLO'
     * is 87 px wide".
     */
    public List<String> describeUi() {
        ResourcesService resources = screenField("resourcesService");
        List<String> lines = new ArrayList<>();
        for (UiImage image : UiImage.values()) {
            TextureRegion region = resources.getUiImage(image);
            StringBuilder line = new StringBuilder(
                    image + " " + region.getRegionWidth() + "x" + region.getRegionHeight());
            try {
                NinePatch patch = resources.getUiNinePatch(image);
                line.append(", nine-patch, borders ").append((int) (patch.getLeftWidth() + patch.getRightWidth()))
                        .append("x")
                        .append((int) (patch.getTopHeight() + patch.getBottomHeight()));
            } catch (IllegalArgumentException notANinePatch) {
                // a plain piece
            }
            try {
                Animation<TextureRegion> animation = resources.getUiAnimation(image);
                line.append(", animation of ").append(animation.getKeyFrames().length).append(" frames, ")
                        .append(Snapshot.number(animation.getAnimationDuration())).append(" s");
            } catch (IllegalArgumentException notAnAnimation) {
                // a still piece
            }
            lines.add(line.toString());
        }
        for (UiFont font : UiFont.values()) {
            BitmapFont bitmapFont = resources.getFont(font);
            lines.add(font + " line height " + (int) bitmapFont.getLineHeight() + ", 'HELLO' is "
                    + (int) new GlyphLayout(bitmapFont, "HELLO").width + " px wide");
        }
        return lines;
    }

    private static String regionName(TextureRegion region) {
        if (region instanceof AtlasRegion atlasRegion) {
            return atlasRegion.name;
        }
        return String.valueOf(region.getTexture());
    }

    public boolean crashed() {
        return crash != null;
    }

    public Cell playerCell() {
        return cellOf(actor(Kind.PLAYER).getTile());
    }

    public Cell cellOf(Kind kind) {
        return cellOf(actor(kind).getTile());
    }

    /** How far the player's picture is lifted above its position right now (0 = standing on the ground). */
    public float playerHopHeight() {
        GameBoardActor player = actor(Kind.PLAYER);
        return player.getAvatar().getY() - player.getAvatarRestY();
    }

    /** What the frog does now, e.g. "SWIMMING" (character.FrogState). */
    public String frogState() {
        return ((Frog) actor(Kind.FROG)).getStateName();
    }

    /** The frog's animation right now, e.g. "frog/hop". */
    public String frogAnimation() {
        return ((Frog) actor(Kind.FROG)).getCurrentAnimation();
    }

    /** Where the frog is drawn right now, in cells (col, row as floats: between two cells while it hops). */
    public Vector2 frogPosition() {
        Vector2 center = actor(Kind.FROG).getCenter();
        return new Vector2((center.x - CELL_SIZE / 2) / CELL_SIZE, (center.y - CELL_SIZE / 2) / CELL_SIZE);
    }

    /** The crop the frog goes for or eats, e.g. "Carrot", or "none". */
    public String frogCrop() {
        ItemOnGround crop = ((Frog) actor(Kind.FROG)).getCrop();
        return crop == null ? "none" : itemName(crop.getItem());
    }

    /** Every frog on the map: its sheet, what it does and its cell, e.g. "frog_pale SITTING (15,2)". */
    public List<String> frogs() {
        List<String> frogs = new ArrayList<>();
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof Frog frog) {
                frogs.add(frog.getSprite().getSheet() + " " + frog.getStateName() + " " + cellOf(frog.getTile()));
            }
        }
        return frogs;
    }

    /** How many frog splashes are on the map right now (jumping into the water or out of it). */
    public int frogSplashes() {
        int splashes = 0;
        for (Actor actor : gameStage().getActors()) {
            if (Frog.SPLASH.equals(actor.getName())) {
                splashes++;
            }
        }
        return splashes;
    }

    /** Is the cell water (nobody walks on it, a frog swims in it)? */
    public boolean isWater(Cell cell) {
        return tile(cell).isWater();
    }

    /** The cow's animation right now, e.g. "cow_brown/idle". */
    public String cowAnimation() {
        return ((Cow) actor(Kind.COW)).getCurrentAnimation();
    }

    /** What the cow is doing (its state machine's state), e.g. "STANDING", "WALKING", "EATING". */
    public String cowState() {
        return ((Cow) actor(Kind.COW)).getState().name();
    }

    /** Is the cow's picture mirrored (it is drawn looking right; walking left it looks left)? */
    public boolean cowLooksLeft() {
        return ((Cow) actor(Kind.COW)).isMirrored();
    }

    /** Where the cow is drawn (bottom-left corner). */
    public float[] cowXY() {
        Actor cow = actor(Kind.COW);
        return new float[]{cow.getX(), cow.getY()};
    }

    /**
     * What the bubble over the cow shows (the quest it offers: the first thing the quest waits for), e.g. "carrot",
     * "hidden" (the button is there), or "none".
     */
    public String cowBubble() {
        return bubbleOver(actor(Kind.COW));
    }

    /** The cow's favourite crop (from Tiled's favouriteDish), e.g. "carrot". */
    public String cowFavourite() {
        return ((Cow) actor(Kind.COW)).getFavouriteType().getName();
    }

    /** Short tap on the picture in the bubble over the animal (the quest it offers; the bubble must be shown). */
    public void tapBubble(Kind kind) {
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof PictureBubble bubble && bubble.getCharacter() == actor(kind) && bubble.isVisible()) {
                Actor picture = bubble.getChildren().peek();
                tap(gameScreenPosition(
                        picture.localToStageCoordinates(
                                new Vector2(picture.getWidth() / 2f, picture.getHeight() / 2f))));
                return;
            }
        }
        throw new IllegalStateException("No bubble shown over " + kind);
    }

    /** The picture bubble over a character; the bubbles on the map are drawn in front of every other actor. */
    private String bubbleOver(Group character) {
        Array<Actor> actors = gameStage().getActors();
        boolean bubblesSoFar = true; // from the front: only bubbles until the first other actor
        String found = "none";
        for (int i = actors.size - 1; i >= 0; i--) {
            Actor actor = actors.get(i);
            if (!(actor instanceof PictureBubble bubble)) {
                bubblesSoFar = false;
                continue;
            }
            if (!bubblesSoFar) {
                throw new IllegalStateException("A bubble isn't in front of everything on the map");
            }
            if (bubble.getCharacter() == character) {
                found = bubble.isVisible() ? bubble.getPictureName() : "hidden";
            }
        }
        return found;
    }

    // farm animals by kind: COW, CHICKEN, CHICKEN_BABY

    /** What the animal is doing (its state machine's state), e.g. "STANDING", "PECKING", "EATING". */
    public String animalState(Kind kind) {
        return ((FarmAnimal) actor(kind)).getStateName();
    }

    /** The animal's animation right now, e.g. "chicken/peck". */
    public String animalAnimation(Kind kind) {
        return ((FarmAnimal) actor(kind)).getCurrentAnimation();
    }

    /** What the bubble over the animal shows (the quest it offers), e.g. "corn", "hidden" (the button is there), "none". */
    public String animalBubble(Kind kind) {
        return bubbleOver(actor(kind));
    }

    /** The animal's favourite crop, e.g. "corn". */
    public String animalFavourite(Kind kind) {
        return ((FarmAnimal) actor(kind)).getFavouriteType().getName();
    }

    /** Can the animal be given something now (its favourite, what its quest waits for)? */
    public boolean canBeFed(Kind kind) {
        return ((FarmAnimal) actor(kind)).canBeFed();
    }

    /** Is the animal's dream (shown now or last) about its favourite thing? */
    public boolean dreamsOfItsFavourite(Kind kind) {
        FarmAnimal animal = (FarmAnimal) actor(kind);
        return animal.getDream().getPicture() == animal.getFavourite().getPicture();
    }

    /** Is the animal dreaming now (the dream bubble over it, while it sleeps the night)? */
    public boolean isDreaming(Kind kind) {
        return ((FarmAnimal) actor(kind)).getDream().isShown()
                && ((FarmAnimal) actor(kind)).getDream().getStage() != null;
    }

    // quests

    /**
     * Lists a quest made for a test, for the maps' quests property: it waits for a crop ({@code waitsFor}, e.g.
     * "carrot") and gives produce for it ({@code gives}: "milk" or "egg"), with this much time. It starts as soon as
     * its animal waits for nothing else and, unless {@code evenWhileAnotherGoesOn}, no other quest goes on.
     */
    public static void registerQuest(String name, String waitsFor, String gives, float timeLimit,
            boolean evenWhileAnotherGoesOn) {
        CropType crop = cropType(waitsFor);
        ProduceType produce = ProduceType.valueOf(gives.toUpperCase());
        QuestBook.register(name, () -> new Quest(name) {
            @Override
            public boolean shouldStart(QuestWorld world) {
                return !world.isWaiting() && (evenWhileAnotherGoesOn || !world.isQuestActive());
            }

            @Override
            protected void run() {
                waitFor(crop);
                give(produce);
            }

            @Override
            public float getTimeLimit() {
                return timeLimit;
            }
        });
    }

    /** Do an animal and the player talk now (the HUD is hidden meanwhile)? */
    public boolean isTalking() {
        Hud hud = screenField("hud");
        boolean talking = uiActors().stream().anyMatch(DialogView.class::isInstance);
        if (talking == hud.isVisible()) {
            throw new IllegalStateException("The HUD and a talk are shown together, or neither is");
        }
        return talking;
    }

    /** The answers the player can choose from in the talk, from the top. */
    public List<String> answers() {
        List<String> answers = new ArrayList<>();
        for (Actor actor : uiActors()) {
            if (actor.getName() != null && actor.getName().startsWith("ANSWER ")) {
                answers.add(actor.getName().substring("ANSWER ".length()));
            }
        }
        return answers;
    }

    /** Short tap on an answer in the talk. */
    public void answer(String text) {
        tap(uiScreenPosition(uiActorNamed("ANSWER " + text)));
    }

    /** What the player's face does in the talk over and over, e.g. "TEEMO_SURPRISED", or "idle". */
    public String reactionInTalk() {
        for (Actor actor : uiActors()) {
            if (actor instanceof Portrait face && face.getPictureName().equals("teemo")
                    && face.firstAscendant(DialogView.class) != null) {
                return face.getReaction() == null ? "idle" : face.getReaction().name();
            }
        }
        throw new IllegalStateException("Nobody talks");
    }

    /** Short taps on both faces and on what the animal says. */
    public void tapFacesAndBubbleOfTheTalk() {
        List<Actor> pieces = new ArrayList<>();
        for (Actor actor : uiActors()) {
            boolean inTalk = actor.firstAscendant(DialogView.class) != null;
            boolean inAnswer = false;
            for (Actor parent = actor.getParent(); parent != null; parent = parent.getParent()) {
                inAnswer |= parent.getName() != null && parent.getName().startsWith("ANSWER ");
            }
            if (inTalk && !inAnswer && (actor instanceof Portrait || actor instanceof Label)) {
                pieces.add(actor);
            }
        }
        for (Actor piece : pieces) {
            tap(uiScreenPosition(piece));
            frames(30);
        }
    }

    /** The quest the animal offers (its bubble), e.g. "giveMilk", or "none". */
    public String questOffered(Kind kind) {
        Quest offered = ((FarmAnimal) actor(kind)).getQuests().getOffered();
        return offered == null ? "none" : offered.getName();
    }

    /**
     * The quest going on, as the panel shows it: its name, who asks, what for, what is in its slot, how much time is
     * left (and the time line's colour), e.g. "giveMilk COW_FACE -> carrot slot=- line=100% ...", or "none".
     */
    public String quest() {
        QuestJournal journal = quests();
        QuestRun run = journal.getActive();
        if (run == null) {
            return "none";
        }
        return run.getQuest().getName() + " " + run.getOwner().getIcon() + " -> " + run.getWaitingFor() + " slot="
                + (journal.getSlot() == null ? "-" : itemName(journal.getSlot())) + " line="
                + questPanel().describeLine();
    }

    /** Lets the game run until a quest just started has shown itself and sits over the backpack (at most 6 s). */
    public void waitForQuestIntro() {
        for (int frame = 0; frame < 6 * 60 && questPanel().isShowingIntro(); frame++) {
            frames(1);
        }
    }

    /** Is a quest just started showing itself in the middle of the screen? */
    public boolean questIntroShown() {
        return questPanel().isShowingIntro();
    }

    /** Is the quest row over the backpack shown? */
    public boolean questPanelShown() {
        return questPanel().isVisible();
    }

    private QuestPanel questPanel() {
        return ((Hud) screenField("hud")).getQuestPanel();
    }

    /** Short tap on the quest row's X (its round button): the quest is cancelled. */
    public void tapCancelQuest() {
        tap(uiScreenPosition(uiActorNamed("CANCEL QUEST")));
    }

    /** Short tap on the middle of the quest row's brown button (it does nothing: the tap stays in the HUD). */
    public void tapQuestRow() {
        tap(uiScreenPosition(uiActorNamed("QUEST ROW")));
    }

    /** Short tap on the quest's golden slot: what is in it jumps out. */
    public void tapQuestSlot() {
        tap(uiScreenPosition(uiActorNamed("QUEST SLOT")));
    }

    private QuestJournal quests() {
        return screenField("quests");
    }

    private Actor uiActorNamed(String name) {
        for (Actor actor : uiActors()) {
            if (name.equals(actor.getName())) {
                return actor;
            }
        }
        throw new IllegalStateException("No " + name + " on the UI");
    }

    /** Is the animal's picture mirrored (its sheet looks right; it looks left)? */
    public boolean animalLooksLeft(Kind kind) {
        return ((FarmAnimal) actor(kind)).isMirrored();
    }

    /** Are hearts over the chicken (or chick) right now? */
    public boolean chickenShowsHearts(Kind kind) {
        return ((Chicken) actor(kind)).showsHearts();
    }

    /** Where the hearts over the chicken (or chick) are drawn relative to its picture: {dx, dy} in screen pixels. */
    public float[] chickenHeartsOffset(Kind kind) {
        Chicken chicken = (Chicken) actor(kind);
        for (Actor child : chicken.getChildren()) {
            if (child.getClass().getSimpleName().equals("PlayOnceImage")) {
                return new float[]{child.getX() - chicken.getAvatar().getX(),
                        child.getY() - chicken.getAvatar().getY()};
            }
        }
        throw new IllegalStateException("No hearts over the " + kind);
    }

    /** Which animal a shown action button (e.g. "STROKE", "GIVE") stands over, or null when there is none. */
    public Kind buttonOver(String name) {
        for (Actor actor : uiActors()) {
            if (actor instanceof ActionButton button && name.equals(button.getName()) && button.getOver() != null) {
                for (Kind kind : List.of(Kind.COW, Kind.CHICKEN, Kind.CHICKEN_BABY)) {
                    if (has(kind) && actor(kind) == button.getOver()) {
                        return kind;
                    }
                }
            }
        }
        return null;
    }

    /** Strokes the animal as the round button would (the player needn't be next to it). */
    public void strokeAnimal(Kind kind) {
        ((FarmAnimal) actor(kind)).stroke();
    }

    /**
     * What is being given to a creature on the player's map and where it is: "none", "waiting" (the buttons fade, it is
     * still in its slot), "carrot held" (over the rabbit's head), "carrot hopping" (on its way to the creature).
     */
    public String giving() {
        Object screen = ((Game) game.game()).getScreen();
        Object area = field(screen, screen.getClass(), "active");
        Giving giving = field(area, area.getClass(), "giving");
        return giving == null ? "none" : giving.describe();
    }

    /** Lets the game run until what is being given has landed on the creature (at most 5 s). */
    public void finishGiving() {
        for (int frame = 0; frame < 5 * 60 && !"none".equals(giving()); frame++) {
            frames(1);
        }
    }

    /** The items flying out of the HUD's slots right now (to an animal, into the quest's slot), e.g. ["carrot"]. */
    public List<String> flyingItems() {
        return ((Hud) screenField("hud")).getFlights().describe();
    }

    /** The small pictures floating up on the map right now, e.g. ["heart"] over the player after stroking the cow. */
    public List<String> floatingPictures() {
        List<String> pictures = new ArrayList<>();
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof FloatingPicture) {
                pictures.add(actor.getName());
            }
        }
        return pictures;
    }

    /** The debug label under the cow (Debug.Tool.STATE_LABELS), or "none". */
    public String cowStateLabel() {
        for (Actor child : actor(Kind.COW).getChildren()) {
            if (child instanceof Label label) {
                return label.getText().toString();
            }
        }
        return "none";
    }

    /** Switches the debug tool that writes each creature's state under it on or off, for games started from now on. */
    public static void showStateLabels(boolean show) {
        if (show) {
            Debug.switchOn(Debug.Tool.STATE_LABELS);
        } else {
            Debug.switchOff(Debug.Tool.STATE_LABELS);
        }
    }

    // fishing (feature.FishingFeature)

    /** Switches fishing (FeatureFlag.FISHING, on as the game ships) on or off, for games started from now on. */
    public static void fishing(boolean on) {
        if (on) {
            FeatureFlag.FISHING.switchOn();
        } else {
            FeatureFlag.FISHING.switchOff();
        }
    }

    /** How hard the fishing game is from now on, 0 .. 1 (0.15 as the game ships; 0.45 suits a 5-year-old, 0.8 an 8). */
    public static void fishingLevel(float level) {
        FishingFeature.setLevel(level);
    }

    private FishingFeature fishingFeature() {
        for (Feature feature : this.<List<Feature>>screenField("features")) {
            if (feature instanceof FishingFeature fishing) {
                return fishing;
            }
        }
        return null;
    }

    /**
     * Where the fishing is at: "READY", "CASTING", "WAITING" (the bobber in the water), "BITE" (tap now!), "GAME" (the
     * fishing game is open), "LANDING" (pulling a caught fish out); "none" without the feature.
     */
    public String fishing() {
        FishingFeature fishing = fishingFeature();
        return fishing == null ? "none" : fishing.getPhase().name();
    }

    /** The bobber: what it does ("drop", "bob", "dip") and its cell, e.g. "bob at (2,2)"; "none" without one. */
    public String bobber() {
        FishingFeature fishing = fishingFeature();
        Bobber bobber = fishing == null ? null : fishing.getBobber();
        if (bobber == null || bobber.getStage() == null) {
            return "none";
        }
        Tile tile = boardService().getTileAt(bobber.getMiddle());
        return bobber.getDoing() + " at " + (tile == null ? "?" : cellOf(tile));
    }

    /** The cells of the map's fishing spots. */
    public List<Cell> fishingSpots() {
        List<Cell> cells = new ArrayList<>();
        for (Tile tile : fishingFeature().getSpots()) {
            cells.add(cellOf(tile));
        }
        cells.sort(java.util.Comparator.comparing(Cell::toString));
        return cells;
    }

    /** The paw's prompt after a bite: seconds left to tap, or -1 without it. */
    public float biteSecondsLeft() {
        BitePrompt prompt = fishingFeature().getPrompt();
        return prompt == null || prompt.getStage() == null ? -1 : prompt.getSecondsLeft();
    }

    /** A short tap in the middle of the screen (anywhere: e.g. to hook a fish, or in the fishing game). */
    public void tapAnywhere() {
        tap(new Vector2(game.screenWidth() / 2f, game.screenHeight() / 2f));
    }

    /**
     * The fishing game: "caught 1, missed 0, of 12 fish", "none" when it isn't open.
     */
    public String fishingGame() {
        RhythmGame rhythmGame = fishingFeature() == null ? null : fishingFeature().getGame();
        if (rhythmGame == null || rhythmGame.getStage() == null) {
            return "none";
        }
        RhythmRound round = rhythmGame.getRound();
        return "caught " + round.getCaught() + ", missed " + round.getMissed() + ", of " + round.getFishCount()
                + " fish";
    }

    /** In the fishing game, the lane with a fish on the line (a tap on its net catches it), or -1 without one. */
    public int fishOnTheLine() {
        RhythmGame rhythmGame = fishingFeature().getGame();
        for (int lane = 0; rhythmGame != null && lane < rhythmGame.getRound().getRules().lanes(); lane++) {
            if (rhythmGame.getRound().isCatchable(lane)) {
                return lane;
            }
        }
        return -1;
    }

    /** In the fishing game, a lane with a fish coming in sight but not on the line yet (a tap scares it), or -1. */
    public int fishTooEarly() {
        RhythmGame rhythmGame = fishingFeature().getGame();
        for (int lane = 0; rhythmGame != null && lane < rhythmGame.getRound().getRules().lanes(); lane++) {
            if (rhythmGame.getRound().isTooEarly(lane)) {
                return lane;
            }
        }
        return -1;
    }

    /** In the fishing game, a short tap on a lane's net (0 the left one). */
    public void tapNet(int lane) {
        tap(uiScreenPosition(fishingFeature().getGame().getNet(lane)));
    }

    /** Is the fishing game's window over all the UI stage shows now (also after a resize)? */
    public boolean fishingGameCoversTheScreen() {
        RhythmGame rhythmGame = fishingFeature().getGame();
        if (rhythmGame == null || rhythmGame.getStage() == null) {
            return false;
        }
        com.badlogic.gdx.utils.viewport.Viewport viewport = rhythmGame.getStage().getViewport();
        com.badlogic.gdx.math.Vector3 centre = viewport.getCamera().position;
        return rhythmGame.getX() <= centre.x - viewport.getWorldWidth() / 2f + 1
                && rhythmGame.getY() <= centre.y - viewport.getWorldHeight() / 2f + 1
                && rhythmGame.getX() + rhythmGame.getWidth() >= centre.x + viewport.getWorldWidth() / 2f - 1
                && rhythmGame.getY() + rhythmGame.getHeight() >= centre.y + viewport.getWorldHeight() / 2f - 1;
    }

    /** How often no fish comes to a cast from now on, 0 .. 1 (0.3 as the game ships). */
    public static void fishingNoFishChance(float chance) {
        FishingFeature.setNoFishChance(chance);
    }

    // day and night (light.DayClock, feature.DayNightFeature, feature.BedtimeFeature)

    /**
     * Day and night as long as these say, for games started from now on (seconds of day, dusk, night, dawn; the night's
     * light as a part of the day's); {@link #dayAndNightAsInTests} brings the tests' own back (an hour of day).
     */
    public static void dayAndNight(float day, float dusk, float night, float dawn, float nightLight) {
        DayNightSettings.use(new DayNightSettings(day, dusk, night, dawn, nightLight));
    }

    /** Day and night as in the other tests (an hour of day: no night), for games started from now on. */
    public static void dayAndNightAsInTests() {
        DayNightSettings.use(TEST_DAYS);
    }

    /**
     * What the day clock at the HUD's top left shows: its picture's part of the day and its arrow (0 at the sun .. 4 at
     * the moon), e.g. "DAY 0".
     */
    public String dayClockShows() {
        TimeOfDay clock = dayClock();
        return clock.getShownPart() + " " + clock.getShownArrow();
    }

    private TimeOfDay dayClock() {
        for (Actor actor : hud().getChildren()) {
            if (actor instanceof TimeOfDay clock) {
                return clock;
            }
        }
        throw new IllegalStateException("No day clock on the HUD");
    }

    /** The time of day: "DAY", "DUSK", "NIGHT" or "DAWN" (night from dusk to dawn). */
    public String timeOfDay() {
        DayClock clock = screenField("clock");
        return clock.getPart().name();
    }

    /** Is "zzz" shown over the animal (sleeping the night), on the map's game stage (dimmed by the night with it)? */
    public boolean zzzOver(Kind kind) {
        Actor zzz = ((FarmAnimal) actor(kind)).getZzz();
        if (zzz.getStage() != null && zzz.getStage() != gameStage()) {
            throw new IllegalStateException("The zzz isn't on the map's game stage, with the animals");
        }
        return zzz.getStage() != null;
    }

    // grass (feature.GrassFeature)

    /** Switches growing grass (FeatureFlag.GROWING_GRASS, on as the game ships) on or off, for games started from now on. */
    public static void growingGrass(boolean on) {
        if (on) {
            FeatureFlag.GROWING_GRASS.switchOn();
        } else {
            FeatureFlag.GROWING_GRASS.switchOff();
        }
    }

    private GrassFeature grassFeature() {
        List<Feature> features = screenField("features");
        for (Feature feature : features) {
            if (feature instanceof GrassFeature grass) {
                return grass;
            }
        }
        return null;
    }

    /** The grass on the map by cell, with its phase (0 a tuft ... 3 a big bush); empty without the feature. */
    public Map<Cell, Integer> grass() {
        Map<Cell, Integer> cells = new TreeMap<>();
        GrassFeature feature = grassFeature();
        if (feature != null) {
            for (Map.Entry<Tile, Grass> entry : feature.getGrass().entrySet()) {
                cells.put(cellOf(entry.getKey()), entry.getValue().getPhase());
            }
        }
        return cells;
    }

    /** Grass sprouts on this cell now (a tuft), as if the dice said so. */
    public void sproutGrass(Cell cell) {
        grassFeature().sprout(tile(cell));
    }

    /** How the grass on this cell is drawn: "under" (behind whoever stands there) or "over alpha=0.9". */
    public String grassDrawn(Cell cell) {
        GrassFeature feature = grassFeature();
        Grass tuft = feature.getGrass().get(tile(cell));
        return feature.isDrawnOverEveryone(tuft) ? "over alpha=" + Snapshot.number(tuft.getColor().a) : "under";
    }

    /**
     * How far the grass picture on this cell starts below the cell's bottom edge, in art pixels (its packed box; the
     * single tuft has 2 empty rows under it, so it starts 2 lower and its blades stand on the edge).
     */
    public float grassBelowTileBottom(Cell cell) {
        Grass tuft = grassFeature().getGrass().get(tile(cell));
        Tile tile = tile(cell);
        float bottom = tile.getCenter().y - tile.getHeight() / 2f;
        return (bottom - tuft.getY()) / com.mantkowicz.light.board.WorldScale.PIXEL_SCALE;
    }

    /** How big the cut tufts still fading out are drawn, 1 = full size (they get smaller as they go). */
    public List<Float> fadingGrassHeights() {
        List<Float> heights = new ArrayList<>();
        for (Actor actor : gameStageActorsDeep()) {
            if (actor instanceof Grass tuft && tuft.isCut()) {
                heights.add(tuft.getScaleY());
            }
        }
        return heights;
    }

    /** How many cut tufts are still fading out on the map. */
    public int grassFadingOut() {
        int fading = 0;
        for (Actor actor : gameStageActorsDeep()) {
            if (actor instanceof Grass tuft && tuft.isCut()) {
                fading++;
            }
        }
        return fading;
    }

    private List<Actor> gameStageActorsDeep() {
        List<Actor> actors = new ArrayList<>();
        collectActors(gameStage().getRoot(), actors);
        return actors;
    }

    /** Does the hint button's bubble show a picture after its text right now ("find" and a carrot)? */
    public boolean hintShowsPicture() {
        return hud().getBubble() != null && hud().getHintPicture() != null;
    }

    /** The chest's animation right now: "chest/open_front" while opening or open, "... (backwards)" closing or closed. */
    public String chestAnimation() {
        return ((Chest) actor(Kind.CHEST)).getCurrentAnimation();
    }

    /** The player's animation right now, e.g. "rabbit/walk_left". */
    public String playerAnimation() {
        return ((Player) actor(Kind.PLAYER)).getCurrentAnimation();
    }

    public String playerPosition() {
        Actor player = actor(Kind.PLAYER);
        return Snapshot.point(player.getX(), player.getY());
    }

    /** Where the player is drawn (bottom-left corner), as numbers for speed checks. */
    public float[] playerXY() {
        Actor player = actor(Kind.PLAYER);
        return new float[]{player.getX(), player.getY()};
    }

    /** Is the player walking (MOVEMENT) or standing (IDLE)? */
    public String playerStatus() {
        return String.valueOf(((Player) actor(Kind.PLAYER)).getStatus());
    }

    public String cameraPosition() {
        Camera camera = gameStage().getCamera();
        return Snapshot.point(camera.position.x, camera.position.y);
    }

    public String torchDistances() {
        List<String> distances = new ArrayList<>();
        for (Light light : lights()) {
            distances.add(Snapshot.number(light.getDistance()));
        }
        return String.join(" ", distances);
    }

    /** Is the tile currently inside the camera view (i.e. clickable by a player)? */
    public boolean isVisible(Cell cell) {
        Vector2 screen = gameScreenPosition(cellCenter(cell), false);
        return screen != null;
    }

    /** The map as the running game built it: one line per tile, sorted by cell. */
    public String describeBoard() {
        Snapshot snapshot = new Snapshot();
        for (Map.Entry<Cell, Tile> entry : tilesByCell().entrySet()) {
            Tile tile = entry.getValue();
            List<String> neighbours = new ArrayList<>();
            for (Tile neighbour : tile.getNeighbours()) {
                neighbours.add(cellOf(neighbour).toString());
            }
            neighbours.sort(null);
            List<String> objects = new ArrayList<>();
            for (TileObject object : tileObjects(tile)) {
                objects.add(kindOf(object) + (object.isAccessible() ? "" : "(blocking)"));
            }
            snapshot.line("%s at=%s size=%sx%s background=%s accessible=%s neighbours=%s objects=%s",
                    entry.getKey(), Snapshot.point(tile.getX(), tile.getY()), Snapshot.number(tile.getWidth()),
                    Snapshot.number(tile.getHeight()), backgroundName(tile), tile.isAccessible(), neighbours, objects);
        }
        return snapshot.toString();
    }

    /** The objects placed on the map, by cell: "PLAYER", "CHEST", "COW", "DOG", "LIGHT", "SPRITE". */
    public Map<Cell, List<String>> objectsByCell() {
        Map<Cell, List<String>> objects = new TreeMap<>(Comparator.comparing(Cell::toString));
        for (Map.Entry<Cell, Tile> entry : tilesByCell().entrySet()) {
            for (TileObject object : tileObjects(entry.getValue())) {
                objects.computeIfAbsent(entry.getKey(), cell -> new ArrayList<>()).add(kindOf(object));
            }
        }
        return objects;
    }

    /** The doors placed on the map, by cell: "name -> target map", e.g. "coop -> maps/coop.tmx". */
    public Map<Cell, String> doors() {
        Map<Cell, String> doors = new TreeMap<>(Comparator.comparing(Cell::toString));
        for (Map.Entry<Cell, Tile> entry : tilesByCell().entrySet()) {
            for (TileObject object : tileObjects(entry.getValue())) {
                if (object instanceof TileDoor door) {
                    doors.put(entry.getKey(), door.getName() + " -> " + door.getTargetMap());
                }
            }
        }
        return doors;
    }

    // maps and doors

    /** The map the player is in (what is drawn and what the other observations look at), e.g. "maps/level1.tmx". */
    public String currentMap() {
        Object screen = ((Game) game.game()).getScreen();
        Object area = field(screen, screen.getClass(), "active");
        return field(area, area.getClass(), "mapName");
    }

    /** The maps of the game (the one it started on, then those its doors lead to), in the order they were built. */
    public List<String> maps() {
        return new ArrayList<>(areas().keySet());
    }

    /** Which map the first of this kind is on now, or null when there is none anywhere. */
    public String whereIs(Kind kind) {
        for (Map.Entry<String, Object> entry : areas().entrySet()) {
            Object area = entry.getValue();
            if (actorOn(field(area, area.getClass(), "gameStage"), kind) != null) {
                return entry.getKey();
            }
        }
        return null;
    }

    /** The state of the first animal of this kind on whatever map it is (also one the player isn't in), or null. */
    /** The quest the first animal of this kind on any map offers, e.g. "layEgg", "none", or null when none is anywhere. */
    public String questOfferedOnAnyMap(Kind kind) {
        for (Object area : areas().values()) {
            GameBoardActor animal = actorOn(field(area, area.getClass(), "gameStage"), kind);
            if (animal != null) {
                Quest offered = ((FarmAnimal) animal).getQuests().getOffered();
                return offered == null ? "none" : offered.getName();
            }
        }
        return null;
    }

    /** The state of the first animal of this kind on any map, e.g. "STANDING", or null when none is anywhere. */
    public String animalStateOnAnyMap(Kind kind) {
        for (Object area : areas().values()) {
            GameBoardActor animal = actorOn(field(area, area.getClass(), "gameStage"), kind);
            if (animal != null) {
                return ((com.mantkowicz.light.character.FarmAnimal) animal).getStateName();
            }
        }
        return null;
    }

    /** The state of the first animal of this kind on this map (e.g. "maps/coop.tmx"), or null when none is there. */
    public String animalStateOn(String map, Kind kind) {
        GameBoardActor animal = animalOn(map, kind);
        return animal == null ? null : ((FarmAnimal) animal).getStateName();
    }

    /** The cell of the first animal of this kind on this map, or null when none is there. */
    public Cell cellOn(String map, Kind kind) {
        GameBoardActor animal = animalOn(map, kind);
        return animal == null ? null : cellOf(animal.getTile());
    }

    /** Did the first chicken on this map come into the coop for the night (it goes back out in the morning)? */
    public boolean sleepsAwayOn(String map) {
        return ((Chicken) animalOn(map, Kind.CHICKEN)).sleepsAway();
    }

    /** Did the first animal of this kind on this map come into its shelter for the night (the coop, the barn)? */
    public boolean sleepsAwayOn(String map, Kind kind) {
        return ((com.mantkowicz.light.character.Sheltered) animalOn(map, kind)).sleepsAway();
    }

    private GameBoardActor animalOn(String map, Kind kind) {
        Object area = areas().get(map);
        return actorOn(field(area, area.getClass(), "gameStage"), kind);
    }

    /** How dark the curtain over the screen is while the player goes through a door: 0 (none) to 1 (black). */
    public float curtain() {
        Actor curtain = screenField("curtain");
        return curtain.getStage() == null ? 0 : curtain.getColor().a;
    }

    /** The path the game would walk from one cell to another (start excluded), or an empty list. */
    public List<Cell> path(Cell from, Cell to) {
        List<Cell> cells = new ArrayList<>();
        for (Tile tile : boardService().getPath(tile(from), tile(to)).getPathNodes()) {
            cells.add(cellOf(tile));
        }
        return cells;
    }

    /** The cell with the selector around it (where the player was sent), or null. */
    public Cell markedCell() {
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof TileSelector selector) {
                return selector.getTile() == null ? null : cellOf(selector.getTile());
            }
        }
        return null;
    }

    /** The left edge and the bottom of the selector ({@link #markedCell}) on the map. */
    public float[] markerXY() {
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof TileSelector) {
                return new float[]{actor.getX(), actor.getY()};
            }
        }
        throw new IllegalStateException("No selector on the map");
    }

    public List<Cell> neighbours(Cell cell) {
        List<Cell> cells = new ArrayList<>();
        for (Tile tile : tile(cell).getNeighbours()) {
            cells.add(cellOf(tile));
        }
        return cells;
    }

    /** The cells sharing a side with this one: from where a chest on it can be used. */
    public List<Cell> sideNeighbours(Cell cell) {
        List<Cell> cells = new ArrayList<>();
        for (Tile tile : tile(cell).getSideNeighbours()) {
            cells.add(cellOf(tile));
        }
        return cells;
    }

    /** The cells a chest or a creature on this one is used from ({@link Tile#getUsedFromNeighbours()}). */
    public List<Cell> usedFromNeighbours(Cell cell) {
        List<Cell> cells = new ArrayList<>();
        for (Tile tile : tile(cell).getUsedFromNeighbours()) {
            cells.add(cellOf(tile));
        }
        return cells;
    }

    public List<Cell> cells() {
        return new ArrayList<>(tilesByCell().keySet());
    }

    public boolean isAccessible(Cell cell) {
        return tile(cell).isAccessible();
    }

    private void describeScene(Snapshot snapshot) {
        Player player = (Player) actor(Kind.PLAYER);
        snapshot.line("player: cell=%s at=%s status=%s", cellOf(player.getTile()), playerPosition(),
                player.getStatus());
        if (has(Kind.DOG)) {
            snapshot.line("dog: cell=%s", cellOf(Kind.DOG));
        }
        snapshot.line("chest: cell=%s", chestCell());
        for (String item : itemsOnGround()) {
            snapshot.line("item on ground: %s", item);
        }
        OrthographicCamera camera = (OrthographicCamera) gameStage().getCamera();
        snapshot.line("camera: at=%s zoom=%s view=%sx%s", cameraPosition(), Snapshot.number(camera.zoom),
                Snapshot.number(camera.viewportWidth), Snapshot.number(camera.viewportHeight));
        snapshot.line("game stage shaded: %s", isGameStageShaded());
        for (Light light : lights()) {
            snapshot.line("torch: at=%s distance=%s color=%s", Snapshot.point(light.getX(), light.getY()),
                    Snapshot.number(light.getDistance()), light.getColor());
        }
        List<Group> buttons = menuButtons();
        snapshot.line("menu buttons: %d", buttons.size());
        for (Group button : buttons) {
            snapshot.line("  button at=%s scale=%s alpha=%s", Snapshot.point(button.getX(), button.getY()),
                    Snapshot.number(button.getScaleX()), alpha(button));
        }
        describeLabels(snapshot, "game stage", gameStage());
        describeLabels(snapshot, "notification stage", notificationStage());
        describeLabels(snapshot, "menu stage", menuStage());
        describeLabels(snapshot, "ui stage", uiStage());
        for (Actor actor : uiStage().getActors()) {
            float alpha = effectiveAlpha(actor);
            if (actor instanceof ActionButton && alpha > 0.01f) {
                snapshot.line("action button on ui stage: %s (a picture) at=%s alpha=%s", actor.getName(),
                        Snapshot.point(actor.getX(), actor.getY()), Snapshot.number(alpha));
            }
        }
    }

    /** Every label a player can see (effective alpha above zero), in drawing order. */
    private void describeLabels(Snapshot snapshot, String stageName, Stage stage) {
        List<Label> labels = new ArrayList<>();
        collectLabels(stage.getRoot(), labels);
        for (Label label : labels) {
            float alpha = effectiveAlpha(label);
            if (alpha > 0.01f && label.isVisible()) {
                Vector2 position = label.localToStageCoordinates(new Vector2());
                snapshot.line("text on %s: \"%s\" at=%s alpha=%s color=%s", stageName, label.getText(),
                        Snapshot.point(position), Snapshot.number(alpha), label.getStyle().fontColor);
            }
        }
    }

    private static void collectLabels(Actor actor, List<Label> labels) {
        if (!actor.isVisible()) {
            return;
        }
        if (actor instanceof Label label) {
            labels.add(label);
        }
        if (actor instanceof Group group) {
            for (Actor child : group.getChildren()) {
                collectLabels(child, labels);
            }
        }
    }

    private static float effectiveAlpha(Actor actor) {
        float alpha = 1;
        for (Actor current = actor; current != null; current = current.getParent()) {
            alpha *= current.getColor().a;
        }
        return alpha;
    }

    private static String alpha(Actor actor) {
        return Snapshot.number(effectiveAlpha(actor));
    }

    /** Is the fade shader (toggled with Q/W) active? The batch always has some shader, so compare with the fade one. */
    private boolean isGameStageShaded() {
        ShaderProgram fadeShader = field(gameStage(), gameStage().getClass(), "shaderProgram");
        return gameStage().getBatch().getShader() == fadeShader;
    }

    /** The chest leaves the board when collected, so it may be missing. */
    private String chestCell() {
        for (Actor actor : gameStage().getActors()) {
            if (actor instanceof Chest chest) {
                return chest.getTile() == null ? "off board" : cellOf(chest.getTile()).toString();
            }
        }
        return "gone";
    }

    // ---------------------------------------------------------------------------------------------- game internals

    private boolean has(Kind kind) {
        try {
            actor(kind);
            return true;
        } catch (IllegalStateException e) {
            return false;
        }
    }

    private GameBoardActor actor(Kind kind) {
        GameBoardActor found = actorOn(gameStage(), kind);
        if (found == null) {
            throw new IllegalStateException("No " + kind + " on the game stage");
        }
        return found;
    }

    /** The first actor of this kind on a map's stage, or null. */
    private static GameBoardActor actorOn(Stage stage, Kind kind) {
        Class<? extends GameBoardActor> type = switch (kind) {
            case PLAYER -> Player.class;
            case DOG -> Dog.class;
            case CHEST -> Chest.class;
            case COW -> Cow.class;
            case FIELD -> com.mantkowicz.light.character.Field.class;
            case CHICKEN, CHICKEN_BABY -> Chicken.class;
            case FROG -> Frog.class;
        };
        for (Actor actor : stage.getActors()) {
            if (type.isInstance(actor) && (!(actor instanceof Chicken chicken)
                    || chicken.getType() == ChickenType.valueOf(kind.name()))) {
                return type.cast(actor);
            }
        }
        return null;
    }

    /** The maps of the game (each a {@code game.Area}), by file name, the first the game started on. */
    private Map<String, Object> areas() {
        return screenField("areas");
    }

    private static String kindOf(TileObject object) {
        if (object instanceof TileSprite)
            return "SPRITE";
        if (object instanceof TileDog)
            return "DOG";
        if (object instanceof TileSpriteActor)
            return object.getObjectType().name();
        if (object instanceof TilePlayer)
            return "PLAYER";
        if (object instanceof TileLight)
            return "LIGHT";
        if (object instanceof TileGrass)
            return "GRASS";
        if (object instanceof TileDoor)
            return "DOOR";
        if (object instanceof TileFishingSpot)
            return "FISHING_SPOT";
        throw new IllegalStateException("Unknown tile object " + object.getClass());
    }

    /**
     * The tile's own picture, or for a map drawn from an atlas its layers' tilesets bottom first, e.g. "water+grass_tiles_v2"
     * (without the tile number: animated water changes it with the clock).
     */
    private static String backgroundName(Tile tile) {
        TextureRegion region = field(tile, Tile.class, "backgroundTexture");
        if (region == null) {
            List<String> layers = new ArrayList<>();
            SpriteBatch recorder = new SpriteBatch() {
                @Override
                public void draw(TextureRegion region, float x, float y, float width, float height) {
                    layers.add(regionName(region));
                }

                @Override
                public void draw(TextureRegion region, float x, float y, float originX, float originY, float width,
                        float height, float scaleX, float scaleY, float rotation) {
                    layers.add(regionName(region));
                }
            };
            try {
                tile.draw(recorder, 1);
            } finally {
                recorder.dispose();
            }
            return layers.isEmpty() ? "none" : String.join("+", layers);
        }
        if (region instanceof AtlasRegion atlasRegion) {
            return atlasRegion.name;
        }
        Texture texture = region.getTexture();
        return String.valueOf(texture);
    }

    private static List<TileObject> tileObjects(Tile tile) {
        return field(tile, Tile.class, "objects");
    }

    private Map<Cell, Tile> tilesByCell() {
        Map<Cell, Tile> tiles = new TreeMap<>();
        for (Tile tile : board().getTiles()) {
            tiles.put(cellOf(tile), tile);
        }
        return tiles;
    }

    private Tile tile(Cell cell) {
        Tile tile = tilesByCell().get(cell);
        if (tile == null) {
            throw new IllegalArgumentException("No tile at " + cell);
        }
        return tile;
    }

    /** Centre of a cell computed from the map geometry, so it also works for cells without a tile. */
    private static Vector2 cellCenter(Cell cell) {
        return new Vector2(cell.col() * CELL_SIZE + CELL_SIZE / 2f, cell.row() * CELL_SIZE + CELL_SIZE / 2f);
    }

    private static Cell cellOf(Tile tile) {
        int col = Math.round(tile.getX() / CELL_SIZE);
        int row = Math.round(tile.getY() / CELL_SIZE);
        return new Cell(col, row);
    }

    private Board board() {
        return screenField("board");
    }

    private BoardService boardService() {
        GameEventService events = screenField("gameEventService");
        return new BoardService(events, board().getTiles());
    }

    private Stage gameStage() {
        return screenField("gameStage");
    }

    private Stage menuStage() {
        return screenField("menuStage");
    }

    private Stage uiStage() {
        return screenField("uiStage");
    }

    /** Every actor on the UI stage, depth first. */
    private List<Actor> uiActors() {
        List<Actor> actors = new ArrayList<>();
        collectActors(uiStage().getRoot(), actors);
        return actors;
    }

    private static void collectActors(Actor actor, List<Actor> actors) {
        actors.add(actor);
        if (actor instanceof Group group) {
            for (Actor child : group.getChildren()) {
                collectActors(child, actors);
            }
        }
    }

    /** How many screen pixels wide a cell is drawn right now. */
    public float cellSizeOnScreen(Cell cell) {
        Vector2 left = gameStage()
                .stageToScreenCoordinates(new Vector2(cell.col() * CELL_SIZE, cell.row() * CELL_SIZE));
        Vector2 right = gameStage()
                .stageToScreenCoordinates(new Vector2((cell.col() + 1) * CELL_SIZE, cell.row() * CELL_SIZE));
        return right.x - left.x;
    }

    /** Where the centre of an actor on the map is on the screen: "x,y" in screen pixels (y down). */
    public String onScreen(Kind kind) {
        Vector2 screen = gameStage().stageToScreenCoordinates(actor(kind).getCenter().cpy());
        return Snapshot.number(screen.x) + "," + Snapshot.number(screen.y);
    }

    /** Where a button is on the screen and how big: "x,y wxh" in screen pixels (bottom-left corner, y down). */
    public String buttonOnScreen(String text) {
        for (Actor actor : uiActors()) {
            if (isButton(actor, text)) {
                Vector2 corner = uiStage().stageToScreenCoordinates(actor.localToStageCoordinates(new Vector2()));
                Vector2 opposite = uiStage().stageToScreenCoordinates(
                        actor.localToStageCoordinates(new Vector2(actor.getWidth(), actor.getHeight())));
                return Snapshot.number(corner.x) + "," + Snapshot.number(corner.y) + " "
                        + Snapshot.number(opposite.x - corner.x) + "x" + Snapshot.number(corner.y - opposite.y);
            }
        }
        throw new IllegalStateException("No \"" + text + "\" button on screen");
    }

    private Vector2 uiScreenPosition(Actor actor) {
        return screenPosition(uiStage(),
                actor.localToStageCoordinates(new Vector2(actor.getWidth() / 2f, actor.getHeight() / 2f)), true);
    }

    private Stage notificationStage() {
        return screenField("notificationStage");
    }

    private Array<Light> lights() {
        RayHandler rayHandler = screenField("rayHandler");
        return field(rayHandler, RayHandler.class, "lightList");
    }

    private List<Group> menuButtons() {
        List<Group> buttons = new ArrayList<>();
        for (Actor actor : menuStage().getActors()) {
            buttons.add((Group) actor);
        }
        return buttons;
    }

    private InputProcessor inputProcessor() {
        return game.inputProcessor();
    }

    private Vector2 gameScreenPosition(Vector2 world) {
        return gameScreenPosition(world, true);
    }

    /** Converts a world position to a screen position; a player can only click what is on screen. */
    private Vector2 gameScreenPosition(Vector2 world, boolean mustBeVisible) {
        return screenPosition(gameStage(), world, mustBeVisible);
    }

    private Vector2 menuScreenPosition(Group button) {
        return screenPosition(menuStage(), button.localToStageCoordinates(new Vector2()), true);
    }

    private Vector2 screenPosition(Stage stage, Vector2 stagePosition, boolean mustBeVisible) {
        Vector2 screen = stage.stageToScreenCoordinates(stagePosition.cpy());
        boolean visible = screen.x >= 0 && screen.y >= 0 && screen.x < game.screenWidth()
                && screen.y < game.screenHeight();
        if (!visible) {
            if (mustBeVisible) {
                throw new IllegalStateException("Target " + Snapshot.point(stagePosition) + " is not on screen");
            }
            return null;
        }
        return screen;
    }

    /**
     * A field of the game screen, or of the map the player is in (its area: board, stages, lights, events, features).
     */
    private <T> T screenField(String name) {
        Object screen = ((Game) game.game()).getScreen();
        if (AREA_FIELDS.contains(name)) {
            Object area = field(screen, screen.getClass(), "active");
            return field(area, area.getClass(), name);
        }
        return field(screen, screen.getClass(), name);
    }

    @SuppressWarnings("unchecked")
    private static <T> T field(Object owner, Class<?> declaringClass, String name) {
        try {
            Field field = declaringClass.getDeclaredField(name);
            field.setAccessible(true);
            return (T) field.get(owner);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(
                    "Game internals changed: update GameDriver (" + declaringClass.getSimpleName() + "." + name + ")",
                    e);
        }
    }
}
