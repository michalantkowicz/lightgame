package com.mantkowicz.light.character;

import com.badlogic.gdx.graphics.g2d.Batch;
import com.badlogic.gdx.graphics.glutils.ShaderProgram;
import com.badlogic.gdx.math.Vector2;
import com.badlogic.gdx.scenes.scene2d.Touchable;
import com.badlogic.gdx.utils.TimeUtils;
import com.mantkowicz.light.actor.Collecting;
import com.mantkowicz.light.actor.GameBoardActor;
import com.mantkowicz.light.actor.Inventory;
import com.mantkowicz.light.actor.Item;
import com.mantkowicz.light.actor.LookAtMeOnClickListener;
import com.mantkowicz.light.actor.PlayerMoveEvent;
import com.mantkowicz.light.actor.Stamina;
import com.mantkowicz.light.actor.Status;
import com.mantkowicz.light.actor.StopWalkingOnTapListener;
import com.mantkowicz.light.context.GameContext;
import com.mantkowicz.light.debug.Debug;
import com.mantkowicz.light.event.GameEventService;
import com.mantkowicz.light.plugin.AnimationPlugin;
import com.mantkowicz.light.plugin.BoardMovementPlugin;
import com.mantkowicz.light.plugin.HopPlugin;
import com.mantkowicz.light.resources.Action;
import com.mantkowicz.light.resources.Direction;
import com.mantkowicz.light.resources.ResourcesService;
import com.mantkowicz.light.resources.Sprite;

import java.util.ArrayList;

import static com.mantkowicz.light.actor.GameActorType.PLAYER;
import static com.mantkowicz.light.actor.Status.IDLE;
import static com.mantkowicz.light.actor.Status.MOVEMENT;
import static com.mantkowicz.light.debug.Debug.Tool.DARKNESS_EXCLAMATION;

public class Player extends GameBoardActor implements Collecting {
    /** The rabbit's sprite sheet; the player is one tile big, the picture sticks out. */
    private static final Sprite SPRITE = Sprite.RABBIT;
    private static final String DESCRIPTION = "player";
    /** How far its head sticks out of its tile (3 art pixels): what shows over its head starts from there (written out: PMD's import limit). */
    public static final float OVER_ITS_TILE = 3 * com.mantkowicz.light.board.WorldScale.PIXEL_SCALE;
    /** Walking pace: seconds to cross one tile (bigger is slower). */
    private static final float SECONDS_PER_TILE = 0.4f;
    /** How high the rabbit hops (px) and how long one hop takes: two hops per tile. */
    private static final float HOP_HEIGHT = 10f;
    private static final float HOP_DURATION = SECONDS_PER_TILE / 2;
    /** Three by design: few enough for the youngest players. The HUD shows a backpack slot for each. */
    private static final int INVENTORY_SIZE = 3;

    private final GameEventService gameEventService;
    private final Shared shared;
    private final AnimationPlugin animationPlugin;
    private final BoardMovementPlugin boardMovementPlugin;
    private Long lastIdleChange;

    /**
     * What every map's rabbit shares (each map has a rabbit of its own, on the map only while the player is there; see
     * the game screen's areas): whatever the player has to keep when it goes through a door belongs here. What lives in
     * the rabbit itself (where it walks, its animation) starts again on the other map.
     */
    private static final class Shared {
        final Inventory inventory = new Inventory(INVENTORY_SIZE, new ArrayList<Item>());
        final Stamina stamina = new Stamina();
    }

    public Player(GameContext context) {
        this(context, new Shared());
    }

    /**
     * The rabbit on another map: it shares what the one there has ({@link Shared}: the same backpack, as tired).
     */
    public Player(GameContext context, Player elsewhere) {
        this(context, elsewhere.shared);
    }

    private Player(GameContext context, Shared shared) {
        super(PLAYER, context, DESCRIPTION);
        gameEventService = context.getGameEventService();
        this.shared = shared;
        lastIdleChange = TimeUtils.millis();
        ResourcesService resourcesService = context.getResourcesService();
        createAvatar(resourcesService.getAnimation(SPRITE, Action.IDLE, Direction.DOWN).getKeyFrame(0),
                resourcesService.getSpriteSheet(SPRITE));

        boardMovementPlugin = new BoardMovementPlugin(this, context, SECONDS_PER_TILE);
        addPlugin(boardMovementPlugin);
        addPlugin(new HopPlugin(this, HOP_HEIGHT, HOP_DURATION));
        animationPlugin = new AnimationPlugin(this, resourcesService, SPRITE);
        addPlugin(animationPlugin);

        PlayerNotificationPlugin playerNotificationPlugin = new PlayerNotificationPlugin(this, context);
        if (Debug.isOn(DARKNESS_EXCLAMATION)) {
            addPlugin(playerNotificationPlugin);
        }

        addListener(new LookAtMeOnClickListener(this, gameEventService));
        addListener(new StopWalkingOnTapListener(this, context.getBoardService(), gameEventService));
        setTouchable(Touchable.enabled);
    }

    /** Through doors, yes; but it isn't moved: each map has a rabbit of its own, with the same backpack. */
    @Override
    public boolean goesThroughDoors() {
        return true;
    }

    @Override
    public void draw(Batch batch, float parentAlpha) {
        // The player is drawn with the batch's default shader, not the game stage's custom one.
        ShaderProgram stageShader = batch.getShader();
        batch.setShader(null);
        super.draw(batch, parentAlpha);
        batch.setShader(stageShader);
    }

    @Override
    public void setStatus(Status status) {
        if (IDLE.equals(status)) {
            lastIdleChange = TimeUtils.millis();
        } else {
            lastIdleChange = null;
        }
        if (MOVEMENT.equals(status) && IDLE.equals(getStatus())) {
            gameEventService.post(new PlayerMoveEvent(this));
        }
        super.setStatus(status);
    }

    public long getIdleLength() {
        if (lastIdleChange != null) {
            return TimeUtils.millis() - lastIdleChange;
        }
        return 0;
    }

    /**
     * The animation being played, e.g. "rabbit/walk_left".
     */
    public String getCurrentAnimation() {
        return animationPlugin.getCurrentAnimation();
    }

    /**
     * Waters what is at {@code target} (a stage point, e.g. a field's middle next to the player): the rabbit tips its
     * watering can once, facing up when it is above, facing down otherwise (also when it is left or right: the owner
     * prefers that pose to the side ones). The can never runs dry.
     */
    public void water(Vector2 target) {
        Vector2 from = getCenter();
        float dx = target.x - from.x;
        float dy = target.y - from.y;
        boolean above = dy > 0 && Math.abs(dy) >= Math.abs(dx);
        animationPlugin.playOnce(Action.WATER, above ? Direction.UP : Direction.DOWN);
    }

    /**
     * Swings its scythe once, facing down (the only direction it has: 8 frames, 0.8 s); walking off stops it.
     */
    public void scythe() {
        animationPlugin.playOnce(Action.SCYTHE, Direction.DOWN);
    }

    /**
     * A fishing pose (facing left, the only way it fishes): CAST once (then still), WAIT, BITE (the rod shakes) or PULL
     * once; held until {@link #stopFishing()} or walking off.
     */
    public void fish(Action pose) {
        animationPlugin.pose(Sprite.RABBIT_FISHING, pose, Direction.LEFT, pose == Action.WAIT || pose == Action.BITE);
    }

    /** Puts the rod away: standing as before. */
    public void stopFishing() {
        animationPlugin.endPose();
    }

    /** Its fishing pose now (CAST, WAIT, BITE, PULL), or null when it isn't fishing. */
    public Action getFishingPose() {
        return animationPlugin.getPose();
    }

    /** Is it swinging its scythe right now? */
    public boolean isScything() {
        return animationPlugin.isPlayingOnce(Action.SCYTHE);
    }

    /** The tile the player walks to, or null while it stands (written out: the class is at PMD's import limit). */
    public com.mantkowicz.light.board.Tile getWalkTarget() {
        return boardMovementPlugin.getTarget();
    }

    /** How much strength the player has left: lower it as time passes or for hard work, fill it after sleeping. */
    public Stamina getStamina() {
        return shared.stamina;
    }

    @Override
    public Inventory getInventory() {
        return shared.inventory;
    }
}
