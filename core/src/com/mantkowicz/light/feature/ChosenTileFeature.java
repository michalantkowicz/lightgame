package com.mantkowicz.light.feature;

import com.badlogic.gdx.math.Vector2;
import com.mantkowicz.light.actor.Creature;
import com.mantkowicz.light.actor.GameBoardActor;
import com.mantkowicz.light.actor.TileSelector;
import com.mantkowicz.light.board.BoardService;
import com.mantkowicz.light.board.Tile;
import com.mantkowicz.light.board.TileChosenEvent;
import com.mantkowicz.light.board.TileOccupant;
import com.mantkowicz.light.character.Player;
import com.mantkowicz.light.context.GameContext;
import com.mantkowicz.light.event.GameEventService;

/**
 * Shows where the player goes: a selector around the tile the finger was let go on, until the player gets there (next
 * to it for a chest or a creature) or is sent somewhere else. Not for a tile close by, where it would only flash.
 */
public class ChosenTileFeature implements PlayerFeature {
    /** Shown only when the tile is at least this many tiles away (a diagonal one counts as one). */
    private static final int MIN_TILES_AWAY = 2;

    private final GameEventService gameEventService;
    private final BoardService boardService;
    private final Player player;
    private final TileSelector selector;
    /** Where the player walked when the selector was shown: the chosen tile, or one next to it. */
    private Tile walkTarget;

    /** Create it before the grass: both go right over the board, and what comes later goes below. */
    public ChosenTileFeature(GameContext context, Player player) {
        this.gameEventService = context.getGameEventService();
        this.boardService = context.getBoardService();
        this.player = player;
        selector = new TileSelector(context.getResourcesService());
        context.getGameStage().getRoot().addActorAt(1, selector); // the board is the first: over it, below everyone
    }

    @Override
    public void run(float delta) {
        Tile target = player.getWalkTarget();
        for (TileChosenEvent event = gameEventService
                .poll(TileChosenEvent.class); event != null; event = gameEventService
                        .poll(TileChosenEvent.class)) {
            if (leadsTo(target, event.getTile()) && isFar(event.getTile())) {
                walkTarget = target;
                show(event.getTile());
            }
        }
        if (target == null || target != walkTarget || selector.isCreatureGone()) {
            selector.hide(); // there, or on its way somewhere else
        }
    }

    private void show(Tile tile) {
        if (tile == walkTarget) {
            selector.show(tile);
            return;
        }
        for (TileOccupant occupant : boardService.getOccupants(tile)) {
            if (occupant instanceof Creature && occupant instanceof GameBoardActor creature) {
                selector.showAround(creature);
                return;
            }
        }
        selector.showInFront(tile);
    }

    @Override
    public void playerLeft() {
        selector.hide();
    }

    /** Does the player walk to this tile (or next to it)? Not when there is no way there. */
    private static boolean leadsTo(Tile target, Tile chosen) {
        return target != null
                && (target == chosen || !chosen.isAccessible() && chosen.getNeighbours().contains(target));
    }

    private boolean isFar(Tile tile) {
        Vector2 way = tile.getCenter().sub(player.getCenter());
        return Math.round(
                Math.max(Math.abs(way.x) / tile.getWidth(), Math.abs(way.y) / tile.getHeight())) >= MIN_TILES_AWAY;
    }
}
