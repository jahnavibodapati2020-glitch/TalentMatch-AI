"""Calculate and save AI match details for existing applications."""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app import extract_resume_text
from db import database_cursor
from ml_engine.matching import calculate_match


def backfill_match_results():
    with database_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT applications.id AS application_id,
                   resumes.extracted_text,
                   resumes.file_path,
                   jobs.description,
                   jobs.skills
            FROM applications
            JOIN jobs ON jobs.id = applications.job_id
            LEFT JOIN resumes ON resumes.id = applications.resume_id
            LEFT JOIN match_results
                ON match_results.application_id = applications.id
            WHERE match_results.application_id IS NULL
               OR match_results.tfidf_score IS NULL
               OR match_results.semantic_score IS NULL
               OR match_results.skill_coverage IS NULL
               OR match_results.explanation IS NULL
            ORDER BY applications.id
            """
        )
        applications = cursor.fetchall()

    updated = 0
    skipped = []
    with database_cursor() as (connection, cursor):
        for application in applications:
            resume_text = application["extracted_text"]
            if not resume_text and application["file_path"]:
                try:
                    with open(application["file_path"], "rb") as resume_file:
                        resume_text = extract_resume_text(resume_file.read())
                except (OSError, ValueError):
                    skipped.append(application["application_id"])
                    continue

            required_skills = [
                skill.strip()
                for skill in application["skills"].replace(";", ",").split(",")
                if skill.strip()
            ]
            if not resume_text or not required_skills:
                skipped.append(application["application_id"])
                continue

            result = calculate_match(
                resume_text,
                application["description"],
                required_skills,
            )
            matched = result["matched_skills"]
            missing = result["missing_skills"]
            skill_coverage = round(len(matched) * 100 / len(required_skills), 2)
            explanation_parts = [
                f"Overall textual match: {result['match_score']:.2f}%.",
                f"Semantic similarity: {result['semantic_score']:.2f}%.",
                f"TF-IDF similarity: {result['tfidf_score']:.2f}%.",
                f"The resume includes {len(matched)} of "
                f"{len(required_skills)} required skills.",
            ]
            if matched:
                explanation_parts.append("Matched skills: " + ", ".join(matched) + ".")
            if missing:
                explanation_parts.append("Skills not found: " + ", ".join(missing) + ".")

            cursor.execute(
                """
                INSERT INTO match_results
                    (application_id, match_score, matched_skills, missing_skills,
                     tfidf_score, semantic_score, skill_coverage, explanation)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    match_score = VALUES(match_score),
                    matched_skills = VALUES(matched_skills),
                    missing_skills = VALUES(missing_skills),
                    tfidf_score = VALUES(tfidf_score),
                    semantic_score = VALUES(semantic_score),
                    skill_coverage = VALUES(skill_coverage),
                    explanation = VALUES(explanation)
                """,
                (
                    application["application_id"],
                    result["match_score"],
                    ", ".join(matched),
                    ", ".join(missing),
                    result["tfidf_score"],
                    result["semantic_score"],
                    skill_coverage,
                    " ".join(explanation_parts),
                ),
            )
            updated += 1

        connection.commit()

    print(f"Updated {updated} application match result(s).")
    if skipped:
        print(f"Skipped {len(skipped)} application(s) without usable resume/skills.")


if __name__ == "__main__":
    backfill_match_results()
