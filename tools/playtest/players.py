#!/usr/bin/env python3
"""Players try the game for the first time and an editor tells what is worth talking about.

    players.py play --dir html/build/dist                    # all of prompts/players/, then the editor
    players.py play --dir html/build/dist --players toddler,parent --goal "You want to make the chicken happy."
    players.py edit build/playtest/<run>                     # only the editor again
    players.py publish build/playtest/<run> [1 3] --dir ..   # its new problems (all, or these) become GitHub issues
    players.py play --dir html/build/dist --publish          # all of it at once, as every night (playtest.yml)

A new player is a new file in prompts/players/. The players know nothing about the game nor about the issues; the
editor knows both. See README.md.
"""

import argparse
import json
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from issues import LABEL, film_of, known_issues, make_issue, problem_body
from playtest import HERE, result_of, run_claude, serve
from review import ask, game_rules, image, text

PLAYERS = HERE / "prompts/players"
AT_ONCE = 3  # more of them on four cores make the game slow
BAD = {"puzzled", "bored", "annoyed", "disappointed"}
STRING, INTEGER = {"type": "string"}, {"type": "integer"}


def shape(**properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


PROBLEMS = shape(
    summary=STRING, liked={"type": "array", "items": STRING},
    problems={"type": "array", "items": shape(
        title=STRING, problem=STRING, whyItMatters=STRING, issue=INTEGER, goal=STRING, question=STRING,
        moments={"type": "array", "items": shape(player=STRING, action=INTEGER, what=STRING)})})
CHECK = shape(verdict={"type": "string", "enum": ["confirmed", "misread", "unclear"]}, seen=STRING)


# playing

def play_one(url, out, player, goal, options):
    folder = out / player
    folder.mkdir()
    rules = (HERE / "prompts/player.md").read_text().replace("{actions}", str(options.actions))
    rules += (PLAYERS / f"{player}.md").read_text()
    if goal:
        rules += f"\n# What you want today\n\n{goal}\n"
    environment = {"PLAYTEST_URL": url, "PLAYTEST_OUT": str(folder), "PLAYTEST_ACTIONS": str(options.actions),
                   "PLAYTEST_SEED": str(options.seed)}
    run_claude("Here is the tablet. Start with `look`.", rules, "player_server.py", environment, options.model, folder,
               options.minutes)
    if not (folder / "session.json").exists():
        print(f"{player}: the game or the player did not start, see {folder / 'transcript.jsonl'}")
        return
    session = json.loads((folder / "session.json").read_text())
    cost = result_of(folder).get("total_cost_usd", 0)
    (folder / "diary.md").write_text(f"# {player}\n\n" + diary(session, pictures=True))
    end = "stopped: " + session["end"]["why"] if session["end"] else "never stopped"
    print(f"{player}: {len(session['actions'])} actions, ${cost:.3f}, {end}", flush=True)


def diary(session, pictures=False):
    """What the player did, expected and felt, one line an action."""
    lines = []
    for action in session["actions"]:
        where = f" {action['x']},{action['y']}" if "x" in action else f" {action['seconds']:.0f} s"
        shown = f" ([picture]({action['pictures'][-1]}))" if pictures else ""
        lines += [f"{action['number']}. {action['do']}{where}{shown}: {action['expect']} -> "
                  f"[{action.get('feeling', '?')}] {action.get('reaction', '')}"]
    end, early = session["end"], session["wantedToStop"]
    if early:
        lines += ["", f"Wanted to stop already after action {early['action']} and was asked to go on: {early['why']}"]
    if end:
        lines += ["", f"Stopped: {end['why']}", f"The game is about: {end['about']}", f"Best: {end['best']}",
                  f"Worst: {end['worst']}", f"Never understood: {'; '.join(end['neverUnderstood']) or 'nothing'}",
                  f"Would play again: {'yes' if end['again'] else 'no'}"]
    return "\n".join(lines) + "\n"


# the editor

def edit(out, options):
    sessions = {folder.parent.name: json.loads(folder.read_text()) for folder in sorted(out.glob("*/session.json"))}
    if not sessions:
        sys.exit("Nobody played: see the transcripts")
    try:
        known = known_issues()
    except RuntimeError as error:
        if not options.without_issues:
            sys.exit(f"{error}\nCan't read the known issues; --without-issues goes on as if there were none.")
        known = []
    if options.without_issues:
        known = []
    system = (HERE / "prompts/editor.md").read_text().replace("{most}", str(options.most)) + "\n" + game_rules()
    parts = [text(f"# Diary of {player}\n\n{diary(session)}") for player, session in sessions.items()]
    parts += [text("# Known issues\n\n" + (json.dumps(known, ensure_ascii=False, indent=1) if known else "None.")),
              text("What is worth talking about?")]
    found, cost = ask(parts, system, options.editor, PROBLEMS)
    states = {issue["number"]: issue["state"] for issue in known}
    for problem in found["problems"]:
        problem["moments"] = [m for m in problem["moments"] if m["player"] in sessions
                              and 1 <= m["action"] <= len(sessions[m["player"]]["actions"])]
        problem["state"] = states.get(problem["issue"], "new")
    to_check = [problem for problem in found["problems"] if problem["state"] != "ACCEPTED"]
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for problem, (check, price) in zip(to_check, pool.map(lambda p: look_at(out, sessions, p, options), to_check)):
            problem.update(check)
            cost += price
    found["players"] = {player: mood(session) for player, session in sessions.items()}
    (out / "problems.json").write_text(json.dumps(found, indent=2, ensure_ascii=False))
    (out / "report.md").write_text(report(out, found))
    print(f"{out / 'report.md'}: {len(found['problems'])} problems, the editor cost ${cost:.3f}")


def look_at(out, sessions, problem, options):
    """The pictures of a problem's first moments, looked at once more: a player often misreads one."""
    parts = [text(f"# {problem['title']}\n\n{problem['problem']}")]
    for moment in problem["moments"][:4]:
        action = sessions[moment["player"]]["actions"][moment["action"] - 1]
        parts += [text(f"{moment['player']}, action {moment['action']} ({action['do']} at {action.get('x')},"
                       f"{action.get('y')}; wanted: {action['expect']}; said: {action.get('reaction', '')}):")]
        parts += [image(out / moment["player"] / picture) for picture in action["pictures"]]
    system = (HERE / "prompts/check.md").read_text() + "\n" + game_rules()
    return ask(parts + [text("What do the pictures show?")], system, options.editor, CHECK)


def mood(session):
    actions = session["actions"]
    return {"actions": len(actions), "badMoments": sum(a.get("feeling") in BAD for a in actions),
            "wantedToStop": session["wantedToStop"], **(session["end"] or {})}


def report(out, found):
    lines = ["# What the players say", "", found["summary"], "", "They liked:", ""]
    lines += [f"- {liked}" for liked in found["liked"]] + ["", "| Player | Actions | Bad moments | Again? | Stopped because |",
                                                           "|---|---|---|---|---|"]
    for player, end in found["players"].items():
        lines += [f"| [{player}]({player}/diary.md) | {end['actions']} | {end['badMoments']} | "
                  f"{'yes' if end.get('again') else 'no'} | {end.get('why', 'never stopped')} |"]
    for number, problem in enumerate(found["problems"], 1):
        if problem["state"] == "ACCEPTED":
            continue
        met = sorted({moment["player"] for moment in problem["moments"]})
        state = "new" if problem["state"] == "new" else f"issue #{problem['issue']}, {problem['state']}"
        lines += ["", f"## {number}. {problem['title']}", "", f"{state}; {len(met)} of {len(found['players'])} players "
                  f"({', '.join(met)}); the pictures: {problem['verdict']}", "", problem["problem"], "",
                  f"Why it matters: {problem['whyItMatters']}", "", f"On the pictures: {problem['seen']}", ""]
        for moment in problem["moments"][:3]:
            lines += [f"- {moment['player']}, action {moment['action']}: {moment['what']}", "",
                      f'  <img src="{moment["player"]}/{moment["action"]:03}-3.png" width="260">', ""]
    accepted = [problem["issue"] for problem in found["problems"] if problem["state"] == "ACCEPTED"]
    if accepted:
        lines += ["", "Met again, but as intended: " + ", ".join(f"#{number}" for number in accepted)]
    return "\n".join(lines) + "\n"


# GitHub

def publish(out, numbers, url=None, dry=False):
    """The new problems become issues, each with a film of the player who shows it best (when the game is at hand)."""
    found = json.loads((out / "problems.json").read_text())
    for number, problem in enumerate(found["problems"], 1):
        if numbers and number not in numbers or problem["state"] != "new" or "published" in problem:
            continue
        players = [moment["player"] for moment in problem["moments"]]
        shown = None
        if url and players:
            best = max(players, key=players.count)  # the first one of those with the most moments
            shown = film_of(url, out / best, [m["action"] for m in problem["moments"] if m["player"] == best])
        made = make_issue(problem["title"], problem_body(problem, found["players"]), [LABEL], shown, dry)
        if made:
            problem["published"] = made
            (out / "problems.json").write_text(json.dumps(found, indent=2, ensure_ascii=False))


def main():
    everyone = sorted(path.stem for path in PLAYERS.glob("*.md"))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    editing = argparse.ArgumentParser(add_help=False)
    editing.add_argument("--editor", default="claude-sonnet-5-6", help="the editor's model")
    editing.add_argument("--most", type=int, default=5, help="at most this many problems")
    editing.add_argument("--without-issues", action="store_true", help="don't ask GitHub what is known already")
    playing = commands.add_parser("play", parents=[editing])
    where = playing.add_mutually_exclusive_group(required=True)
    where.add_argument("--url", help="a deployed game")
    where.add_argument("--dir", type=Path, help="a built game (html/build/dist), served from here")
    playing.add_argument("--players", default=",".join(everyone), help=f"some of: {', '.join(everyone)}")
    playing.add_argument("--goal", help="what they want today (an issue's Retest gives one)")
    playing.add_argument("--model", default="claude-haiku-5-5", help="the players' model")
    playing.add_argument("--actions", type=int, default=50)
    playing.add_argument("--seed", type=int, default=1)
    playing.add_argument("--minutes", type=int, default=40)
    playing.add_argument("--out", type=Path, help="a new folder (default: build/playtest/<time>)")
    playing.add_argument("--publish", action="store_true", help="make GitHub issues of the new problems, with films")
    commands.add_parser("edit", parents=[editing]).add_argument("run", type=Path)
    publishing = commands.add_parser("publish")
    publishing.add_argument("run", type=Path)
    publishing.add_argument("problems", type=int, nargs="*", help="their numbers in report.md (default: all new)")
    publishing.add_argument("--url", help="the same version of the game, for the films")
    publishing.add_argument("--dir", type=Path, help="the same version of the game, for the films")
    publishing.add_argument("--dry-run", action="store_true", help="only print the issues")
    options = parser.parse_args()

    if options.command == "publish":
        url = options.url or options.dir and serve(options.dir)
        publish(options.run, options.problems, url, options.dry_run)
        return
    if not shutil.which("claude"):
        parser.error("Claude Code (`claude`) is not installed")
    if options.command == "edit":
        edit(options.run, options)
        return
    players = options.players.split(",")
    if set(players) - set(everyone):
        parser.error(f"no such player: {', '.join(set(players) - set(everyone))}")
    if options.dir and not (options.dir / "index.html").exists():
        parser.error(f"no game in {options.dir}: run ./gradlew html:dist")
    out = (options.out or HERE.parents[1] / "build/playtest" / time.strftime("%Y%m%d-%H%M%S")).resolve()
    out.mkdir(parents=True)
    url = options.url or serve(options.dir)
    with ThreadPoolExecutor(AT_ONCE) as pool:
        list(pool.map(lambda player: play_one(url, out, player, options.goal, options), players))
    edit(out, options)
    if options.publish:
        publish(out, [], url)


if __name__ == "__main__":
    main()
