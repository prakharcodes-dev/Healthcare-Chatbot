
import re
import os
import hashlib
from datetime import datetime

TYPO_MAP = {
    'pian': 'pain',
    'pqain': 'pain',
    'paain': 'pain',
    'pinn': 'pain',
    'blede': 'bleed',
    'bleding': 'bleeding',
    'headace': 'headache',
    'hedache': 'headache',
    'headachee': 'headache',
    'nausia': 'nausea',
    'vomting': 'vomiting',
    'fevr': 'fever',
    'coug': 'cough',
    'coughingg': 'cough',
    'diziness': 'dizziness',
    'fatguing': 'fatigue',
    'chils': 'chills',
    'sweling': 'swelling',
    'stomachach': 'stomach ache',
    'faver': 'fever',
    'headake': 'headache',
    'faitgue': 'fatigue',
}


def split_symptom_phrases(text):
    """Split symptom lists outside parenthetical context."""
    if not isinstance(text, str) or not text:
        return []

    separator = re.compile(r"[,;]+|\b(?:and/or|and|or)\b", re.IGNORECASE)
    parts = []
    depth = 0
    scanned_to = 0
    part_start = 0
    for match in separator.finditer(text):
        depth += text[scanned_to:match.start()].count('(')
        depth -= text[scanned_to:match.start()].count(')')
        if depth == 0:
            part = text[part_start:match.start()].strip()
            if part:
                parts.append(re.sub(r"^(?:and|or)\s+", "", part, flags=re.IGNORECASE))
            part_start = match.end()
        scanned_to = match.end()
    tail = text[part_start:].strip()
    if tail:
        parts.append(re.sub(r"^(?:and|or)\s+", "", tail, flags=re.IGNORECASE))
    return [part for part in parts if part]


def normalize_symptom_term(text):
    """Normalize narrowly supported everyday-language symptom equivalents."""
    if not isinstance(text, str):
        return ''
    normalized = re.sub(r"\s+", " ", text.casefold()).strip(" \t\r\n.,!?;:")
    # Drop only explanatory tails; severity, timing and progression remain part
    # of the matching phrase rather than being broadly equated with another term.
    normalized = re.sub(r"\s+(?:especially|for example|such as)\b.*$", "", normalized)
    aliases = {
        'stomach ache': 'stomach pain',
        'stomachache': 'stomach pain',
        'body ache': 'body pain',
        'body aches': 'body pain',
        'joint ache': 'joint pain',
        'joint aches': 'joint pain',
        'joint pains': 'joint pain',
        'muscle ache': 'muscle pain',
        'muscle aches': 'muscle pain',
        'throwing up': 'vomiting',
        'throw up': 'vomiting',
        'threw up': 'vomiting',
        'vomit': 'vomiting',
        'difficulty breathing': 'shortness of breath',
        'breathing difficulty': 'shortness of breath',
        'breathlessness': 'shortness of breath',
        'sick to my stomach': 'nausea',
        'feeling sick to my stomach': 'nausea',
    }
    return aliases.get(normalized, normalized)


def clean_symptoms(text):
    """
    Clean symptom descriptions without splitting normal sentences
    into individual words.
    """

    if not text:
        return []

    if isinstance(text, (list, tuple)):
        text = ", ".join(
            str(item) for item in text
            if isinstance(item, str) and item.strip()
        )

    if not isinstance(text, str):
        return []

    text = text.lower().strip()

    for typo, correction in TYPO_MAP.items():
        text = re.sub(
            r'\b' + re.escape(typo) + r'\b',
            correction,
            text
        )

    cleaned = []

    # Separate sentences while ignoring follow-up questions.
    sentences = re.split(r'(?<=[.!?])\s+', text)

    question_patterns = (
        r'^(what|why|how|when|where|who|could|can|should|would|'
        r'is it|are there|do you|does it|tell me|please explain)\b'
    )

    filler_patterns = [
        r'\bi have\b',
        r"\bi'm having\b",
        r'\bi am having\b',
        r'\bi am feeling\b',
        r"\bi'm feeling\b",
        r'\bi feel\b',
        r'\bsuffering from\b',
        r'\bexperiencing\b',
        r'\bwith\b'
    ]

    for sentence in sentences:
        sentence = sentence.strip()

        if not sentence:
            continue

        # Do not interpret follow-up questions as symptoms.
        if re.search(question_patterns, sentence, re.IGNORECASE):
            continue

        for pattern in filler_patterns:
            sentence = re.sub(pattern, '', sentence, flags=re.IGNORECASE)

        # Split symptom lists, not individual words.
        parts = split_symptom_phrases(sentence)

        for part in parts:
            symptom = part.strip()

            symptom = re.sub(
                r'^(?:a|an|the)\s+',
                '',
                symptom,
                flags=re.IGNORECASE
            )

            symptom = re.sub(r'[^\w\s-]', '', symptom)
            symptom = re.sub(r'\s+', ' ', symptom).strip()

            if symptom and len(symptom) > 1:
                cleaned.append(symptom)

    # Remove duplicates while preserving order.
    result = []
    seen = set()

    for symptom in cleaned:
        if symptom not in seen:
            seen.add(symptom)
            result.append(symptom)

    return result


def generate_session_id():
    timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S%f')
    random_part = hashlib.md5(os.urandom(32)).hexdigest()[:8]
    return f"session_{timestamp}_{random_part}"


def analyze_sentiment(text):
    positive = ['good', 'great', 'better', 'fine', 'ok', 'happy', 'well']
    negative = ['bad', 'worse', 'pain', 'hurt', 'sick', 'terrible', 'worried', 'scared']

    text_lower = text.lower()
    pos_count = sum(1 for word in positive if word in text_lower)
    neg_count = sum(1 for word in negative if word in text_lower)

    total = pos_count + neg_count
    return 0.5 if total == 0 else pos_count / total


def detect_relevant_measurements(user_symptoms):
    """
    Identifies relevant measurement types to request.
    """

    s_text = (
        " ".join([s.lower() for s in user_symptoms])
        if isinstance(user_symptoms, list)
        else str(user_symptoms).lower()
    )

    needed = []

    temp_keywords = [
        'fever', 'chill', 'hot', 'shiver', 'cold sweat',
        'feverish', 'pyrexia', 'temperature', 'warm'
    ]

    if any(k in s_text for k in temp_keywords):
        needed.append('temperature')

    bp_keywords = [
        'faint', 'fainted', 'dizz', 'lighthead', 'vertigo',
        'pass out', 'passed out', 'syncope', 'bp',
        'pressure', 'weak'
    ]

    if any(k in s_text for k in bp_keywords):
        needed.append('blood_pressure')

    weight_keywords = [
        'weight', 'obese', 'obesity', 'skinny',
        'underweight', 'slimming', 'anorexia'
    ]

    if any(k in s_text for k in weight_keywords):
        needed.append('weight')

    return needed


def check_urgent_safety_triggers(user_symptoms):
    """
    Identifies reported high-risk / emergency red-flag symptoms.
    """

    s_text = (
        " ".join([s.lower() for s in user_symptoms])
        if isinstance(user_symptoms, list)
        else str(user_symptoms).lower()
    )

    urgent_keywords = [
        'faint',
        'fainted',
        'unconscious',
        'loss of consciousness',
        'pass out',
        'passed out',
        'chest pain',
        'severe breathing',
        'difficulty breathing',
        'breathing difficulty',
        'shortness of breath',
        'severe bleeding',
        'hemorrhage',
        'confusion',
        'seizure',
        'convulsion'
    ]

    matched = [kw for kw in urgent_keywords if kw in s_text]

    return matched


def extract_inline_measurements(text):
    """
    Extracts temperature, blood pressure and weight from user text.
    """

    if not text or not isinstance(text, str):
        return {}

    measurements = {}

    temp_match = re.search(
        r'(\d{2,3}(?:\.\d)?)\s*(?:°?\s*([cCfF])\b|degrees?)',
        text,
        re.IGNORECASE
    )

    if temp_match:
        val = float(temp_match.group(1))
        unit = (
            temp_match.group(2).upper()
            if temp_match.group(2)
            else ('F' if val > 50 else 'C')
        )

        temp_c = (
            round((val - 32) * 5 / 9, 1)
            if unit == 'F' or val > 70
            else round(val, 1)
        )

        if 30.0 <= temp_c <= 45.0:
            measurements['temperature'] = temp_c

    bp_match = re.search(
        r'(\d{2,3})\s*[\/\\]\s*(\d{2,3})',
        text
    )

    if bp_match:
        sys_v = float(bp_match.group(1))
        dia_v = float(bp_match.group(2))

        if 50.0 <= sys_v <= 250.0 and 30.0 <= dia_v <= 150.0:
            measurements['bp_sys'] = sys_v
            measurements['bp_dia'] = dia_v

    weight_match = re.search(
        r'(?:weight|wt)?\s*(\d{2,3}(?:\.\d)?)\s*(?:kg|kilos|kilograms)\b',
        text,
        re.IGNORECASE
    )

    if weight_match:
        wt_v = float(weight_match.group(1))

        if 1.0 <= wt_v <= 300.0:
            measurements['weight'] = wt_v

    return measurements
