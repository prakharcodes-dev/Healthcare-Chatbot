"""Use-case orchestration for symptom matching, independent of Flask."""
from dataclasses import dataclass
from typing import Dict, Tuple
from backend.core.symptom_report import SymptomReport, parse_symptom_report

@dataclass(frozen=True)
class SymptomAssessment:
    report: SymptomReport
    matches: Tuple[Dict, ...]
    insufficient_evidence: bool = False

class SymptomAssessmentService:
    def assess(self, raw_symptoms, matcher):
        report = parse_symptom_report(raw_symptoms)
        if not report.positive:
            return SymptomAssessment(report, ())

        # A single symptom that is common throughout the catalog cannot
        # support a useful disease ranking. Keep single, less common symptoms
        # eligible and allow combinations to proceed through normal scoring.
        if (len(report.positive) == 1 and hasattr(matcher, '_disease_symptom_sets')
                and len(matcher.diseases) >= 50):
            term = report.positive[0]
            disease_count = max(1, len(matcher.diseases))
            prevalence = sum(
                term in symptom_set for symptom_set in matcher._disease_symptom_sets
            ) / disease_count
            if prevalence >= 0.10:
                return SymptomAssessment(report, (), insufficient_evidence=True)

        weights = {symptom: max(0.5, 1.0 - (idx * 0.1)) for idx, symptom in enumerate(report.positive)}
        scored = matcher.match_with_weights(report.positive, weights, report.negated)
        vector_scored = matcher.vector_match(report.positive, report.negated)
        merged = {}
        for item in [*scored, *vector_scored]:
            key = item['disease'].strip().casefold()
            current = merged.get(key)
            if current is None or item.get('match_score', 0) > current.get('match_score', 0):
                merged[key] = item
        matches = sorted(merged.values(), key=lambda item: (item.get('match_score', 0), item.get('confidence', 0)), reverse=True)[:10]
        return SymptomAssessment(report, tuple(matches))
