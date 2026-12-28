package com.mantkowicz.light.board;

import com.badlogic.gdx.math.Vector2;

import java.util.List;

/**
 * Finds the tile under a point at once, by its column and row, instead of asking every tile: straightening one path
 * asks thousands of times ({@link BoardService#isWalkableLine}).
 */
class TileGrid {
    private final List<Tile> tiles;
    private float left, bottom;
    private float cellWidth, cellHeight;
    /** By column, then row; null where the map has no tile. */
    private Tile[][] cells = new Tile[0][0];

    /** The tiles have their positions already, and never move. */
    TileGrid(List<Tile> tiles) {
        this.tiles = tiles;
        if (!tiles.isEmpty()) {
            fill();
        }
    }

    private void fill() {
        cellWidth = tiles.get(0).getWidth();
        cellHeight = tiles.get(0).getHeight();
        left = Float.MAX_VALUE;
        bottom = Float.MAX_VALUE;
        float right = -Float.MAX_VALUE;
        float top = -Float.MAX_VALUE;
        for (Tile tile : tiles) {
            left = Math.min(left, tile.getX());
            bottom = Math.min(bottom, tile.getY());
            right = Math.max(right, tile.getX());
            top = Math.max(top, tile.getY());
        }
        cells = new Tile[Math.round((right - left) / cellWidth) + 1][Math.round((top - bottom) / cellHeight) + 1];
        for (Tile tile : tiles) {
            cells[Math.round((tile.getX() - left) / cellWidth)][Math.round((tile.getY() - bottom) / cellHeight)] = tile;
        }
    }

    /** The tile under a stage point, or {@code null} where the map has no tile. */
    Tile at(Vector2 point) {
        int column = (int) Math.floor((point.x - left) / cellWidth);
        int row = (int) Math.floor((point.y - bottom) / cellHeight);
        if (column >= 0 && column < cells.length && row >= 0 && row < cells[column].length) {
            Tile tile = cells[column][row];
            if (tile != null && tile.doesContainPoint(point)) {
                return tile;
            }
        }
        // a hole, off the map or right on an edge: the tiles themselves decide
        for (Tile tile : tiles) {
            if (tile.doesContainPoint(point)) {
                return tile;
            }
        }
        return null;
    }
}
