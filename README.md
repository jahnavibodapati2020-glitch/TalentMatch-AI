# TalentMatch AI 🚀

### AI-Powered Recruitment and Resume Matching Platform

TalentMatch AI is a full-stack recruitment platform designed to connect applicants with suitable job opportunities through intelligent resume analysis and job matching.

The application provides separate applicant and recruiter accounts, job management, PDF resume uploads, AI-based skill matching, application tracking, and recruitment analytics.

## 🌐 Live Demo

| Resource | Link |
|---|---|
| Live Application | [TalentMatch AI](https://talent-match-ai-9m58.vercel.app/applicant) |
| Backend API | [Render Backend](https://talentmatch-ai-bakend.onrender.com) |
| GitHub Repository | [TalentMatch AI on GitHub](https://github.com/jahnavibodapati2020-glitch/TalentMatch-AI) |

## 📸 Application Screenshots

### 1. Landing Page

<img width="1657" height="891" alt="image" src="https://github.com/user-attachments/assets/32877dd4-6fba-4c18-b4a3-dd668c99f568" />


### 2. Applicant Dashboard

<img width="1438" height="883" alt="image" src="https://github.com/user-attachments/assets/8375ac32-4516-487b-b26e-d696a1f64757" />


### 3. Recruiter Dashboard

<img width="1376" height="896" alt="image" src="https://github.com/user-attachments/assets/570102a7-89db-4e03-818a-3d4d6ddf691d" />


## ✨ Key Features

### 👩‍💻 Applicant Module
- Separate applicant registration and login.
- Browse available job opportunities.
- Search jobs, recruiters, and skills.
- Upload PDF resumes and apply for jobs.
- View resume matching scores and skill analysis.
- Track application status.

### 🏢 Recruiter Module
- Separate recruiter registration and login.
- Create, edit, and manage job postings.
- View applicants for posted jobs.
- Review applicant resumes and matching results.
- View matched and missing skills.
- Accept or reject applications.
- Access recruitment analytics and applicant statistics.

### 🤖 AI-Powered Resume Matching
- Extract text from PDF resumes.
- Preprocess resume and job description text.
- Identify relevant skills.
- Apply TF-IDF and semantic similarity techniques.
- Calculate skill coverage and matching scores.
- Generate matching explanations for recruiter review.

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React, JavaScript, Tailwind CSS |
| Backend | Python, Flask |
| API | REST APIs |
| Database | MySQL, TiDB Cloud |
| Machine Learning | Scikit-learn |
| NLP | TF-IDF, Sentence Transformers |
| PDF Processing | PyMuPDF |
| Frontend Deployment | Vercel |
| Backend Deployment | Render |
| Version Control | Git, GitHub |
| CI/CD | GitHub Actions |

## 🏗️ System Architecture

```text
             Applicants / Recruiters
                       |
                       v
                React Frontend
                   (Vercel)
                       |
                    REST API
                       |
                       v
                 Flask Backend
                   (Render)
                       |
               +-------+-------+
               |               |
               v               v
          TiDB Cloud       AI Matching
           Database          Engine
                               |
                      +--------+--------+
                      |                 |
                      v                 v
                  TF-IDF          Sentence
                Similarity       Transformers
                      |                 |
                      +--------+--------+
                               |
                               v
                       Matching Results
```

## 🔍 Resume Matching Workflow

1. Applicant uploads a PDF resume.
2. Backend extracts text from the uploaded resume.
3. Resume text is cleaned and processed.
4. Relevant skills are extracted.
5. Resume content is compared with the job description.
6. TF-IDF and semantic similarity techniques are applied.
7. Matching scores, skill coverage, and explanations are generated.
8. Recruiters can review the matching results and make application decisions.

## 🔐 Security and Validation

- Signed bearer-token authentication with eight-hour expiration.
- Role-based API access for applicants and recruiters.
- Recruiter ownership validation for job management.
- Configurable CORS origins.
- Environment-based storage of sensitive credentials.
- PDF-only resume uploads with a 5 MB and 50-page limit.
- SSL-secured cloud database connections.

## ⚙️ Local Setup

### Requirements

- Python 3.12
- Node.js 22
- MySQL 8 or compatible database

### 1. Clone the repository

```bash
git clone https://github.com/jahnavibodapati2020-glitch/TalentMatch-AI.git
cd TalentMatch-AI
```

### 2. Set up the database

Create the database and tables:

```bash
mysql -u root -p < database/schema.sql
```

For an existing database, apply the migrations in order:

```bash
mysql -u root -p < database/migrations/002_recruitment_features.sql
mysql -u root -p < database/migrations/003_ai_match_analysis.sql
```

If migration 002 has already been applied, run only migration 003.

### 3. Configure the backend

From the project root:

```powershell
Copy-Item backend/.env.example backend/.env
```

Configure the database credentials and generate a unique secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Keep your `.env` file and credentials private. Never commit secrets to GitHub.

### 4. Install and run the backend

```bash
cd backend

python -m pip install torch --index-url https://download.pytorch.org/whl/cpu

python -m pip install -r requirements-api.txt

python app.py
```

Backend API:

`http://127.0.0.1:5000`

### 5. Install and run the frontend

Open another terminal:

```bash
cd frontend

npm ci

npm run dev
```

Frontend:

`http://localhost:5173`

Set `VITE_API_BASE_URL` if your API is hosted at a different location.

## 🧪 Tests and Builds

### Backend Tests

```bash
cd backend
python -m unittest discover -s tests -v
```

### Frontend Lint and Build

```bash
cd frontend
npm run lint
npm run build
```

GitHub Actions is configured to run backend tests and frontend lint/build checks on pushes and pull requests.

## 🚀 Deployment

TalentMatch AI is deployed using cloud services:

| Component | Platform |
|---|---|
| Frontend | Vercel |
| Backend API | Render |
| Cloud Database | TiDB Cloud |

The application uses environment variables for database configuration, authentication secrets, and frontend CORS settings.

The backend connects to TiDB Cloud using SSL certificate verification.

## 📌 Future Enhancements

- Advanced candidate filtering and recommendations.
- Improved resume matching and ranking.
- Automated interview scheduling.
- Enhanced recruitment analytics.
- Additional resume formats and document processing capabilities.

## 👩‍💻 Developer

**Bodapati Jahnavi**

B.Tech – Computer Science and Engineering (AI & ML)

[GitHub Profile](https://github.com/jahnavibodapati2020-glitch)

---

⭐ If you find this project interesting, consider giving the repository a star!
