"""
Unit tests for the synthetic student and subject cohort generator and API endpoints.
"""
import unittest
import os
import sys
import json

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.generator import (
    generate_subject_catalog,
    generate_student_cohort,
    generate_single_random_student_data,
    generate_random_subject_profile
)
from app import app
import config


class TestGeneratorAndAPI(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        app.testing = True

    def test_generate_subject_catalog(self):
        """Validates that requested number of subjects are generated properly."""
        subs_4 = generate_subject_catalog(4)
        self.assertEqual(len(subs_4), 4)
        for s in subs_4:
            self.assertIn("id", s)
            self.assertIn("name", s)
            self.assertIn("category", s)

        subs_12 = generate_subject_catalog(12)
        self.assertEqual(len(subs_12), 12)

    def test_generate_student_cohort(self):
        """Validates synthetic student generation with custom subjects and student count."""
        subs = generate_subject_catalog(5)
        stus = generate_student_cohort(15, subs, random_seed=42)
        self.assertEqual(len(stus), 15)

        for s in stus:
            self.assertTrue(s.id.startswith("S"))
            self.assertGreater(len(s.name), 2)
            self.assertGreaterEqual(s.past_rating, 3.5)
            self.assertLessEqual(s.past_rating, 5.0)
            self.assertGreaterEqual(len(s.availability), 2)
            # Check skills and needs populated
            self.assertGreater(len(s.skills), 0)

    def test_single_random_student_data(self):
        """Validates single random student data for intake form autofill."""
        subs = generate_subject_catalog(6)
        data = generate_single_random_student_data(subs)
        self.assertIn("name", data)
        self.assertIn("batch", data)
        self.assertIn("course_grades", data)
        self.assertIn("quiz_scores", data)
        self.assertIn("aspirations", data)
        self.assertEqual(len(data["course_grades"]), 6)

    def test_random_subject_profile(self):
        """Validates random subject generation."""
        sub = generate_random_subject_profile(existing_ids=["DSA", "ML"])
        self.assertIn("id", sub)
        self.assertNotIn(sub["id"], ["DSA", "ML"])
        self.assertIn("name", sub)

    def test_api_generate_cohort_and_reset(self):
        """Tests /api/generate_cohort, /api/random_student, and /api/reset endpoints."""
        # 1. Generate custom cohort: 10 students, 4 subjects
        res = self.client.post("/api/generate_cohort", json={"num_students": 10, "num_subjects": 4})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["student_count"], 10)
        self.assertEqual(data["subject_count"], 4)

        # 2. Test /api/random_student
        res_stu = self.client.get("/api/random_student")
        self.assertEqual(res_stu.status_code, 200)
        stu_data = res_stu.get_json()
        self.assertEqual(stu_data["status"], "success")
        self.assertIn("name", stu_data["data"])
        self.assertEqual(len(stu_data["data"]["course_grades"]), 4)

        # 3. Test /api/random_subject
        res_sub = self.client.get("/api/random_subject")
        self.assertEqual(res_sub.status_code, 200)
        sub_data = res_sub.get_json()
        self.assertEqual(sub_data["status"], "success")
        self.assertIn("id", sub_data["data"])

        # 4. Test /api/reset
        res_reset = self.client.post("/api/reset")
        self.assertEqual(res_reset.status_code, 200)
        reset_data = res_reset.get_json()
        self.assertEqual(reset_data["status"], "success")
        self.assertEqual(reset_data["student_count"], 24)
        self.assertEqual(reset_data["subject_count"], 7)

    def test_api_custom_cohort_and_previews(self):
        """Tests preview_random_subjects, preview_random_students, and custom cohort creation."""
        # Preview subjects
        res_sub = self.client.get("/api/cohort/preview_random_subjects?count=3")
        self.assertEqual(res_sub.status_code, 200)
        subs = res_sub.get_json()["subjects"]
        self.assertEqual(len(subs), 3)

        # Preview students
        res_stus = self.client.post("/api/cohort/preview_random_students", json={"count": 6, "subjects": subs})
        self.assertEqual(res_stus.status_code, 200)
        stus = res_stus.get_json()["students"]
        self.assertEqual(len(stus), 6)

        # Random single student
        res_single = self.client.post("/api/cohort/random_single_student", json={"subjects": subs, "student_id": "S999"})
        self.assertEqual(res_single.status_code, 200)
        single_stu = res_single.get_json()["student"]
        self.assertEqual(single_stu["id"], "S999")
        self.assertIn("skills", single_stu)

        # Apply custom cohort
        custom_payload = {
            "subjects": subs,
            "students": stus
        }
        res_custom = self.client.post("/api/cohort/custom", json=custom_payload)
        self.assertEqual(res_custom.status_code, 200)
        custom_data = res_custom.get_json()
        self.assertEqual(custom_data["status"], "success")
        self.assertEqual(custom_data["subject_count"], 3)
        self.assertEqual(custom_data["student_count"], 6)

        # Reset back
        res_reset = self.client.post("/api/reset")
        self.assertEqual(res_reset.status_code, 200)


if __name__ == "__main__":
    unittest.main()

