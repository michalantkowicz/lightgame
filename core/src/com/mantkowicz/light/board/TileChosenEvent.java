package com.mantkowicz.light.board;

import com.mantkowicz.light.event.GameEvent;

/** The finger was let go on this tile, one the player can be sent to: a tap (also on a creature there), or the end of steering it. */
public class TileChosenEvent extends GameEvent {
    private final Tile tile;

    public TileChosenEvent(Tile tile) {
        this.tile = tile;
    }

    public Tile getTile() {
        return tile;
    }
}
