"""The tester's hands and eyes: an MCP server with a few tools (look, tap, hold, wait, report). No other access.

Started by playtest.py, which passes the session's settings in the environment.
"""

import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import Image, MCPServer

from game import HEIGHT, WIDTH, Game

OUT = Path(os.environ["PLAYTEST_OUT"])
MAX_ACTIONS = int(os.environ["PLAYTEST_ACTIONS"])
TASKS = int(os.environ.get("PLAYTEST_TASKS", "0"))  # how many tasks the tester's list has

game = Game(os.environ["PLAYTEST_URL"], int(os.environ["PLAYTEST_SEED"]), os.environ.get("PLAYTEST_SHOW") == "1")
session = {"actions": [], "reports": [], "tasks": [], "summary": None, "errors": game.errors}


def save():
    (OUT / "session.json").write_text(json.dumps(session, indent=2, ensure_ascii=False))


@asynccontextmanager
async def playing(_server):
    await game.start()
    save()
    try:
        yield
    finally:
        save()
        await game.stop()


server = MCPServer("game", lifespan=playing)


async def act(name, **arguments):
    """Does it, takes the picture the tester gets back and writes both down."""
    number = len(session["actions"]) + 1
    if number > MAX_ACTIONS:
        return "No actions left. Report the bugs you haven't reported yet, then call finish."
    action = {"number": number, "do": name, **arguments}
    await game.perform(action)
    picture = f"{number:03}.png"
    data = await game.picture(OUT / picture)
    session["actions"].append({**action, "picture": picture, "gameSeconds": round(game.seconds, 1)})
    save()
    return [f"Action {number} of {MAX_ACTIONS}. Game time: {game.seconds:.0f} s.", Image(data=data, format="png")]


def on_screen(x, y):
    return {"x": min(max(x, 0), WIDTH - 1), "y": min(max(y, 0), HEIGHT - 1)}


@server.tool()
async def look():
    """The screen as it is now."""
    return await act("look")


@server.tool()
async def tap(x: int, y: int, why: str):
    """Tap the screen (768 wide, 1024 high; 0,0 is the top left corner), then see it 1.5 seconds later.

    why: in a few words, what you want to do and what you expect to happen.
    """
    return await act("tap", **on_screen(x, y), why=why)


@server.tool()
async def hold(x: int, y: int, seconds: float, why: str):
    """Press, hold for some seconds (up to 5), let go, then see the screen a moment later."""
    return await act("hold", **on_screen(x, y), seconds=min(max(seconds, 0.1), 5), why=why)


@server.tool()
async def wait(seconds: float):
    """Let the game run for some seconds (up to 20) without touching it, then see the screen."""
    return await act("wait", seconds=min(max(seconds, 0.1), 20))


@server.tool()
async def report_bug(title: str, what_happened: str, expected: str, seen_on_actions: list[int], sure_percent: int):
    """Report one thing that is broken.

    seen_on_actions: the numbers of the actions whose pictures show it.
    sure_percent: 0-100, how sure you are that it is a bug and not how the game is meant to be.
    """
    session["reports"].append({"title": title, "whatHappened": what_happened, "expected": expected,
                               "actions": seen_on_actions, "surePercent": sure_percent,
                               "reportedAfter": len(session["actions"])})
    save()
    return "Written down. Go on playing."


async def task_result(task: int, result: Literal["works", "broken", "not done"], before: str, after: str):
    """Say how one task of your list went, right after you did it.

    before, after: what the pictures showed before and after it (numbers and kinds of things, not your opinion).
    """
    session["tasks"].append({"task": task, "result": result, "before": before, "after": after,
                             "reportedAfter": len(session["actions"])})
    save()
    missing = sorted(set(range(1, TASKS + 1)) - {done["task"] for done in session["tasks"]})
    broken = " Now report it with report_bug too, if you haven't." if result == "broken" else ""
    return f"Written down.{broken} Tasks left: {missing or 'none, call finish'}."


if TASKS:
    server.tool()(task_result)


@server.tool()
async def finish(fun: str, less_fun: str, confusing: str, fun_score: int):
    """End the session: what was fun, what was less fun, what was confusing, and a score from 1 to 10."""
    session["summary"] = {"fun": fun, "lessFun": less_fun, "confusing": confusing, "funScore": fun_score}
    save()
    return "Thank you, the session is over. Don't call any more tools."


if __name__ == "__main__":
    server.run()
