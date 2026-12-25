# TalentMatch AI

TalentMatch is a React and Flask recruitment application backed by MySQL. It
supports separate applicant and recruiter accounts, job management, PDF resume
applications, skill matching, application decisions, and recruiter analytics.

## Local setup

Requirements: Python 3.12, Node.js 22, and MySQL 8 or later.

1. Create the database and tables:

   ```powershell
   cmd /c "mysql -u root -p < database\schema.sql"
   ```

   For an existing database, apply the migrations in order. If the database
   predates recruitment features, run:

   ```powershell
   cmd /c "mysql -u root -p < database\migrations\002_recruitment_features.sql"
   cmd /c "mysql -u root -p < database\migrations\003_ai_match_analysis.sql"
   ```

   If migration 002 was already applied, run only migration 003.

2. Configure the backend:

   ```powershell
   Copy-Item backend\.env.example backend\.env
   ```

   Set the database credentials and generate a unique `SECRET_KEY`, for
   example with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
   Do not commit `.env` or reuse the example values.

3. Install and run the API:

   ```powershell
   Set-Location backend
   python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
   python -m pip install -r requirements-api.txt
   python app.py
   ```

   The API listens on `http://127.0.0.1:5000`.

4. In a second terminal, install and run the frontend:

   ```powershell
   Set-Location frontend
   npm ci
   npm run dev
   ```

   The frontend listens on `http://localhost:5173`. Set
   `VITE_API_BASE_URL` only if the API is hosted somewhere other than
   `http://127.0.0.1:5000/api`.

## Features

- Recruiter-owned job creation, editing, listing, and soft deletion.
- Applicant applications and recruiter decisions persisted in MySQL.
- PDF-only resume upload, limited to 5 MB and 50 pages. Files are stored under
  `backend\uploads` for local runs and in a persistent Docker volume for
  Compose runs.
- Resume text extraction and a transparent exact-skill match score with
  matched and missing skills. Scanned/image-only PDFs are not OCR processed.
- Hybrid TF-IDF and semantic resume matching, with skill coverage and a saved
  explanation for recruiter review.
- Recruiter analytics for applicant status, per-job applicant counts, and
  average skill-match scores.
- Signed bearer tokens expire after eight hours. API routes enforce account
  roles and recruiter ownership; CORS origins are configurable.

The first resume match in a fresh environment loads the
`all-MiniLM-L6-v2` Sentence Transformers model. The backend needs outbound
HTTPS access to Hugging Face on first use. Compose stores the downloaded model
in a persistent volume so backend container restarts can reuse it.

## Tests and builds

```powershell
Set-Location backend
python -m unittest discover -s tests -v

Set-Location ..\frontend
npm run lint
npm run build
```

GitHub Actions runs the backend tests and frontend lint/build for pushes and
pull requests.

## Docker deployment

Copy `.env.example` to `.env`, replace every placeholder with strong unique
values, set `FRONTEND_ORIGIN` to the browser-visible frontend origin, then
run:

```powershell
docker compose up --build -d
```

The app is served at `http://localhost:8080` by default. MySQL data and uploaded
resumes use persistent Docker volumes. The initial schema is applied only when
the MySQL data volume is first created. For existing volumes, apply the SQL
migrations `002_recruitment_features.sql` and
`003_ai_match_analysis.sql` as needed before deploying the updated API. Rebuild
the backend image so it includes the ML engine and its dependencies:

```powershell
docker compose build backend
docker compose up -d
```

To calculate match details for applications submitted before this update, run
the backfill once after applying migration 003 and installing the updated API
requirements:

```powershell
Set-Location backend
python backfill_match_results.py
```

This workspace currently has no Git repository or configured GitHub remote.
The CI workflow is in `.github/workflows/ci.yml` and will run after the project
is added to a GitHub repository. No remote deployment has been performed.
