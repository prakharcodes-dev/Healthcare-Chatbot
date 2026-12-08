"""Parse symptom statements without interpreting similarity as diagnosis."""
from dataclasses import dataclass
from typing import Tuple
import re
from backend.utils import clean_symptoms, split_symptom_phrases

_NEGATION = re.compile(
    r"^(?:i\s+(?:do\s+not|don't)\s+have|i\s+have\s+no|"
    r"i\s+(?:do\s+not|don't)\s+experience|not\s+experiencing|"
    r"denies?|without|no)\s+(?:any\s+)?",
    re.I,
)
_POSITIVE = re.compile(
    r"^(?:i\s+(?:have|am\s+experiencing|experience|feel|am\s+feeling)|"
    r"experiencing|suffering\s+from)\s+",
    re.I,
)
_CONTRAST_WORD = re.compile(r"\b(?:but|however|although)\b", re.I)

@dataclass(frozen=True)
class SymptomReport:
    positive: Tuple[str, ...]
    negated: Tuple[str, ...]
    original_text: str = ''

def parse_symptom_report(text):
    """Return deduplicated positive and explicitly negated symptom phrases.

    This is intentionally conservative: it recognizes simple negation only and
    does not infer duration, severity, or diagnoses from free text.
    """
    if isinstance(text, (list, tuple)):
        text = ", ".join(item for item in text if isinstance(item, str))
    if not isinstance(text, str) or not text.strip():
        return SymptomReport((), (), '')

    original_text = text

    positives, negatives = [], []

    # A contrast starts a new clause. Within each clause, a negative opener
    # applies to its comma/conjunction list until explicit positive wording
    # begins. This handles "do not have fever, cough, or breathing difficulty"
    # without letting the list items leak back into positive evidence.
    clauses = []
    depth = 0
    scanned_to = 0
    clause_start = 0
    for match in _CONTRAST_WORD.finditer(text):
        depth += text[scanned_to:match.start()].count('(')
        depth -= text[scanned_to:match.start()].count(')')
        if depth == 0:
            clauses.append(text[clause_start:match.start()])
            clause_start = match.end()
        scanned_to = match.end()
    clauses.append(text[clause_start:])

    for clause in clauses:
        polarity = None
        for raw_part in split_symptom_phrases(clause):
            part = raw_part.strip()
            negative_match = _NEGATION.match(part)
            positive_match = _POSITIVE.match(part)
            if negative_match:
                phrase = part[negative_match.end():].strip()
                # In symptom descriptions, "no consciousness" denotes an
                # observed loss of consciousness, not a denial of that symptom.
                if re.fullmatch(r"(?:consciousness|conscious awareness)", phrase, re.I):
                    polarity = True
                    phrase = 'loss of consciousness'
                else:
                    polarity = False
            elif positive_match:
                polarity = True
                phrase = part[positive_match.end():].strip()
            else:
                if polarity is None:
                    polarity = True
                phrase = part

            cleaned = clean_symptoms(phrase)
            (positives if polarity else negatives).extend(cleaned)

    def unique(items):
        result, seen = [], set()
        for item in items:
            key = re.sub(r"\s+", " ", item).strip().casefold()
            if key and key not in seen:
                seen.add(key)
                result.append(key)
        return tuple(result)

    negative = unique(negatives)
    negative_set = set(negative)
    positive = tuple(item for item in unique(positives) if item not in negative_set)
    return SymptomReport(positive, negative, original_text)
