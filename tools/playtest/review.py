#!/usr/bin/env python3
"""Looks at a session's pictures once more, only for what looks wrong: a tester who plays doesn't notice it.

    review.py build/playtest/<session>                                  # the pictures on their own
    review.py build/playtest/<session> --reference-dir <a good build>   # next to the same taps in a good version

With a reference it plays the session's taps again there (the same dice, the same clock), so each picture has its
twin; twins that are the same aren't sent. The findings go to review.json and to the end of report.md.
"""

import argparse
import asyncio
import base64
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from game import Game

HERE = Path(__file__).resolve().parent
BATCH = 6  # pictures (or pairs) looked at together
AT_ONCE = 3
FINDINGS = {"type": "object", "required": ["findings"], "additionalProperties": False, "properties": {"findings": {
    "type": "array", "items": {
        "type": "object", "required": ["title", "whatLooksWrong", "pictures", "surePercent"],
        "additionalProperties": False, "properties": {
            "title": {"type": "string"}, "whatLooksWrong": {"type": "string"},
            "pictures": {"type": "array", "items": {"type": "integer"}},
            "surePercent": {"type": "integer"}}}}}}


async def replay(session, url, seed, out):
    """Plays the session's actions in another version of the game, a picture after each."""
    out.mkdir(exist_ok=True)
    game = Game(url, seed)
    await game.start()
    try:
        for action in session["actions"]:
            await game.perform(action)
            await game.picture(out / action["picture"])
    finally:
        await game.stop()


def text(words):
    return {"type": "text", "text": words}


def image(path):
    data = base64.b64encode(path.read_bytes()).decode()
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}}


def ask(content, system, model, schema=None):
    """One question to the model; returns its answer (in this shape, else FINDINGS) and what it cost."""
    message = {"type": "user", "message": {"role": "user", "content": content}}
    with tempfile.TemporaryDirectory() as empty:
        answer = subprocess.run(
            ["claude", "-p", "--model", model, "--system-prompt", system, "--tools", "", "--strict-mcp-config",
             "--setting-sources", "", "--no-session-persistence", "--json-schema", json.dumps(schema or FINDINGS),
             "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"],
            cwd=empty, input=json.dumps(message) + "\n", capture_output=True, text=True, timeout=600)
    for line in reversed(answer.stdout.splitlines()):
        try:
            result = json.loads(line)
        except ValueError:
            continue
        if isinstance(result, dict) and result.get("type") == "result" and result.get("structured_output"):
            return result["structured_output"], result.get("total_cost_usd", 0)
    raise RuntimeError(f"No answer from the model: {(answer.stdout + answer.stderr)[-500:]}")


def described(action):
    what = {"tap": "tap at {x},{y}", "hold": "hold at {x},{y} for {seconds} s", "wait": "wait {seconds} s",
            "look": "look"}[action["do"]].format(**action)
    return f"Picture {action['number']} (after: {what})"


def review(folder, model, reference=None):
    """Returns the findings, each once, and what they cost."""
    session = json.loads((folder / "session.json").read_text())
    system = (HERE / "prompts/review.md").read_text() + "\n" + game_rules()
    if reference:
        system += "\n" + (HERE / "prompts/review-reference.md").read_text()
    batches, batch = [], []
    seen = set()
    for action in session["actions"]:
        picture = folder / action["picture"]
        twin = reference and reference / action["picture"]
        key = (picture.read_bytes(), twin.read_bytes() if twin else None)
        if key in seen or twin and key[0] == key[1]:
            continue  # nothing new on it, or the same as in the good version
        seen.add(key)
        if twin:
            batch += [[text(described(action) + ", the good version:"), image(twin), text("the new version:"),
                       image(picture)]]
        else:
            batch += [[text(described(action) + ":"), image(picture)]]
        if len(batch) == BATCH:
            batches, batch = batches + [batch], []
    batches += [batch] if batch else []
    question = text("What looks wrong on these pictures?")
    with ThreadPoolExecutor(AT_ONCE) as pool:
        answers = list(pool.map(lambda parts: ask([block for part in parts for block in part] + [question], system,
                                                  model), batches))
    findings = [finding for found, _ in answers for finding in found["findings"]]
    cost = sum(cost for _, cost in answers)
    if len(findings) > 1:
        merged, merging = ask([text("Several people looked at different pictures of one session. Join the findings "
                                      "about the same problem into one, with all its pictures and the highest "
                                      "surePercent. Leave none out and add none.\n" + json.dumps(findings))], system,
                                model)
        findings = merged["findings"]
        cost += merging
    return findings, cost, sum(len(batch) for batch in batches)


def game_rules():
    """How the game is meant to work, out of the tester's rules."""
    rules = (HERE / "prompts/rules.md").read_text()
    return rules[rules.index("# How the game"):]


def write(folder, name, findings, cost, looked_at):
    (folder / f"review-{name}.json").write_text(json.dumps({"findings": findings, "cost": cost}, indent=2))
    lines = ["", f"## Pictures looked at again ({name}): {len(findings)} findings", "",
             f"{looked_at} pictures sent, ${cost:.3f}.", ""]
    for finding in findings:
        lines += [f"### {finding['title']} ({finding['surePercent']}% sure)", "", finding["whatLooksWrong"], ""]
        lines += [f'<img src="{number:03}.png" width="300" alt="action {number}">' for number in finding["pictures"][:3]]
        lines += [""]
    with open(folder / "report.md", "a") as report:
        report.write("\n".join(lines) + "\n")
    print(f"{folder.name}, {name}: {len(findings)} findings, {looked_at} pictures, ${cost:.3f}")


def main():
    from playtest import serve
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("session", type=Path, help="the folder of a session (playtest.py made it)")
    where = parser.add_mutually_exclusive_group()
    where.add_argument("--reference-dir", type=Path, help="a built game to compare with (a good version)")
    where.add_argument("--reference-url", help="a deployed game to compare with")
    parser.add_argument("--seed", type=int, default=1, help="the session's seed")
    parser.add_argument("--model", default="claude-haiku-5-5")
    options = parser.parse_args()
    reference, name = None, "alone"
    if options.reference_dir or options.reference_url:
        reference, name = options.session / "reference", "with a good version"
        session = json.loads((options.session / "session.json").read_text())
        asyncio.run(replay(session, options.reference_url or serve(options.reference_dir), options.seed, reference))
    write(options.session, name.replace(" ", "-"), *review(options.session, options.model, reference))


if __name__ == "__main__":
    main()
