package com.mantkowicz.light.feature;

import com.badlogic.gdx.math.Interpolation;
import com.badlogic.gdx.scenes.scene2d.Actor;
import com.badlogic.gdx.scenes.scene2d.Group;
import com.badlogic.gdx.scenes.scene2d.Touchable;
import com.badlogic.gdx.scenes.scene2d.actions.Actions;
import com.badlogic.gdx.scenes.scene2d.ui.Image;
import com.mantkowicz.light.actor.Creature;
import com.mantkowicz.light.actor.Item;
import com.mantkowicz.light.character.Player;
import com.mantkowicz.light.context.GameContext;
import com.mantkowicz.light.ui.hud.DialogView;
import com.mantkowicz.light.ui.hud.Hud;

import java.util.function.Consumer;
import java.util.function.Supplier;

/**
 * Giving a creature something (its favourite, what its quest waits for), one step after another, one at a time:
 * <ol>
 * <li>every action button over the player and the creature fades out, the bubbles go (the face's, the creature's
 * quest), and the creature stops where it is, waiting ({@link Creature#awaitGift});</li>
 * <li>after {@link #SHOW_SECONDS} a picture of the thing shows over the player's head, jumping up and down once, held
 * up (the thing itself stays in its slot);</li>
 * <li>{@link #HOLD_SECONDS} later it hops over to the creature; as it lands, the thing leaves its slot and the creature
 * gets it (it eats it, shows its hearts, and gives back what its quest gives). Gone from its slot meanwhile (thrown
 * out), nothing is given.</li>
 * </ol>
 * While it goes on the creature buttons don't come back ({@link CreatureButtons#add}). Only on the map the player is
 * in ({@link PlayerFeature}); the player going away, nothing is given.
 */
public class Giving implements PlayerFeature {
    /**
     * How long the buttons fade before the thing shows over the player's head; from then until it hops over to the
     * creature (its jump over the head, a moment held up); how long that hop takes.
     */
    static final float SHOW_SECONDS = 1, HOLD_SECONDS = 0.9f, HOP_SECONDS = 0.6f;
    /** Its jump as it shows over the head: this high, this long. */
    private static final float JUMP = 30, JUMP_SECONDS = 0.5f;
    /** The thing held up: screen pixels per pixel of its picture (as on the ground), how far it sinks into the head (owner: 24 was too low). */
    private static final float SCALE = 6, INTO_THE_HEAD = 0;
    /** How much higher than the higher of its ends the hop goes. */
    private static final float ARC = 60;

    private final GameContext context;
    private final Player player;
    private final Hud hud;
    private Creature to;
    /** What is given (its picture over the head); it stays in its slot until it lands. */
    private Item shown;
    private Supplier<Item> takeOut;
    private Consumer<Item> landed;
    private float time;
    /** Over the player's head (it follows it), with the thing in it (which jumps). */
    private Group held;
    private boolean hopping;

    public Giving(GameContext context, Player player, Hud hud) {
        this.context = context;
        this.player = player;
        this.hud = hud;
    }

    /** Is something being given right now? */
    public boolean isOn() {
        return to != null;
    }

    /** Do the buttons over creatures stay away: something is given, or an animal and the player talk? */
    boolean hidesButtons() {
        return isOn() || DialogView.isOpen(hud);
    }

    /**
     * Starts giving the creature something (nothing happens while something else is being given).
     *
     * @param shown   what is given (its picture over the player's head)
     * @param takeOut takes the thing out of its slot as it lands; null when it is gone meanwhile (then nothing is
     *                given)
     * @param landed  what happens as it lands on the creature (it gets it)
     */
    void start(Creature creature, Item shown, Supplier<Item> takeOut, Consumer<Item> landed) {
        if (isOn()) {
            return;
        }
        to = creature;
        this.shown = shown;
        this.takeOut = takeOut;
        this.landed = landed;
        time = 0;
        creature.awaitGift();
        creature.setOfferShown(false);
        hud.hideBubble();
    }

    @Override
    public void run(float delta) {
        if (!isOn()) {
            return;
        }
        time += delta;
        if (held == null && time >= SHOW_SECONDS) {
            hold();
        }
        if (held != null && !hopping) {
            keepOverTheHead();
            if (time >= SHOW_SECONDS + HOLD_SECONDS) {
                hop();
            }
        }
    }

    /** The thing's picture over the player's head, as if held up in its paws: it jumps up and down once. */
    private void hold() {
        Image picture = new Image(shown.getPicture());
        picture.setSize(shown.getPicture().getRegionWidth() * SCALE, shown.getPicture().getRegionHeight() * SCALE);
        picture.addAction(Actions.sequence(Actions.moveBy(0, JUMP, JUMP_SECONDS / 2, Interpolation.pow2Out),
                Actions.moveBy(0, -JUMP, JUMP_SECONDS / 2, Interpolation.pow2In)));
        held = new Group();
        held.setName("held " + CreatureButtons.nameOf(shown));
        held.setSize(picture.getWidth(), picture.getHeight());
        held.setTouchable(Touchable.disabled);
        held.addActor(picture);
        keepOverTheHead();
        player.getParent().addActor(held); // over everyone on the map
    }

    private void keepOverTheHead() {
        held.setPosition(Math.round(player.getX() + (player.getWidth() - held.getWidth()) / 2f),
                player.getY() + player.getHeight() + Player.OVER_ITS_TILE - INTO_THE_HEAD);
    }

    /** It hops over to the creature in an arc; the creature gets it as it lands. */
    private void hop() {
        hopping = true;
        Actor creature = to.getActor();
        float toX = creature.getX() + (creature.getWidth() - held.getWidth()) / 2f;
        float toY = creature.getY() + creature.getHeight() - INTO_THE_HEAD; // as high over it as over the player
        float top = Math.max(held.getY(), toY) + ARC;
        held.addAction(Actions.sequence(
                Actions.parallel(Actions.moveBy(toX - held.getX(), 0, HOP_SECONDS),
                        Actions.sequence(Actions.moveBy(0, top - held.getY(), HOP_SECONDS / 2, Interpolation.pow2Out),
                                Actions.moveBy(0, toY - top, HOP_SECONDS / 2, Interpolation.pow2In))),
                Actions.run(this::land),
                Actions.removeActor()));
    }

    /** It landed: the thing leaves its slot and the creature gets it (gone from its slot meanwhile: nothing). */
    private void land() {
        Item given = takeOut.get();
        if (given == null) {
            stop();
            return;
        }
        Consumer<Item> whenLanded = landed;
        Creature creature = to;
        reset();
        creature.setOfferShown(true);
        whenLanded.accept(given);
    }

    /** Nothing is given after all: the creature goes on. */
    private void stop() {
        to.stopAwaitingGift();
        to.setOfferShown(true);
        if (held != null) {
            held.remove();
        }
        reset();
    }

    private void reset() {
        to = null;
        takeOut = null;
        landed = null;
        shown = null;
        held = null;
        hopping = false;
        time = 0;
    }

    /** The player went through a door meanwhile: nothing is given (the thing is still in its slot). */
    @Override
    public void playerLeft() {
        if (isOn()) {
            stop();
        }
    }

    /** What is being given and where it is now, e.g. "carrot held" (for tests), or "none". */
    public String describe() {
        if (!isOn()) {
            return "none";
        }
        if (held == null) {
            return "waiting";
        }
        return CreatureButtons.nameOf(shown) + (hopping ? " hopping" : " held");
    }
}
