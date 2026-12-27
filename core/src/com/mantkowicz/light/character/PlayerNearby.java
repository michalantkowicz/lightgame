package com.mantkowicz.light.character;

import com.badlogic.gdx.scenes.scene2d.Actor;
import com.mantkowicz.light.actor.GameBoardActor;
import com.mantkowicz.light.board.Tile;

/**
 * Is the rabbit right next to an animal (diagonally too) or on its way to a tile next to it? Then the animal doesn't
 * walk away (it may be hard to catch, but it never runs from the rabbit coming to it), and it doesn't feed itself
 * (grazing, pecking at the ground): it stands, idle, for the rabbit. Going for a crop it goes on.
 */
final class PlayerNearby {
    private PlayerNearby() {
    }

    static boolean isNear(GameBoardActor animal) {
        Player player = findPlayer(animal);
        Tile tile = animal.getTile();
        return player != null && tile != null && (isNextTo(tile, player.getTile())
                || isNextTo(tile, player.getWalkTarget()));
    }

    private static boolean isNextTo(Tile tile, Tile other) {
        return other != null && (other == tile || tile.getNeighbours().contains(other));
    }

    private static Player findPlayer(GameBoardActor animal) {
        if (animal.getStage() == null) {
            return null;
        }
        for (Actor actor : animal.getStage().getActors()) {
            if (actor instanceof Player player) {
                return player;
            }
        }
        return null;
    }
}
