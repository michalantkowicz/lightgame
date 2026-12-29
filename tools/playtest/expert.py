#!/usr/bin/env python3
"""Somebody who knows the game looks for what doesn't work as it should, and checks each suspicion in slow motion.

    expert.py play --dir html/build/dist                                  # it plays itself
    expert.py play --dir html/build/dist --diaries build/playtest/<run>   # and reads what the players ran into

The same taps with the same seed play out the same way, so a suspicious moment can be played again with many pictures.
Only what another look at those confirms as a fault is reported. See README.md.
"""

import argparse
import asyncio
import io
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

from game import Game
from hands import moments_of, touch
from issues import LABEL, film_of, fault_body, known_issues, make_issue
from players import INTEGER, STRING, diary, shape
from playtest import HERE, result_of, run_claude, serve
from review import ask, game_rules, image, text

AT_ONCE = 3
STEP = 0.2  # seconds of the game between two pictures in slow motion
MOST_SECONDS = 6  # of a suspicious moment, from the action on into the ones after it
SURE = 70  # percent: a fault the judge is less sure of is only listed at the end
SHEET = (4, 2)  # pictures side by side and rows on a sheet
SMALL = (384, 512)
SUSPICIONS = shape(suspicions={"type": "array", "items": shape(player=STRING, action=INTEGER, title=STRING, seen=STRING,
                                                               should=STRING)})
KNOWN = shape(faults={"type": "array", "items": shape(fault=INTEGER, issue=INTEGER, sameAsFault=INTEGER)})
VERDICT = shape(verdict={"type": "string", "enum": ["fault", "intended", "misread", "unclear"]}, title=STRING,
                shown=STRING, should=STRING, surePercent=INTEGER)


def play(url, folder, seed, options):
    """One session of the expert; returns its suspicions."""
    folder.mkdir()
    rules = (HERE / "prompts/expert.md").read_text().replace("{actions}", str(options.actions)) + game_rules()
    environment = {"PLAYTEST_URL": url, "PLAYTEST_OUT": str(folder), "PLAYTEST_ACTIONS": str(options.actions),
                   "PLAYTEST_SEED": str(seed)}
    run_claude("Play the game now. Start with `look`.", rules, "expert_server.py", environment, options.model, folder,
               options.minutes)
    if not (folder / "session.json").exists():
        print(f"{folder.name}: did not start, see {folder / 'transcript.jsonl'}")
        return []
    session = json.loads((folder / "session.json").read_text())
    print(f"{folder.name}: {len(session['actions'])} actions, {len(session['suspicions'])} suspicions, "
          f"${result_of(folder).get('total_cost_usd', 0):.3f}", flush=True)
    return [{"session": folder, **suspicion} for suspicion in session["suspicions"]]


def read_diaries(run, options):
    """What the players ran into that shouldn't have been, by the rules."""
    sessions = {path.parent.name: json.loads(path.read_text()) for path in sorted(run.glob("*/session.json"))}
    system = (HERE / "prompts/suspicions.md").read_text().replace("{most}", str(options.most)) + "\n" + game_rules()
    found, cost = ask([text(f"# Diary of {player}\n\n{diary(session)}") for player, session in sessions.items()], system,
                      options.judge, SUSPICIONS)
    print(f"diaries: {len(found['suspicions'])} suspicions, ${cost:.3f}", flush=True)
    return [{"session": run / s.pop("player"), **s} for s in found["suspicions"] if s["player"] in sessions]


async def slow_motion(url, folder, numbers, out):
    """
    Plays a session again, once, taking many pictures from each of these actions on. Returns for each its pictures as
    (seconds, file), and whether the game went the same way as then.
    """
    session = json.loads((folder / "session.json").read_text())
    taken, same = {number: [] for number in numbers}, {number: True for number in numbers}
    since = {}  # the game's time when each moment began
    game = Game(url, session.get("seed", 1))
    await game.start()
    try:
        for action in session["actions"]:
            number = action["number"]
            if number in taken:
                since[number] = game.seconds
                await picture(game, out, number, taken, since)
            if all(n in since and game.seconds - since[n] >= MOST_SECONDS for n in taken):
                break
            await touch(game, action)
            for part, seconds in enumerate(moments_of(action)):
                left = seconds
                while left > 0.001:
                    watching = [n for n in since if game.seconds - since[n] < MOST_SECONDS]
                    step = min(STEP, left) if watching else left
                    await game.wait(step)
                    left -= step
                    for n in watching:
                        await picture(game, out, n, taken, since)
            if any(game.seconds - since[n] < MOST_SECONDS for n in since):
                now = pixels(await game.page.screenshot())
                if now != pixels((folder / action["pictures"][-1]).read_bytes()):
                    for n in since:
                        same[n] = same[n] and game.seconds - since[n] >= MOST_SECONDS
        for n in since:  # the session's last actions: watch on
            while game.seconds - since[n] < 3:
                await game.wait(STEP)
                await picture(game, out, n, taken, since)
    finally:
        await game.stop()
    return taken, same


def pixels(png):
    return Image.open(io.BytesIO(png)).convert("RGB").tobytes()


async def picture(game, out, number, taken, since):
    path = out / f"{number:03}-{len(taken[number]):02}.png"
    await game.picture(path)
    taken[number].append((game.seconds - since[number], path))


def sheets(pictures, out, number):
    """The pictures small, several on a sheet, their times in the corners."""
    each, made = SHEET[0] * SHEET[1], []
    for start in range(0, len(pictures), each):
        sheet = Image.new("RGB", (SHEET[0] * (SMALL[0] + 4), SHEET[1] * (SMALL[1] + 4)), "white")
        for place, (seconds, path) in enumerate(pictures[start:start + each]):
            small = Image.open(path).convert("RGB").resize(SMALL)
            draw = ImageDraw.Draw(small)
            draw.rectangle((150, 0, 215, 24), fill="black")
            draw.text((158, 2), f"{seconds:.1f} s", fill="white", font_size=18)
            sheet.paste(small, (place % SHEET[0] * (SMALL[0] + 4), place // SHEET[0] * (SMALL[1] + 4)))
        made.append(out / f"slow-{number:03}-{start // each + 1}.png")
        sheet.save(made[-1])
    return made


def judge(suspicion, options):
    session = json.loads((suspicion["session"] / "session.json").read_text())
    number = suspicion["action"]
    acted = "\n".join(f"- {a['number']}. {a['do']} at {a.get('x', '-')},{a.get('y', '-')} "
                      f"{a.get('seconds', '')}: {a['expect']}" for a in session["actions"][max(0, number - 4):number + 3])
    parts = [text(f"# Suspected\n\n{suspicion['title']}\n\nSeen: {suspicion['seen']}\n\nShould be: "
                  f"{suspicion['should']}\n\n# What was done (slow motion starts with action {number})\n\n{acted}"),
             image(suspicion["pictures"][0][1])] + [image(sheet) for sheet in suspicion["sheets"]]
    system = (HERE / "prompts/judge.md").read_text() + "\n" + game_rules()
    return ask(parts + [text("Is it a fault?")], system, options.judge, VERDICT)


def faults_of(suspicions):
    return [s for s in suspicions if s["verdict"] == "fault" and s["surePercent"] >= SURE]


def publish(url, out, suspicions, options):
    """The faults not known yet become issues, each once, with a film of the moment."""
    faults = faults_of(suspicions)
    if not faults:
        return
    known = known_issues()
    listed = "\n\n".join(f"{number}. {fault['title']}: {fault['shown']}" for number, fault in enumerate(faults, 1))
    answer, _ = ask([text(f"# Faults\n\n{listed}"), text("# Known issues\n\n" + json.dumps(known, ensure_ascii=False))],
                    (HERE / "prompts/known.md").read_text(), options.judge, KNOWN)
    old = {match["fault"]: match for match in answer["faults"]}
    for number, fault in enumerate(faults, 1):
        match = old.get(number, {"issue": 0, "sameAsFault": 0})
        if match["issue"] or 0 < match["sameAsFault"] < number:
            print(f"known already (#{match['issue']}, fault {match['sameAsFault']}): {fault['title']}")
            continue
        make_issue(fault["title"], fault_body(fault, out.name), [LABEL, "bug"],
                   film_of(url, fault["session"], [fault["action"]]), options.dry_run)


def report(out, suspicions):
    order = {"fault": 0, "unclear": 1, "intended": 2, "misread": 3, "not the same": 4}
    suspicions = sorted(suspicions, key=lambda s: (order[s["verdict"]], -s.get("surePercent", 0)))
    faults = faults_of(suspicions)
    lines = ["# What the expert found", "", f"{len(suspicions)} suspicions, {len(faults)} of them faults.", ""]
    for fault in faults:
        lines += [f"## {fault['title']} ({fault['surePercent']}% sure)", "", f"**Shown:** {fault['shown']}", "",
                  f"**Should be:** {fault['should']}", "", f"{fault['session'].name}, action {fault['action']}:", ""]
        lines += [f'<img src="{sheet.relative_to(out)}" width="700">' for sheet in fault["sheets"]] + [""]
    lines += ["## Not reported", ""]
    lines += [f"- **{s['verdict']}** ({s['session'].name}, action {s['action']}): {s['title']}. {s.get('shown', '')}"
              for s in suspicions if s not in faults]
    (out / "report.md").write_text("\n".join(lines) + "\n")
    kept = [{**{k: v for k, v in s.items() if k not in ("pictures", "sheets")}, "session": str(s["session"])}
            for s in suspicions]
    (out / "suspicions.json").write_text(json.dumps(kept, indent=2, ensure_ascii=False))
    print(f"{out / 'report.md'}: {len(faults)} faults of {len(suspicions)} suspicions")


def check(url, out, suspicions, options):
    """Slow motion of every suspicious moment, then a judgement of each."""
    by_session = {}
    for suspicion in suspicions:
        actions = json.loads((suspicion["session"] / "session.json").read_text())["actions"]
        suspicion["action"] = min(max(suspicion["action"], 1), len(actions))
        by_session.setdefault(suspicion["session"], []).append(suspicion)

    def replay(folder):
        slow = out / f"slow-{folder.name}"
        slow.mkdir()
        numbers = sorted({s["action"] for s in by_session[folder]})
        taken, same = asyncio.run(slow_motion(url, folder, numbers, slow))
        for suspicion in by_session[folder]:
            number = suspicion["action"]
            suspicion["pictures"], suspicion["same"] = taken[number], same[number]
            suspicion["sheets"] = sheets(taken[number], slow, number)

    with ThreadPoolExecutor(AT_ONCE) as pool:
        list(pool.map(replay, by_session))
        print("slow motion taken", flush=True)
        cost = 0
        for suspicion, (verdict, price) in zip(suspicions, pool.map(lambda s: judge(s, options), suspicions)):
            suspicion["suspected"] = suspicion["title"]
            suspicion.update(verdict)
            cost += price
    print(f"judged, ${cost:.3f}; played out differently: {sum(not s['same'] for s in suspicions)}")
    report(out, suspicions)
    if options.publish or options.dry_run:
        publish(url, out, suspicions, options)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    playing = parser.add_subparsers(dest="command", required=True).add_parser("play")
    where = playing.add_mutually_exclusive_group(required=True)
    where.add_argument("--url", help="a deployed game")
    where.add_argument("--dir", type=Path, help="a built game (html/build/dist), served from here")
    playing.add_argument("--sessions", type=int, default=2, help="how many times it plays (each with its own seed)")
    playing.add_argument("--diaries", type=Path, help="a run of players.py on the same version")
    playing.add_argument("--model", default="claude-haiku-5-5", help="who plays")
    playing.add_argument("--judge", default="claude-sonnet-5-6", help="who reads the diaries and judges")
    playing.add_argument("--actions", type=int, default=50)
    playing.add_argument("--most", type=int, default=8, help="at most this many suspicions from the diaries")
    playing.add_argument("--publish", action="store_true", help="make GitHub issues of the new faults, with films")
    playing.add_argument("--dry-run", action="store_true", help="only print the issues it would make")
    playing.add_argument("--minutes", type=int, default=40)
    playing.add_argument("--out", type=Path, help="a new folder (default: build/playtest/<time>)")
    options = parser.parse_args()
    if options.dir and not (options.dir / "index.html").exists():
        parser.error(f"no game in {options.dir}: run ./gradlew html:dist")
    out = (options.out or HERE.parents[1] / "build/playtest" / time.strftime("expert-%Y%m%d-%H%M%S")).resolve()
    out.mkdir(parents=True)
    url = options.url or serve(options.dir)
    with ThreadPoolExecutor(AT_ONCE) as pool:
        plays = [pool.submit(play, url, out / f"expert-{seed}", seed, options) for seed in range(1, options.sessions + 1)]
        reading = pool.submit(read_diaries, options.diaries.resolve(), options) if options.diaries else None
        suspicions = [s for done in plays for s in done.result()] + (reading.result() if reading else [])
    if not list(out.glob("*/session.json")):
        parser.error("The expert did not play: see the transcripts")
    check(url, out, suspicions, options)


if __name__ == "__main__":
    main()
