"""A player's hands and eyes: an MCP server to look, tap, hold, wait and stop, with a diary written along the way.

Started by players.py, which passes the session's settings in the environment.
"""

from typing import Literal

from mcp.server.mcpserver import MCPServer

from hands import Hands

Feeling = Literal["delighted", "pleased", "curious", "neutral", "puzzled", "bored", "annoyed", "disappointed"]

hands = Hands(wantedToStop=None, end=None)
session = hands.session
ENOUGH = min(20, hands.most)  # who wants to stop sooner is asked once to go on
server = MCPServer("game", lifespan=hands.playing)


def felt(reaction, feeling):
    """The reaction is to what the action before did."""
    if hands.actions:
        hands.actions[-1].update(reaction=reaction, feeling=feeling)


async def act(do, reaction, feeling, expect, **arguments):
    felt(reaction, feeling)
    if hands.is_over():
        return "The tablet is taken away now. Call stop_playing."
    return await hands.act(do, expect, **arguments)


@server.tool()
async def look():
    """What is on the tablet when you get it: only for the very beginning."""
    return await hands.first_picture()


@server.tool()
async def tap(reaction: str, feeling: Feeling, x: int, y: int, expect: str):
    """Tap the screen, then see what happens in the next seconds."""
    return await act("tap", reaction, feeling, expect, x=x, y=y)


@server.tool()
async def hold(reaction: str, feeling: Feeling, x: int, y: int, seconds: float, expect: str):
    """Keep the finger on the screen for some seconds (up to 5), then see what happens."""
    return await act("hold", reaction, feeling, expect, x=x, y=y, seconds=min(max(seconds, 0.1), 5))


@server.tool()
async def wait(reaction: str, feeling: Feeling, seconds: float, expect: str):
    """Only watch for some seconds (up to 15), without touching anything."""
    return await act("wait", reaction, feeling, expect, seconds=min(max(seconds, 0.5), 15))


@server.tool()
async def stop_playing(reaction: str, feeling: Feeling, why: str, what_is_it_about: str, best: str, worst: str,
                       never_understood: list[str], again: bool):
    """Put the tablet away.

    reaction, feeling: about the last thing that happened.
    why: why you stop now.
    what_is_it_about: what one does in this game, as you would tell a friend.
    best, worst: the one moment you liked most, and least.
    never_understood: what you saw but never found out.
    again: would you take the tablet again tomorrow for this game?
    """
    felt(reaction, feeling)
    if len(hands.actions) < ENOUGH and session["wantedToStop"] is None:
        session["wantedToStop"] = {"action": len(hands.actions), "why": why}
        hands.save()
        return "Somebody next to you says: you have only just started, look around a little longer. Go on playing."
    session["end"] = {"why": why, "about": what_is_it_about, "best": best, "worst": worst,
                      "neverUnderstood": never_understood, "again": again}
    hands.save()
    return "Thank you for playing. Don't call any more tools."


if __name__ == "__main__":
    server.run()
