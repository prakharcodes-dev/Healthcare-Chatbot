"""Build a provenance-preserving, normalized disease catalog from the source JSON."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "diseases.json"
BACKUP = ROOT / "data" / "diseases.original.backup.json"
OUTPUT = ROOT / "data" / "diseases.cleaned.json"
SCHEMA_VERSION = "2.0"

CONTEXT_PREFIX = re.compile(
    r"^(?P<context>(?:in|among|during|at|early|late|first|second|initial|"
    r"subsequent|acute|chronic|stage\s+\w+|phase\s+\w+|biphasic)"
    r"[^:]{0,70}):\s*(?P<body>.+)$",
    re.IGNORECASE,
)
ANATOMICAL_PREFIX = re.compile(
    r"^(?P<context>(?:cervicofacial|thoracic|abdominal|pelvic|cutaneous|"
    r"gastrointestinal|neurological|ocular|liver abscess)):\s*(?P<body>.+)$",
    re.IGNORECASE,
)
QUALIFIERS = {
    "acute", "chronic", "sudden", "severe", "mild", "high", "low",
    "persistent", "recurrent", "intermittent", "progressive", "gradual",
    "unexplained", "unintentional", "prolonged", "occasional", "frequent",
}
REQUIRED = (
    "disease", "symptoms", "severity", "category", "medicine", "advice",
    "prevention_tips", "specialist", "age_group",
)


def slug(value: str) -> str:
    result = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return result or "unnamed-disease"


def canonical_severity(raw: object) -> str:
    value = str(raw or "").casefold()
    levels = set()
    for level in ("mild", "moderate", "high", "severe"):
        if re.search(rf"\b{level}\b", value):
            levels.add("high" if level == "severe" else level)
    # A mixed/ranged descriptor must not be silently collapsed to one level.
    if len(levels) > 1 or re.search(r"\bto\b|\bor\b", value):
        return "context_dependent"
    return next(iter(levels), "unknown")


def split_symptom_wording(value: str, age_group: object, source_id: str):
    """Split clear list syntax while retaining source wording and context."""
    text = re.sub(r"\s+", " ", value).strip()
    context = None
    prefix = CONTEXT_PREFIX.match(text) or ANATOMICAL_PREFIX.match(text)
    if prefix:
        context = prefix.group("context").strip()
        text = prefix.group("body").strip()

    # A slash between alternatives such as "blurred/double vision" denotes
    # two separately represented concepts; original wording is retained below.
    text = re.sub(
        r"\b([A-Za-z][A-Za-z-]*)\s*/\s*([A-Za-z][A-Za-z-]*)(\s+[A-Za-z][A-Za-z-]*)",
        r"\1 \3; \2 \3",
        text,
    )
    # Expand coordinated body locations that share the final word "pain".
    text = re.sub(
        r"\b(joint|bone|muscle|back|neck|chest|abdominal|stomach|head|ear|eye|leg|arm)"
        r"\s+and\s+(joint|bone|muscle|back|neck|chest|abdominal|stomach|head|ear|eye|leg|arm)\s+pain\b",
        r"\1 pain; \2 pain",
        text,
        flags=re.IGNORECASE,
    )
    parts = re.split(r"\s*[,;]\s*|\s+and/or\s+", text, flags=re.IGNORECASE)
    expanded = []
    for part in parts:
        # Split coordinated list items unless the conjunction is part of a
        # relational phrase (for example, "pain in joints and muscles").
        if not re.search(r"\b(?:in|of|with|after|before|during|from|between|without|except|versus|vs|due to)\b", part, re.I):
            expanded.extend(re.split(r"\s+and\s+|\s+or\s+", part, flags=re.I))
        else:
            expanded.append(part)

    concepts = []
    for item in expanded:
        original = re.sub(r"^[\s•-]+|[\s•-]+$", "", item).strip()
        original = re.sub(r"^(?:and|or)\s+", "", original, flags=re.IGNORECASE)
        if not original:
            continue
        canonical = re.sub(r"^[\"']|[\"']$", "", original).strip()
        canonical = re.sub(r"^(?:a|an|the)\s+", "", canonical, flags=re.I)
        qualifiers = []
        qualifiers.extend(re.findall(r"\(([^)]{1,100})\)", canonical))
        canonical = re.sub(r"\s*\([^)]*\)", "", canonical)
        trailing = re.search(
            r"\s+(worsening at night|worse at night|especially\b.*|"
            r"more common\b.*|typically\b.*|often\b.*)$",
            canonical,
            flags=re.IGNORECASE,
        )
        if trailing:
            qualifiers.append(trailing.group(1))
            canonical = canonical[:trailing.start()]
        words = canonical.split()
        while words and words[0].casefold() in QUALIFIERS and len(words) > 1:
            qualifiers.append(words.pop(0).casefold())
        canonical = " ".join(words).strip(" .!?\t").casefold()
        canonical = re.sub(r"\s+", " ", canonical)
        if len(canonical) < 2:
            continue
        composite_unresolved = bool(re.search(
            r"[,;:]|\b(?:and|or)\b|\w/\w", canonical, flags=re.IGNORECASE
        ))
        concepts.append({
            "canonical": canonical,
            "original_wording": value,
            "source_item": original,
            "synonyms": [],
            "qualifiers": qualifiers,
            "context": context,
            "age_group": age_group,
            "source_record_id": source_id,
            "review_status": "unverified",
            "normalization_status": "needs_manual_review" if composite_unresolved else "normalized_concept",
        })
    return concepts


def field_diff(rows):
    keys = sorted(set().union(*(row.keys() for row in rows)))
    return {
        key: [row.get(key) for row in rows]
        for key in keys
        if any(row.get(key) != rows[0].get(key) for row in rows[1:])
    }


def category_normalized(value):
    return re.sub(r"\s+", " ", str(value or "").strip()).title()


def mergeable_case_only(rows):
    diffs = field_diff(rows)
    return not diffs or (
        set(diffs) == {"category"}
        and len({str(row.get("category", "")).casefold() for row in rows}) == 1
    )


def build_record(rows, canonical_id, duplicate_status):
    source_entries = []
    concepts = []
    for source_index, original in rows:
        source_id = f"source-json-{source_index + 1:04d}"
        source_entries.append({
            "source_record_id": source_id,
            "original_record": original,
        })
        for wording in original.get("symptoms", []):
            if isinstance(wording, str) and wording.strip():
                concepts.extend(split_symptom_wording(
                    wording, original.get("age_group"), source_id
                ))

    # Keep every original mention in symptom_concepts. The matcher-facing list
    # is a stable de-duplicated set of the normalized concept labels.
    normalized_symptoms = list(dict.fromkeys(c["canonical"] for c in concepts))
    base = dict(rows[0][1])
    if duplicate_status == "merged_case_only_duplicate":
        base["category"] = category_normalized(base.get("category"))
    raw_severity = list(dict.fromkeys(str(row.get("severity", "")) for _, row in rows))
    canonical_name = str(base.get("disease", "")).strip()
    variant_suffix = ""
    if duplicate_status == "unresolved_duplicate_variant":
        variant_suffix = f"-variant-{rows[0][0] + 1:04d}"
    disease_id = canonical_id + variant_suffix
    base.update({
        "disease_id": disease_id,
        "canonical_disease_id": canonical_id,
        "canonical_disease_name": canonical_name,
        "alternative_names": [],
        "symptoms": normalized_symptoms,
        "symptom_concepts": concepts,
        "severity": canonical_severity(base.get("severity")),
        "severity_raw": raw_severity,
        "duplicate_status": duplicate_status,
        "review_status": "unverified",
        "medical_sources": [],
        "source_records": source_entries,
    })
    # No disease-specific pillar is inferred from another field. Existing
    # source values remain untouched; absent values stay null.
    for field in ("causes", "risk_factors", "prevention", "treatment", "when_to_seek_care"):
        base.setdefault(field, None)
    return base


def main():
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)
    source_bytes = SOURCE.read_bytes()
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    if not BACKUP.exists():
        shutil.copy2(SOURCE, BACKUP)
    elif hashlib.sha256(BACKUP.read_bytes()).hexdigest() != source_hash:
        raise RuntimeError(f"Existing backup differs from source: {BACKUP}")

    source = json.loads(source_bytes.decode("utf-8"))
    if not isinstance(source, list):
        raise ValueError("Expected the source disease catalog to be a JSON list")
    for index, row in enumerate(source):
        if not isinstance(row, dict):
            raise ValueError(f"Record {index + 1} is not a JSON object")
        if not isinstance(row.get("disease"), str) or not row["disease"].strip():
            raise ValueError(f"Record {index + 1} has no disease name")
        if not isinstance(row.get("symptoms"), list):
            raise ValueError(f"Record {index + 1} symptoms is not a list")

    groups = defaultdict(list)
    for i, record in enumerate(source):
        groups[re.sub(r"\s+", " ", record["disease"].strip()).casefold()].append((i, record))

    records = []
    duplicate_audit = []
    slug_counts = Counter()
    for normalized_name, rows in groups.items():
        canonical_name = rows[0][1]["disease"].strip()
        root_id = slug(canonical_name)
        slug_counts[root_id] += 1
        canonical_id = root_id if slug_counts[root_id] == 1 else f"{root_id}-{slug_counts[root_id]}"
        if len(rows) == 1:
            records.append(build_record(rows, canonical_id, "unique_source_record"))
            continue
        diffs = field_diff([row for _, row in rows])
        if mergeable_case_only([row for _, row in rows]):
            records.append(build_record(rows, canonical_id, "merged_case_only_duplicate"))
            status = "merged_case_only_duplicate"
            action = "Merged; all fields identical except category capitalization. Original records retained in source_records."
        else:
            for row in rows:
                records.append(build_record([row], canonical_id, "unresolved_duplicate_variant"))
            status = "unresolved_duplicate_conflict"
            action = "Retained as separate variants; one or more source fields differ and no medical reconciliation was attempted."
        duplicate_audit.append({
            "disease_name": canonical_name,
            "source_record_ids": [f"source-json-{i + 1:04d}" for i, _ in rows],
            "status": status,
            "action": action,
            "differing_fields": diffs,
        })

    seen_ids = set()
    for rec in records:
        if rec["disease_id"] in seen_ids:
            raise ValueError(f"Duplicate disease_id: {rec['disease_id']}")
        seen_ids.add(rec["disease_id"])
        rec["category"] = category_normalized(rec.get("category"))

    output = {
        "schema_version": SCHEMA_VERSION,
        "metadata": {
            "source_file": "data/diseases.json",
            "source_sha256": source_hash,
            "transformation": "tools/clean_disease_dataset.py",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "source_record_count": len(source),
            "record_count": len(records),
            "verified_medical_record_count": 0,
            "review_status": "unverified; source catalog contains no reliable source references",
            "severity_definition": "Normalized legacy label only; context-dependent ranges are not reduced to a single level. Not a clinical triage scale.",
            "duplicate_review": duplicate_audit,
        },
        "records": records,
    }
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "source_records": len(source),
        "clean_records": len(records),
        "unique_canonical_names": len(groups),
        "duplicates_merged": sum(x["status"] == "merged_case_only_duplicate" for x in duplicate_audit),
        "duplicate_groups_unresolved": sum(x["status"] == "unresolved_duplicate_conflict" for x in duplicate_audit),
        "output": str(OUTPUT),
        "backup": str(BACKUP),
    }, indent=2))


if __name__ == "__main__":
    main()
