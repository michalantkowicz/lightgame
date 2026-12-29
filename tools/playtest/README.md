# Playtest

A model (Claude Haiku) plays the HTML5 version of the game: it sees pictures of the screen and taps. Three uses:

- **Players** (`players.py`, the one to use): children and a parent try the game knowing nothing about it, and keep a
  diary; an editor says what is worth thinking about. The owner decides what, if anything, to do about it.
- **The expert** (`expert.py`): knows how the game is meant to work and looks for what shows for a moment, doesn't react
  or stays though it should go. No list, no older version to compare with.
- **Testers** (`playtest.py`, `review.py`): they know how the game is meant to work and look for what is broken. A
  trial, mostly covered by `e2e`; see `trial/RESULTS.md` for how far such a model can be trusted.

## Setup (once per machine)

You need [Claude Code](https://code.claude.com/docs) signed in with your subscription (`claude`, then `/login`), and:

```sh
python3 -m venv build/playtest/venv
build/playtest/venv/bin/pip install -r tools/playtest/requirements.txt
build/playtest/venv/bin/playwright install chromium
```

If `ANTHROPIC_API_KEY` is set, Claude Code can use that key instead of the subscription: unset it first.

## Players

```sh
./gradlew html:dist
build/playtest/venv/bin/python tools/playtest/players.py play --dir html/build/dist    # everyone, then the editor
build/playtest/venv/bin/python tools/playtest/players.py publish build/playtest/<run> 1 3   # as issues; --dir: with films
```

- **A new player** is a new file in `prompts/players/`: who it is, what it likes, whether it can read. Nothing else to
  change. `--players toddler,parent` takes only some.
- `report.md`: the few problems the editor found, who met them, their pictures, and whether a second look at the
  pictures bears them out. Each player's `diary.md` has every tap with what it expected and felt.
- **Issues** (label `playtest`) hold what is known. The players never hear of them, or they would look for them instead
  of playing; the editor reads them and names the issue when a problem comes back. Label one `as-intended` (or close it
  as not planned) and say why in a comment: it won't be reported again. Comments by others than the owner are ignored.
- Each issue ends with its **retest**: the command (a goal that doesn't give the problem away) and the question the new
  diaries should answer.
- They are a model playing children, not children. Believe what several of them stumble over, not how much they like it.

### Every night

`.github/workflows/playtest.yml` plays at night when the game has changed since the last time (or by hand: Actions,
Playtest, Run workflow) and makes an issue of each new problem and fault, with a film and the second at which it shows.
It needs the secret `CLAUDE_CODE_OAUTH_TOKEN` (`claude setup-token`; the runs count towards that subscription's limits).
If a run warns that an issue has no film, add `PLAYTEST_FILM_TOKEN`: a classic personal access token with `public_repo`.

What you do with an issue: discuss it, fix it, or label it `as-intended` (or close it as not planned) so it never comes
back. `--dry-run` prints the issues instead of making them (`players.py publish <run> --dry-run`, `expert.py play`).

### Films

```sh
build/playtest/venv/bin/python tools/playtest/film.py build/playtest/<run>/<player> --dir html/build/dist
```

Plays the session again (no model, nothing used up) and makes `film.mp4`: the game, the finger, what the player expects
and thinks. Small on purpose, about 50 KB an action. It needs the same version of the game as the session.

## The expert

```sh
build/playtest/venv/bin/python tools/playtest/expert.py play --dir html/build/dist --diaries build/playtest/<players' run>
```

It plays a few sessions itself and reads the players' diaries for moments where, by the rules, something else should have
happened. A model often misreads a picture, so nothing is believed at once: the same taps are played again with a
picture every 0.2 s, and another model judges those. Only confirmed faults are in `report.md`; what was turned down is
listed at its end. **It is as good as `prompts/rules.md`**: add every new feature there, or it is taken for a fault.

## Testers

```sh
./gradlew html:dist
build/playtest/venv/bin/python tools/playtest/playtest.py --dir html/build/dist --persona toddler --show
build/playtest/venv/bin/python tools/playtest/playtest.py --dir html/build/dist --tasks crops
build/playtest/venv/bin/python tools/playtest/playtest.py --url https://gra.antkowicz.pl/ --persona quester
```

`--show` opens a window to watch. The report (`report.md`, a picture after every action, `session.json`, the whole
conversation in `transcript.jsonl`) goes to a new folder in `build/playtest/`. Personas: `toddler` taps everything,
`quester` follows things to their end. What the tester knows about the game is in `prompts/rules.md`: update it when the
game changes, or it reports the changes as bugs.

`--tasks crops|animals|places` goes through a list instead (`prompts/tasks/`): the tester says of each task what was
there before and after, and whether it works. Add a line there for a new feature.

## Looking at the pictures again

Who plays notices what a tap does, not what looks wrong. So look at a session's pictures once more:

```sh
build/playtest/venv/bin/python tools/playtest/review.py build/playtest/<session> --reference-dir <a good build>
```

It plays the same taps in the good build, sends the model each pair of pictures that differ and adds what it finds to
`report.md`. Trust what is 70% sure or more. Without a reference it looks at the
pictures alone, which mostly raises false alarms. Give it the session's `--seed`.

## The trial

```sh
tools/playtest/trial/build.sh    # four games in build/playtest/games: clean, a, b and c (five planted bugs each)
```

Play each, look at the pictures again, then compare the reports with `trial/ANSWERS.md`. The bugs are patches
(`trial/bugs-*.patch`) put into temporary worktrees; when a patch no longer applies to the game, plant the bug again.

## How it works

- `hands.py`, `player_server.py`, `expert_server.py`: the same for the players and the expert, with three pictures after
  each action.
- `game.py` plays the game in headless Chromium. The game's clock stands still while the model thinks, and the same
  `--seed` gives the same dice, so the same taps play out the same way. The game itself is not changed.
- `server.py` gives the model its only tools: `look`, `tap`, `hold`, `wait`, `report_bug`, `finish` (and
  `task_result` with a list). It can't read the
  code, the disk or the web.
- `playtest.py` starts Claude Code with them and writes the report. Browser errors go there too; the tester isn't told.
