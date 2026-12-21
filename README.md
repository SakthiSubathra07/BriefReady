# BriefReady · Milestone 1

Paste one client request and see preliminary requirements, classifications, reasons and quoted phrases. Browser state disappears on refresh. Only the extractor is implemented. No verification, review, questions, brief generation or replies yet.

## Run on Windows

Use Python 3.12 (tested with 3.12.14), Node 24 (tested with 24.14.1) and npm 11. Run these in two PowerShell terminals from the repository root. On the original workstation the virtual environment and frontend dependencies are already installed, so skip the creation and install steps there.

Backend setup for a new checkout

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Frontend setup for a new checkout

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open http://localhost:5173 and choose **Load sample** then **Analyze request**. Demo mode accepts only the example, allowing line wrapping. Other input produces a visible error. A failed live call never triggers the fixture.

On macOS or Linux run `python3.12 -m venv .venv` inside backend, then `source .venv/bin/activate`, `python -m pip install -r requirements.txt`, `cp env.example .env` and `python -m uvicorn app.main:app --reload`. Use npm in place of npm.cmd. Optional Windows activation is `.\.venv\Scripts\Activate.ps1`.

## Live extraction

Start Ollama with a locally installed gemma3:4b model. Check with `ollama list`. Change LLM_MODE to live in backend/.env and restart the backend, or use these PowerShell commands from the repository root with the prepared environment.

```powershell
cd backend
$env:LLM_MODE = "live"
$env:LLM_MODEL = "gemma3:4b"
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```

Refresh the browser and check for **Local model** before submitting. Remove sensitive details. For demo mode again set LLM_MODE to demo and restart. LLM_PROVIDER is ollama. Leave LLM_API_KEY blank because local inference requires no key. FRONTEND_ORIGIN sets CORS. MAX_REQUEST_LENGTH defaults to 5000 Unicode characters and LLM_TIMEOUT_SECONDS to 150. The Vite dev proxy forwards /api to port 8000. For a separate frontend host set VITE_API_URL to the backend URL including /api and update FRONTEND_ORIGIN. The local model must run on the backend machine.

[Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs) constrain JSON shape. They cannot guarantee accurate extraction or resistance to every malicious message. The app sends the text to the local Ollama service on loopback. Use a trusted local model and service. BriefReady does not store requests on disk or log their contents. Browser extensions, other software, service logs and machine access are outside its control. See the [Ollama FAQ](https://docs.ollama.com/faq). Keep this development server private.

## Smoke test

> I need a modern e-commerce website with a homepage, product page and contact page. Customers should be able to order products online. I need it ASAP.

Expect the website, three individual pages and online ordering to be confirmed. Modern design and the deadline should be unclear. No payment provider, account or delivery feature should appear. The installed model produced these seven classifications in a local run. Wording and completeness can vary. No broader accuracy benchmark has been run.

## Code and contracts

- backend/app/main.py and routes/analyze.py expose GET /api/health, GET /api/sample and POST /api/analyze. The sample uses the same client_request field as the POST body. See http://127.0.0.1:8000/docs and /openapi.json.
- backend/app/schemas/project.py and frontend/src/types/project.ts mirror section 9. IDs are assigned within each new project. Unverified evidence has verified=false and start=end=-1. Never slice with these positions.
- backend/app/agents/extractor.py, prompts/extractor.txt and services/llm_client.py separate the prompt, validated claims and bounded provider call. The demo fixture is explicitly gated.
- frontend/src contains the entry point, layout, form, page, API client and in-memory Zustand store. BriefReady.md describes the larger roadmap.

## Checks

From backend with the virtual environment activated run `python -m pytest -q` and `ruff check app tests`. From frontend run the following with Chrome installed and ports 8000 and 5173 free. Playwright starts both servers in demo mode.

```powershell
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
npm.cmd run e2e
```

Verified locally with 14 backend tests, two frontend tests and two Chrome scenarios at 390 and 1280 pixels. The injection test checks message isolation with a controlled response. The live sample was a separate extractor check.
