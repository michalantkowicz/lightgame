package com.mantkowicz.light.board;

import com.badlogic.gdx.ai.pfa.DefaultGraphPath;
import com.badlogic.gdx.ai.pfa.indexed.IndexedAStarPathFinder;
import com.badlogic.gdx.math.Vector2;
import com.mantkowicz.light.event.GameEventService;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Predicate;

public class BoardService {
    private static final float LINE_SAMPLE_STEP = 4f;

    private final List<Tile> tiles;
    private final TileGrid tileGrid;
    private final GameActorsByTile gameActorsByTile;
    private final GameEventService gameEventService;
    private BoardGraph boardGraph;
    private IndexedAStarPathFinder<Tile> pathFinder;
    private OccupantListener occupantListener;
    private int changes;

    public BoardService(GameEventService gameEventService, List<Tile> tiles) {
        this.gameEventService = gameEventService;
        this.tiles = tiles;

        this.tileGrid = new TileGrid(tiles);
        this.gameActorsByTile = new GameActorsByTile(tiles);
        this.boardGraph = new BoardGraph(tiles);
        this.pathFinder = new IndexedAStarPathFinder<>(boardGraph);
    }

    /** Every tile of the map. */
    public List<Tile> getTiles() {
        return tiles;
    }

    /**
     * The tile under a stage point, or {@code null} where the map has no tile.
     */
    public Tile getTileAt(Vector2 point) {
        return tileGrid.at(point);
    }

    /**
     * Is the straight line between two stage points walkable for something {@code clearance} px wide on each side?
     * The line is checked every few px together with the corners of a square of that clearance around it, so it never
     * crosses or clips a missing or inaccessible tile.
     */
    public boolean isWalkableLine(Vector2 from, Vector2 to, float clearance) {
        int samples = Math.max(1, (int) Math.ceil(from.dst(to) / LINE_SAMPLE_STEP));
        Vector2 point = new Vector2();
        Vector2 probe = new Vector2();
        for (int i = 0; i <= samples; i++) {
            point.set(from).lerp(to, i / (float) samples);
            for (int dx = -1; dx <= 1; dx++) {
                for (int dy = -1; dy <= 1; dy++) {
                    Tile tile = getTileAt(probe.set(point.x + dx * clearance, point.y + dy * clearance));
                    if (tile == null || !tile.isAccessible()) {
                        return false;
                    }
                }
            }
        }
        return true;
    }

    /**
     * Blocks or frees a floor tile while the game runs, for what blocks a tile and moves (a wandering cow blocks the
     * tile it steps onto and frees the one it left). Paths found from now on know about it.
     */
    public void setAccessible(Tile tile, boolean accessible) {
        if (!(tile instanceof FloorTile floor)) {
            throw new IllegalArgumentException("Only a floor tile can be blocked or freed");
        }
        floor.setAccessible(accessible);
        // the whole graph again: simple, and cheap for small maps (see BoardGraph for the numbers and the alternative)
        boardGraph = new BoardGraph(tiles);
        pathFinder = new IndexedAStarPathFinder<>(boardGraph);
        changes++;
    }

    /** How many times a tile got blocked or freed: another number than before means a path found then may be outdated. */
    public int getChanges() {
        return changes;
    }

    /** Who is told when something steps onto a tile (the game screen sets it before anything is on the board). */
    public void setOccupantListener(OccupantListener occupantListener) {
        this.occupantListener = occupantListener;
    }

    /** Puts something on a tile and tells the listener. */
    public void registerOccupant(Tile tile, TileOccupant occupant) {
        gameActorsByTile.putGameActor(tile, occupant);
        if (occupantListener != null) {
            occupantListener.entered(occupant, tile);
        }
    }

    /**
     * Whether the tile holds something used from a side neighbour (a chest): clicking it means "walk next to it".
     */
    public boolean isUsedFromNeighbour(Tile tile) {
        for (TileOccupant occupant : gameActorsByTile.getGameActors(tile)) {
            if (occupant.isUsedFromNeighbour()) {
                return true;
            }
        }
        return false;
    }

    /** What is on a tile right now (the player, a dog, items lying there...), as a copy. */
    public List<TileOccupant> getOccupants(Tile tile) {
        return new ArrayList<>(gameActorsByTile.getGameActors(tile));
    }

    public void unregisterOccupant(Tile tile, TileOccupant occupant) {
        gameActorsByTile.removeGameActor(tile, occupant);
    }

    /**
     * A shortest path (A*) from the start to the end tile, without the start tile. Empty when the end can't be reached or is the start.
     */
    public BoardPath getPath(Tile startTile, Tile endTile) {
        DefaultGraphPath<Tile> graphPath = new DefaultGraphPath<>();
        List<Tile> result = new ArrayList<>();
        if (pathFinder.searchNodePath(startTile, endTile, boardGraph.getHeuristic(), graphPath)) {
            for (int i = 1; i < graphPath.getCount(); i++) {
                result.add(graphPath.get(i));
            }
        }
        return new BoardPath(result);
    }

    /**
     * The fewest steps from a tile to the nearest goal tile, over the tiles {@code passable} allows (whatever is
     * accessible right now: it may pretend a tile is blocked or free, e.g. "if the chicken stood there, could the
     * player still get to the carrot?"). Diagonally too: a diagonal step only between two passable side tiles, as the
     * player's paths (no cutting corners). The steps without the start; empty when the start is a goal; null when no
     * goal can be reached.
     */
    public List<Tile> findSteps(Tile from, Predicate<Tile> isGoal, Predicate<Tile> passable, boolean diagonally) {
        Map<Tile, Tile> cameFrom = new HashMap<>();
        Deque<Tile> next = new ArrayDeque<>();
        cameFrom.put(from, from);
        next.add(from);
        while (!next.isEmpty()) {
            Tile tile = next.poll();
            if (isGoal.test(tile)) {
                return stepsTo(tile, from, cameFrom);
            }
            for (Tile neighbour : diagonally ? tile.getNeighbours() : tile.getSideNeighbours()) {
                if (!cameFrom.containsKey(neighbour) && canStep(tile, neighbour, passable)) {
                    cameFrom.put(neighbour, tile);
                    next.add(neighbour);
                }
            }
        }
        return null;
    }

    /** The steps from {@code from} to {@code to} (without {@code from}), following where each tile was reached from. */
    private static List<Tile> stepsTo(Tile to, Tile from, Map<Tile, Tile> cameFrom) {
        List<Tile> steps = new ArrayList<>();
        for (Tile at = to; at != from; at = cameFrom.get(at)) {
            steps.add(0, at);
        }
        return steps;
    }

    /** Onto a passable neighbour; a diagonal one only between two passable side tiles. */
    private static boolean canStep(Tile from, Tile to, Predicate<Tile> passable) {
        return passable.test(to) && (from.getSideNeighbours().contains(to) || bothSidesPassable(from, to, passable));
    }

    /** A diagonal step passes between the two side tiles touching both ends: both must be passable. */
    private static boolean bothSidesPassable(Tile from, Tile to, Predicate<Tile> passable) {
        int open = 0;
        for (Tile side : from.getSideNeighbours()) {
            if (to.getSideNeighbours().contains(side) && passable.test(side)) {
                open++;
            }
        }
        return open >= 2;
    }
}
