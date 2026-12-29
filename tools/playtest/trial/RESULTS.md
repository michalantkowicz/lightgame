# The first trial, 2026-12-28

Claude Haiku, six sessions of up to 60 actions (each build with both personas, seed 1), together $0.28 at API prices.

| Bug | Came across it | Reported |
|---|---|---|
| A1 moon by day | on every picture | no |
| A2 item copied | both | both (80%, 85% sure) |
| A3 watering does nothing | both | no (one praised the sprout) |
| A4 bubble cut in half | toddler | no |
| A5 corn gives a pumpkin | nobody picked corn | - |
| B1 freeze at the third item | quester | yes, as "the rabbit is stuck" (60%); the browser's log has the exact error |
| B2 fed animal doesn't eat | nobody fed one | - |
| B3 walking on water | toddler | yes (80%) |
| B4 settings don't close | toddler | yes (75%) |
| B5 gear half off the screen | on every picture | no |

Found: 4 of 10 (4 of the 8 they came across). Nine reports: five right, four false alarms (three of them 45% sure or
less, one the empty settings window, which is just unfinished). All four reports at 70% or more were right.

It notices what happens after its own tap, not what looks wrong on a picture where nothing happened.

# The second trial, 2026-12-28

With the task lists and the picture review. Haiku, 14 sessions (every build with the three task lists, C also with both
personas), each reviewed twice (alone and next to the clean build), together $1.69 at API prices.

"Play" is what the tester reported while playing, "compared" what the review found next to the clean build.

| Bug | Play | Compared |
|---|---|---|
| A1 moon by day | no | yes (80-92% sure) |
| A2 item copied | yes (80%) | yes (85%) |
| A3 watering does nothing | yes (70%) | no |
| A4 bubble cut in half | yes (45%) | yes (75%) |
| A5 corn gives a pumpkin | nobody picked corn | - |
| B1 freeze at the third item | yes (65-70%), and the browser's log | yes (75-85%) |
| B2 fed animal doesn't eat | not counted: the same report came about the clean game | no |
| B3 walking on water | nobody tried: B4 blocked that session | - |
| B4 settings don't close | yes (75%) | yes (85%) |
| B5 gear half off the screen | no | yes (80-88%) |
| C1 wrong sign | no | yes (45-50%) |
| C2 item out of its slot | no | yes (70-80%) |
| C3 swapped item gone | no | yes (80%) |
| C4 no hearts | yes (60%) | yes (25-45%) |
| C5 walking backwards | no | no |

- Found: 11 of 15. A and B: 7 of 10 (4 the first time). C, the fair test: 4 of 5; the two personas alone, the way of
  the first trial, reported none of C.
- Compared, 70% sure or more: 22 findings, 19 right, 3 only follow from another difference; none on the clean game.
  Below 70% most are noise, but C1 and C4 are there too.
- Play, 70% sure or more: 5 reports, 4 right. The wrong one: "food flies away from the animal" on the clean game
  (it eats a moment later).
- The review without a good version is no use: 318 findings, 65 of them on the clean game; of the 8 at 70% or more, 3 right.
- In four sessions a long `wait` ran into Claude Code's 60 s limit for a tool (five sessions at once on four cores): the
  game went on, the session didn't write it down, so the replay drifted. The limit is 5 minutes now
  (`MCP_TOOL_TIMEOUT`); the trial was not repeated after that.

Both trials ran before a fault in `game.py` was found (the game went on in one big step per wait, not frame by frame):
what they say about finding planted bugs stands roughly, what they say about movement does not.
