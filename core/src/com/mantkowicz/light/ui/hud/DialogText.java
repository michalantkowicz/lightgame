package com.mantkowicz.light.ui.hud;

import com.badlogic.gdx.graphics.g2d.TextureRegion;
import com.badlogic.gdx.scenes.scene2d.Actor;
import com.badlogic.gdx.scenes.scene2d.Group;
import com.badlogic.gdx.scenes.scene2d.ui.Image;
import com.badlogic.gdx.scenes.scene2d.ui.Label;
import com.mantkowicz.light.quest.Thing;
import com.mantkowicz.light.resources.ResourcesService;
import com.mantkowicz.light.resources.UiImage;
import com.mantkowicz.light.ui.UiStyle;

import java.util.ArrayList;
import java.util.List;

/**
 * A dialog's text in lines at most this wide, as big as the HUD; a {@link Thing}'s name in braces is its picture,
 * an emoji's between colons that emoji.
 */
final class DialogText extends Group {
    /** Between words and between lines, in pack pixels. */
    private static final float SPACE = 4, LINE_GAP = 4;

    DialogText(ResourcesService resources, String text, float maxWidth) {
        List<Actor> row = new ArrayList<>();
        float x = 0;
        for (String word : text.split(" ")) {
            Actor piece = piece(resources, word);
            if (x > 0 && x + piece.getWidth() > maxWidth) {
                addRow(row);
                x = 0;
            }
            piece.setX(x);
            row.add(piece);
            setWidth(Math.max(getWidth(), x + piece.getWidth()));
            x += piece.getWidth() + SPACE * Hud.SCALE;
        }
        addRow(row);
    }

    /** Under the rows so far, which move up; its words and pictures have their middles on one line. */
    private void addRow(List<Actor> row) {
        float height = 0;
        for (Actor piece : row) {
            height = Math.max(height, piece.getHeight());
        }
        float up = height + (getHeight() > 0 ? LINE_GAP * Hud.SCALE : 0);
        for (Actor above : getChildren()) {
            above.moveBy(0, up);
        }
        for (Actor piece : row) {
            piece.setY(Math.round((height - piece.getHeight()) / 2f));
            addActor(piece);
        }
        setHeight(getHeight() + up);
        row.clear();
    }

    private static Actor piece(ResourcesService resources, String word) {
        if (word.startsWith("{")) {
            return picture(Thing.named(word.substring(1, word.length() - 1)).create(resources).getPicture());
        }
        if (isEmoji(word)) {
            return picture(resources.getUiImage(UiImage.emoji(word.substring(1, word.length() - 1))));
        }
        return word(resources, word);
    }

    /** Does the text begin with an emoji (then it is all pictures)? */
    static boolean isEmoji(String text) {
        return text.startsWith(":");
    }

    private static Actor word(ResourcesService resources, String word) {
        Label label = new Label(word, new Label.LabelStyle(resources.getFont(), UiStyle.TEXT));
        label.setFontScale(Hud.SCALE);
        label.setSize(label.getPrefWidth(), label.getPrefHeight());
        return label;
    }

    private static Actor picture(TextureRegion region) {
        Image picture = new Image(region);
        picture.setSize(region.getRegionWidth() * Hud.SCALE, region.getRegionHeight() * Hud.SCALE);
        return picture;
    }
}
