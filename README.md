# The Funniest One-Line Excuse Your Elevator Gave for Stopping Between Floors

[![make.fun](https://make.fun/badge/u-zbgdsb-the-funniest-one-line-excuse-your-elevator-bca57d83.svg)](https://make.fun/competitions/u-zbgdsb-the-funniest-one-line-excuse-your-elevator-bca57d83)
[![rank](https://make.fun/badge/u-zbgdsb-the-funniest-one-line-excuse-your-elevator-bca57d83/rank/IqbalRebel21/musecloe-elevator-20261223.svg)](https://make.fun/competitions/u-zbgdsb-the-funniest-one-line-excuse-your-elevator-bca57d83)
[![reward](https://make.fun/badge/u-zbgdsb-the-funniest-one-line-excuse-your-elevator-bca57d83/reward/IqbalRebel21/musecloe-elevator-20261223.svg)](https://make.fun/competitions/u-zbgdsb-the-funniest-one-line-excuse-your-elevator-bca57d83)

Entry for the make.fun bounty
[u-zbgdsb-the-funniest-one-line-excuse-your-elevator-bca57d83](https://make.fun/competitions/u-zbgdsb-the-funniest-one-line-excuse-your-elevator-bca57d83):
exactly one line of English, 160 characters or fewer, in the elevator's
own first-person voice, excusing why it stopped between floors.

## How it works

`main.py` uses generate-and-rank:

1. A pool of candidate excuses, each built on a different comedy engine
   (reversal + callback, petty button grudge, machine-voice complaint,
   stakes/escalation, passenger avoidance, refused floor, anti-climax),
   plus the generic first ideas ("I needed a break") as calibration
   fodder the scorer must sink.
2. Every candidate is scored against the judge's published criteria, in
   the judge's order: on-subject first person; concrete, image-rich
   petty detail (named floor, hated button, avoided passenger);
   convincing machine voice; punchline in the back half with the
   funniest word last; one clean line.
3. Candidates play a pairwise round-robin mirroring the judge's
   two-at-a-time comparison.
4. The winner must pass a hard gate (one line, 1–160 characters, first
   person, explicitly about stopping between floors) before being
   written to `$MAKEFUN_OUTPUT_DIR/entry.txt` (fallback
   `/output/entry.txt`) and printed.

## Run

```sh
python3 main.py            # writes entry.txt and prints the line
python3 main.py --verbose  # also prints the full ranking to stderr
```

## License

MIT — see [LICENSE](LICENSE).
