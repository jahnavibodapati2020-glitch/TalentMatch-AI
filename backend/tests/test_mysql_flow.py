import io
import os
import unittest
import uuid

import pymupdf

from app import app
from db import get_db_connection


@unittest.skipUnless(
    os.getenv("RUN_MYSQL_INTEGRATION") == "1",
    "Set RUN_MYSQL_INTEGRATION=1 to run MySQL integration tests"
)
class MySQLRecruitmentFlowTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.user_ids = []
        self.job_id = None
        self.application_id = None
        self.resume_path = None
        suffix = uuid.uuid4().hex

        self.applicant_token, applicant_id = self._register_and_login(
            f"applicant-{suffix}@example.test",
            "Integration Applicant",
            "Applicant"
        )
        self.recruiter_token, _ = self._register_and_login(
            f"recruiter-{suffix}@example.test",
            "Integration Recruiter",
            "Recruiter",
            company_name="Integration Test Company"
        )
        self.user_ids.append(applicant_id)

    def tearDown(self):
        connection = get_db_connection()
        try:
            cursor = connection.cursor()
            if self.application_id is not None:
                cursor.execute(
                    "SELECT resume_id FROM applications WHERE id = %s",
                    (self.application_id,)
                )
                row = cursor.fetchone()
                resume_id = row[0] if row else None
                cursor.execute(
                    "DELETE FROM match_results WHERE application_id = %s",
                    (self.application_id,)
                )
                cursor.execute(
                    "DELETE FROM applications WHERE id = %s",
                    (self.application_id,)
                )
                if resume_id is not None:
                    cursor.execute(
                        "SELECT file_path FROM resumes WHERE id = %s",
                        (resume_id,)
                    )
                    row = cursor.fetchone()
                    if row:
                        self.resume_path = row[0]
                    cursor.execute("DELETE FROM resumes WHERE id = %s", (resume_id,))
            if self.job_id is not None:
                cursor.execute("DELETE FROM jobs WHERE id = %s", (self.job_id,))
            for user_id in self.user_ids:
                cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
            connection.commit()
            cursor.close()
        finally:
            connection.close()
        if self.resume_path and os.path.isfile(self.resume_path):
            os.remove(self.resume_path)

    def _register_and_login(self, email, name, role, company_name=None):
        user_id = None
        user_data = {
            "name": name,
            "email": email,
            "password": "integration-password-123",
            "role": role
        }
        if company_name:
            user_data["company_name"] = company_name
        registered = self.client.post("/api/register", json=user_data)
        self.assertEqual(registered.status_code, 201, registered.get_json())

        logged_in = self.client.post("/api/login", json={
            "email": email,
            "password": user_data["password"],
            "role": role
        })
        self.assertEqual(logged_in.status_code, 200, logged_in.get_json())
        data = logged_in.get_json()
        user_id = data["user"]["id"]
        self.user_ids.append(user_id)
        return data["token"], user_id

    @staticmethod
    def _authorization(token):
        return {"Authorization": f"Bearer {token}"}

    @staticmethod
    def _pdf():
        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((72, 72), "Python engineer experienced with SQL")
        contents = document.tobytes()
        document.close()
        return contents

    def test_job_application_matching_review_and_analytics(self):
        response = self.client.post(
            "/api/jobs",
            json={
                "title": "Integration Developer",
                "location": "Remote",
                "type": "Full-time",
                "skills": "Python, SQL",
                "description": "Integration test job."
            },
            headers=self._authorization(self.recruiter_token)
        )
        self.assertEqual(response.status_code, 201, response.get_json())
        self.job_id = response.get_json()["job_id"]

        response = self.client.put(
            f"/api/jobs/{self.job_id}",
            json={
                "title": "Updated Integration Developer",
                "location": "Remote",
                "type": "Full-time",
                "skills": "Python, SQL",
                "description": "Updated test job."
            },
            headers=self._authorization(self.recruiter_token)
        )
        self.assertEqual(response.status_code, 200, response.get_json())

        response = self.client.post(
            f"/api/jobs/{self.job_id}/apply",
            data={"resume": (io.BytesIO(self._pdf()), "resume.pdf")},
            headers=self._authorization(self.applicant_token),
            content_type="multipart/form-data"
        )
        self.assertEqual(response.status_code, 201, response.get_json())
        self.application_id = response.get_json()["application_id"]
        match = response.get_json()["match"]
        self.assertGreaterEqual(match["score"], 0)
        self.assertLessEqual(match["score"], 100)
        self.assertCountEqual(match["matched_skills"], ["Python", "SQL"])
        self.assertEqual(match["missing_skills"], [])

        response = self.client.post(
            f"/api/jobs/{self.job_id}/apply",
            data={"resume": (io.BytesIO(self._pdf()), "resume.pdf")},
            headers=self._authorization(self.applicant_token),
            content_type="multipart/form-data"
        )
        self.assertEqual(response.status_code, 409, response.get_json())

        response = self.client.patch(
            f"/api/applications/{self.application_id}/status",
            json={"status": "Shortlisted"},
            headers=self._authorization(self.recruiter_token)
        )
        self.assertEqual(response.status_code, 200, response.get_json())

        response = self.client.get(
            f"/api/jobs/{self.job_id}/applications",
            headers=self._authorization(self.recruiter_token)
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        applicant = response.get_json()[0]
        self.assertEqual(applicant["status"], "Shortlisted")
        self.assertEqual(float(applicant["skill_coverage"]), 100)
        for field in ("tfidf_score", "semantic_score", "explanation"):
            self.assertIsNotNone(applicant[field])

        response = self.client.get(
            "/api/analytics",
            headers=self._authorization(self.recruiter_token)
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["total_applicants"], 1)
        self.assertEqual(response.get_json()["statuses"]["Shortlisted"], 1)


if __name__ == "__main__":
    unittest.main()
