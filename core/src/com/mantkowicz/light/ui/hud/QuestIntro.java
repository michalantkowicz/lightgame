package com.mantkowicz.light.ui.hud;

import com.badlogic.gdx.graphics.Color;
import com.badlogic.gdx.math.Interpolation;
import com.badlogic.gdx.scenes.scene2d.Actor;
import com.badlogic.gdx.scenes.scene2d.Group;
import com.badlogic.gdx.scenes.scene2d.Touchable;
import com.badlogic.gdx.scenes.scene2d.actions.Actions;

/**
 * A quest just started shows itself first (owner): the quest row's brown button, {@link #SCALE} times as big, in the
 * middle of the screen, empty; the animal's face pops in, then the arrow, then what it wants; then it shrinks and flies
 * down to its place over the backpack. There the golden slot pops in with what it wants inside, which shakes and turns
 * into its dark brown shape (bring me this; owner: the slot belongs there, not in the middle), and the X and the time
 * line come. Meanwhile nothing on it can be tapped.
 */
final class QuestIntro {
    /** How big the row is in the middle of the screen (owner: 2 was too small). */
    static final float SCALE = 2.6f;
    /** When each step starts (seconds from the start) and how long a pop takes. */
    private static final float FACE_AT = 0.3f, ARROW_AT = 0.8f, WANTED_AT = 1.3f, FLY_AT = 2.2f, SLOT_AT = 2.9f,
            SHAKE_AT = 3.4f, BROWN_AT = 3.9f, CONTROLS_AT = 4.5f, POP_SECONDS = 0.35f, SHAKE_SECONDS = 0.5f,
            BROWN_SECONDS = 0.5f, FLY_SECONDS = 0.6f, CONTROLS_SECONDS = 0.3f;
    /** How far it moves to each side when it shakes. */
    private static final float SHAKE = 6;

    private final QuestPanel panel;
    private boolean on;
    private float time;

    QuestIntro(QuestPanel panel) {
        this.panel = panel;
    }

    boolean isOn() {
        return on;
    }

    /** Plays it from the start; it ends with the row at its home ({@code homeX}, {@code homeY}: over the backpack). */
    void play(float homeX, float homeY, Color shape) {
        on = true;
        time = 0;
        panel.clearActions();
        panel.setTouchable(Touchable.disabled);
        panel.setScale(SCALE);
        keepInTheMiddle();
        Actor[] pictures = {panel.getFace(), panel.getArrow(), panel.getWanted()};
        float[] at = {FACE_AT, ARROW_AT, WANTED_AT};
        for (int i = 0; i < pictures.length; i++) {
            pictures[i].clearActions();
            pop(pictures[i], at[i]);
        }
        panel.getSlot().clearActions();
        pop(panel.getSlot(), SLOT_AT);
        Actor item = panel.getIntroItem();
        item.clearActions();
        pop(item, SLOT_AT);
        item.addAction(Actions.sequence(Actions.delay(SHAKE_AT),
                Actions.moveBy(-SHAKE, 0, SHAKE_SECONDS / 6), Actions.moveBy(2 * SHAKE, 0, SHAKE_SECONDS / 3),
                Actions.moveBy(-2 * SHAKE, 0, SHAKE_SECONDS / 3), Actions.moveBy(SHAKE, 0, SHAKE_SECONDS / 6),
                Actions.parallel(Actions.color(new Color(shape.r, shape.g, shape.b, 0), BROWN_SECONDS))));
        Actor brown = panel.getShape();
        brown.clearActions();
        brown.getColor().a = 0;
        brown.addAction(Actions.sequence(Actions.delay(BROWN_AT), Actions.alpha(1, BROWN_SECONDS)));
        for (Actor control : new Actor[]{panel.getCancel(), panel.getTrack(), panel.getLine()}) {
            control.clearActions();
            control.getColor().a = 0;
            control.addAction(Actions.sequence(Actions.delay(CONTROLS_AT), Actions.alpha(1, CONTROLS_SECONDS)));
        }
        panel.addAction(Actions.sequence(Actions.delay(FLY_AT),
                Actions.parallel(Actions.moveTo(homeX, homeY, FLY_SECONDS, Interpolation.pow2),
                        Actions.scaleTo(1, 1, FLY_SECONDS, Interpolation.pow2)),
                Actions.delay(CONTROLS_AT + CONTROLS_SECONDS - FLY_AT - FLY_SECONDS), Actions.run(this::end)));
        // the golden slot pops in only over the backpack (its pop starts after the flight)
    }

    /** Until it flies down, it stays in the middle of the screen (the window may change); it is over everything. */
    void update(float delta) {
        time += delta;
        if (on && time < FLY_AT) {
            keepInTheMiddle();
        }
        if (on && panel.getParent() != null) {
            panel.getParent().toFront(); // over the action buttons on the map (they come later on the UI stage)
        }
    }

    private void keepInTheMiddle() {
        Group hud = panel.getParent();
        if (hud != null) {
            // the brown button in the middle (the golden slot right of it comes later, over the backpack)
            panel.setPosition(Math.round((hud.getWidth() - panel.getRowWidth() * SCALE) / 2f),
                    Math.round((hud.getHeight() - panel.getHeight() * SCALE) / 2f));
        }
    }

    /** Hidden, then it pops in (grows from nothing, a little past its size and back). */
    private static void pop(Actor actor, float at) {
        actor.setOrigin(actor.getWidth() / 2f, actor.getHeight() / 2f);
        actor.setScale(0);
        actor.getColor().a = 1;
        actor.addAction(Actions.sequence(Actions.delay(at),
                Actions.scaleTo(1, 1, POP_SECONDS, Interpolation.swingOut)));
    }

    private void end() {
        on = false;
        panel.setTouchable(Touchable.childrenOnly);
    }
}
