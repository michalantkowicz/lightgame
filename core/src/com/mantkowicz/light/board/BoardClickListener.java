package com.mantkowicz.light.board;

import com.badlogic.gdx.math.Vector2;
import com.badlogic.gdx.scenes.scene2d.InputEvent;
import com.badlogic.gdx.scenes.scene2d.utils.ClickListener;
import com.mantkowicz.light.event.GameEventService;

/**
 * Steers the player: it goes to the tile under the finger (or the mouse) from the moment it is pressed, and follows it
 * for as long as it is held; let go, the player still ends its walk there. {@link #follow()} looks every frame, because
 * the map also moves under a finger held still, when the camera follows the player.
 * <p>
 * A {@link TileTouchedEvent} (a new path) is posted only when it can change something: another tile is under the
 * finger, or a tile of the board got blocked or freed (an animal's step), so the path is never an outdated one.
 */
public class BoardClickListener extends ClickListener {
    private static final int NO_POINTER = -1;

    private final Board board;
    private final BoardService boardService;
    private final GameEventService gameEventService;
    /** Where the finger is on the screen: the map may move under it. */
    private final Vector2 screenPoint = new Vector2();
    private final Vector2 stagePoint = new Vector2();
    /** The finger that steers (the last one put down), or {@link #NO_POINTER}. */
    private int steeringPointer = NO_POINTER;
    /** Where the player was last sent by this finger, and the board's changes then. */
    private Tile sentTo;
    private int sentAtChange;

    public BoardClickListener(BoardService boardService, GameEventService gameEventService, Board board) {
        this.board = board;
        this.boardService = boardService;
        this.gameEventService = gameEventService;
    }

    @Override
    public boolean touchDown(InputEvent event, float x, float y, int pointer, int button) {
        steeringPointer = pointer;
        sentTo = null;
        moveTo(event);
        follow();
        return true;
    }

    @Override
    public void touchDragged(InputEvent event, float x, float y, int pointer) {
        if (pointer == steeringPointer) {
            moveTo(event); // the next frame follows it: many drags may come in one
        }
    }

    @Override
    public void touchUp(InputEvent event, float x, float y, int pointer, int button) {
        if (pointer != steeringPointer) {
            return;
        }
        if (!event.isTouchFocusCancel()) {
            moveTo(event);
            follow();
            Tile tile = tileUnderFinger();
            if (tile != null) {
                gameEventService.post(canBeWalkedTo(tile)
                        ? new TileChosenEvent(tile) // ChosenTileFeature marks it
                        : new NoPathEvent(tile)); // NoPathFeature says so
            }
        }
        steeringPointer = NO_POINTER;
        sentTo = null;
    }

    /** Sends the player to the tile under the held finger, if it isn't on its way there already. */
    void follow() {
        if (steeringPointer == NO_POINTER) {
            return;
        }
        Tile tile = tileUnderFinger();
        if (tile == null || !canBeWalkedTo(tile)) {
            return; // over water, a wall...: the player goes on to where it was sent
        }
        int change = boardService.getChanges();
        if (tile != sentTo || change != sentAtChange) {
            sentTo = tile;
            sentAtChange = change;
            gameEventService.post(new TileTouchedEvent(tile));
        }
    }

    private boolean canBeWalkedTo(Tile tile) {
        return tile.isAccessible() || boardService.isUsedFromNeighbour(tile);
    }

    private void moveTo(InputEvent event) {
        board.getStage().stageToScreenCoordinates(screenPoint.set(event.getStageX(), event.getStageY()));
    }

    private Tile tileUnderFinger() {
        return boardService.getTileAt(board.getStage().screenToStageCoordinates(stagePoint.set(screenPoint)));
    }
}
