"""What a model playing the game holds in its hands: actions, three pictures after each, and the session written down.

Shared by player_server.py and expert_server.py; players.py and expert.py pass the settings in the environment.
"""

import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

from mcp.server.mcpserver import Image

from game import HEIGHT, WIDTH, Game

MOMENTS = [0.4, 0.8, 1.3]  # seconds between the pictures after an action: how it began, went on and ended
TAP_SECONDS = 0.08


def moments_of(action):
    """How long the game goes on before each of the action's pictures."""
    return [action["seconds"] / len(MOMENTS)] * len(MOMENTS) if action["do"] == "wait" else MOMENTS


async def touch(game, action):
    """The finger's part of the action (none when only waiting)."""
    if action["do"] != "wait":
        await game.tap(action["x"], action["y"], hold=action.get("seconds", TAP_SECONDS))


class Hands:
    def __init__(self, **session):
        self.out = Path(os.environ["PLAYTEST_OUT"])
        self.most = int(os.environ["PLAYTEST_ACTIONS"])
        self.game = Game(os.environ["PLAYTEST_URL"], int(os.environ["PLAYTEST_SEED"]))
        self.session = {"seed": self.game.seed, "actions": [], **session, "errors": self.game.errors}
        self.actions = self.session["actions"]

    def save(self):
        (self.out / "session.json").write_text(json.dumps(self.session, indent=2, ensure_ascii=False))

    @asynccontextmanager
    async def playing(self, _server):
        await self.game.start()
        self.save()
        try:
            yield
        finally:
            self.save()
            await self.game.stop()

    def is_over(self):
        return len(self.actions) >= self.most

    async def first_picture(self):
        return [Image(data=await self.game.picture(self.out / "000.png"), format="png")]

    async def act(self, do, expect, **arguments):
        """Does it, writes it down and returns the pictures."""
        if "x" in arguments:
            arguments.update(x=min(max(arguments["x"], 0), WIDTH - 1), y=min(max(arguments["y"], 0), HEIGHT - 1))
        action = {"number": len(self.actions) + 1, "do": do, **arguments, "expect": expect, "pictures": []}
        await touch(self.game, action)
        images = []
        for part, seconds in enumerate(moments_of(action), 1):
            await self.game.wait(seconds)
            action["pictures"].append(f"{action['number']:03}-{part}.png")
            images.append(Image(data=await self.game.picture(self.out / action["pictures"][-1]), format="png"))
        self.actions.append({**action, "gameSeconds": round(self.game.seconds, 1)})
        self.save()
        return images
