import hashlib
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from backend import load_diseases
from backend.extensions import db
from backend.matcher import EnhancedDiseaseMatcher
from backend.services.chat_response import build_structured_chat_response
from backend.services.symptom_assessment import SymptomAssessmentService
from backend import create_app


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


class CleanedDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((DATA / "diseases.cleaned.json").read_text(encoding="utf-8"))
        cls.records = cls.catalog["records"]
        cls.matcher = EnhancedDiseaseMatcher(cls.records)

    def test_source_backup_and_provenance_are_complete(self):
        source = DATA / "diseases.json"
        backup = DATA / "diseases.original.backup.json"
        self.assertEqual(hashlib.sha256(source.read_bytes()).digest(), hashlib.sha256(backup.read_bytes()).digest())
        source_ids = [
            ref["source_record_id"]
            for record in self.records
            for ref in record["source_records"]
        ]
        self.assertEqual(len(source_ids), 727)
        self.assertEqual(len(source_ids), len(set(source_ids)))

    def test_schema_and_duplicate_disposition(self):
        self.assertEqual(self.catalog["schema_version"], "2.0")
        self.assertEqual(len(self.records), 709)
        self.assertEqual(len({r["disease_id"] for r in self.records}), len(self.records))
        for record in self.records:
            for key in ("disease", "disease_id", "canonical_disease_name", "symptoms", "symptom_concepts", "severity", "review_status", "medical_sources"):
                self.assertIn(key, record)
            self.assertTrue(record["disease"].strip())
            self.assertIsInstance(record["symptoms"], list)
            self.assertTrue(all(isinstance(s, str) and s.strip() for s in record["symptoms"]))
            self.assertEqual(len(record["symptoms"]), len(set(record["symptoms"])))
            self.assertTrue(all(c["canonical"].strip() for c in record["symptom_concepts"]))
            self.assertTrue(all(isinstance(record.get(k), str) and record[k].strip() for k in ("disease", "category", "severity", "age_group")))
            self.assertTrue(all(record.get(k) is None or isinstance(record[k], str) for k in ("medicine", "advice", "prevention_tips", "specialist", "causes", "risk_factors", "prevention", "treatment", "when_to_seek_care")))
            self.assertIn(record["severity"], {"mild", "moderate", "high", "context_dependent", "unknown"})
            self.assertEqual(record["review_status"], "unverified")
        review = self.catalog["metadata"]["duplicate_review"]
        self.assertEqual(sum(x["status"] == "merged_case_only_duplicate" for x in review), 18)
        self.assertEqual(sum(x["status"] == "unresolved_duplicate_conflict" for x in review), 7)
        repeated_names = {}
        for record in self.records:
            repeated_names.setdefault(record["disease"].casefold(), []).append(record)
        for group in repeated_names.values():
            if len(group) > 1:
                self.assertTrue(all(r["duplicate_status"] == "unresolved_duplicate_variant" for r in group))

    def test_catalog_contains_no_empty_or_malformed_records(self):
        self.assertTrue(all(isinstance(record, dict) for record in self.records))
        for record in self.records:
            self.assertIsInstance(record["disease_id"], str)
            self.assertTrue(record["disease_id"].strip())
            for concept in record["symptom_concepts"]:
                self.assertIsInstance(concept, dict)
                self.assertTrue(concept["canonical"].strip())
                self.assertTrue(concept["original_wording"].strip())
                self.assertIsInstance(concept["synonyms"], list)
                self.assertIsInstance(concept["source_record_id"], str)

    def test_grouped_hydrocephalus_symptoms_are_structured_and_context_preserved(self):
        hydro = next(r for r in self.records if r["disease"] == "Hydrocephalus")
        for symptom in ("headache", "blurred vision", "double vision", "balance problems", "gait difficulty"):
            self.assertIn(symptom, hydro["symptoms"])
        contextual = [c for c in hydro["symptom_concepts"] if c["canonical"] == "headache"]
        self.assertTrue(contextual)
        self.assertEqual(contextual[0]["context"], "in older children/adults")
        self.assertIn("headache, blurred/double vision", contextual[0]["original_wording"])

    def test_absent_medical_pillars_are_not_generated(self):
        for record in self.records:
            for field in ("causes", "risk_factors", "prevention", "treatment", "when_to_seek_care"):
                if not any(source["original_record"].get(field) for source in record["source_records"]):
                    self.assertIsNone(record[field])
        self.assertEqual(self.catalog["metadata"]["verified_medical_record_count"], 0)

    def test_all_required_symptom_queries_execute(self):
        cases = [
            "headache", "fever", "fever and body pain", "headache and nausea",
            "cough and fever", "headache, blurred vision and balance problems",
            "chest pain and difficulty breathing", "headache but no fever",
        ]
        for text in cases:
            with self.subTest(text=text):
                assessment = SymptomAssessmentService().assess(text, self.matcher)
                self.assertTrue(assessment.report.positive)
                if len(assessment.report.positive) == 1 and assessment.report.positive[0] in {"headache", "fever"}:
                    self.assertFalse(assessment.matches)
                    self.assertTrue(assessment.insufficient_evidence)
                else:
                    self.assertTrue(assessment.matches)
                self.assertTrue(all(m["match_score"] < 100 for m in assessment.matches))

    def test_three_prediction_regressions_do_not_reproduce_100_percent_cases(self):
        cases = [
            ("I have a headache. What could be the possible reasons?", "Hydrocephalus"),
            ("I have fever and body pain.", "Ewing Sarcoma"),
            ("I have a headache but no fever.", "Hydrocephalus"),
        ]
        for text, old_result in cases:
            with self.subTest(text=text):
                assessment = SymptomAssessmentService().assess(text, self.matcher)
                if assessment.insufficient_evidence:
                    self.assertEqual(assessment.matches, ())
                    continue
                self.assertTrue(assessment.matches)
                self.assertTrue(all(m["match_percentage"] < 100 for m in assessment.matches))
                self.assertNotEqual(assessment.matches[0]["disease"], old_result)
                self.assertTrue(all(m["source_review_status"] == "unverified" for m in assessment.matches))
        negated = SymptomAssessmentService().assess(cases[2][0], self.matcher).report
        self.assertEqual(negated.positive, ("headache",))
        self.assertEqual(negated.negated, ("fever",))

    def test_response_does_not_expose_unverified_condition_treatment(self):
        match = self.matcher.match_with_weights(["headache"])[0]
        response = build_structured_chat_response(["headache"], [match])
        self.assertIn("cannot establish a diagnosis", response["what_you_can_do_details"]["treatment"])
        self.assertIsNone(match["medicine"])

    def test_cleaned_catalog_is_the_loader_source(self):
        loaded = load_diseases()
        self.assertEqual(len(loaded), 709)
        self.assertTrue(all(record.get("disease_id") for record in loaded))
        self.assertTrue(all(record.get("review_status") == "unverified" for record in loaded))

    def test_flask_routes_use_cleaned_catalog_and_preserve_response_contract(self):
        with patch.dict(os.environ, {"ENABLE_SCHEDULER": "false"}):
            app = create_app({
                "APP_ENV": "testing",
                "TESTING": True,
                "SECRET_KEY": "dataset-integration-test",
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                "CORS_ORIGINS": [],
            })
        with app.test_client() as client:
            health = client.get("/health")
            self.assertEqual(health.status_code, 200)
            search = client.post("/api/knowledge/search", json={"query": "headache", "limit": 5})
            self.assertEqual(search.status_code, 200)
            self.assertTrue(search.get_json()["results"])
            self.assertEqual(search.get_json()["results"][0]["review_status"], "unverified")
            self.assertNotIn("source_records", search.get_json()["results"][0])
            detail = client.get("/api/knowledge/Hydrocephalus")
            self.assertEqual(detail.status_code, 200)
            self.assertNotIn("source_records", detail.get_json()["disease"])
            self.assertNotIn("symptom_concepts", detail.get_json()["disease"])
            with patch("backend.routes.get_ai_response") as emergency_ai_call:
                prediction = client.post("/predict", json={
                    "symptoms": "I am experiencing severe difficulty breathing and chest pain.",
                    "skip_measurements": True,
                })
            self.assertEqual(prediction.status_code, 200)
            body = prediction.get_json()
            self.assertIn("matches", body)
            self.assertIn("structured_response", body)
            self.assertIn("emergency_warning", body["structured_response"])
            self.assertTrue(body["structured_response"]["emergency_warning"].startswith("URGENT SAFETY ALERT"))
            self.assertEqual(body["matches"], [])
            self.assertEqual(body["total_matches"], 0)
            self.assertEqual(body["ai_response"], None)
            self.assertTrue(body["urgent_flags"])
            emergency_ai_call.assert_not_called()
            with patch("backend.routes.get_ai_response", return_value={
                "success": True,
                "data": {
                    "response": "General information for non-emergency symptoms.",
                    "predicted_category": "health_question",
                    "model": "medgemma:4b",
                    "disclaimer": "General information only.",
                },
            }) as ai_call:
                normal = client.post("/predict", json={
                    "symptoms": "I have a runny nose and sneezing.",
                    "skip_measurements": True,
                })
            self.assertEqual(normal.status_code, 200)
            self.assertEqual(normal.get_json()["ai_response"], "General information for non-emergency symptoms.")
            ai_call.assert_called_once()
        with app.app_context():
            db.session.remove()
            db.engine.dispose()


if __name__ == "__main__":
    unittest.main()
