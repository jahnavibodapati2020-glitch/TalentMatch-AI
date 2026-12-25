import unittest

import pymupdf

from app import (
    MAX_RESUME_BYTES,
    _token_for,
    app,
    calculate_skill_match,
    extract_resume_text,
)
from config import Config


class RecruitmentFeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Config.SECRET_KEY = "test-only-secret-key-for-unit-tests"

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_skill_match_reports_exact_matches_and_score(self):
        score, matched, missing = calculate_skill_match(
            "Python, C++, React",
            "Experienced in python and C++ development."
        )

        self.assertEqual(score, 66.67)
        self.assertEqual(matched, ["Python", "C++"])
        self.assertEqual(missing, ["React"])

    def test_skill_match_does_not_match_partial_skill_names(self):
        score, matched, missing = calculate_skill_match(
            "Java, SQL",
            "Worked with JavaScript and NoSQL databases."
        )

        self.assertEqual(score, 0)
        self.assertEqual(matched, [])
        self.assertEqual(missing, ["Java", "SQL"])

    def test_skill_match_distinguishes_c_from_c_plus_plus(self):
        score, matched, missing = calculate_skill_match(
            "C, C++",
            "C++ development"
        )

        self.assertEqual(score, 50)
        self.assertEqual(matched, ["C++"])
        self.assertEqual(missing, ["C"])

    def test_skill_match_does_not_double_count_repeated_requirements(self):
        score, matched, missing = calculate_skill_match(
            "Python, python, SQL",
            "Python developer"
        )

        self.assertEqual(score, 50)
        self.assertEqual(matched, ["Python"])
        self.assertEqual(missing, ["SQL"])

    def test_resume_pdf_text_is_extracted(self):
        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((72, 72), "Python developer with SQL experience")
        file_bytes = document.tobytes()
        document.close()

        self.assertIn("Python developer", extract_resume_text(file_bytes))

    def test_resume_parser_rejects_non_pdf_data(self):
        with self.assertRaisesRegex(ValueError, "not a valid PDF"):
            extract_resume_text(b"not a PDF document")

    def test_resume_parser_enforces_size_limit(self):
        with self.assertRaisesRegex(ValueError, "5 MB"):
            extract_resume_text(b"%PDF-" + b"x" * MAX_RESUME_BYTES)

    def test_recruiter_job_creation_requires_authentication(self):
        response = self.client.post("/api/jobs", json={})

        self.assertEqual(response.status_code, 401)

    def test_api_responses_include_security_headers(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_applicant_token_cannot_create_recruiter_jobs(self):
        token = _token_for({"id": 4, "role": "Applicant"})
        response = self.client.post(
            "/api/jobs",
            json={},
            headers={"Authorization": f"Bearer {token}"}
        )

        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
