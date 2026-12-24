# BriefReady

Freelancers often receive a short message that leaves cost, scope and delivery open. BriefReady turns it into a reviewable project brief, a checklist and questions to send back. Every proposed client fact has a place to check its source. The freelancer decides what to accept.

**For a reliable presentation, use the offline sample first.** It needs no model, account, network service or API key after installation. Use live mode for custom requests and natural-language replies. Guest work clears on refresh. In a private workspace, enable brief saving and use **Save project** to keep reviews and drafts.

## Freelancer and client workflow

1. Open the app at http://localhost:5173 and play or skip the panther intro. Choose **Create Project Brief** and **Create an account**. For the guest analyzer choose **Continue as demo guest**.
2. For local testing without SMTP, use synthetic email addresses. Read the latest verification code with `Get-Content backend/.local/latest-code.txt` from the repository root. Only one development code is displayed at a time. Never expose this directory or use this mailbox for real clients.
3. Name the workspace. Choose 7, 30 or 90 days for saved replies, or leave history off. **New project** takes a client name, email and original message. Use **Client questionnaire** to preview, adjust the industry, add questions and create a private link. Copy it before leaving the screen.
4. Open the link in a separate browser profile. Verify the invited email, answer questions, compare concepts and submit. On the freelancer side choose **Refresh** and open **Conversations**. Review the answers before applying them. Deleting a conversation clears the project review snapshot too. Separate design choices have their own delete control.
5. History off provides one collection within 24 hours. For zero response upload, select manual handoff when creating the link. The client copies answers directly. Changing retention revokes existing links. Original requests and client contact details remain until project or account deletion.

### Private hosting prerequisites

Use one HTTPS origin with a reverse proxy for /api or same-site HTTPS subdomains. Cross-site cookies are unsupported. Configure APP_ENV=production and exact FRONTEND_ORIGIN. Export DATABASE_URL (PostgreSQL), BRIEFREADY_KEY (a persistent Fernet key), SMTP_HOST, SMTP_FROM, SMTP_USER, SMTP_PASSWORD and optionally SMTP_PORT (465 for implicit TLS) in the backend process environment. Keep the key separate from backups. Run `python -m alembic upgrade head` from backend and schedule `python -m app.purge` regularly for expired records. Development uses SQLite and a generated key in backend/.local. Keep development on loopback. Conversation bodies, project text, snapshots and invitation forms are encrypted. Contact fields, titles and timestamps are readable in the database.

Discovery uses local TF-IDF cosine ranking and conditional rules across ten categories. Three original HTML layouts adapt the content and navigation. These previews are illustrative. No image generation, CLIP service or trained personalization model is connected. Google login is unavailable. The existing live analyzer still requires its own configured provider. Validate production email, PostgreSQL, recovery and hosting before inviting real clients.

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

For cloud inference see [Cloud setup and verification](CLOUD_SETUP.md). Start in backend and keep your existing .env private. Set LLM_MODE=live and LLM_PROVIDER=cloud after filling in the three private values. Remove any shell overrides left by a demo session and restart the API. Each unfinished task goes to Groq first. Cloudflare receives its data only on eligible failures or during a provider cooldown.

For optional local development only, set APP_ENV=development, LLM_PROVIDER=ollama and LLM_MODE=live with a local Ollama service and the tag in LLM_MODEL. The cloud path never starts or calls Ollama.

| Variable | Default | Use |
|---|---|---|
| LLM_MODE | demo | Explicit offline demo or live |
| LLM_PROVIDER | cloud | Backend model adapter |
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

React 19, TypeScript, Vite, Tailwind, Lucide and Zustand run in the browser. FastAPI, Pydantic, Uvicorn, Jinja2 and HTTPX run on the server. See [architecture, agent responsibilities, API contracts and verification notes](docs/architecture.md), [interactive API docs](http://127.0.0.1:8000/docs) and [OpenAPI](http://127.0.0.1:8000/openapi.json).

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

Playwright starts a separate demo API on port 8017 and frontend on port 5187. To check a separate production API origin in a fresh PowerShell terminal from frontend, set `$env:VITE_API_URL="http://127.0.0.1:8017/api"` and `$env:BRIEFREADY_PREVIEW="1"`, run `npm.cmd run build`, then `npm.cmd run e2e -- reply.spec.ts`. Close that terminal afterward. The test uses a local production preview and the demo backend.

## Hosting after approval

See [the cloud deployment guide](CLOUD_DEPLOYMENT_GUIDE.md) for production settings, failure testing and optional authorized inference. The supplied configuration targets a **hosted demo**. Render cannot reach Ollama on your laptop through its own loopback address. For hosted live mode follow CLOUD_SETUP.md and configure private server settings. Do not expose the local Ollama port.

1. After approval, make the reviewed code available on GitHub. Choose the intended Vercel project origin. Review plan availability and charges before provisioning anything.
2. On Render, use the root [Blueprint](render.yaml). It selects the backend directory, pinned Python version, demo mode and /api/health check. Enter the exact Vercel origin for FRONTEND_ORIGIN. Confirm the health endpoint returns ok and demo. Auto-deploy is off. See [Blueprint reference](https://render.com/docs/blueprint-spec) and [Python versions](https://render.com/docs/python-version).
3. On Vercel, import the frontend directory as the project root, select Node 24 and set VITE_API_URL to the HTTPS Render URL followed by /api. The [configuration](frontend/vercel.json) builds dist. [Vite settings are public at build time](https://vercel.com/docs/frameworks/frontend/vite). Rebuild after changing them.
4. If the actual Vercel origin differs, update FRONTEND_ORIGIN on Render and restart. Test the sample, review, copy and reply flow. Hosted platforms, cold starts, account plans and custom domains have not been tested.

## Privacy and limits

Use synthetic or redacted requests. The API receives complete project snapshots, including source history. Private workspaces store account and project data on the server. The freelancer sends invitation links manually. The app does not intentionally log request bodies or credentials. Browser extensions, clipboard history, server infrastructure and provider logs are outside its control. [Ollama describes local processing](https://docs.ollama.com/faq) and supports OLLAMA_NO_CLOUD=1 on the Ollama server. Hosted demo inputs still leave the browser for Render.

Matching words do not prove the interpretation. Ambiguous answers, informal phrasing and unusual page lists can be misunderstood. Review every decision. Prompt isolation reduces risk but is not an absolute guarantee. CORS is not authentication. Keep live use private. The local measurements and remaining limitations are in [architecture.md](docs/architecture.md#verification-record).
