
import os
import re
import uuid
import sys
from datetime import timedelta
from functools import wraps

import pymupdf
from flask import Flask, g, jsonify, request, send_file
from flask_cors import CORS
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from mysql.connector import Error
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from config import Config
from db import database_cursor

# Add the main project folder to Python's import path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml_engine.matching import calculate_match


MAX_RESUME_BYTES = 5 * 1024 * 1024
MAX_REQUEST_BYTES = MAX_RESUME_BYTES + 1024 * 1024
TOKEN_MAX_AGE = int(timedelta(hours=8).total_seconds())

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
app.config["UPLOAD_FOLDER"] = Config.UPLOAD_FOLDER

CORS(
    app,
    resources={
        r"/api/*": {
            "origins": [
                origin.strip()
                for origin in Config.FRONTEND_ORIGIN.split(",")
                if origin.strip()
            ]
        }
    }
)


def _token_serializer():
    if (
        not Config.SECRET_KEY
        or len(Config.SECRET_KEY) < 32
        or Config.SECRET_KEY.startswith("replace-with-")
    ):
        raise RuntimeError(
            "Set SECRET_KEY to a unique random value of at least 32 characters."
        )

    return URLSafeTimedSerializer(
        Config.SECRET_KEY,
        salt="talentmatch-auth"
    )


def _json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def _token_for(user):
    return _token_serializer().dumps({
        "uid": user["id"],
        "role": user["role"]
    })


def auth_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):

            auth_header = request.headers.get("Authorization", "")

            if not auth_header.startswith("Bearer "):
                return jsonify({"error": "Authentication required"}), 401

            try:
                claims = _token_serializer().loads(
                    auth_header[7:],
                    max_age=TOKEN_MAX_AGE
                )

                user_id = claims.get("uid")
                role = claims.get("role")

                if not isinstance(user_id, int) or role not in {
                    "Applicant", "Recruiter"
                }:
                    raise BadSignature("Invalid token claims")

            except SignatureExpired:
                return jsonify({
                    "error": "Session expired. Please log in again."
                }), 401

            except BadSignature:
                return jsonify({
                    "error": "Invalid authentication token"
                }), 401

            except RuntimeError:
                app.logger.exception(
                    "Authentication is not configured"
                )
                return jsonify({
                    "error": "Server authentication is not configured"
                }), 500

            if roles and role not in roles:
                return jsonify({
                    "error": "You do not have permission to do this"
                }), 403

            try:
                with database_cursor(dictionary=True) as (_, cursor):
                    cursor.execute(
                        """
                        SELECT id, name, email, role, company_name
                        FROM users
                        WHERE id = %s
                        """,
                        (user_id,)
                    )
                    user = cursor.fetchone()

            except Error:
                app.logger.exception(
                    "Could not verify authenticated user"
                )
                return jsonify({
                    "error": "Could not verify your session"
                }), 500

            if not user or user["role"] != role:
                return jsonify({
                    "error": "Invalid authentication session"
                }), 401

            g.current_user = user

            return view(*args, **kwargs)

        return wrapped

    return decorator


def _clean_job_data(data):

    fields = {
        "title": 150,
        "location": 100,
        "type": 50,
        "skills": 10000,
        "description": 20000
    }

    if not all(
        isinstance(data.get(key), str) and data[key].strip()
        for key in fields
    ):
        return None

    clean = {
        key: data[key].strip()
        for key in fields
    }

    if any(
        len(clean[key]) > limit
        for key, limit in fields.items()
    ):
        return None

    return clean


def calculate_skill_match(required_skills, resume_text):

    skills = []
    seen_skills = set()

    for value in re.split(r"[,;\n]", required_skills):

        skill = value.strip()
        normalized = skill.casefold()

        if skill and normalized not in seen_skills:
            skills.append(skill)
            seen_skills.add(normalized)

    text = resume_text.casefold()

    matched = [
        skill for skill in skills
        if re.search(
            r"(?<![\w+#.-])"
            + re.escape(skill.casefold())
            + r"(?![\w+#.-])",
            text
        )
    ]

    missing = [
        skill for skill in skills
        if skill not in matched
    ]

    score = (
        round(len(matched) * 100 / len(skills), 2)
        if skills else 0
    )

    return score, matched, missing


def extract_resume_text(file_bytes):

    if not file_bytes or len(file_bytes) > MAX_RESUME_BYTES:
        raise ValueError(
            "Resume must be between 1 byte and 5 MB."
        )

    if b"%PDF-" not in file_bytes[:1024]:
        raise ValueError(
            "The uploaded file is not a valid PDF."
        )

    try:
        with pymupdf.open(
            stream=file_bytes,
            filetype="pdf"
        ) as document:

            if document.is_encrypted:
                raise ValueError(
                    "Password-protected PDFs are not supported."
                )

            if document.page_count == 0 or document.page_count > 50:
                raise ValueError(
                    "Resume PDF must contain between 1 and 50 pages."
                )

            text = "\n".join(
                page.get_text("text")
                for page in document
            )

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            "The uploaded PDF could not be read."
        ) from error

    text = text.strip()

    if not text:
        raise ValueError(
            "No readable text was found in the PDF."
        )

    return text


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify({
        "error": "The uploaded file exceeds the 5 MB limit."
    }), 413


@app.after_request
def add_security_headers(response):

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-store"

    return response


@app.route("/")
def home():
    return jsonify({
        "message": "TalentMatch AI Backend is running!"
    })


# ========================= REGISTER =========================

@app.route("/api/register", methods=["POST"])
def register():

    data = _json_body()

    if data is None:
        return jsonify({
            "error": "A JSON request body is required"
        }), 400

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role")
    company_name = data.get("company_name", "")

    if not all(
        isinstance(value, str) and value.strip()
        for value in (name, email, password, role)
    ):
        return jsonify({
            "error": "All fields are required"
        }), 400

    name = name.strip()
    email = email.strip().lower()
    role = role.strip()

    if role not in ("Applicant", "Recruiter"):
        return jsonify({
            "error": "Invalid role"
        }), 400

    if role == "Recruiter" and (
        not isinstance(company_name, str)
        or not company_name.strip()
        or len(company_name.strip()) > 150
    ):
        return jsonify({
            "error": "Recruiters must provide a company name up to 150 characters"
        }), 400

    if len(name) > 100 or len(email) > 150 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email
    ):
        return jsonify({
            "error": "Enter a valid name and email address"
        }), 400

    if len(password) < 8:
        return jsonify({
            "error": "Password must be at least 8 characters"
        }), 400

    try:
        with database_cursor() as (connection, cursor):

            cursor.execute(
                """
                INSERT INTO users
                    (name, email, password, role, company_name)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    name,
                    email,
                    generate_password_hash(password),
                    role,
                    company_name.strip() if role == "Recruiter" else None
                )
            )

            connection.commit()

        return jsonify({
            "message": "Registration successful"
        }), 201

    except Error as error:

        if error.errno == 1062:
            return jsonify({
                "error": "Email already registered"
            }), 409

        app.logger.exception("Could not register user")

        return jsonify({
            "error": "Could not register user"
        }), 500


# ========================= LOGIN =========================

@app.route("/api/login", methods=["POST"])
def login():

    data = _json_body()

    if data is None:
        return jsonify({
            "error": "A JSON request body is required"
        }), 400

    email, password, role = (
        data.get("email"),
        data.get("password"),
        data.get("role")
    )

    if not all(
        isinstance(value, str) and value.strip()
        for value in (email, password, role)
    ):
        return jsonify({
            "error": "All fields are required"
        }), 400

    role = role.strip()

    if role not in ("Applicant", "Recruiter"):
        return jsonify({
            "error": "Invalid role"
        }), 400

    try:
        with database_cursor(dictionary=True) as (_, cursor):

            cursor.execute(
                """
                SELECT id, name, email, role, company_name, password
                FROM users
                WHERE email = %s AND role = %s
                """,
                (email.strip().lower(), role)
            )

            user = cursor.fetchone()

    except Error:
        app.logger.exception("Could not authenticate user")

        return jsonify({
            "error": "Could not authenticate user"
        }), 500

    if not user or not check_password_hash(
        user["password"], password
    ):
        return jsonify({
            "error": "Invalid email or password"
        }), 401

    safe_user = {
        key: user[key]
        for key in (
            "id", "name", "email", "role", "company_name"
        )
    }

    try:
        token = _token_for(safe_user)

    except RuntimeError:
        app.logger.exception(
            "Authentication is not configured"
        )

        return jsonify({
            "error": "Server authentication is not configured"
        }), 500

    return jsonify({
        "message": "Login successful",
        "user": safe_user,
        "token": token
    }), 200


# ========================= GET JOBS =========================

@app.route("/api/jobs", methods=["GET"])
def get_jobs():

    try:
        with database_cursor(dictionary=True) as (_, cursor):

            cursor.execute(
                """
                SELECT
                    jobs.id,
                    jobs.recruiter_id,
                    jobs.title,
                    jobs.location,
                    jobs.employment_type AS type,
                    jobs.skills,
                    jobs.description,
                    jobs.created_at,
                    users.name AS recruiter_name,
                    COALESCE(
                        application_counts.applicant_count, 0
                    ) AS applicants
                FROM jobs
                JOIN users
                    ON jobs.recruiter_id = users.id
                LEFT JOIN (
                    SELECT job_id, COUNT(*) AS applicant_count
                    FROM applications
                    GROUP BY job_id
                ) AS application_counts
                    ON application_counts.job_id = jobs.id
                WHERE jobs.is_active = TRUE
                ORDER BY jobs.created_at DESC
                """
            )

            return jsonify(cursor.fetchall()), 200

    except Error:
        app.logger.exception("Could not fetch jobs")

        return jsonify({
            "error": "Could not fetch jobs"
        }), 500


# ========================= CREATE JOB =========================

@app.route("/api/jobs", methods=["POST"])
@auth_required("Recruiter")
def create_job():

    data = _json_body()
    job = _clean_job_data(data or {})

    if job is None:
        return jsonify({
            "error": "Provide valid values for all job fields"
        }), 400

    try:
        with database_cursor() as (connection, cursor):

            cursor.execute(
                """
                INSERT INTO jobs
                    (recruiter_id, title, location, employment_type,
                     skills, description)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    g.current_user["id"],
                    job["title"],
                    job["location"],
                    job["type"],
                    job["skills"],
                    job["description"]
                )
            )

            job_id = cursor.lastrowid

            connection.commit()

        return jsonify({
            "message": "Job created successfully",
            "job_id": job_id
        }), 201

    except Error:
        app.logger.exception("Could not create job")

        return jsonify({
            "error": "Could not create job"
        }), 500


# ========================= MANAGE JOB =========================

@app.route("/api/jobs/<int:job_id>", methods=["PUT", "DELETE"])
@auth_required("Recruiter")
def manage_job(job_id):

    try:
        with database_cursor() as (connection, cursor):

            cursor.execute(
                """
                SELECT id FROM jobs
                WHERE id = %s
                  AND recruiter_id = %s
                  AND is_active = TRUE
                """,
                (job_id, g.current_user["id"])
            )

            if not cursor.fetchone():
                return jsonify({
                    "error": "Job not found"
                }), 404

            if request.method == "DELETE":

                cursor.execute(
                    """
                    UPDATE jobs
                    SET is_active = FALSE
                    WHERE id = %s
                    """,
                    (job_id,)
                )

                connection.commit()

                return jsonify({
                    "message": "Job deleted successfully"
                }), 200

            job = _clean_job_data(_json_body() or {})

            if job is None:
                return jsonify({
                    "error": "Provide valid values for all job fields"
                }), 400

            cursor.execute(
                """
                UPDATE jobs
                SET title = %s,
                    location = %s,
                    employment_type = %s,
                    skills = %s,
                    description = %s
                WHERE id = %s AND recruiter_id = %s
                """,
                (
                    job["title"],
                    job["location"],
                    job["type"],
                    job["skills"],
                    job["description"],
                    job_id,
                    g.current_user["id"]
                )
            )

            connection.commit()

        return jsonify({
            "message": "Job updated successfully"
        }), 200

    except Error:
        app.logger.exception("Could not update job")

        return jsonify({
            "error": "Could not update job"
        }), 500


# ========================= APPLICANT APPLICATIONS =========================

@app.route("/api/applications", methods=["GET"])
@auth_required("Applicant")
def get_applications():

    try:
        with database_cursor(dictionary=True) as (_, cursor):

            cursor.execute(
                """
                SELECT
                    applications.id,
                    applications.job_id,
                    applications.status,
                    applications.applied_at,
                    jobs.title,
                    jobs.location,
                    jobs.employment_type AS type,
                    users.name AS recruiter_name,
                    resumes.filename AS resume
                FROM applications
                JOIN jobs
                    ON jobs.id = applications.job_id
                JOIN users
                    ON users.id = jobs.recruiter_id
                LEFT JOIN resumes
                    ON resumes.id = applications.resume_id
                WHERE applications.applicant_id = %s
                ORDER BY applications.applied_at DESC
                """,
                (g.current_user["id"],)
            )

            return jsonify(cursor.fetchall()), 200

    except Error:
        app.logger.exception("Could not fetch applications")

        return jsonify({
            "error": "Could not fetch applications"
        }), 500


# ========================= APPLY FOR JOB / AI MATCHING =========================

@app.route("/api/jobs/<int:job_id>/apply", methods=["POST"])
@auth_required("Applicant")
def apply_for_job(job_id):
    upload = request.files.get("resume")

    if upload is None or not upload.filename:
        return jsonify({
            "error": "Upload a PDF resume to apply"
        }), 400

    file_bytes = upload.stream.read(MAX_RESUME_BYTES + 1)

    try:
        resume_text = extract_resume_text(file_bytes)

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400

    try:
        with database_cursor(dictionary=True) as (connection, cursor):

            cursor.execute(
                """
                SELECT id, skills, description
                FROM jobs
                WHERE id = %s AND is_active = TRUE
                """,
                (job_id,)
            )

            job = cursor.fetchone()

            if not job:
                return jsonify({
                    "error": "Job not found"
                }), 404

            required_skills = [
                skill.strip()
                for skill in re.split(r"[,;\n]", job["skills"])
                if skill.strip()
            ]

            if not required_skills:
                return jsonify({
                    "error": "This job has no valid required skills."
                }), 400

            try:
                match_result = calculate_match(
                    resume_text,
                    job["description"],
                    required_skills
                )

                score = match_result["match_score"]
                tfidf_score = match_result["tfidf_score"]
                semantic_score = match_result["semantic_score"]
                matched = match_result["matched_skills"]
                missing = match_result["missing_skills"]

                skill_coverage = round(
                    (len(matched) / len(required_skills)) * 100,
                    2
                )

                explanation_parts = [
                    f"Overall textual match: {score:.2f}%.",
                    f"Semantic similarity: {semantic_score:.2f}%.",
                    f"TF-IDF similarity: {tfidf_score:.2f}%.",
                    f"The resume includes {len(matched)} of "
                    f"{len(required_skills)} required skills."
                ]

                if matched:
                    explanation_parts.append(
                        "Matched skills: " + ", ".join(matched) + "."
                    )

                if missing:
                    explanation_parts.append(
                        "Skills not found: " + ", ".join(missing) + "."
                    )

                explanation = " ".join(explanation_parts)

            except (ValueError, KeyError, TypeError):
                app.logger.exception("AI matching failed")

                return jsonify({
                    "error": "Could not calculate the AI match."
                }), 500

            upload_folder = app.config["UPLOAD_FOLDER"]
            os.makedirs(upload_folder, exist_ok=True)

            stored_name = f"{uuid.uuid4().hex}.pdf"
            stored_path = os.path.join(
                upload_folder,
                stored_name
            )

            original_name = (
                secure_filename(upload.filename) or "resume.pdf"
            )

            try:
                with open(stored_path, "xb") as resume_file:
                    resume_file.write(file_bytes)

                cursor.execute(
                    """
                    INSERT INTO resumes
                        (applicant_id, filename, file_path, extracted_text)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        g.current_user["id"],
                        original_name,
                        stored_path,
                        resume_text
                    )
                )

                resume_id = cursor.lastrowid

                cursor.execute(
                    """
                    INSERT INTO applications
                        (applicant_id, job_id, resume_id)
                    VALUES (%s, %s, %s)
                    """,
                    (
                        g.current_user["id"],
                        job_id,
                        resume_id
                    )
                )

                application_id = cursor.lastrowid

                cursor.execute(
                    """
                    INSERT INTO match_results
                    (
                        application_id,
                        match_score,
                        matched_skills,
                        missing_skills,
                        tfidf_score,
                        semantic_score,
                        skill_coverage,
                        explanation
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        application_id,
                        score,
                        ", ".join(matched),
                        ", ".join(missing),
                        tfidf_score,
                        semantic_score,
                        skill_coverage,
                        explanation
                    )
                )

                connection.commit()

            except Error as error:

                connection.rollback()

                if os.path.exists(stored_path):
                    os.remove(stored_path)

                if error.errno == 1062:
                    return jsonify({
                        "error": "You have already applied for this job"
                    }), 409

                raise

            except OSError:

                connection.rollback()

                if os.path.exists(stored_path):
                    os.remove(stored_path)

                app.logger.exception(
                    "Could not store uploaded resume"
                )

                return jsonify({
                    "error": "Could not store uploaded resume"
                }), 500

        return jsonify({
            "message": "Application submitted successfully",
            "application_id": application_id,
            "match": {
                "score": score,
                "matched_skills": matched,
                "missing_skills": missing
            }
        }), 201

    except Error:
        app.logger.exception("Could not create application")

        return jsonify({
            "error": "Could not submit application"
        }), 500


# ========================= RECRUITER APPLICANTS =========================

@app.route("/api/jobs/<int:job_id>/applications", methods=["GET"])
@auth_required("Recruiter")
def get_job_applications(job_id):

    try:
        with database_cursor(dictionary=True) as (_, cursor):

            cursor.execute(
                """
                SELECT id
                FROM jobs
                WHERE id = %s
                  AND recruiter_id = %s
                  AND is_active = TRUE
                """,
                (job_id, g.current_user["id"])
            )

            if not cursor.fetchone():
                return jsonify({
                    "error": "Job not found"
                }), 404

            cursor.execute(
                """
                SELECT
                    applications.id,
                    applications.status,
                    applications.applied_at,
                    users.name,
                    users.email,
                    resumes.filename AS resume,
                    match_results.match_score AS score,
                    match_results.matched_skills AS matched,
                    match_results.missing_skills AS missing,
                    match_results.tfidf_score AS tfidf_score,
                    match_results.semantic_score AS semantic_score,
                    match_results.skill_coverage AS skill_coverage,
                    match_results.explanation AS explanation
                FROM applications
                JOIN users
                    ON users.id = applications.applicant_id
                LEFT JOIN resumes
                    ON resumes.id = applications.resume_id
                LEFT JOIN match_results
                    ON match_results.application_id = applications.id
                WHERE applications.job_id = %s
                ORDER BY
                    match_results.match_score DESC,
                    applications.applied_at
                """,
                (job_id,)
            )

            return jsonify(cursor.fetchall()), 200

    except Error:
        app.logger.exception("Could not fetch job applicants")

        return jsonify({
            "error": "Could not fetch applicants"
        }), 500


# ========================= UPDATE APPLICATION STATUS =========================

@app.route(
    "/api/applications/<int:application_id>/status",
    methods=["PATCH"]
)
@auth_required("Recruiter")
def update_application_status(application_id):

    data = _json_body()
    status = data.get("status") if data else None

    if status not in ("Pending", "Shortlisted", "Rejected"):
        return jsonify({
            "error": "Invalid application status"
        }), 400

    try:
        with database_cursor() as (connection, cursor):

            cursor.execute(
                """
                SELECT applications.id
                FROM applications
                JOIN jobs
                    ON jobs.id = applications.job_id
                WHERE applications.id = %s
                  AND jobs.recruiter_id = %s
                """,
                (
                    application_id,
                    g.current_user["id"]
                )
            )

            if not cursor.fetchone():
                return jsonify({
                    "error": "Application not found"
                }), 404

            cursor.execute(
                """
                UPDATE applications
                SET status = %s
                WHERE id = %s
                """,
                (status, application_id)
            )

            connection.commit()

        return jsonify({
            "message": "Application status updated"
        }), 200

    except Error:
        app.logger.exception(
            "Could not update application status"
        )

        return jsonify({
            "error": "Could not update application status"
        }), 500


# ========================= DOWNLOAD RESUME =========================

@app.route(
    "/api/applications/<int:application_id>/resume",
    methods=["GET"]
)
@auth_required("Recruiter")
def download_application_resume(application_id):

    try:
        with database_cursor(dictionary=True) as (_, cursor):

            cursor.execute(
                """
                SELECT resumes.file_path, resumes.filename
                FROM applications
                JOIN jobs
                    ON jobs.id = applications.job_id
                JOIN resumes
                    ON resumes.id = applications.resume_id
                WHERE applications.id = %s
                  AND jobs.recruiter_id = %s
                """,
                (
                    application_id,
                    g.current_user["id"]
                )
            )

            resume = cursor.fetchone()

        if not resume or not os.path.isfile(resume["file_path"]):
            return jsonify({
                "error": "Resume not found"
            }), 404

        return send_file(
            resume["file_path"],
            mimetype="application/pdf",
            as_attachment=True,
            download_name=resume["filename"]
        )

    except Error:
        app.logger.exception(
            "Could not fetch application resume"
        )

        return jsonify({
            "error": "Could not fetch resume"
        }), 500


# ========================= RECRUITER ANALYTICS =========================

@app.route("/api/analytics", methods=["GET"])
@auth_required("Recruiter")
def recruiter_analytics():

    try:
        with database_cursor(dictionary=True) as (_, cursor):

            cursor.execute(
                """
                SELECT COUNT(*) AS total_jobs
                FROM jobs
                WHERE recruiter_id = %s
                  AND is_active = TRUE
                """,
                (g.current_user["id"],)
            )

            total_jobs = cursor.fetchone()["total_jobs"]

            cursor.execute(
                """
                SELECT applications.status, COUNT(*) AS total
                FROM applications
                JOIN jobs
                    ON jobs.id = applications.job_id
                WHERE jobs.recruiter_id = %s
                  AND jobs.is_active = TRUE
                GROUP BY applications.status
                """,
                (g.current_user["id"],)
            )

            statuses = {
                row["status"]: row["total"]
                for row in cursor.fetchall()
            }

            cursor.execute(
                """
                SELECT
                    jobs.id,
                    jobs.title,
                    COUNT(applications.id) AS applicants,
                    COALESCE(
                        AVG(match_results.match_score), 0
                    ) AS average_match
                FROM jobs
                LEFT JOIN applications
                    ON applications.job_id = jobs.id
                LEFT JOIN match_results
                    ON match_results.application_id = applications.id
                WHERE jobs.recruiter_id = %s
                  AND jobs.is_active = TRUE
                GROUP BY jobs.id, jobs.title
                ORDER BY
                    applicants DESC,
                    jobs.created_at DESC
                """,
                (g.current_user["id"],)
            )

            jobs = cursor.fetchall()

        return jsonify({
            "total_jobs": total_jobs,
            "total_applicants": sum(statuses.values()),
            "statuses": {
                "Pending": statuses.get("Pending", 0),
                "Shortlisted": statuses.get("Shortlisted", 0),
                "Rejected": statuses.get("Rejected", 0)
            },
            "jobs": jobs
        }), 200

    except Error:
        app.logger.exception(
            "Could not fetch analytics"
        )

        return jsonify({
            "error": "Could not fetch analytics"
        }), 500


# ========================= RUN SERVER =========================

if __name__ == "__main__":

    app.run(
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
        port=5000
    )
