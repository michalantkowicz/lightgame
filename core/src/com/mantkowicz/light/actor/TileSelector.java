package com.mantkowicz.light.actor;

import com.badlogic.gdx.graphics.g2d.TextureRegion;
import com.badlogic.gdx.math.Interpolation;
import com.badlogic.gdx.scenes.scene2d.Group;
import com.badlogic.gdx.scenes.scene2d.Touchable;
import com.badlogic.gdx.scenes.scene2d.actions.Actions;
import com.badlogic.gdx.scenes.scene2d.ui.Image;
import com.badlogic.gdx.utils.Align;
import com.mantkowicz.light.board.Tile;
import com.mantkowicz.light.board.WorldScale;
import com.mantkowicz.light.resources.ResourcesService;
import com.mantkowicz.light.resources.UiImage;

/**
 * The pack's white selector around a tile: a bracket in each of its corners, a little see-through, slowly getting
 * fainter and brighter. Around a creature it is in front of it and moves with it. Only a picture: taps go through it.
 */
public class TileSelector extends Group {
    /** Screen pixels per pixel of the picture (at the world's 8 the four brackets would cover the whole tile). */
    private static final float SCALE = 4;
    /** How far inside the tile's edges the brackets are. */
    private static final float INSET = 12;
    /** It goes from the one to the other and back, each way this long. */
    private static final float BRIGHT = 0.8f, FAINT = 0.35f, BLINK_SECONDS = 0.8f;
    private static final float FADE_SECONDS = 0.2f;

    private final Image topLeft, topRight, bottomLeft, bottomRight;
    private boolean shown;
    private Tile tile;
    /** The creature it goes along with, or null around a tile. */
    private GameBoardActor creature;
    /** Its place among the map's actors when it is on the ground (from its first use), before it comes to the front. */
    private int groundIndex = -1;

    public TileSelector(ResourcesService resources) {
        setTouchable(Touchable.disabled);
        setVisible(false);
        topLeft = bracket(resources, UiImage.SELECTOR_TOP_LEFT);
        topRight = bracket(resources, UiImage.SELECTOR_TOP_RIGHT);
        bottomLeft = bracket(resources, UiImage.SELECTOR_BOTTOM_LEFT);
        bottomRight = bracket(resources, UiImage.SELECTOR_BOTTOM_RIGHT);
    }

    private Image bracket(ResourcesService resources, UiImage picture) {
        TextureRegion region = resources.getUiImage(picture);
        Image image = new Image(region);
        image.setSize(region.getRegionWidth() * SCALE, region.getRegionHeight() * SCALE);
        addActor(image);
        return image;
    }

    /** Fades in around this tile, on the ground (already there, it just stays). */
    public void show(Tile tile) {
        show(tile, null, false);
    }

    /** The same in front of what stands on the tile, e.g. a chest. */
    public void showInFront(Tile tile) {
        show(tile, null, true);
    }

    /** Fades in around a creature, in front of it, and goes along with it when it moves. */
    public void showAround(GameBoardActor creature) {
        show(creature.getTile(), creature, true);
    }

    private void show(Tile tile, GameBoardActor creature, boolean inFront) {
        if (shown && creature == this.creature && (creature != null || tile == this.tile)) {
            return;
        }
        shown = true;
        this.tile = tile;
        this.creature = creature;
        if (groundIndex < 0) {
            groundIndex = getZIndex();
        }
        if (inFront) {
            toFront();
        } else {
            setZIndex(groundIndex);
        }
        if (creature == null) {
            place(tile.getX() + INSET, tile.getY() + INSET, tile.getWidth() - 2 * INSET, tile.getHeight() - 2 * INSET);
        } else {
            placeAroundTheCreature();
        }

        clearActions();
        setVisible(true);
        getColor().a = 0;
        addAction(Actions.sequence(Actions.alpha(BRIGHT, FADE_SECONDS),
                Actions.forever(Actions.sequence(Actions.alpha(FAINT, BLINK_SECONDS, Interpolation.sine),
                        Actions.alpha(BRIGHT, BLINK_SECONDS, Interpolation.sine)))));
    }

    /** In front of the creature it acts after it, so it is where the creature is now; also while it fades out. */
    @Override
    public void act(float delta) {
        super.act(delta);
        if (creature != null && isVisible()) {
            placeAroundTheCreature();
        }
    }

    /**
     * As wide as its picture (a cow's is wider than the tile) and a tile high: above that its picture has only room for
     * other animations.
     */
    private void placeAroundTheCreature() {
        Image picture = creature.getAvatar();
        place(creature.getX() + picture.getX(), creature.getY() + picture.getY(), picture.getWidth(),
                WorldScale.TILE_SIZE); // the brackets just outside the body
    }

    /** The brackets in the corners of this box. */
    private void place(float x, float y, float width, float height) {
        setBounds(x, y, width, height);
        topLeft.setPosition(0, height, Align.topLeft);
        topRight.setPosition(width, height, Align.topRight);
        bottomLeft.setPosition(0, 0, Align.bottomLeft);
        bottomRight.setPosition(width, 0, Align.bottomRight);
    }

    /** Fades out. */
    public void hide() {
        if (!shown) {
            return;
        }
        shown = false;
        clearActions();
        addAction(Actions.sequence(Actions.fadeOut(FADE_SECONDS), Actions.visible(false)));
    }

    /** The tile it is around (its creature's now), or null when it isn't shown (or is fading out). */
    public Tile getTile() {
        if (!shown) {
            return null;
        }
        return creature == null ? tile : creature.getTile();
    }

    /** Did the creature it is around leave the map (through a door)? */
    public boolean isCreatureGone() {
        return creature != null && creature.getStage() == null;
    }
}
