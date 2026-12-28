package com.mantkowicz.light.e2e.scenario;

import com.mantkowicz.light.e2e.Cell;
import com.mantkowicz.light.e2e.GameDriver;
import com.mantkowicz.light.e2e.TestMap;
import org.junit.jupiter.api.Test;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** The selector around the cell the finger was let go on, when it is far enough, until the rabbit gets there. */
class ChosenTileTest {
    /** From the rabbit: f is four cells away, i on an island. */
    private static final TestMap MAP = TestMap.of(
            "~~~~~~~~",
            "~f.....~",
            "~......~",
            "~~~~...~",
            "~i~~...~",
            "~~~~P..~",
            "~......~",
            "~~~~~~~~");
    private static final Cell FAR = MAP.cell('f'), ISLAND = MAP.cell('i');
    private static final Cell NEAR = new Cell(MAP.cell('P').col(), MAP.cell('P').row() + 1);

    @Test
    void aFarCellIsMarkedUntilTheRabbitIsThere() {
        GameDriver game = start();
        game.click(FAR);
        assertEquals(FAR, game.markedCell());
        while (!FAR.equals(game.playerCell())) {
            assertEquals(FAR, game.markedCell(), "all the way");
            game.frames(1);
        }
        game.seconds(1);
        assertNull(game.markedCell(), "it is there");
        assertFalse(game.crashed());
    }

    @Test
    void aNearCellIsNotMarked() {
        GameDriver game = start();
        game.click(NEAR);
        assertNull(game.markedCell());
        assertFalse(game.crashed());
    }

    @Test
    void twoCellsAwayIsFarEnough() {
        GameDriver game = start();
        Cell twoAway = new Cell(NEAR.col(), NEAR.row() + 1);
        game.click(twoAway);
        assertEquals(twoAway, game.markedCell());
        assertFalse(game.crashed());
    }

    @Test
    void itIsMarkedOnlyWhenTheFingerIsLetGo() {
        GameDriver game = start();
        game.press(FAR);
        game.frames(5);
        assertNull(game.markedCell(), "still held");
        game.release();
        assertEquals(FAR, game.markedCell());
        game.press(NEAR);
        assertNull(game.markedCell(), "sent somewhere else");
        assertFalse(game.crashed());
    }

    @Test
    void aCellWithNoWayThereIsNotMarked() {
        GameDriver game = start();
        game.click(ISLAND);
        assertNull(game.markedCell());
        assertFalse(game.crashed());
    }

    @Test
    void aChestIsMarkedUntilTheRabbitIsNextToIt() {
        TestMap map = TestMap.of("~~~", "~C~", "~.~", "~.~", "~.~", "~P~", "~~~");
        GameDriver game = GameDriver.start(map.write("chosen-tile-chest"));
        game.click(map.cell('C'));
        assertEquals(map.cell('C'), game.markedCell());
        game.seconds(3);
        assertNull(game.markedCell());
        assertFalse(game.crashed());
    }

    @Test
    void aTappedCowIsMarkedUntilTheRabbitIsNextToIt() {
        TestMap map = TestMap.of("~~~", "~K~", "~.~", "~.~", "~.~", "~P~", "~~~").with('K', "COW", Map.of());
        GameDriver game = GameDriver.start(map.write("chosen-tile-cow"));
        game.click(GameDriver.Kind.COW);
        assertEquals(map.cell('K'), game.markedCell());
        game.seconds(3);
        assertNull(game.markedCell());
        assertFalse(game.crashed());
    }

    /** Tapped in the middle of its step, the cow walks on and the selector goes with it. */
    @Test
    void theSelectorMovesWithTheCow() {
        TestMap map = TestMap.of("~~~~~", "~.K.~", "~...~", "~~.~~", "~~.~~", "~~P~~", "~~~~~")
                .with('K', "COW", Map.of());
        GameDriver game = GameDriver.start(map.write("chosen-tile-walking-cow"));
        for (int frame = 0; !"WALKING".equals(game.cowState()); frame++) {
            assertTrue(frame < 60 * 60, "the cow never walked");
            game.frames(1);
        }
        game.click(GameDriver.Kind.COW);
        float[] cow = game.cowXY(), marker = game.markerXY();
        float moved = 0;
        for (int frame = 0; frame < 20; frame++) {
            game.frames(1);
            assertEquals(game.cellOf(GameDriver.Kind.COW), game.markedCell());
            float dx = game.cowXY()[0] - cow[0], dy = game.cowXY()[1] - cow[1];
            assertEquals(marker[0] + dx, game.markerXY()[0], 0.01f, "with the cow, frame " + frame);
            assertEquals(marker[1] + dy, game.markerXY()[1], 0.01f, "with the cow, frame " + frame);
            moved = Math.max(moved, Math.abs(dx) + Math.abs(dy));
        }
        assertTrue(moved > 10, "the cow walked on: " + moved);
        assertFalse(game.crashed());
    }

    private static GameDriver start() {
        return GameDriver.start(MAP.write("chosen-tile"));
    }
}
