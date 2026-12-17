"""Extract course constraints from an English surf-map brief."""

import math
import re


_WORDS = dict(zip(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen".split(), range(20)))
_WORDS.update(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))
_MOVES = {
    "slalom": r"slaloms?|zig[ -]?zags?|s[ -]?(?:bends?|turns?|curves?)",
    "fork": r"forks?|shortcuts?|split routes?|branching paths?|alternate routes?",
    "plunge": r"plunges?|waterfalls?|dramatic drops?|vertical drops?",
    "gate": r"gates?|arches|arch|keyholes?|signature obstacles?",
    "kicker": r"kickers?|ski jumps?|launch lips?",
    "risk": r"high[ -]risk transfers?|precision jumps?|long gaps?",
    "drop": r"drops?|dives?",
    "switchback": r"switchbacks?|hairpins?|u[ -]?turns?",
    "sweep": r"sweeps?|sweeping(?: turns?| bends?)?|arcs?",
    "left": r"left(?:ward|s)?",
    "right": r"right(?:ward|s)?",
    "straight": r"straight(?:aways?|s)?",
}
_MOVE = re.compile(r"\b(?:" + "|".join(f"(?P<{k}>{v})" for k, v in _MOVES.items()) + r")\b")
_MATERIAL = re.compile(
    r"\b(?:[\w./-]+\.vmat|concrete|glass|metal|steel|wood(?:en)?|stone|marble|"
    r"granite|tiles?|brick|sand(?:stone)?|ice|snow|grass|water|lava|gold|"
    r"copper|chrome|obsidian|basalt|crystal|quartz|ceramic|asphalt|plastic|"
    r"rubber|carbon fiber|grid|checkerboard|neon|glow|dev)\b", re.I)
_STYLE = re.compile(
    r"\b(?:minimal(?:ist)?|clean|modern|futuristic|sci[ -]?fi|cyberpunk|neon|"
    r"industrial|brutalist|ancient|ruins|temple|jungle|desert|ocean|underwater|coastal|"
    r"tropical|space|cosmic|vaporwave|synthwave|retro|abstract|gothic|"
    r"mountain|canyon|city|sunset|night|dark|bright|pastel|monochrome|"
    r"red|orange|yellow|green|cyan|blue|purple|pink|white|black|teal)\b")


def _unique(values, default, name):
    options = set(values)
    if len(options) > 1:
        raise ValueError(f"Conflicting {name} choices, please specify one")
    return next(iter(options), default)


def _duration(text, stages):
    clock = re.findall(r"\b(\d+):(\d{2}(?:\.\d+)?)\b", text)
    times = []
    for m, s in clock:
        if float(s) >= 60:
            raise ValueError("Use minutes:seconds with seconds below 60")
        times.append(float(m) * 60 + float(s))
    number = r"(-?\d+(?:\.\d+)?)"
    minute = number + r"[\s-]*(?:minutes?|mins?|m)(?=\b|\d)"
    second = number + r"[\s-]*(?:seconds?|secs?|s)\b"
    for m, s, only_s in re.findall(r"(?<![\w.:])(?:" + minute +
                                   r"(?:\s*(?:and\s+)?" + second + r")?|" + second + ")", text):
        times.append(float(m or 0) * 60 + float(s or only_s or 0))
    seconds = _unique(times, None, "duration")
    if seconds is not None:
        if re.search(r"\b(?:(?:per|each|a) stage|stage lasts)\b|(?:seconds?|secs?|minutes?|mins?|\ds|\dm|\d:\d\d)\s+each\b", text):
            seconds *= stages
        if not math.isfinite(seconds) or seconds <= 0:
            raise ValueError("Target time must be positive and finite")
    return seconds


def _number(match):
    parts = re.split(r"[ -]", match.group())
    return str(sum(_WORDS[word] for word in parts))


def parse_prompt(text):
    """Return a normalized brief. Time is the entire run, excluding resets."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Provide a course description")
    materials = list(dict.fromkeys(
        m if m.lower().endswith(".vmat") else m.lower() for m in _MATERIAL.findall(text)))
    # Don't interpret names in paths as turns or tier constraints.
    text = re.sub(r"\b[\w./-]+\.vmat\b", " ", text.lower())
    tens = "|".join(w for w, n in _WORDS.items() if n >= 20)
    units = "|".join(w for w, n in _WORDS.items() if 0 < n < 10)
    text = re.sub(rf"\b(?:(?:{tens})[ -](?:{units})|{'|'.join(_WORDS)})\b", _number, text)
    text = re.sub(r"\b(?:a minute|single[ -]stage)\b",
                  lambda m: "1 minute" if m[0] == "a minute" else "1 stage", text)
    tiers = re.findall(r"\b(?:tier|t)[-:=]?\s*(-?\d+(?:\.\d+)?)\b", text)
    tier = _unique(tiers, "2", "tier")
    if not tier.isdigit() or not 1 <= int(tier) <= 8:
        raise ValueError("Choose an integer tier from 1 to 8")
    counts = re.findall(r"(?<![\w.])(-?\d+(?:\.\d+)?)[ -]+stages?\b", text)
    counts += re.findall(r"\bstages\s*[:=]\s*(-?\d+(?:\.\d+)?)\b", text)
    staged = bool(re.search(r"\bstaged\b|\bmulti[ -]?stage\b", text))
    count = _unique(counts, "3" if staged else "1", "stage count")
    if not count.isdigit() or not 1 <= int(count) <= 33:
        raise ValueError("Choose a whole number of stages from 1 to 33")
    stages = int(count)
    if re.search(r"\blinear\b", text) and (stages > 1 or staged):
        raise ValueError("Choose either linear or staged")
    sizing = re.sub(r"(seconds?|secs?|minutes?|mins?|\ds|\dm|\d:\d\d)\s+long\b", " ", text)
    length = _unique(re.findall(r"\b(short|medium|long)\b(?![ -](?:gaps?|turns?|"
                                r"transfers?|ramps?|sweeps?|drops?|straights?|jumps?))", sizing),
                     None, "length")
    easy = re.search(r"\b(easy|gentle|forgiving|beginner|relaxed)\b", text)
    hard = re.search(r"\b(hard|difficult|challenging|technical|precise|tight|expert)\b", text)
    difficulty = None if bool(easy) == bool(hard) else "easy" if easy else "hard"
    custom = re.search(r"""\b(?:style|theme|design)\s*[:=]\s*["']?([^,.;"'\n]+)""", text)
    style = custom[1].strip() if custom else " ".join(dict.fromkeys(_STYLE.findall(text)))
    moves, excluded = [], []
    for m in _MOVE.finditer(text):
        negative = re.search(r"\b(?:no|avoid|without)\s+$", text[max(0, m.start()-16):m.start()])
        if not negative and m.lastgroup=='fork' and moves[-1:]==['fork']:
            continue
        (excluded if negative else moves).append(m.lastgroup)
    if set(moves).intersection(excluded):
        raise ValueError("Conflicting route directions")
    return dict(**({'exclude': excluded} if excluded else {}),
                tier=int(tier), stages=stages, seconds=_duration(text, stages),
                length=length, style=style or "clean", materials=materials,
                moves=moves, difficulty=difficulty)
