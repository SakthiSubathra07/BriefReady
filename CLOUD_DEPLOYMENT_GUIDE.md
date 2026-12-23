> **Live migration update.** See [Cloud setup](CLOUD_SETUP.md) for the default live Groq and Cloudflare adapters. The generic hosted protocol below is an optional legacy mode. The deployment blueprint still starts in demo mode.

# BriefReady cloud deployment guide

**P1 · Readiness verified locally on 23 December 2026 · No publication performed**

The repository is prepared for a public sample and manual workflow after deployment. Live AI needs separate authorized infrastructure. No account, endpoint, billable resource or live URL was created. The steps involving hosting are for a future approved release.

## 1. Current architecture

React and TypeScript run in the browser. Zustand holds the active project, previous review, draft and staged replies in tab memory. The FastAPI backend validates each submitted snapshot. It uses the same three agents, sequential runner, Claim Guard, quote verifier, human review and Jinja2 brief builder. The seven API routes, statuses and Section 9 field names are unchanged.

| Dependency found | Deployment treatment |
|---|---|
| Vite serves localhost and proxies `/api` to port 8000 | Development only. A Vercel build now requires an explicit HTTPS API base. |
| Local Ollama uses loopback port 11434 | Available in development. Production excludes this adapter, even if the local provider default remains set. |
| Browser notices assumed every live call used local inference | Production displays Live mode and describes transmission through the backend. |
| Development CORS origin used port 5173 | Production validates explicit HTTPS origins. No wildcard. |
| Prompts, checklists and Jinja template load from disk | Relative to application modules. Ship the complete `backend/app` tree. No developer home directory or permanent disk is required. |
| Developer Python environment, installed Chrome and Node tools | Recreate dependencies from manifests. Chrome is needed for browser tests only. Never upload a virtual environment, test artifacts or local secrets. |
| Unauthenticated API and model processing | Public access can consume resources. CORS controls browser reads and does not prevent direct requests. Keep hosted inference disabled until usage controls and data handling are approved. |

## 2. Proposed cloud architecture

```mermaid
flowchart LR
  User[Browser and temporary state] -->|Load app| Site[Vercel static frontend]
  User -->|HTTPS JSON| API[Render FastAPI]
  API --> Review[Verification, human decisions and deterministic brief]
  API --> Runner[Three agents and sequential runner]
  Runner -->|Optional server-only HTTPS| Model[Authorized independent inference service]
```

The deployed browser calls the API directly. There is no developer laptop, tunnel, frontend secret, database or always-running local process in this design. The hosted demo makes no inference calls. The separate task endpoint is optional and has only been exercised with mock HTTP responses.

## 3. Frontend deployment requirements

After approval, select `frontend` as the Vercel project root. Choose [Node 24.x](https://vercel.com/docs/functions/runtimes/node-js/node-js-versions), matching the tested major version. Keep [vercel.json](frontend/vercel.json) with `npm ci`, `npm run build -- --mode vercel` and output `dist`. The custom build mode validates configuration even if Vercel system variables are unavailable.

Set `VITE_API_URL` to the assigned HTTPS backend origin followed by `/api`, for example `https://api.example.org/api`. This is an example domain. Use the real approved domain for each environment. Rebuild after changing it. Use no credentials, query strings or URL fragments. Vite variables exposed to browser code are public. See [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite).

The only page route is `/`. Review and draft views are state changes on this page. Refresh reloads the app and clears the project as designed. No wildcard rewrite is needed. A route that rewrites API requests to HTML would mask configuration errors. The plain local build defaults to relative `/api` and requires a same-origin API when served that way. Do not upload that build to a separate static host without configuring the API.

## 4. Backend deployment requirements

Use the root [render.yaml](render.yaml) with a Python web service rooted at `backend`. The Blueprint selects free compute, Python 3.12.14, production settings, demo mode and `/api/health`. Verify runtime availability during the first hosted build. [Python version selection](https://render.com/docs/python-version) and [Blueprint settings](https://render.com/docs/blueprint-spec) describe the platform behavior.

Enter the exact frontend HTTPS origin in `FRONTEND_ORIGIN`. Use the final domain without a page path. If a preview must be enabled, add only its specific approved origin. Finalize the origin after the site domain is known. Restart the API after changing it. An allowed preflight for POST with Content-Type must succeed, and an unrelated origin must receive no allow-origin header.

Auto-deploy is off on Render. Creating a hosted project or connecting a Git integration can still trigger an initial publication. Wait for authorization and review each platform's deployment controls before doing so.

## 5. Environment variable documentation

Use [backend/env.example](backend/env.example) and [frontend/env.example](frontend/env.example) for local setup. Only the API base belongs in the client build.

| Variable | Location | Meaning |
|---|---|---|
| `VITE_API_URL` | Frontend build | Local `/api` or public HTTPS base ending in `/api` |
| `APP_ENV` | Backend | `development` by default. Set `production` on Render to enforce HTTPS origins and exclude local inference. |
| `HOST`, `PORT` | Backend | Local `127.0.0.1` and `8000`. Render uses `0.0.0.0` and its assigned `PORT`. |
| `PYTHON_VERSION` | Render | Blueprint runtime pin `3.12.14` |
| `FRONTEND_ORIGIN` | Backend | Comma-separated exact origins, local default `http://localhost:5173`. Required explicitly for production. |
| `LLM_MODE` | Backend | `demo` accepts the sample and numbered replies. `live` invokes only configured eligible adapters. Manual start is available in either mode. |
| `LLM_PROVIDER` | Backend | `ollama` for development, `hosted` for the optional generic task protocol. Without an eligible production adapter, live tasks report unavailability. |
| `LLM_MODEL` | Local backend | `gemma4:e4b` for Ollama. Hosted model selection belongs to the independent service. |
| `INFERENCE_URL` | Backend secret settings | Empty by default. Exact approved HTTPS task URL. Never put a token in its URL. |
| `LLM_API_KEY` | Backend secret settings | Empty by default. Only for the authorized task endpoint. No local Ollama or demo key required. |
| `MAX_REQUEST_LENGTH` | Backend | 5,000 characters by default. Separate 2 MiB POST limit. |
| `LLM_TIMEOUT_SECONDS` | Backend | 150 seconds per attempt by default, capped by the request's remaining inference budget. |
| `BRIEFREADY_PREVIEW` | Local test shell only | Set to `1` to permit a local HTTP loopback preview outside Vercel. |

## 6. Laptop-independent operation requirements

**Future acceptance test.** From another device on an independent connection, turn the developer laptop off. Load the published root, check the HTTPS health URL, review the sample and copy a draft. Start a separate manual request. For approved live mode, use synthetic inputs to verify extraction, gap analysis, replies and a partial failure. Inspect browser requests for any local target. No hosted test has happened yet.

| Scenario | Expected behavior | Current evidence | Remaining limit and recommendation |
|---|---|---|---|
| Laptop off | Public frontend and API work | Local production configuration excludes loopback inference | Requires real hosting and the separate-device test |
| Local model unavailable | No dependency on it in production | Production adapter selection and disabled-inference startup tested | Development live analysis still needs Ollama or a configured service |
| Backend temporarily unavailable | Keep user input, retry health, keep existing draft | Browser reconnection and outage tests passed | Server review and generation must wait. Reconnect and retry explicitly. |
| Cold start | Explain waiting and allow typing | Health allows 20 seconds per attempt, plus up to three automatic retries after 1, 2 and 4 seconds for retryable errors | About 87 seconds if each request times out. Fast failures can exhaust retries sooner. Use Reconnect. |
| Invalid response | Reject invalid state, show an error | HTML and malformed successful JSON tested | Check API URL and response format. Permanent contract errors require correction. |
| Network interruption | No automatic POST replay | Browser abort test retained the original request | Remote processing might have finished. Review state before manually retrying. |
| Refresh | Reload root reliably | Chrome tested the root and blank new workspace | Copy drafts before refresh. Memory-only state cannot survive reload. |
| Partial processing failure | Retain verified extraction and show checklist warnings | Offline sequential tests cover failed gap analysis | A lost server response before delivery cannot resume mid-stage. |
| Inference unavailable during manual work | Use manual add, edit, review and brief tools | Local live-mode API and Chrome manual paths tested | Manual notes retain their unconfirmed label. Backend must remain reachable. |

## 7. Startup configuration

From `backend`, install the pinned dependencies and start the same entry point as Render.

```powershell
python -m pip install -r requirements.txt
python -m pip check
python -m app.start
```

Use an isolated Python 3.12 environment. The launcher reads host and port, disables access logging and runs one Uvicorn worker. The [Render port guidance](https://render.com/docs/web-services) requires public binding to the assigned port. Missing production origin or invalid port fails startup with configuration field names. An unavailable model does not block startup. `GET /api/health` returns `status` and `mode`, plus the request limit header. This proves the API responds. It makes no inference call.

## 8. Security checklist

- Keep .env files, keys, local hosting metadata, logs and test artifacts out of Git. Use server-managed secrets. Never paste a real secret into chat or a sample.
- Review the exact HTTPS destination before enabling hosted inference. Confirm access authorization, retention policy and who can submit requests. Deployment operators control DNS and network policy. URL checks alone cannot establish trust.
- Keep sensitive data out of prompts and project examples. The API receives full project snapshots. Inference tasks can contain original text and relevant prior decisions. Static hosting does not make the workflow local to the browser.
- API responses use no-store and omit sensitive configuration. The app uses aggregate timings and counts. Disable verbose HTTP tracing and check host logs separately. Avoid recording request bodies, screenshots or clipboard history with confidential content.
- Use a synthetic marker to check for leaks in production bundles, logs and errors. Pattern scanning cannot guarantee absence of every secret. Rotate any exposed secret through the authorized operator.
- Before public live inference, evaluate access controls, abuse limits, concurrency, budgets and accidental sharing. No account system or per-user quota was added.

## 9. Testing instructions

Use only synthetic requests. In the activated backend virtual environment run `python -m pytest -q` and `ruff check .`. In `frontend` run `npm ci` in a clean checkout, then `npm run typecheck`, `npm run lint`, `npm run test`, `npm run build` and `npm run e2e`. Chrome tests start their own demo servers. Leave local ports 5173 and 8000 free.

For a separate-origin production preview, run these from `frontend` in a temporary PowerShell session.

```powershell
$env:BRIEFREADY_PREVIEW = "1"
$env:VITE_API_URL = "http://127.0.0.1:8000/api"
npm.cmd run build
npm.cmd run e2e -- demo.spec.ts deployment.spec.ts review.spec.ts reply.spec.ts recovery.spec.ts
```

The preview deliberately uses a local test API. Rebuild before distributing any artifacts. In a fresh shell, test the deployment build without publishing.

```powershell
$env:VITE_API_URL = "https://api.example.org/api"
npm.cmd run build -- --mode vercel
```

This example domain is only a build fixture. The Vercel build should reject an unset address, a relative `/api`, HTTP and loopback destinations.

### Local verification record

- Clean installs succeeded from the npm lockfile and Python requirements. Pip reported no dependency conflicts. npm warned that the pinned ESLint 9 release is unsupported. A major tooling change was left out of this phase.
- 125 backend, 24 frontend unit and 16 Chrome tests passed, including the original 126. Eight of the browser tests also passed against a separate-origin production preview. TypeScript, ESLint, Ruff and production builds passed.
- Clean Vercel-mode build with a synthetic HTTPS base took 4.45 seconds in Vite. Gzip sizes were 80.71 kB JavaScript, 3.60 kB CSS and 0.28 kB HTML. One local 360-pixel Chrome preview reload reported 32 ms through loadEventEnd. This is a warm local navigation, excluding subsequent API readiness.
- A clean Windows Python 3.12.14 process with production settings, disabled inference and a synthetic HTTPS origin reached health in 2.25 seconds on the worker measurement run. Twenty sequential loopback calls per route gave medians of 5.13 ms for health and 15.66 ms for a one-note brief. The API worker used about 65 MiB peak working set and 1.61 cumulative CPU seconds during this short run. No model ran in the API.
- The probe allowed the configured origin, rejected an unlisted preflight, returned a controlled 503 on live extraction and completed manual review and rendering. Captured startup and request output contained no synthetic client marker. These observations do not predict hosted throughput, actual cold starts, Linux build success or concurrent load.

## 10. Troubleshooting guide

| Symptom | Check |
|---|---|
| Build rejects the address | Use a canonical HTTPS origin plus `/api`. Rebuild the frontend. Do not include a key, extra path, query or fragment. |
| Site loads but API is unreachable | Check the health URL directly, the browser network destination and the CORS origin. Allow for a sleeping service. |
| HTML appears in an API reply | Verify that the host is the API. Check for a startup page, redirect or static-site rewrite. |
| Render fails before health | Confirm Python version, root directory, installed packages, bundled prompt files, exact frontend origin and port. |
| Health says live but analysis fails | Check provider selection and the independent task endpoint through the authorized operator. Use Continue manually in the meantime. |
| Demo rejects a custom message | Load the supplied sample for simulated extraction or choose Continue manually for your own text. |
| Draft disappeared after refresh | Tab memory was cleared. There is no persistent server copy or automatic recovery after reload. |

## 11. Expected free-tier limitations

Official documentation reviewed 23 December 2026. Recheck terms, eligibility, available quotas and spending settings before any launch.

- [Vercel pricing](https://vercel.com/pricing) limits Hobby to personal, non-commercial use. [Hobby limits](https://vercel.com/docs/plans/hobby) include 100 GB of fast data transfer. Features can become unavailable after limits are reached. Confirm that the intended project use qualifies.
- [Render Free](https://render.com/docs/free) describes sleep after 15 idle minutes, about one minute to wake and 750 monthly free instance hours shared by the workspace. Free web services have ephemeral disks. Build minutes and bandwidth have separate limits. Overage billing or suspension can apply depending on account settings. Verify that paid overages are disabled before provisioning. Render advises against relying on free instances for production.
- [Render compute plans](https://render.com/docs/compute-plans) list 0.1 CPU and 512 MB for free web compute. Keep model execution separate. Test concurrency and latency on the selected host. The local worker measurement is not a capacity guarantee.

The lowest-cost candidate is an eligible static Hobby site plus a Free API in demo/manual mode. Free hosting does not guarantee uptime, continuous availability or free AI capacity. No paid upgrade or artificial keep-awake traffic is part of this plan.

## 12. Remaining inference infrastructure requirements

The optional `hosted` adapter defines a BriefReady task protocol. It is provider-neutral and needs an independently hosted service that supports this protocol. It cannot automatically use an arbitrary model URL. No service was provisioned or contacted.

1. Obtain explicit approval for the destination, intended users, submitted data, usage limits and costs. Keep secrets with the server operator.
2. The backend sends an HTTPS POST with a server-only bearer credential and JSON fields `task`, `instructions`, `input` and `schema`. Task names are `Extraction`, `Corrections`, `Findings` and `Matches`. Input carries the original text and relevant task context. The service selects the authorized model.
3. Return the exact schema object as application/json without a wrapper. The adapter rejects redirects, oversized responses and reflected configuration. The shared parser and evidence checks still apply. No model may approve a change.
4. Only after authorization, supply `INFERENCE_URL` and `LLM_API_KEY` in server settings, select `LLM_PROVIDER=hosted` and `LLM_MODE=live`, then restart. The existing sequential runner remains in place. The generic hosted adapter selects one endpoint. The cloud provider mode supports sequential fallback.
5. Qualify the real service with synthetic data, including multilingual requests, conflicts, unavailable inference, privacy review, latency and recovery. Confirm the browser never receives the bearer value. The hosted service, its data retention, capacity, uptime and cost remain unverified.
