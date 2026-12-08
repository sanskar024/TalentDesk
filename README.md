# TalentDesk

TalentDesk is a small, full-stack recruiting workspace built for the Defitex Agentic AI Intern brief. It combines candidate and job CRUD, deliberate messy CSV cleanup, policy document upload and grounded Q&A, and server-enforced approval for assistant-proposed stage changes.

## Stack

- **Frontend:** React + Vite, responsive dark interface
- **Backend:** Django REST Framework
- **Database:** SQLite for a zero-setup local demo
- **AI:** Document Q&A uses Groq chat completions and requires `GROQ_API_KEY`.
- **Document search:** Groq reads passages from uploaded PDF/TXT documents. Django checks each cited quotation against its source.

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
python manage.py runserver 127.0.0.1:8000
```

```bash
# Terminal 2: frontend
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173 to manage jobs and candidates, import a CSV, and upload policies. TalentDesk runs as a local single-user workspace. Vite proxies `/api/` to Django, and both development servers listen on loopback.

On Windows, activate the virtual environment with `.venv\Scripts\Activate.ps1` from PowerShell, or run `.venv\Scripts\python.exe` directly in place of `python`.

If port `8000` is unavailable, start Django with `python manage.py runserver 127.0.0.1:8010` (or another available port), then set `TALENTDESK_API_PORT` to the same port before starting Vite. In PowerShell, run `$env:TALENTDESK_API_PORT = '8010'` in the frontend terminal.

## Enable Groq for the chatbot

1. Create an API key in the [Groq Console](https://console.groq.com/keys).
2. Create or edit `.env` in the TalentDesk project root, next to this README. Paste your key after `GROQ_API_KEY=` and save the file. Git ignores `.env`.

   ```dotenv
   GROQ_API_KEY=your_groq_api_key_here
   GROQ_MODEL=openai/gpt-oss-20b
   ```

3. Restart the Django backend and open **AI assistant**. Upload a PDF or TXT under **Jobs & policies** and ask a question about it. Groq receives the question, recent document-chat turns, and document passages. Expand a source to read its supporting quotation. If the documents contain no answer, the chatbot replies **No**.

## What works

- Create, view, update, and delete jobs and candidates through REST endpoints. The UI provides candidate/job creation and listing.
- Import messy CSV headers such as `E-mail`, `Full Name`, `Job Title`, and `Notice Period`; normalize email/name/stage values, skip invalid rows, and merge duplicate email addresses.
- Upload `.txt` and `.pdf` policies. The assistant cites the uploaded files used in its answer.
- Ask a question such as “What is the annual leave allowance?” and follow up with “When should I request it?”
- Ask “Move Arjun Kapoor to Interview”. The proposal shows the current and requested stages. Choose **Approve change** or **Decline** in the browser that created it. The server checks the proposal belongs to that browser session and confirms the candidate's stage still matches before updating it.
- Open workspace search with **Ctrl+K** or **⌘K** to find a candidate, job, or policy document. **Notifications** opens recent candidate additions, and **Quick guide** explains the main workflows.

A purposely untidy sample CSV is included at `sample-data/messy_candidates.csv`. It contains inconsistent spacing and casing, emails that already exist in the demo, an invalid row, and an unrecognized stage.

## Tests

Run `python manage.py test recruitment` from `backend` and `npm run build` from `frontend`. The API tests cover candidate and job CRUD, CSV cleanup, PDF and TXT policy retrieval, source citations, unknown answers, and approvals bound to the originating browser. They use a temporary database and a mocked Groq response.

## API overview

`/api/candidates/`, `/api/jobs/`, `/api/metrics/`, `/api/import/candidates/`, `/api/documents/`, `/api/chat/`, `/api/actions/<id>/approve/`, `/api/actions/<id>/reject/`.

## Notes

This is a focused demo, not a production hiring system. For deployment, configure a strong secret, HTTPS, database backups, private media storage, request limits, explicit recruiter roles, audit retention, and malware scanning for uploads. Review the cited passages before using an answer for a hiring decision.
