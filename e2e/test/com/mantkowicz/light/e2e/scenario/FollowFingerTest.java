package com.mantkowicz.light.e2e.scenario;

import com.mantkowicz.light.e2e.Cell;
import com.mantkowicz.light.e2e.GameDriver;
import com.mantkowicz.light.e2e.TestMap;
import org.junit.jupiter.api.Test;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * The rabbit goes where the finger is from the moment it is pressed, and follows it while it is held: dragged to
 * another cell, or held still while the map moves under it. Let go, it still walks to the last cell.
 */
class FollowFingerTest {
    private static final TestMap ROOM = TestMap.of(
            "~~~~~~~",
            "~a...b~",
            "~.....~",
            "~..P..~",
            "~....c~",
            "~~~~~~~");
    private static final Cell A = ROOM.cell('a'), B = ROOM.cell('b'), C = ROOM.cell('c');

    @Test
    void itWalksBeforeTheFingerIsLetGo() {
        GameDriver game = GameDriver.start(ROOM.write("follow-finger"));
        game.press(A);
        assertEquals("MOVEMENT", game.playerStatus());
        game.seconds(2);
        assertEquals(A, game.playerCell(), "still held, and it is there");
        assertEquals("IDLE", game.playerStatus());
        game.release();
        game.seconds(1);
        assertEquals(A, game.playerCell());
        assertFalse(game.crashed());
    }

    @Test
    void itFollowsTheDraggedFinger() {
        GameDriver game = GameDriver.start(ROOM.write("follow-finger"));
        game.press(A);
        game.seconds(0.3f);
        game.dragTo(B);
        game.seconds(2);
        assertEquals(B, game.playerCell(), "turned round on the way to " + A);
        game.dragTo(C);
        game.release();
        game.seconds(2);
        assertEquals(C, game.playerCell(), "let go, it still walks to the last cell");
        assertFalse(game.crashed());
    }

    /** Over the water it goes on to the last cell it could walk to. */
    @Test
    void draggedOverWaterItGoesToTheLastGoodCell() {
        GameDriver game = GameDriver.start(ROOM.write("follow-finger"));
        game.press(A);
        game.dragTo(new Cell(0, A.row()));
        game.seconds(2);
        assertEquals(A, game.playerCell());
        assertFalse(game.crashed());
    }

    @Test
    void heldStillItGoesOnAsTheMapMovesUnderTheFinger() {
        TestMap road = TestMap.of(
                "~~~~~~~~~~~~~~~~",
                "~P..f..........~",
                "~~~~~~~~~~~~~~~~");
        GameDriver game = GameDriver.start(road.write("follow-finger-road"));
        Cell pressed = road.cell('f');
        game.press(pressed);
        game.seconds(5);
        assertTrue(game.playerCell().col() > pressed.col() + 2, "went past " + pressed + ": " + game.playerCell());
        game.release();
        game.seconds(2);
        Cell stopped = game.playerCell();
        game.seconds(2);
        assertEquals(stopped, game.playerCell(), "let go, it stops");
        assertFalse(game.crashed());
    }

    /** Through a door the held finger is forgotten: on the other map it waits for a new press. */
    @Test
    void aDoorEndsTheFollowing() {
        String farmName = "follow-finger-farm", coopName = "follow-finger-coop";
        TestMap farm = TestMap.of("~~~~~~", "~P..O~", "~~~~~~").with('O', "DOOR", door(coopName));
        TestMap coop = TestMap.of("~~~~~~", "~O..a~", "~~~~~~").with('O', "DOOR", door(farmName));
        coop.write(coopName);
        String farmPath = farm.write(farmName);
        GameDriver game = GameDriver.start(farmPath);
        game.press(farm.cell('O'));
        game.seconds(3);
        assertEquals(TestMap.pathOf(coopName), game.currentMap());
        assertEquals(coop.cell('O'), game.playerCell(), "still held, it stays where it came out");
        game.release();

        game.click(coop.cell('a'));
        game.seconds(2);
        game.click(coop.cell('O'));
        game.seconds(3);
        assertEquals(farmPath, game.currentMap());
        assertEquals(farm.cell('O'), game.playerCell(), "back, it doesn't follow the finger of before");
        assertFalse(game.crashed());
    }

    private static Map<String, String> door(String to) {
        return Map.of("door", "between", "targetMap", TestMap.pathOf(to), "passes", "PLAYER");
    }
}
