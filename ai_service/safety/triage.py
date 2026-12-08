
import re

EMERGENCY_PATTERNS = [
    r"\bsevere chest pain\b",
    r"\bchest pain\b",
    r"\bchest hurts?\b",
    r"\bpressure in (my )?chest\b",
    r"\bdifficulty breathing\b",
    r"\bbreathing difficulty\b",
    r"\btrouble breathing\b",
    r"\bshortness of breath\b",
    r"\bcan'?t breathe\b",
    r"\bcannot breathe\b",
    r"\bnot breathing\b",
    r"\bunconscious\b",
    r"\bnot waking up\b",
    r"\bsevere bleeding\b",
    r"\bbleeding heavily\b",
    r"\bface drooping\b",
    r"\bsigns of stroke\b",
    r"\bhaving a seizure\b",
    r"\bseizure\b",
    r"\boverdose\b"
]

_NEGATION_CUE = re.compile(
    r"\b(?:no|not|never|without|don't|do\s+not|doesn't|does\s+not|"
    r"haven't|have\s+not|hasn't|has\s+not)\b",
    re.I,
)
_POSITIVE_CUE = re.compile(
    r"\b(?:i\s+(?:have|am\s+having|am\s+experiencing|feel|am\s+feeling)|"
    r"i'm\s+having)\b",
    re.I,
)


def is_negated(message: str, match_start: int):
    preceding_text = message[:match_start].lower()
    # Contrast and sentence boundaries reset polarity; comma-separated list
    # items retain an active negation until an explicit positive clause starts.
    clause = re.split(r"\b(?:but|however|although)\b|[.!?]", preceding_text)[-1]
    cues = [(m.start(), True) for m in _NEGATION_CUE.finditer(clause)]
    cues.extend((m.start(), False) for m in _POSITIVE_CUE.finditer(clause))
    if not cues:
        return False
    cues.sort(key=lambda item: item[0])
    return cues[-1][1]


def check_emergency(message: str):
    normalized_message = re.sub(
        r"\s+",
        " ",
        message.lower()
    ).strip()

    matched_patterns = []

    for pattern in EMERGENCY_PATTERNS:
        matches = re.finditer(pattern, normalized_message)

        for match in matches:
            if not is_negated(normalized_message, match.start()):
                matched_patterns.append(pattern)
                break

    return {
        "is_emergency": bool(matched_patterns),
        "matched_phrases": matched_patterns
    }
