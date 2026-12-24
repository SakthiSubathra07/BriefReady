# BriefReady cloud setup

This copy is based on ShreyaSingh0210/BreifReady at cbb8e236bab8833681ab00f9ba27b354b8028e51. Extract it into a fresh folder. Keep uncommitted work in your existing checkout safe. The included frontend is unchanged. No keys or local models are bundled.

## Windows setup

Use Python 3.13 and Node 22.12+ or a compatible newer Node release. Open PowerShell in the extracted project folder.

```powershell
Set-Location backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad.exe .env
```

In backend/.env fill GROQ_API_KEY, CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID. Use the Cloudflare account ID from Workers AI, a 32-character hexadecimal identifier. Use a scoped Workers AI token. Set LLM_MODE=live and LLM_PROVIDER=cloud. When upgrading an existing file replace LLM_PROVIDER=ollama and merge missing settings from .env.example. Keep the two model IDs from the sample. The legacy LLM_MODEL is ignored in cloud mode. Environment variables take precedence over the file. Use a fresh terminal if a previous session set demo mode.

Keep credentials out of Git, client code, logs and screenshots. Only send data approved for processing by both providers. Start with synthetic inputs. The default demo remains available without keys. A hosted model still needs a running backend.

## Verify and start

Run from backend. The first two commands use mocked responses. The two smoke commands each send a synthetic bakery website extraction to the selected service using its own credentials and may consume quota. Each checks the schema and a literal source quote. No fallback runs during a smoke test. A missing configuration or denied request requires checking that provider's access and settings.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest tests/test_cloud.py tests/test_sequential.py -v
.\.venv\Scripts\python.exe -m app.smoke groq
.\.venv\Scripts\python.exe -m app.smoke cloudflare
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

In another PowerShell terminal at the project root run

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open http://localhost:5173 and confirm http://127.0.0.1:8000/api/health reports live. Health only checks the API. Leave Ollama stopped. Try “I need a bakery website with a menu. Budget $500. No online payments.” Review the original quotes, confirm the budget and submit “Change the budget to $900.” Check the proposed change before approval. Real model quality varies. Run the mocked pipeline test to reproduce a quota failure without exhausting your allowance.

## How recovery works

The existing Sequential runner shares a request deadline across extraction, quote repairs, gap analysis and reply operations. Each operation uses the same immutable prompt, schema and JSON payload on failover. The approved project stays in the app. Both providers receive only the relevant operation. A failed later stage keeps prior verified results where the existing workflow supports partial recovery.

Groq uses openai/gpt-oss-120b with JSON object mode and low reasoning effort. Cloudflare uses @cf/google/gemma-4-26b-a4b-it with schema instructions. Both use non-streaming chat completions and the same strict local validator. Explicit refusals, access failures and invalid requests stop the chain. Timeouts, connection failures, 5xx, recognized throttling and malformed output allow sequential recovery. Only a failed connection setup gets one jittered retry. Cooldowns grow exponentially and respect Retry-After. Cloudflare daily limit code 3036 waits until the UTC reset. For missing reset headers the next eligible request probes after cooldown. No paid plan is selected by the code. Verify your existing account billing settings and quotas independently.

The template sets three concurrent operations per provider, 30 seconds initial cooldown, a 150 second per-attempt cap and a 290 second request budget. The runner reserves time for fallback. Concurrency, cooldowns and coalescing of identical in-flight tasks apply within a single backend process. A restart clears them. Completed responses are not cached. A remote service may finish a request after a local timeout. Plain-text refusal detection is best effort. Refreshing the browser still clears the workspace.

Enable the briefready.metrics logger at INFO to inspect provider, model, elapsed time, outcomes, connection retries, reported token counts and per-request fallback counters. Keep verbose HTTP tracing disabled. Provider retention and any external infrastructure logs are separate.

## Deployment and extension

For laptop-independent use, host the API and frontend. Configure the backend secrets through server settings, APP_ENV=production, LLM_MODE=live, LLM_PROVIDER=cloud and the exact HTTPS FRONTEND_ORIGIN. Set VITE_API_URL to the HTTPS backend URL ending in /api before building the frontend. The included Render blueprint stays in demo mode. Protect a public deployment with access controls and usage limits first. CORS alone cannot protect the provider budget. No database, public hosting or deployment is included.

For another provider implement Adapter.complete in backend/app/services, add protected settings in config.py, register it in hosted.configured_adapters and extend the provider choices. Check request fields, refusal handling, quotas and error semantics against its docs. Test a mocked transport and a separate opt-in smoke test before adding it to the sequence.

## Reference links

- [Groq model](https://console.groq.com/docs/model/openai/gpt-oss-120b), [structured output](https://console.groq.com/docs/structured-outputs), [limits](https://console.groq.com/docs/rate-limits)
- [Cloudflare model](https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/), [chat API](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/), [errors](https://developers.cloudflare.com/workers-ai/platform/errors/), [pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/)
