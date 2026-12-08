# TalentDesk

TalentDesk is a small, full-stack recruiting workspace built for the Defitex Agentic AI Intern brief. It combines candidate and job CRUD, deliberate messy CSV cleanup, policy document upload and grounded Q&A, and server-enforced approval for assistant-proposed stage changes.

## Stack

- **Frontend:** React + Vite, responsive dark interface
- **Backend:** Django REST Framework
- **Database:** SQLite for a zero-setup local demo
- **AI:** Optional Groq chat completions (`GROQ_API_KEY`). Without a key the app uses a grounded local response path and clearly reports when data is missing.
- **Document search:** extracted text from uploaded PDF/TXT documents, ranked by keyword overlap

## Run locally

Requires Python 3.10+ and Node.js 20+.

```bash
# Terminal 1: backend
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate --run-syncdb
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

```bash
# Terminal 2: frontend
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The Django API is proxied through Vite at `/api/`. Sign in with the staff account you created to approve changes proposed by the assistant. Workspace data is readable without signing in. Candidate/job writes, CSV imports, policy uploads, and assistant-proposed changes require an authenticated staff account. Assistant changes are rechecked against the candidate's current stage at approval time.

Optional AI setup: copy `.env.example` to `.env` in the project root and add a Groq API key. The assistant is instructed to answer only from records and retrieved policy excerpts passed to it. All answers display their source records/documents. If Groq is not configured or unavailable, deterministic grounded replies are used.

## What works

- Create, view, update, and delete jobs and candidates through REST endpoints. The UI provides candidate/job creation and listing.
- Import messy CSV headers such as `E-mail`, `Full Name`, `Job Title`, and `Notice Period`; normalize email/name/stage values, skip invalid rows, and merge duplicate email addresses.
- Upload `.txt` and `.pdf` policies. The assistant cites retrieved document titles and live data sources.
- Ask questions such as “Who can join soon?” or “Show candidates in interview”.
- Ask “Move Alex Chen to Interview”. The assistant creates a proposal only. An authenticated staff user must approve it; the backend checks permissions and verifies the candidate stage has not changed since proposal creation.

A purposely untidy sample CSV is included at `sample-data/messy_candidates.csv`; it contains inconsistent spacing/casing, duplicate emails, an invalid email, and an unrecognized stage so you can inspect the import cleanup.

## API overview

`/api/candidates/`, `/api/jobs/`, `/api/metrics/`, `/api/import/candidates/`, `/api/documents/`, `/api/chat/`, `/api/session/`, `/api/login/`, `/api/actions/<id>/approve/`, `/api/actions/<id>/reject/`.

## Notes

This is a focused demo, not a production hiring system. For deployment, configure a strong secret, HTTPS, database backups, private media storage, request limits, explicit recruiter roles, audit retention, and malware scanning for uploads. Policy matching is intentionally simple and the assistant should not be used as the sole basis for hiring decisions.
