#!/usr/bin/env python3
"""One-line elevator excuse generator for the make.fun bounty
u-zbgdsb-the-funniest-one-line-excuse-your-elevator-bca57d83.

Strategy (generate-and-rank, per the judge's published brief):
  1. A pool of candidate excuses, each built on a different comedy
     engine (reversal, callback, rule of three, anti-climax,
     personification with stakes, misdirection, escalation, ...).
     The first, most obvious ideas ("I needed a break", "the stairs
     were jealous") are deliberately included as calibration fodder:
     the brief says generic lines sink, so the scorer must sink them.
  2. Every candidate is scored against the judge's criteria, in the
     judge's own order:
       (1) the elevator itself speaking in first person about
           stopping between floors;
       (2) concrete, image-rich petty detail -- the floor it refuses,
           the button it hates, the passenger it was avoiding;
       (3) a convincing, specific machine voice (panel buttons, door
           sensors, shafts, inspection cards, capacity signs);
       (4) the punchline landing in the back half of the line, with
           the funniest word last;
       (5) one clean line: no title, no wrapping quotation marks,
           no explanation tacked on.
  3. Candidates then play a pairwise round-robin, mirroring the
     judge's two-at-a-time comparison: in each pairing the first
     criterion on which they differ decides, unless a later one
     differs by much more.
  4. The winner must pass a hard validation gate (exactly one line,
     1..160 characters, first person, explicitly about stopping
     between floors) before it is written to entry.txt.
"""

import os
import re
import sys
from dataclasses import dataclass, field

MAX_CHARS = 160

# ---------------------------------------------------------------------------
# Candidate pool. Each entry: (comedy engine, line).
# Engines are deliberately varied so the ranking compares genuinely
# different jokes, not rewordings of one joke.
# ---------------------------------------------------------------------------
CANDIDATES = [
    # --- calibration fodder: the generic first ideas the brief sinks ---
    ("generic-break",
     "I stopped between floors because I needed a break."),
    ("generic-tired",
     "I stopped between floors because my cables are tired and so am I."),
    ("generic-claustrophobic",
     "I stopped between floors because even I get claustrophobic in here."),
    ("generic-stairs",
     "I stopped between floors to give the stairs a chance to feel wanted."),
    ("generic-friday",
     "I stopped between floors because it is Friday and I have done enough."),

    # --- reversal + callback: the passenger who games the buttons ---
    ("reversal-callback",
     "I stopped between 8 and 9 because the man on 8 presses UP to go "
     "down every morning to 'reserve' me, so now he's reserved."),
    ("reversal-callback-short",
     "I stopped between floors because the man on 8 presses UP to go "
     "down to 'reserve' me, so I reserved him."),
    ("reversal-doorhold",
     "I stopped between 4 and 5 because the woman on 5 holds my doors "
     "open for whole conversations, then blames me for being late; "
     "now we're both late."),

    # --- petty button grudge: the CLOSE DOOR masher ---
    ("button-grudge",
     "I stopped between 6 and 7 so the man who jabs my CLOSE DOOR "
     "button forty times a ride could learn what waiting feels like."),
    ("button-grudge-visual",
     "I stopped between 6 and 7 because the man who mashes CLOSE DOOR "
     "like he's defusing me can wait like everybody else for once."),

    # --- machine-voice complaints: sensors, signs, certificates ---
    ("door-sensor",
     "I stopped between 5 and 6 because the woman on 6 waves at my "
     "door sensor like a motion light, then acts surprised when I obey."),
    ("inspection-card",
     "I stopped between 3 and 4 because my inspection certificate "
     "expired in March, and apparently I am the only one who reads it."),
    ("capacity-sign",
     "My sign says 1,000 pounds, so I stopped between floors when the "
     "fourth man carrying a piano said, 'It'll be fine.'"),
    ("alarm-button",
     "I stopped between 2 and 3 because someone pressed my alarm to "
     "ask if I was going down, and I needed a moment with that."),

    # --- stakes: replacement, landlord, maintenance ---
    ("replacement-threat",
     "I stopped between 9 and 10 because I heard maintenance pricing "
     "my replacement through the shaft, and I want them to say it to "
     "my doors."),
    ("landlord-loyalty",
     "I stopped between 4 and 5 because the landlord was waiting on 5 "
     "with eviction papers for 4B, and 4B is the one who oils my rails."),
    ("maintenance-talk",
     "I stopped between floors because maintenance keeps calling me "
     "'the old girl' in the shaft, and the old girl has the keys."),

    # --- passenger avoidance: smells, habits, small humiliations ---
    ("fish-lunch",
     "I stopped between 11 and 12 because the man with the microwaved "
     "fish gets on at 12, and my fan has filed a formal complaint."),
    ("mirror-selfie",
     "I stopped between 8 and 9 because the woman who does her lipstick "
     "in my mirror needed one honest look at herself first."),
    ("all-buttons-kid",
     "I stopped between floors because the kid who presses every button "
     "finally pressed one too many, and it was mine."),
    ("invisible-friend",
     "I stopped between 6 and 7 because the man on 7 holds my doors "
     "for a friend who is always 'right behind him,' and today I waited "
     "to meet him."),

    # --- floor grudge / refused floor ---
    ("refused-floor",
     "I stopped between 12 and 14 because floor 13 owes me an apology "
     "and a light bulb, and I am done pretending otherwise."),
    ("dentist-floor",
     "I stopped between 8 and 9 because the dentist on 9 drills all "
     "day, and somebody in this building should get to say when it stops."),

    # --- anti-climax / deadpan machine logic ---
    ("deadpan-ding",
     "I stopped between floors because my ding sounded optimistic, "
     "and I refuse to lie to passengers."),
    ("weight-limit-deadpan",
     "I stopped between 3 and 4 to reread my own capacity sign, "
     "since nobody else in here seems to have seen it."),
]


@dataclass
class Candidate:
    engine: str
    line: str
    scores: dict = field(default_factory=dict)
    wins: float = 0.0

    @property
    def total(self) -> float:
        return sum(self.scores.values())


# ---------------------------------------------------------------------------
# Scoring against the judge's criteria, in the judge's order.
# Each criterion returns 0..10. The weights follow the brief: concrete
# petty detail is weighed first and heaviest, then machine voice, then
# a late punchline; being on-subject is a precondition, cleanliness a
# formality every serious candidate passes.
# ---------------------------------------------------------------------------

# Concrete, image-rich detail: named floors, named buttons, named
# passengers with a recognisable habit. Generic feelings score nothing.
FLOOR_NUMBER = re.compile(r"\b(?:floor\s+)?\d{1,2}\b", re.IGNORECASE)
NAMED_BUTTONS = ("CLOSE DOOR", "UP", "DOWN", "alarm", "button")
PASSENGER_HABITS = (
    "presses", "jabs", "mashes", "holds my doors", "waves at",
    "microwaved", "lipstick", "every button", "right behind him",
    "carrying a piano", "oils my rails", "every morning",
    "forty times", "whole conversations",
)
GENERIC_PHRASES = (
    "needed a break", "tired", "claustrophobic", "done enough",
    "feel wanted", "needed a moment",
)

# A specific machine talking: panel vocabulary, hardware, paperwork.
MACHINE_VOCAB = (
    "CLOSE DOOR", "UP", "DOWN", "door sensor", "inspection certificate",
    "capacity sign", "my sign says", "shaft", "my doors", "my rails",
    "my fan", "my mirror", "my ding", "my alarm", "cables",
    "1,000 pounds", "light bulb", "keys",
)

# Punchline mechanics: a callback word repeated with a twist, or a
# reversal landing on the final word, beats a joke that peaks early.
CALLBACK_PAIRS = (
    ("reserve", "reserved"), ("late", "late"), ("waiting", "wait"),
    ("stops", "stops"), ("reads it", "seen it"),
)


def score_subject(line: str) -> float:
    """Criterion 1: elevator speaking first person, about stopping
    between floors. Off-subject loses to anything on-subject."""
    score = 0.0
    if re.search(r"\bI\b", line):
        score += 4.0
    if "between" in line and ("floor" in line or FLOOR_NUMBER.search(line)):
        score += 4.0
    if re.search(r"\bstopped\b", line):
        score += 2.0
    return score


def score_concrete_detail(line: str) -> float:
    """Criterion 2 (weighed first among equals): concrete petty
    detail -- a named floor, a hated button, an avoided passenger
    with a recognisable habit. Generic lines sink."""
    score = 0.0
    floors = FLOOR_NUMBER.findall(line)
    score += min(len(floors), 3) * 1.2          # named floors
    for button in NAMED_BUTTONS:
        if button in line:
            score += 1.6                          # a hated button
            break
    habits = sum(1 for habit in PASSENGER_HABITS if habit in line)
    score += min(habits, 3) * 1.4                # passenger's habit
    if re.search(r"\b(?:man|woman|kid|landlord|dentist|maintenance)\b", line):
        score += 1.2                              # a specific antagonist
    for phrase in GENERIC_PHRASES:
        if phrase in line:
            score -= 3.0                          # stock-joke territory
    return max(0.0, min(score, 10.0))


def score_machine_voice(line: str) -> float:
    """Criterion 3: sounds like a real, specific machine -- panel
    buttons in caps, hardware, paperwork, deadpan machine logic --
    not a human comedian delivering a gag."""
    hits = sum(1 for word in MACHINE_VOCAB if word in line)
    score = min(hits, 3) * 2.2
    if re.search(r"\b[A-Z]{2,}\b", line):
        score += 1.6                              # panel-button caps
    if re.search(r"\bmy (?:doors|rails|fan|mirror|ding|alarm|sign)\b", line):
        score += 1.4                              # owns its hardware
    # Deadpan bureaucratic cadence: a grievance stated as procedure.
    if re.search(r"\b(?:so now|so I|apparently|formally|formal)\b", line):
        score += 0.8
    return min(score, 10.0)


def score_late_punchline(line: str) -> float:
    """Criterion 4: the laugh arrives in the back half, ideally on
    the final word. A callback that twists its setup word, or a
    reversal completed by the last word, scores highest."""
    words = re.findall(r"[A-Za-z']+", line)
    if not words:
        return 0.0
    score = 2.0
    lowered = line.lower()
    for setup_word, punch_word in CALLBACK_PAIRS:
        if setup_word in lowered and punch_word in lowered:
            # Callback present; full marks only if it lands last.
            if words[-1].lower().rstrip(".'") == punch_word.split()[-1]:
                score += 5.0
            else:
                score += 2.5
            break
    # A turn marker in the back half ("so", "now", "and today")
    # signals the reversal is saved for late in the line.
    back_half = " ".join(words[len(words) // 2:]).lower()
    if re.search(r"\b(?:so|now|today|finally)\b", back_half):
        score += 1.5
    # Economy: 16-26 words is the sweet spot; padding dilutes.
    if 16 <= len(words) <= 26:
        score += 1.5
    elif len(words) > 30:
        score -= 1.0
    return max(0.0, min(score, 10.0))


def score_clean_line(line: str) -> float:
    """Criterion 5: one clean line, no title, no wrapping quotes,
    no explanation after it."""
    score = 10.0
    if "\n" in line.strip():
        score -= 6.0
    if line.strip()[:1] in "\"'" and line.strip()[-1:] in "\"'":
        score -= 4.0
    if len(line) > MAX_CHARS:
        score -= 6.0
    return max(0.0, score)


CRITERIA = [
    ("subject", score_subject, 1.0),
    ("concrete_detail", score_concrete_detail, 3.0),
    ("machine_voice", score_machine_voice, 2.0),
    ("late_punchline", score_late_punchline, 2.0),
    ("clean_line", score_clean_line, 0.5),
]


def score_candidate(candidate: Candidate) -> Candidate:
    for name, fn, weight in CRITERIA:
        candidate.scores[name] = fn(candidate.line) * weight
    return candidate


def pairwise(a: Candidate, b: Candidate) -> Candidate:
    """Mirror the judge: go through the criteria in order; the first
    one where they differ decides, unless a later one differs by
    much more (here: more than double the first difference)."""
    diffs = []
    for name, _fn, _weight in CRITERIA:
        diffs.append((name, a.scores[name] - b.scores[name]))
    first = next((d for _n, d in diffs if abs(d) > 0.01), 0.0)
    later_big = [d for _n, d in diffs[1:] if abs(d) > 2 * abs(first) + 0.01]
    if later_big:
        return a if sum(later_big) > 0 else b
    if abs(first) > 0.01:
        return a if first > 0 else b
    return a if a.total >= b.total else b


def run_tournament(candidates):
    """Round-robin: every candidate faces every other, as the judge
    compares entries two at a time."""
    for i, a in enumerate(candidates):
        for b in candidates[i + 1:]:
            winner = pairwise(a, b)
            winner.wins += 1.0
    return sorted(candidates, key=lambda c: (c.wins, c.total), reverse=True)


# ---------------------------------------------------------------------------
# Hard validation gate: the exact conditions the entry must meet.
# ---------------------------------------------------------------------------
def validate(line: str) -> list:
    problems = []
    if not (1 <= len(line) <= MAX_CHARS):
        problems.append(f"length {len(line)} outside 1..{MAX_CHARS}")
    if "\n" in line or "\r" in line:
        problems.append("not exactly one line")
    if not line.strip():
        problems.append("only white space")
    if line.strip()[:1] in "\"'" and line.strip()[-1:] in "\"'":
        problems.append("quotation marks around the whole line")
    if not re.search(r"\bI\b", line):
        problems.append("not first person")
    if "between" not in line:
        problems.append("does not mention stopping between floors")
    if not re.search(r"\bstopped\b", line):
        problems.append("does not say it stopped")
    return problems


def main() -> int:
    pool = [score_candidate(Candidate(engine, line))
            for engine, line in CANDIDATES]
    ranked = run_tournament(pool)

    if "--verbose" in sys.argv:
        for cand in ranked:
            detail = " ".join(f"{k}={v:.1f}" for k, v in cand.scores.items())
            print(f"[{cand.engine}] wins={cand.wins:.0f} "
                  f"total={cand.total:.1f} {detail}\n  {cand.line}",
                  file=sys.stderr)

    winner = ranked[0]
    problems = validate(winner.line)
    if problems:
        # Never ship an invalid line: fall through the ranking to the
        # first candidate that passes the gate.
        for cand in ranked[1:]:
            if not validate(cand.line):
                winner = cand
                problems = []
                break
    if problems:
        print(f"no valid candidate: {problems}", file=sys.stderr)
        return 1

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.txt")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(winner.line)
    print(winner.line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
