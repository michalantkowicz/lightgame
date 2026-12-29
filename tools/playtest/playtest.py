#!/usr/bin/env python3
"""One playtest: a model plays the HTML5 game in a headless browser and reports what is broken and what is fun.

    playtest.py --dir html/build/dist --persona toddler
    playtest.py --dir html/build/dist --tasks crops
    playtest.py --url https://gra.antkowicz.pl/ --persona quester --show

The model runs in Claude Code (`claude`), signed in as you: it uses your subscription. See README.md.
"""

import argparse
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PERSONAS = ["toddler", "quester"]
TOOL_MILLISECONDS = "300000"  # a wait given up half way would leave the game ahead of what session.json says
TASKS = ["crops", "animals", "places"]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(directory):
    """Serves a built game on a free local port and returns its address."""
    handler = functools.partial(QuietHandler, directory=str(directory))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_port}/"


def run_claude(prompt, rules, server, environment, model, out, minutes):
    """
    A session of Claude Code with this server's tools and nothing else; returns its exit code (None: out of time).
    No built-in tools, no settings, an empty folder: it can't read the code (nor the planted bugs).
    """
    config = {"mcpServers": {"game": {"command": sys.executable, "args": [str(HERE / server)], "env": environment}}}
    with tempfile.TemporaryDirectory() as empty, open(out / "transcript.jsonl", "w") as transcript:
        command = ["claude", "-p", prompt, "--model", model,
                   "--system-prompt", rules, "--tools", "", "--mcp-config", json.dumps(config), "--strict-mcp-config",
                   "--allowedTools", "mcp__game", "--setting-sources", "", "--no-session-persistence",
                   "--output-format", "stream-json", "--verbose"]
        try:
            return subprocess.run(command, cwd=empty, stdin=subprocess.DEVNULL, stdout=transcript,
                                  stderr=subprocess.STDOUT, timeout=minutes * 60,
                                  env={**os.environ, "MCP_TIMEOUT": "90000",
                                       "MCP_TOOL_TIMEOUT": TOOL_MILLISECONDS}).returncode
        except subprocess.TimeoutExpired:
            return None


def play(url, out, persona, tasks, model, actions, seed, show, minutes):
    """Runs the session; returns Claude Code's exit code (None: it ran out of time)."""
    environment = {"PLAYTEST_URL": url, "PLAYTEST_OUT": str(out), "PLAYTEST_ACTIONS": str(actions),
                   "PLAYTEST_SEED": str(seed), "PLAYTEST_SHOW": "1" if show else "0"}
    how = (HERE / (f"prompts/tasks/{tasks}.md" if tasks else f"prompts/{persona}.md")).read_text()
    rules = (HERE / "prompts/rules.md").read_text().replace("{actions}", str(actions))
    if tasks:
        environment["PLAYTEST_TASKS"] = str(sum(line[0].isdigit() for line in how.splitlines()))
        rules += "\n" + (HERE / "prompts/tasks.md").read_text()
    rules += "\n" + how
    return run_claude("Play the game now. Start with `look`.", rules, "server.py", environment, model, out, minutes)


def result_of(out):
    """Claude Code's last line about the session: its cost, its turns."""
    for line in reversed((out / "transcript.jsonl").read_text().splitlines()):
        try:
            message = json.loads(line)
        except ValueError:
            continue
        if isinstance(message, dict) and message.get("type") == "result":
            return message
    return {}


def write_report(out, title, session, result):
    actions, summary = session["actions"], session["summary"]
    errors = [error for error in session["errors"] if "Failed to load resource" not in error["text"]]
    lines = [f"# {title}", "", f"- Actions: {len(actions)}, game time: "
             f"{actions[-1]['gameSeconds'] if actions else 0:.0f} s",
             f"- Cost at API prices (on a subscription: its share of the limit): ${result.get('total_cost_usd', 0):.3f}",
             f"- Errors in the browser (the tester doesn't see them): {len(errors)}", ""]
    lines += [f"  - after {error['gameSeconds']} s: `{error['text'][:200]}`" for error in errors[:5]]
    lines += ["", f"## Bugs reported: {len(session['reports'])}", ""]
    pictures = {action["number"]: action["picture"] for action in actions}
    for number, bug in enumerate(session["reports"], 1):
        lines += [f"### {number}. {bug['title']} ({bug['surePercent']}% sure)", "", f"**Happened:** {bug['whatHappened']}",
                  "", f"**Expected:** {bug['expected']}", ""]
        lines += [f'<img src="{pictures[a]}" width="300" alt="action {a}">' for a in bug["actions"][:3] if a in pictures]
        lines += [""]
    if session["tasks"]:
        lines += ["## Tasks", ""]
        lines += [f"- {done['task']}: **{done['result']}**. Before: {done['before']} After: {done['after']}"
                  for done in session["tasks"]] + [""]
    lines += ["## How it was to play", ""]
    if summary:
        lines += [f"- Fun: {summary['fun']}", f"- Less fun: {summary['lessFun']}",
                  f"- Confusing: {summary['confusing']}", f"- Score: {summary['funScore']}/10"]
    else:
        lines += ["The tester never finished the session."]
    lines += ["", "## What it did", ""]
    for action in actions:
        where = f" {action['x']},{action['y']}" if "x" in action else ""
        lines += [f"{action['number']}. [{action['do']}{where}]({action['picture']}) {action.get('why', '')}".rstrip()]
    (out / "report.md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--url", help="a deployed game")
    where.add_argument("--dir", type=Path, help="a built game (html/build/dist), served from here")
    how = parser.add_mutually_exclusive_group()
    how.add_argument("--persona", choices=PERSONAS, default="toddler", help="play freely, like this child")
    how.add_argument("--tasks", choices=TASKS, help="go through this list of things to try")
    parser.add_argument("--model", default="claude-haiku-5-5")
    parser.add_argument("--actions", type=int, default=60)
    parser.add_argument("--seed", type=int, default=1, help="the same seed: the same dice in the game")
    parser.add_argument("--minutes", type=int, default=30, help="stop a session that takes longer")
    parser.add_argument("--out", type=Path, help="a new folder for the report (default: build/playtest/<time>)")
    parser.add_argument("--show", action="store_true", help="watch it play in a window")
    options = parser.parse_args()
    if not shutil.which("claude"):
        parser.error("Claude Code (`claude`) is not installed")
    if options.dir and not (options.dir / "index.html").exists():
        parser.error(f"no game in {options.dir}: run ./gradlew html:dist")

    out = options.out or HERE.parents[1] / "build/playtest" / time.strftime("%Y%m%d-%H%M%S")
    out = out.resolve()
    out.mkdir(parents=True)
    url = options.url or serve(options.dir)
    code = play(url, out, options.persona, options.tasks, options.model,
                options.actions, options.seed, options.show, options.minutes)
    if not (out / "session.json").exists():
        sys.exit(f"The game or the tester did not start, see {out / 'transcript.jsonl'}")
    session, result = json.loads((out / "session.json").read_text()), result_of(out)
    write_report(out, f"Playtest: {options.tasks or options.persona}, {options.model}, seed {options.seed}", session, result)
    print(f"{out / 'report.md'}: {len(session['actions'])} actions, {len(session['reports'])} bugs, "
          f"${result.get('total_cost_usd', 0):.3f}")
    if code != 0 or result.get("is_error"):
        sys.exit("The session did not end properly" if code is not None else "The session ran out of time")


if __name__ == "__main__":
    main()
