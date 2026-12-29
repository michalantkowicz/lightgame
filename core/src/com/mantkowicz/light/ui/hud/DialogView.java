package com.mantkowicz.light.ui.hud;

import com.badlogic.gdx.graphics.g2d.NinePatch;
import com.badlogic.gdx.graphics.g2d.TextureRegion;
import com.badlogic.gdx.scenes.scene2d.Actor;
import com.badlogic.gdx.scenes.scene2d.Group;
import com.badlogic.gdx.scenes.scene2d.InputEvent;
import com.badlogic.gdx.scenes.scene2d.InputListener;
import com.badlogic.gdx.scenes.scene2d.Touchable;
import com.badlogic.gdx.scenes.scene2d.actions.Actions;
import com.badlogic.gdx.scenes.scene2d.ui.Image;
import com.badlogic.gdx.scenes.scene2d.utils.ClickListener;
import com.badlogic.gdx.scenes.scene2d.utils.NinePatchDrawable;
import com.badlogic.gdx.utils.viewport.Viewport;
import com.mantkowicz.light.quest.Dialog;
import com.mantkowicz.light.resources.ResourcesService;
import com.mantkowicz.light.resources.UiImage;

import java.util.List;
import java.util.function.Consumer;

/**
 * An animal and the player talking, like a messenger, over the darkened map (instead of the HUD, {@link #open}).
 * From the bottom: the player's answers (one under another) with its face on their right; what the animal says, with
 * its face on the left; and the player's last answer, darkened, with its small face. An answer tapped shows bright
 * over the animal, which thinks for a moment ("...") and then says its next line. The answer without a next line ends
 * the talk. Taps anywhere else do nothing.
 */
public final class DialogView extends Group {
    /** The animal thinks this long; the answers can be tapped this long after they show (not by a hasty second tap). */
    static final float THINK_SECONDS = 0.9f, ANSWERS_SECONDS = 0.5f;
    /** Everything stands in a column this wide in the middle of the screen. */
    private static final float WIDTH = 800;
    private static final float MARGIN = 20, BOTTOM = 36, GAP = 28;
    private static final float ANSWER_WIDTH = WIDTH - 3 * MARGIN - Portrait.WIDTH - 4, ANSWER_HEIGHT = 100;
    /** Answers in pictures are higher, and next to each other. */
    private static final float PICTURE_ANSWER_HEIGHT = 168;
    private static final float MAP_DARKNESS = 0.45f, THINKING_BRIGHTNESS = 0.6f, LAST_BRIGHTNESS = 0.68f;
    /** Around the text in the animal's bubble and in the player's, and how wide they may be. */
    private static final float SAY_PAD_X = 40, SAY_PAD_Y = 32, LAST_PAD_X = 28, LAST_PAD_Y = 22;
    private static final float SAY_WIDTH = 572, LAST_WIDTH = 560;
    /** The player's small face: this many screen pixels per pack pixel, and where the head is on its picture. */
    private static final float SMALL_FACE_SCALE = 2;
    private static final int HEAD_X = 4, HEAD_Y = 1, HEAD_WIDTH = 27, HEAD_HEIGHT = 26;
    /**
     * The dialog box (30x28, pack pixels): its pointer (its first 4 columns, reaching 3 into the box), the box right of
     * it with borders of 6, and a plain row and column away from the pointer and the corners.
     */
    private static final int BOX_X = 4, BORDER = 6, BOX_WIDTH = 26, BOX_HEIGHT = 28, PLAIN = 7, PLAIN_WIDTH = 1,
            POINTER_Y = 9, POINTER_WIDTH = 7, POINTER_HEIGHT = 12;

    private final ResourcesService resources;
    private final Dialog dialog;
    private final UiImage animal;
    private final Consumer<Boolean> onEnd;
    private final Image darkness;
    private final Group column = new Group();

    /**
     * They talk, instead of the HUD, which is back when they are done.
     *
     * @param line   the line it begins with
     * @param animal its face
     * @param onEnd  what happens when the talk is over: true when the player refused
     */
    public static void open(Hud hud, ResourcesService resources, Dialog dialog, String line, UiImage animal,
            Consumer<Boolean> onEnd) {
        hud.setVisible(false);
        hud.getStage().addActor(new DialogView(resources, dialog, line, animal, refused -> {
            hud.setVisible(true);
            onEnd.accept(refused);
        }));
    }

    /** Do they talk now (the HUD is hidden only then)? */
    public static boolean isOpen(Hud hud) {
        return !hud.isVisible();
    }

    private DialogView(ResourcesService resources, Dialog dialog, String line, UiImage animal,
            Consumer<Boolean> onEnd) {
        this.resources = resources;
        this.dialog = dialog;
        this.animal = animal;
        this.onEnd = onEnd;
        darkness = new Image(resources.getTexture("black.png"));
        darkness.getColor().a = MAP_DARKNESS;
        addListener(new InputListener() {
            @Override
            public boolean touchDown(InputEvent event, float x, float y, int pointer, int button) {
                return true; // a tap anywhere (the darkness, a face, a bubble) stays here: nobody walks
            }
        });
        addActor(darkness);
        column.setTouchable(Touchable.childrenOnly);
        addActor(column);
        show(dialog.getLine(line), null);
    }

    /** The animal's line (null: it thinks) over the player's answers, under the player's last answer (or null). */
    private void show(Dialog.Line line, String last) {
        boolean thinking = line == null;
        column.clearChildren();
        List<Dialog.Answer> answers = thinking ? List.of() : line.answers();
        float answersHeight = Math.max(2, answers.size()) * (ANSWER_HEIGHT + GAP) - GAP;
        if (!answers.isEmpty() && DialogText.isEmoji(answers.get(0).text())) {
            addPictureAnswers(answers, BOTTOM + (answersHeight - PICTURE_ANSWER_HEIGHT) / 2f);
        } else {
            float y = BOTTOM + (answersHeight + answers.size() * (ANSWER_HEIGHT + GAP) - GAP) / 2f - ANSWER_HEIGHT;
            for (Dialog.Answer answer : answers) {
                add(answerButton(answer, ANSWER_WIDTH, ANSWER_HEIGHT), MARGIN, y);
                y -= ANSWER_HEIGHT + GAP;
            }
        }
        add(playersFace(line), WIDTH - MARGIN - Portrait.WIDTH, BOTTOM + (answersHeight - Portrait.HEIGHT) / 2f);

        float sayY = BOTTOM + answersHeight + GAP;
        add(new Portrait(resources, animal.name(), new Portrait.Idle("still", null, animal, 0)), MARGIN, sayY);
        Group say = bubble(thinking ? "..." : line.say(), SAY_WIDTH, SAY_PAD_X, SAY_PAD_Y, false, Portrait.HEIGHT / 2);
        add(say, MARGIN + Portrait.WIDTH + 4, sayY + Math.max(0, Portrait.HEIGHT - say.getHeight()) / 2f);

        if (last != null) {
            addLast(last, sayY + Math.max(Portrait.HEIGHT, say.getHeight()) + GAP, thinking ? 1 : LAST_BRIGHTNESS);
        }
    }

    /** Dark while the animal thinks (no line), else reacting to its line until the player answers. */
    private Portrait playersFace(Dialog.Line line) {
        Portrait player = new Portrait(resources, "teemo", Hud.AWAKE);
        if (line == null) {
            darken(player, THINKING_BRIGHTNESS);
        } else if (line.reaction() != null) {
            player.play(line.reaction(), Float.MAX_VALUE);
        }
        return player;
    }

    private void addPictureAnswers(List<Dialog.Answer> answers, float y) {
        float width = (ANSWER_WIDTH + GAP) / answers.size() - GAP;
        float x = MARGIN;
        for (Dialog.Answer answer : answers) {
            add(answerButton(answer, width, PICTURE_ANSWER_HEIGHT), x, y);
            x += width + GAP;
        }
    }

    private void addLast(String text, float y, float brightness) {
        Image face = new Image(new TextureRegion(resources.getUiImage(UiImage.TEEMO_STILL), HEAD_X, HEAD_Y, HEAD_WIDTH,
                HEAD_HEIGHT));
        face.setSize(HEAD_WIDTH * SMALL_FACE_SCALE, HEAD_HEIGHT * SMALL_FACE_SCALE);
        Group bubble = bubble(text, LAST_WIDTH, LAST_PAD_X, LAST_PAD_Y, true, 0);
        float faceX = WIDTH - MARGIN - face.getWidth();
        add(face, faceX, y + (bubble.getHeight() - face.getHeight()) / 2f);
        add(bubble, faceX - bubble.getWidth() - 4, y);
        face.setColor(brightness, brightness, brightness, 1);
        darken(bubble, brightness);
    }

    private void add(Actor actor, float x, float y) {
        actor.setPosition(Math.round(x), Math.round(y));
        column.addActor(actor);
    }

    private static void darken(Group group, float brightness) {
        for (Actor child : group.getChildren()) {
            child.setColor(brightness, brightness, brightness, 1);
            if (child instanceof Group inner) {
                darken(inner, brightness);
            }
        }
    }

    private Group answerButton(Dialog.Answer answer, float width, float height) {
        NinePatch patch = new NinePatch(resources.getUiNinePatch(UiImage.QUEST_BUTTON));
        patch.scale(Hud.SCALE, Hud.SCALE);
        Group button = new Group();
        button.setName("ANSWER " + answer.text());
        button.setSize(width, height);
        Image background = new Image(new NinePatchDrawable(patch));
        background.setSize(width, height);
        button.addActor(background);
        DialogText text = new DialogText(resources, answer.text(), width - 2 * BORDER * Hud.SCALE, Hud.SCALE);
        text.setPosition(Math.round((width - text.getWidth()) / 2f),
                Math.round((height - text.getHeight()) / 2f + Hud.SCALE)); // the button's side is under its face
        button.addActor(text);
        button.addListener(new ClickListener() {
            @Override
            public void clicked(InputEvent event, float x, float y) {
                choose(answer);
            }
        });
        button.setTouchable(Touchable.disabled);
        button.addAction(Actions.delay(ANSWERS_SECONDS, Actions.touchable(Touchable.enabled)));
        return button;
    }

    private void choose(Dialog.Answer answer) {
        if (answer.next() == null) {
            remove();
            onEnd.accept(answer.refuse());
            return;
        }
        show(null, answer.text());
        addAction(Actions.delay(THINK_SECONDS,
                Actions.run(() -> show(dialog.getLine(answer.next()), answer.text()))));
    }

    /**
     * The pack's dialog box around a text.
     *
     * @param fromRight its pointer is on its right (the player's), else on its left
     * @param pointerY  how high the pointer's middle is in a bubble higher than twice that; else it is in the middle
     */
    private Group bubble(String words, float maxWidth, float padX, float padY, boolean fromRight, float pointerY) {
        TextureRegion box = resources.getUiImage(UiImage.DIALOG_BOX);
        int[] x = {0, PLAIN, BOX_WIDTH - BORDER}, width = {BORDER, PLAIN_WIDTH, BORDER};
        int[] y = {0, PLAIN, BOX_HEIGHT - BORDER};
        TextureRegion[] parts = new TextureRegion[9];
        for (int i = 0; i < parts.length; i++) {
            parts[i] = new TextureRegion(box, BOX_X + x[i % 3], y[i / 3], width[i % 3], width[i / 3]);
        }
        NinePatch patch = new NinePatch(parts);
        patch.scale(Hud.SCALE, Hud.SCALE);
        float pointerOut = BOX_X * Hud.SCALE;
        DialogText text = new DialogText(resources, words, maxWidth - 2 * padX - pointerOut, Hud.SCALE);

        Group bubble = new Group();
        bubble.setSize(text.getWidth() + 2 * padX + pointerOut, text.getHeight() + 2 * padY);
        Image body = new Image(new NinePatchDrawable(patch));
        body.setBounds(fromRight ? 0 : pointerOut, 0, bubble.getWidth() - pointerOut, bubble.getHeight());
        bubble.addActor(body);
        TextureRegion tip = new TextureRegion(box, 0, POINTER_Y, POINTER_WIDTH, POINTER_HEIGHT);
        tip.flip(fromRight, false);
        Image pointer = new Image(tip);
        pointer.setSize(POINTER_WIDTH * Hud.SCALE, POINTER_HEIGHT * Hud.SCALE);
        float middle = pointerY > 0 ? Math.min(pointerY, bubble.getHeight() / 2f) : bubble.getHeight() / 2f;
        pointer.setPosition(fromRight ? bubble.getWidth() - pointer.getWidth() : 0,
                Math.round(middle - pointer.getHeight() / 2f));
        bubble.addActor(pointer);
        text.setPosition(body.getX() + padX, padY + 2);
        bubble.addActor(text);
        return bubble;
    }

    /** Over everything on the UI, over the whole screen whatever the window. */
    @Override
    public void act(float delta) {
        super.act(delta);
        if (getStage() == null) {
            return;
        }
        toFront();
        Viewport viewport = getStage().getViewport();
        setBounds(viewport.getCamera().position.x - viewport.getWorldWidth() / 2f,
                viewport.getCamera().position.y - viewport.getWorldHeight() / 2f, viewport.getWorldWidth(),
                viewport.getWorldHeight());
        darkness.setSize(getWidth(), getHeight());
        column.setPosition(Math.round((getWidth() - WIDTH) / 2f), 0);
    }
}
