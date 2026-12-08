import unittest

from backend.matcher import EnhancedDiseaseMatcher
from backend.core.symptom_report import parse_symptom_report
from backend.services.symptom_assessment import SymptomAssessmentService
from backend.utils import normalize_symptom_term
from backend import load_diseases


class FakeMatcher:
    def match_with_weights(self, symptoms, weights, negative_symptoms=None):
        return [{'disease': 'Example', 'match_score': 0.8, 'confidence': 0.8}]

    def vector_match(self, symptoms, negative_symptoms=None):
        return [{'disease': 'Other', 'match_score': 0.6, 'confidence': 0.6}]


class SymptomAssessmentTests(unittest.TestCase):
    def test_parser_separates_positive_and_negated_symptoms(self):
        report = parse_symptom_report('headace and nausea, no fever or cough')
        self.assertEqual(report.positive, ('headache', 'nausea'))
        self.assertEqual(report.negated, ('fever', 'cough'))

    def test_parser_handles_negation_after_a_contrast_clause(self):
        report = parse_symptom_report('I have headache but no fever')
        self.assertEqual(report.positive, ('headache',))
        self.assertEqual(report.negated, ('fever',))

    def test_negation_scope_carries_across_coordinated_lists(self):
        report = parse_symptom_report(
            'I do not have fever, cough, or breathing difficulty'
        )
        self.assertEqual(report.positive, ())
        self.assertEqual(report.negated, ('fever', 'cough', 'breathing difficulty'))

    def test_negative_clause_does_not_negate_after_contrast(self):
        report = parse_symptom_report('No fever, but I have body pain')
        self.assertEqual(report.positive, ('body pain',))
        self.assertEqual(report.negated, ('fever',))

    def test_positive_symptoms_and_typos_are_preserved(self):
        report = parse_symptom_report('I have faver, headake and faitgue')
        self.assertEqual(report.positive, ('fever', 'headache', 'fatigue'))
        self.assertEqual(report.negated, ())

    def test_parenthetical_comma_does_not_split_the_report(self):
        report = parse_symptom_report('I have mental changes (anxiety, hallucinations)')
        self.assertEqual(report.positive, ('mental changes anxiety hallucinations',))

    def test_loss_of_consciousness_wording_is_positive_evidence(self):
        report = parse_symptom_report('reflex actions but no consciousness')
        self.assertEqual(report.positive, ('reflex actions', 'loss of consciousness'))
        self.assertEqual(report.negated, ())

    def test_assessment_skips_matcher_for_empty_positive_symptoms(self):
        assessment = SymptomAssessmentService().assess('no fever', FakeMatcher())
        self.assertEqual(assessment.matches, ())
        self.assertEqual(assessment.report.negated, ('fever',))

    def test_single_common_symptom_returns_insufficient_evidence(self):
        matcher = EnhancedDiseaseMatcher(load_diseases())
        assessment = SymptomAssessmentService().assess('I have a headache.', matcher)
        self.assertEqual(assessment.report.positive, ('headache',))
        self.assertEqual(assessment.matches, ())
        self.assertTrue(assessment.insufficient_evidence)

    def test_live_negation_input_does_not_promote_denied_symptoms(self):
        matcher = EnhancedDiseaseMatcher(load_diseases())
        text = 'I have a headache, but I do not have fever, cough, or nausea.'
        assessment = SymptomAssessmentService().assess(text, matcher)
        self.assertEqual(assessment.report.positive, ('headache',))
        self.assertEqual(assessment.report.negated, ('fever', 'cough', 'nausea'))
        self.assertEqual(assessment.matches, ())
        self.assertTrue(assessment.insufficient_evidence)
        self.assertEqual(assessment.report.original_text, text)

    def test_live_typo_input_matches_with_corrected_display(self):
        matcher = EnhancedDiseaseMatcher(load_diseases())
        text = 'I have a hedache, fevr and body pain. What could be the reason?'
        assessment = SymptomAssessmentService().assess(text, matcher)
        self.assertEqual(assessment.report.positive, ('headache', 'fever', 'body pain'))
        self.assertEqual(assessment.report.original_text, text)
        self.assertEqual(assessment.matches[0]['disease'], 'Histoplasmosis')
        self.assertNotIn('hedache', assessment.matches[0]['matched_symptoms'])

    def test_live_cold_and_allergy_inputs_keep_combination_matches(self):
        matcher = EnhancedDiseaseMatcher(load_diseases())
        viral = SymptomAssessmentService().assess(
            'I have a sore throat, cough, and mild fever. What could be causing these symptoms?', matcher
        )
        allergy = SymptomAssessmentService().assess(
            'I have a runny nose, frequent sneezing, and an itchy throat. What could explain this?', matcher
        )
        self.assertEqual(viral.matches[0]['disease'], 'COVID-19')
        self.assertEqual(allergy.matches[0]['disease'], 'Seasonal Allergic Rhinitis')

    def test_assessment_merges_and_sorts_matcher_results(self):
        assessment = SymptomAssessmentService().assess('headache', FakeMatcher())
        self.assertEqual([item['disease'] for item in assessment.matches], ['Example', 'Other'])

    def test_everyday_language_aliases_match_existing_concepts(self):
        matcher = EnhancedDiseaseMatcher([{
            'disease': 'Example condition',
            'symptoms': [
                'body aches', 'vomiting', 'shortness of breath',
                'joint pain', 'headache', 'stomach ache', 'nausea',
            ],
            'severity': 'moderate',
        }])
        assessment = SymptomAssessmentService().assess(
            'body pain, throwing up, breathing difficulty, joint aches, '
            'headake, stomach pain',
            matcher,
        )
        self.assertEqual(len(assessment.matches), 1)
        self.assertEqual(
            assessment.matches[0]['matched_dataset_symptoms'],
            ['body aches', 'vomiting', 'shortness of breath', 'joint pain', 'headache', 'stomach ache'],
        )
        self.assertEqual(normalize_symptom_term('feeling sick'), 'feeling sick')
        self.assertEqual(normalize_symptom_term('feeling sick to my stomach'), 'nausea')

    def test_explicitly_absent_symptom_is_weak_negative_evidence(self):
        matcher = EnhancedDiseaseMatcher([
            {'disease': 'Condition with fever', 'symptoms': ['headache', 'fever']},
            {'disease': 'Condition with rash', 'symptoms': ['headache', 'rash']},
        ])
        assessment = SymptomAssessmentService().assess(
            'headache but no fever', matcher
        )
        self.assertEqual(assessment.matches[0]['disease'], 'Condition with rash')
        fever_candidate = next(m for m in assessment.matches if m['disease'] == 'Condition with fever')
        self.assertIn('fever', fever_candidate['negative_evidence'])
        self.assertGreater(fever_candidate['match_score'], 0)
        self.assertLess(fever_candidate['match_score'], 66.67)

    def test_single_common_symptom_is_not_a_perfect_condition_match(self):
        matcher = EnhancedDiseaseMatcher([{
            'disease': 'Example condition',
            'symptoms': ['headache', 'fever', 'fatigue', 'nausea'],
        }])
        result = matcher.match_with_weights(['headache'])[0]
        self.assertLess(result['match_score'], 100)

    def test_duplicate_variants_return_one_best_ranked_condition(self):
        matcher = EnhancedDiseaseMatcher([
            {'disease': 'Same condition', 'symptoms': ['headache', 'fever']},
            {'disease': 'Same condition', 'symptoms': ['headache']},
        ])
        matches = matcher.match_with_weights(['headache'])
        self.assertEqual(sum(m['disease'] == 'Same condition' for m in matches), 1)
        self.assertEqual(matches[0]['match_score'], 100)


if __name__ == '__main__':
    unittest.main()
