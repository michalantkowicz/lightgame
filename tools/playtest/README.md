# Playtest

A model (Claude Haiku) plays the HTML5 version of the game like a child: it sees pictures of the screen, taps, and
reports what is broken and what is fun. This is a trial: does it find bugs, and how many false alarms does it raise?

## Setup (once per machine)

You need [Claude Code](https://code.claude.com/docs) signed in with your subscription (`claude`, then `/login`), and:

```sh
python3 -m venv build/playtest/venv
build/playtest/venv/bin/pip install -r tools/playtest/requirements.txt
build/playtest/venv/bin/playwright install chromium
```

If `ANTHROPIC_API_KEY` is set, Claude Code can use that key instead of the subscription: unset it first.

## Playing

```sh
./gradlew html:dist
build/playtest/venv/bin/python tools/playtest/playtest.py --dir html/build/dist --persona toddler --show
build/playtest/venv/bin/python tools/playtest/playtest.py --url https://gra.antkowicz.pl/ --persona quester
```

`--show` opens a window to watch. The report (`report.md`, a picture after every action, `session.json`, the whole
conversation in `transcript.jsonl`) goes to a new folder in `build/playtest/`. Personas: `toddler` taps everything,
`quester` follows things to their end. What the tester knows about the game is in `prompts/rules.md`: update it when the
game changes, or it reports the changes as bugs.

## The trial

```sh
tools/playtest/trial/build.sh    # three games in build/playtest/games: clean, a and b (five planted bugs each)
```

Play each with both personas, then compare the reports with `trial/ANSWERS.md`. The bugs are patches
(`trial/bugs-*.patch`) put into temporary worktrees; when a patch no longer applies to the game, plant the bug again.

## How it works

- `game.py` plays the game in headless Chromium. The game's clock stands still while the model thinks, and the same
  `--seed` gives the same dice, so the same taps play out the same way. The game itself is not changed.
- `server.py` gives the model its only tools: `look`, `tap`, `hold`, `wait`, `report_bug`, `finish`. It can't read the
  code, the disk or the web.
- `playtest.py` starts Claude Code with them and writes the report. Browser errors go there too; the tester isn't told.
