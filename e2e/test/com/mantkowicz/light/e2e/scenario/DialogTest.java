package com.mantkowicz.light.e2e.scenario;

import com.badlogic.gdx.Gdx;
import com.mantkowicz.light.e2e.Cell;
import com.mantkowicz.light.e2e.GameDriver;
import com.mantkowicz.light.e2e.GameDriver.Kind;
import com.mantkowicz.light.e2e.TestMap;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Talks in quests (quest.Dialog, ui.hud.DialogView), with level 1's cow quest (giveMilk): its button opens the talk
 * instead of the HUD; the player answers line by line and always ends it; agreed, the quest goes on; refused, it ends
 * and is offered again later; the pumpkin given and eaten, the cow says thanks and gives its milk.
 */
class DialogTest {
    private static final TestMap MEADOW = TestMap.of(
            "~~~~~~~~~",
            "~.......~",
            "~...K...~",
            "~...P...~",
            "~.......~",
            "~~~~~~~~~")
            .with('K', "COW", Map.of("quests", "giveMilk"));

    @Test
    void agreedTheQuestGoesOnAndEndsWithThanks() {
        GameDriver game = talking();
        assertEquals(List.of("What food?", "Bye!"), game.answers());
        assertFalse(game.questPanelShown(), "nothing to bring yet");
        answer(game, "What food?");
        answer(game, "Okay!");
        assertTrue(game.isTalking());
        game.answer("Bye bye!");
        game.frames(2);
        assertFalse(game.isTalking(), "the player's last word ends it");
        assertTrue(game.quest().contains("-> pumpkin slot=- line=100%"),
                "its time starts after the talk: " + game.quest());
        assertTrue(game.questIntroShown());
        game.waitForQuestIntro();

        Cell rabbit = game.playerCell();
        Cell beside = new Cell(rabbit.col() - 1, rabbit.row());
        game.dropCrop("pumpkin", beside);
        game.seconds(1);
        game.click(beside);
        game.seconds(1.5f);
        game.click(rabbit);
        for (int frame = 0; frame < 15 * 60 && !game.buttonAlphas("DELIVER").equals(List.of(1f)); frame++) {
            game.frames(1); // the cow may be on its way somewhere
        }
        game.clickButton("DELIVER");
        game.finishGiving();
        assertFalse(game.isTalking(), "first it eats");
        for (int frame = 0; frame < 15 * 60 && !game.isTalking(); frame++) {
            game.frames(1);
        }
        assertEquals(List.of("Thank you!"), game.answers());
        assertEquals(List.of(), game.itemsOnGround(), "the milk comes after the thanks");
        game.seconds(1);
        game.answer("Thank you!");
        game.seconds(1.5f);
        assertEquals("none", game.quest());
        assertTrue(game.itemsOnGround().stream().anyMatch(item -> item.startsWith("Milk cell=")),
                "its milk: " + game.itemsOnGround());
        assertFalse(game.crashed());
    }

    @Test
    void refusedTheQuestIsOfferedAgainLater() {
        GameDriver game = talking();
        answer(game, "Bye!");
        game.answer("Bye bye!");
        game.frames(2);
        assertFalse(game.isTalking());
        assertEquals("none", game.quest());
        assertFalse(game.questPanelShown());
        assertEquals("none", game.questOffered(Kind.COW), "not at once");
        game.seconds(22);
        assertEquals("giveMilk", game.questOffered(Kind.COW));
        assertFalse(game.crashed());
    }

    /** A hasty second tap chooses nothing, nor does a tap beside the answers; the rabbit doesn't walk. */
    @Test
    void onlyAnAnswerTappedCalmlyCounts() {
        GameDriver game = GameDriver.start(MEADOW.write("dialog-meadow"));
        game.seconds(23);
        Cell rabbit = game.playerCell();
        game.clickButton("QUEST");
        game.frames(2);
        game.answer("Bye!");
        game.seconds(1);
        assertEquals(List.of("What food?", "Bye!"), game.answers(), "tapped too soon");
        game.click(new Cell(rabbit.col() + 1, rabbit.row()));
        game.seconds(1);
        assertTrue(game.isTalking());
        assertEquals(rabbit, game.playerCell());
        assertEquals(List.of(), game.buttonAlphas("STROKE"), "no buttons over the cow meanwhile");
        assertFalse(game.crashed());
    }

    @Test
    void theRabbitReactsUntilThePlayerAnswers() {
        GameDriver game = talking();
        assertEquals("TEEMO_SURPRISED", game.reactionInTalk());
        game.seconds(20);
        assertEquals("TEEMO_SURPRISED", game.reactionInTalk(), "over and over");
        game.answer("What food?");
        game.frames(10);
        assertEquals("idle", game.reactionInTalk(), "answered");
        game.seconds(1.5f);
        assertEquals("idle", game.reactionInTalk(), "a line without a reaction");
        assertFalse(game.crashed());
    }

    @Test
    void theFaceTappedSaysTheQuestsHelpElseATip() {
        GameDriver game = GameDriver.start(MEADOW.write("dialog-meadow"));
        String help = "Find a pumpkin {pumpkin} and give it to the cow.";
        String last = "";
        for (int tap = 0; tap < 10; tap++) {
            game.tapFace();
            game.frames(2);
            assertNotNull(game.faceSays());
            assertNotEquals(last, game.faceSays(), "not the same tip twice in a row");
            assertNotEquals(help, game.faceSays());
            last = game.faceSays();
        }
        game.seconds(23);
        assertNull(game.faceSays(), "gone by itself");
        game.clickButton("QUEST");
        game.seconds(1);
        answer(game, "What food?");
        answer(game, "Okay!");
        game.answer("Bye bye!");
        game.frames(2);
        game.waitForQuestIntro();
        game.tapFace();
        game.frames(2);
        assertEquals(help, game.faceSays());
        game.seconds(4);
        assertEquals(help, game.faceSays(), "long enough to read it");
        assertFalse(game.crashed());
    }

    /** Bug: a tap on a face or on the animal's bubble walked the rabbit to the tile under it. */
    @Test
    void tapsOnTheFacesAndTheBubbleStayInTheTalk() {
        GameDriver game = GameDriver.start(TestMap.of(
                "~~~~~~~~~~~",
                "~....K....~",
                "~....P....~",
                "~.........~",
                "~.........~",
                "~.........~",
                "~.........~",
                "~.........~",
                "~.........~",
                "~~~~~~~~~~~").with('K', "COW", Map.of("quests", "giveMilk")).write("dialog-field"));
        game.seconds(23);
        Cell rabbit = game.playerCell();
        game.clickButton("QUEST");
        game.seconds(1);
        game.tapFacesAndBubbleOfTheTalk();
        game.seconds(1);
        assertEquals(rabbit, game.playerCell());
        assertEquals(List.of("What food?", "Bye!"), game.answers());
        assertFalse(game.crashed());
    }

    @Test
    void theyTalkInTheLanguageChosenInTheSettings() {
        assertEquals(List.of("Co zjesz?", "Pa!"), answersIn("pl"));
        assertEquals(List.of(":yes:", ":no:"), answersIn("pictures"));
        assertEquals("pictures", Gdx.app.getPreferences("lightgame").getString("language"),
                "remembered for the next start");
    }

    /** What can be answered first in this language, chosen in a new game's settings. */
    private static List<String> answersIn(String language) {
        GameDriver game = GameDriver.start(MEADOW.write("dialog-meadow"));
        game.pressGear();
        game.seconds(3.1f);
        game.release();
        assertEquals("en", game.markedLanguage());
        game.chooseLanguage(language);
        game.frames(2);
        assertEquals(language, game.markedLanguage());
        game.closeSettings();
        for (int frame = 0; frame < 40 * 60 && !game.buttonAlphas("QUEST").equals(List.of(1f)); frame++) {
            game.frames(1);
        }
        game.clickButton("QUEST");
        game.seconds(1);
        assertFalse(game.crashed());
        return game.answers();
    }

    private static GameDriver talking() {
        GameDriver game = GameDriver.start(MEADOW.write("dialog-meadow"));
        game.seconds(23);
        assertFalse(game.isTalking());
        game.clickButton("QUEST");
        game.seconds(1);
        assertTrue(game.isTalking());
        return game;
    }

    /** Chooses the answer, waits until the cow has thought and its next line's answers can be tapped. */
    private static void answer(GameDriver game, String text) {
        game.answer(text);
        game.frames(10);
        assertEquals(List.of(), game.answers(), "the cow thinks first");
        game.seconds(1.5f);
    }
}
