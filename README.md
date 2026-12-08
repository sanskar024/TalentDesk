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

For a fresh checkout, run the commands below. If you already have TalentDesk, open your existing project folder. Start both terminals in the folder containing this README.

```bash
git clone https://github.com/sanskar024/TalentDesk.git
cd TalentDesk
```

### Windows PowerShell

**Terminal 1 — Django backend.** These commands use port `8010` so port `8000` can remain available to Docker or another service.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate --run-syncdb
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8010
```

**Terminal 2 — React frontend.** Set the proxy port in the same window where you start Vite.

```powershell
cd frontend
npm.cmd ci
$env:TALENTDESK_API_PORT = "8010"
npm.cmd run dev
```

Open [TalentDesk](http://127.0.0.1:5173) and keep both terminals running. On later starts, run the Django `runserver` command from `backend`, then set the proxy port and run `npm.cmd run dev` from `frontend`. To enable the AI assistant, follow the [Groq setup](#enable-groq-for-the-chatbot).

### macOS or Linux

```bash
# Terminal 1: backend
cd backend
python -m venv .venv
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

If port `8000` is occupied, use `python manage.py runserver 127.0.0.1:8010` in the backend terminal and `TALENTDESK_API_PORT=8010 npm run dev` in the frontend terminal.

## Enable Groq for the chatbot

1. Create an API key in the [Groq Console](https://console.groq.com/keys).
2. Open the TalentDesk project root, next to this README. If you already have a `.env` file, edit it. On a fresh checkout, create it with `Copy-Item .env.example .env` in PowerShell or `cp .env.example .env` on macOS or Linux. Paste your key after `GROQ_API_KEY=` in **`.env`** and save. Django reads this file and Git ignores it.

   ```dotenv
   GROQ_API_KEY=your_groq_api_key_here
   GROQ_MODEL=openai/gpt-oss-20b
   ```

3. Restart the Django backend and open **AI assistant**. Upload a PDF or TXT under **Jobs & policies** and ask a question about it. Groq receives the question, recent document-chat turns, and document passages. Expand a source to read its supporting quotation. If the documents contain no answer, the chatbot replies **No**.

## What works

- Create, view, update, and delete jobs and candidates through REST endpoints. The UI provides candidate/job creation and listing.
- Import messy CSV headers such as `E-mail`, `Full Name`, `Job Title`, and `Notice Period`; normalize email/name/stage values, skip invalid rows, and merge duplicate email addresses.
- Ask about the sample people policy installed by `seed_demo`, or upload your own `.txt` and `.pdf` policies. The assistant cites each policy it uses and shows the supporting quote.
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
