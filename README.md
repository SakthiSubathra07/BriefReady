# BriefReady

Freelancers often receive a short message that leaves cost, scope and delivery open. BriefReady turns it into a reviewable project brief, a checklist and questions to send back. Every proposed client fact has a place to check its source. The freelancer decides what to accept.

**For a reliable presentation, use the offline sample first.** It needs no model, account, network service or API key after installation. Use live mode for custom requests and natural-language replies. Refreshing clears the project, including draft edits. Copy anything you want to keep.

## Start on the prepared Windows computer

Open two PowerShell terminals at the repository root. For a new checkout, complete the installation section first.

Backend

```powershell
cd backend
$env:LLM_MODE = "demo"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Frontend

```powershell
cd frontend
npm.cmd run dev
```

Open [BriefReady](http://localhost:5173). Check [health](http://127.0.0.1:8000/api/health) for the mode. Health checks the API process only. Stop each server with Ctrl+C.

## Fresh installation

Tested with Python 3.12.14, Node.js 24.14.1 and npm 11.11.0. Use Python 3.12 and Node 24. The app uses Python 3.12 syntax. Run each setup block from the root. Copy the examples only if your own environment files do not exist.

**Windows PowerShell**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item env.example .env }
cd ../frontend
npm.cmd ci
```

If activation is unavailable, use the full virtual environment interpreter path shown above for pip and Uvicorn. The frontend works with its default API URL.

**macOS and Linux**

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
test -f .env || cp env.example .env
python -m uvicorn app.main:app --reload
```

In another terminal from the root run `cd frontend`, `npm ci`, then `npm run dev`.

## Live mode and configuration

Install [Ollama](https://ollama.com/) locally and start its service. Check `ollama list` and `ollama show gemma4:e4b`. If necessary, `ollama pull gemma4:e4b` downloads several GB. Restart the backend in live mode and refresh the page.

```powershell
cd backend
$env:LLM_MODE = "live"
$env:LLM_MODEL = "gemma4:e4b"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

On macOS or Linux with the environment active in backend, run `LLM_MODE=live LLM_MODEL=gemma4:e4b python -m uvicorn app.main:app --reload`. Run `ollama ps` during analysis to see the loaded model. A later request may reload it after one minute idle. If a model request fails, check the installed tag and Ollama service, then retry. The app keeps the text and does not switch to demo on failure.

| Variable | Default | Use |
|---|---|---|
| LLM_MODE | demo | Explicit offline demo or live |
| LLM_PROVIDER | ollama | Backend model adapter |
| LLM_MODEL | gemma4:e4b | Local model tag |
| LLM_API_KEY | empty | Unused for local Ollama. Keep blank |
| FRONTEND_ORIGIN | http://localhost:5173 | Comma-separated exact allowed frontend origins with scheme and port, no path |
| MAX_REQUEST_LENGTH | 5000 | Characters per original message or reply |
| LLM_TIMEOUT_SECONDS | 150 | Per call, up to 300 seconds. Initial analysis has a five-minute overall limit |
| VITE_API_URL | /api | Only frontend setting. Separate hosting needs the absolute API URL including /api |

Backend settings load from backend/.env when started in backend. Shell variables override the file. Frontend settings go in frontend/.env before starting or building. Vite proxies /api to port 8000 in development. Never put credentials in VITE variables.

## Three-minute sample walkthrough

1. Select **Load sample**, then **Analyze request**. Click Homepage and check the highlighted words. Try the Unclear filter and pick a design suggestion. It stays tentative. In live mode also try “I want a three-page website with Home, About, Products, Gallery and Contact.” Select Conflicts to see both quotes. Reset before returning to the main sample.
2. Accept Homepage, Product page and Online ordering. Reject Contact page and try **Undo rejection** under Rejected. Use **Edit** or **Add requirement** for a freelancer note. Accepting ASAP still leaves the timeline open.
3. Choose **Generate brief**. Check the scope, edit a section, toggle a deliverable and use **Copy full brief**. Edit and copy numbered questions. Only the user sends them. Check the IDs in your own project before using this example.

```text
Q01: Should customers pay online?
Q02: What is your exact budget?
Q03: What is your deadline?
```

4. Under **Client reply**, paste the answers below and choose **Match reply**.

```text
Q01: Yes, online payments are required.
Q02: My budget is ₹25,000.
Q03: January 20, 2027.
```

5. Inspect the quotes and previous values. Approve payment and budget, reject the date, then **Apply decisions**. The date stays open. Compare the drafts before replacing edited text. **Keep my draft** also keeps the old questions. Regenerate when you want the latest list.
6. Check **Approved changes**. In **Back to review**, select Budget and switch between the reply and request. Try another round with `Q03: January 20, 2027.` Offline demo matches numbered lines only. Live mode also accepts unnumbered responses.

## Project map and API

```text
backend/
  app/{agents,checklists,core,prompts,routes,schemas,services,templates}/
  app/{main.py,config.py}
  tests/  requirements.txt  env.example  pytest.ini
frontend/
  src/{components,pages,services,store,tests,types,utils}/
  tests/  package.json  package-lock.json  env.example  vercel.json
docs/{architecture.md,master-prompt.md}
BriefReady.md  README.md  render.yaml
```

React 19, TypeScript, Vite, Tailwind, Lucide and Zustand run in the browser. FastAPI, Pydantic, Uvicorn, Jinja2 and the Ollama Python client run on the server. See [architecture, agent responsibilities, API contracts and verification notes](docs/architecture.md), [interactive API docs](http://127.0.0.1:8000/docs) and [OpenAPI](http://127.0.0.1:8000/openapi.json).

## Test and build

Stop existing servers on ports 5173 and 8000. Use Chrome for Playwright. On macOS or Linux use npm instead of npm.cmd and the activation command above.

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m pip check
python -m pytest -q
ruff check app tests
cd ../frontend
npm.cmd ci
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
npm.cmd run e2e
```

Playwright starts the local services. To check a separate production API origin in a fresh PowerShell terminal from frontend, set `$env:VITE_API_URL="http://127.0.0.1:8000/api"` and `$env:BRIEFREADY_PREVIEW="1"`, run `npm.cmd run build`, then `npm.cmd run e2e -- reply.spec.ts`. Close that terminal afterward. The test uses a local production preview and the demo backend.

## Hosting after approval

See [the cloud deployment guide](CLOUD_DEPLOYMENT_GUIDE.md) for production settings, failure testing and optional authorized inference. The supplied configuration targets a **hosted demo**. Render cannot reach Ollama on your laptop through its own loopback address. Use local live mode for development or provision a separate authorized inference service for hosted live mode. Do not expose the local Ollama port.

1. After approval, make the reviewed code available on GitHub. Choose the intended Vercel project origin. Review plan availability and charges before provisioning anything.
2. On Render, use the root [Blueprint](render.yaml). It selects the backend directory, pinned Python version, demo mode and /api/health check. Enter the exact Vercel origin for FRONTEND_ORIGIN. Confirm the health endpoint returns ok and demo. Auto-deploy is off. See [Blueprint reference](https://render.com/docs/blueprint-spec) and [Python versions](https://render.com/docs/python-version).
3. On Vercel, import the frontend directory as the project root, select Node 24 and set VITE_API_URL to the HTTPS Render URL followed by /api. The [configuration](frontend/vercel.json) builds dist. [Vite settings are public at build time](https://vercel.com/docs/frameworks/frontend/vite). Rebuild after changing them.
4. If the actual Vercel origin differs, update FRONTEND_ORIGIN on Render and restart. Test the sample, review, copy and reply flow. Hosted platforms, cold starts, account plans and custom domains have not been tested.

## Privacy and limits

Use synthetic or redacted requests. The API receives complete project snapshots, including source history. There is no account, server database or automatic client messaging. The app does not intentionally log request bodies or credentials. Browser extensions, clipboard history, server infrastructure and provider logs are outside its control. [Ollama describes local processing](https://docs.ollama.com/faq) and supports OLLAMA_NO_CLOUD=1 on the Ollama server. Hosted demo inputs still leave the browser for Render.

Matching words do not prove the interpretation. Ambiguous answers, informal phrasing and unusual page lists can be misunderstood. Review every decision. Prompt isolation reduces risk but is not an absolute guarantee. CORS is not authentication. Keep live use private. The local measurements and remaining limitations are in [architecture.md](docs/architecture.md#verification-record).
