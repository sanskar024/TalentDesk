# TalentDesk

TalentDesk is a small, full-stack recruiting workspace built for the Defitex Agentic AI Intern brief. It combines candidate and job CRUD, deliberate messy CSV cleanup, policy document upload and grounded Q&A, and server-enforced approval for assistant-proposed stage changes.

## Stack

- **Frontend:** React + Vite, responsive dark interface
- **Backend:** Django REST Framework
- **Database:** SQLite for a zero-setup local demo
- **AI:** Optional Groq chat completions (`GROQ_API_KEY`). Without a key the app uses a grounded local response path and clearly reports when data is missing.
- **Document search:** extracted text from uploaded PDF/TXT documents, ranked by keyword overlap

## Run locally

Requires Python 3.10+ and Node.js 22.12+.

```bash
git clone https://github.com/sanskar024/TalentDesk.git
cd TalentDesk
```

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
npm ci
npm run dev
```

Open http://localhost:5173. Vite proxies `/api/` to Django. Use **Recruiter account** to sign in with the staff account you created. The demo allows read-only browsing without signing in. Candidate and job changes, CSV imports, policy uploads, and stage-change proposals require staff access.

On Windows, activate the virtual environment with `.venv\Scripts\Activate.ps1` from PowerShell, or run `.venv\Scripts\python.exe` directly in place of `python`.

If port `8000` is unavailable, start Django with `python manage.py runserver 127.0.0.1:8010` (or another available port), then set `TALENTDESK_API_PORT` to the same port before starting Vite. In PowerShell, run `$env:TALENTDESK_API_PORT = '8010'` in the frontend terminal.

## Enable Groq for the chatbot

1. Create an API key in the [Groq Console](https://console.groq.com/keys).
2. Create or edit `.env` in the TalentDesk project root, next to this README. Paste your key after `GROQ_API_KEY=` and save the file. Git ignores `.env`.

   ```dotenv
   GROQ_API_KEY=your_groq_api_key_here
   GROQ_MODEL=openai/gpt-oss-20b
   ```

3. Restart the Django backend and open **AI assistant**. Try “Who can join soon?” to get a Groq-generated answer that cites matching candidate records. The chatbot also uses relevant excerpts from uploaded policies.

## What works

- Create, view, update, and delete jobs and candidates through REST endpoints. The UI provides candidate/job creation and listing.
- Import messy CSV headers such as `E-mail`, `Full Name`, `Job Title`, and `Notice Period`; normalize email/name/stage values, skip invalid rows, and merge duplicate email addresses.
- Upload `.txt` and `.pdf` policies. The assistant cites retrieved document titles and live data sources.
- Ask questions such as “Who can join soon?” or “Show candidates in interview”.
- While signed in, ask “Move Arjun Kapoor to Interview”. The proposal shows the current and requested stages. The recruiter who requested it can **Approve change** or **Decline**. The server checks the recruiter's permission, confirms the candidate's stage still matches, and updates the proposal and candidate in one database transaction.
- Open workspace search with **Ctrl+K** or **⌘K** to find a candidate, job, or policy document. **Notifications** opens recent candidate additions, and **Quick guide** explains the main workflows.

A purposely untidy sample CSV is included at `sample-data/messy_candidates.csv`. It contains inconsistent spacing and casing, emails that already exist in the demo, an invalid row, and an unrecognized stage.

## Tests

Run `python manage.py test recruitment` from `backend` and `npm run build` from `frontend`. The API tests cover recruiter sessions, candidate and job CRUD, CSV cleanup, PDF and TXT policy retrieval, source citations, unknown answers, and approvals against current candidate data. They use a temporary database and a mocked Groq response.

## API overview

`/api/candidates/`, `/api/jobs/`, `/api/metrics/`, `/api/import/candidates/`, `/api/documents/`, `/api/chat/`, `/api/session/`, `/api/login/`, `/api/actions/<id>/approve/`, `/api/actions/<id>/reject/`.

## Notes

This is a focused demo, not a production hiring system. For deployment, configure a strong secret, HTTPS, database backups, private media storage, request limits, explicit recruiter roles, audit retention, and malware scanning for uploads. Policy matching is intentionally simple and the assistant should not be used as the sole basis for hiring decisions.
