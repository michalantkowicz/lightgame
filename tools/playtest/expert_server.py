"""The expert's hands and eyes: an MCP server to look, tap, hold, wait, and write down what doesn't seem right.

Started by expert.py, which passes the session's settings in the environment.
"""

from mcp.server.mcpserver import MCPServer

from hands import Hands

hands = Hands(suspicions=[], finished=False)
server = MCPServer("game", lifespan=hands.playing)


async def act(do, expect, **arguments):
    if hands.is_over():
        return "No actions left. Write down what you still suspect, then call finish."
    return [f"Action {len(hands.actions) + 1} of {hands.most}."] + await hands.act(do, expect, **arguments)


@server.tool()
async def look():
    """The screen at the very beginning."""
    return await hands.first_picture()


@server.tool()
async def tap(x: int, y: int, expect: str):
    """Tap the screen, then see it 0.5, 1.3 and 2.6 seconds later. expect: what should happen now, by the rules."""
    return await act("tap", expect, x=x, y=y)


@server.tool()
async def hold(x: int, y: int, seconds: float, expect: str):
    """Keep the finger on the screen for some seconds (up to 5), then see what happens."""
    return await act("hold", expect, x=x, y=y, seconds=min(max(seconds, 0.1), 5))


@server.tool()
async def wait(seconds: float, expect: str):
    """Only watch for some seconds (up to 15); three pictures along the way."""
    return await act("wait", expect, seconds=min(max(seconds, 0.5), 15))


@server.tool()
async def suspect(action: int, title: str, seen: str, should: str):
    """Something didn't go as it should. It will be looked at again in slow motion, so say it even when not sure.

    action: the number of the action after which it happened.
    seen: exactly what the pictures show, and where on the screen.
    should: what should have been there instead, by the rules.
    """
    hands.session["suspicions"].append({"action": action, "title": title, "seen": seen, "should": should})
    hands.save()
    return "Written down. Play on."


@server.tool()
async def finish():
    """The end."""
    hands.session["finished"] = True
    hands.save()
    return "Thank you. Don't call any more tools."


if __name__ == "__main__":
    server.run()
