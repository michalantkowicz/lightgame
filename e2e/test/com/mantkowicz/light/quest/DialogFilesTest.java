package com.mantkowicz.light.quest;

import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.graphics.g2d.BitmapFont;
import com.mantkowicz.light.e2e.GameDriver;
import com.mantkowicz.light.resources.Language;
import com.mantkowicz.light.resources.UiFont;
import com.mantkowicz.light.resources.UiImage;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Every quest's dialog file (android/assets/dialogs) is there in every language and can be talked through to its end. */
class DialogFilesTest {
    private static final int MOST_ANSWERS = 2;
    /** An answer longer than this doesn't fit its button. */
    private static final int LONGEST_ANSWER = 20;

    private static BitmapFont.BitmapFontData font;

    /** The game's files are read through a running (headless) game. */
    @BeforeAll
    static void startTheGame() {
        GameDriver.start(GameDriver.defaultMap());
        font = new BitmapFont.BitmapFontData(
                Gdx.files.internal("ui-pack/fonts/" + UiFont.PIXEL_7X7.getFont() + ".fnt"), false);
    }

    @Test
    void everyTalkOfEveryQuestEnds() {
        for (String name : QuestBook.getNames()) {
            for (Quest quest : QuestBook.create(name)) {
                for (QuestStep step : quest.getSteps()) {
                    if (step instanceof QuestStep.Talk talk) {
                        for (Language language : Language.values()) {
                            check(language + " " + name, Dialog.of(name, language), talk.getLine(), new HashSet<>());
                        }
                    }
                }
            }
        }
    }

    @Test
    void everyHelpAndTipCanBeShown() {
        for (Language language : Language.values()) {
            for (String name : QuestBook.getNames()) {
                for (Quest quest : QuestBook.create(name)) {
                    if (quest.hasDialog()) {
                        checkText(language + " " + name + ", help", Dialog.of(name, language).getHelp());
                    }
                }
            }
            assertTrue(Advice.tips(language).size() > 1, language + ": one tip is never said twice in a row");
            for (String tip : Advice.tips(language)) {
                checkText(language + " tips", tip);
            }
        }
    }

    /** The line, and every line its answers lead to: no way comes back to a line said before, so each one ends. */
    private static void check(String quest, Dialog dialog, String name, Set<String> before) {
        String where = quest + ", line " + name;
        assertTrue(before.add(name), where + " comes again: the talk may never end");
        Dialog.Line line = dialog.getLine(name);
        assertFalse(line.answers().isEmpty(), where + ": the player has no answer");
        assertTrue(line.answers().size() <= MOST_ANSWERS, where + ": too many answers");
        checkText(where, line.say());
        for (Dialog.Answer answer : line.answers()) {
            checkText(where, answer.text());
            assertTrue(answer.text().length() <= LONGEST_ANSWER, where + ": '" + answer.text() + "' is too long");
            assertFalse(answer.next() != null && answer.refuse(), where + ": refuse only counts where the talk ends");
            if (answer.next() != null) {
                check(quest, dialog, answer.next(), new HashSet<>(before));
            }
        }
    }

    /** The font has every letter, and what is in braces (a thing) or between colons (an emoji) has a picture. */
    private static void checkText(String where, String text) {
        for (String word : text.split(" ")) {
            if (word.startsWith("{")) {
                Thing.named(word.substring(1, word.length() - 1));
            } else if (word.startsWith(":")) {
                UiImage.emoji(word.substring(1, word.length() - 1));
            } else {
                assertTrue(word.chars().allMatch(letter -> font.hasGlyph((char) letter)),
                        where + ": the font has no letter for all of '" + word + "'");
            }
        }
    }
}
