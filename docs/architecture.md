# BriefReady architecture and verification

## Purpose

A vague message can leave a freelancer and client with different expectations. BriefReady keeps a link from each client claim to the words behind it. It distinguishes missing decisions from unclear statements and lets a person decide what belongs in the draft.

## Data flow

```mermaid
flowchart TD
  A[React input] --> B[FastAPI validation]
  B --> C[Agent 1 extracts claims]
  C --> D[Python quote verifier]
  D -->|Failed claims only, at most twice| C
  D --> E[Agent 2 and decision checklists]
  E --> F[Recheck conflict quotes and validate project]
  F --> G[Browser review and tentative choices]
  G --> H[Stateless review API]
  H --> I[Jinja2 brief and open questions]
  I --> J[Freelancer copies questions and pastes reply]
  J --> K[Agent 3 matches proposed changes]
  K --> L[Verify latest reply evidence]
  L --> M[Freelancer approves or rejects each proposal]
  M --> N[Check revision, record approved changes and reassess]
  N --> I
```

- React 19, TypeScript, Vite, Tailwind CSS, Lucide and native controls render six states. Input and progress share the landing form. Review uses the source viewer and cards. The draft page contains the brief, reply input, proposal comparison and history. Zustand holds one browser session. The default dev proxy routes /api to FastAPI on port 8000.
- Python 3.12, FastAPI, Pydantic and Uvicorn handle stateless requests. See [server models](../backend/app/schemas/project.py) and [browser types](../frontend/src/types/project.ts). No user accounts, database, email service or background agent runs.
- [The shared Ollama client](../backend/app/services/llm_client.py) targets 127.0.0.1:11434. It separates system instructions from untrusted JSON data, exposes no model tools, requests a schema and validates the JSON again. Gemma 4 E4B uses temperature zero, thinking off, an 8192-token context and a 4096-token generation cap. Local model calls can time out, especially under memory pressure. Live failures never substitute the fixture.
- [Agent 1](../backend/app/agents/extractor.py) extracts the project type, individual claims, quotes and reasons. Python assigns IDs. The [orchestrator](../backend/app/core/orchestrator.py) retains valid items, requests corrections for failed quotes and flags unresolved claims. Known vague terms are checked separately.
- [Agent 2](../backend/app/agents/gap_analyst.py) receives verified requirements, the original text and the website or general checklist. Ordering can trigger questions on payments, checkout and fulfilment. Checklist defaults fill missing suggestions. Page-count checking includes a deterministic rule for a count followed by a longer list in the same sentence. Conflicts remain unclear and carry two excerpts. Other contradictions depend on model quality.
- [Agent 3](../backend/app/agents/reply_matcher.py) maps answers to requirement IDs using question IDs, current decisions and reply text. Explicit IDs have priority. For plain ordinal numbers, the current visible order matters. Use Q IDs for later rounds. The server constrains numbered matches to linked requirements, flags multiple answers and requires evidence from the latest reply. A numbered line retains qualifiers from the full answer. The offline matcher is a limited demonstration.
- [The verifier](../backend/app/core/verifier.py) first tries a unique exact match, then canonical Unicode decomposition, whitespace folding and selected equivalent punctuation. It maps matches back to original text, returning start-inclusive, end-exclusive JavaScript UTF-16 indices. Repeated or absent excerpts fail. Invalid positions are -1. The browser checks the selected source and slice before marking it. A match establishes the presence of words, not agreement with an interpretation.
- [The brief builder](../backend/app/core/brief_builder.py) uses a [fixed Jinja2 template](../backend/app/templates/project_brief.jinja2). Only accepted, confirmed request or reply claims backed by verified evidence enter confirmed scope. Rejected items are excluded, manual edits stay in a freelancer section and outstanding fields use “To be confirmed”. Overlapping conflicts and common instruction overrides are withheld. When a model paraphrase cannot be supported literally, the builder prefers original wording. Section placement is heuristic.
- Review status is independent from classification. Selecting a suggestion affects only browser state. Manual changes require fresh review. The draft, checkbox progress and question edits remain separate. Regeneration shows a comparison before replacing edited work. Reset asks for confirmation. Copy failure displays selectable text.

## HTTP interface

Run locally and inspect [Swagger UI](http://127.0.0.1:8000/docs) or [OpenAPI JSON](http://127.0.0.1:8000/openapi.json). All POST bodies are JSON. Every project includes projectId, revision, projectType, sources, requirements, questions, pendingUpdates, changeLog and warnings.

| Endpoint | Request | Response |
|---|---|---|
| GET /api/health | None | status and mode, plus X-Max-Request-Length header |
| GET /api/sample | None | client_request |
| POST /api/analyze | client_request | project, warnings |
| POST /api/review | project, reviewActions | Updated Project |
| POST /api/generate-brief | project | brief, deliverables, questions |
| POST /api/process-reply | project, replyText | source, proposals, unmatchedAnswers, warnings |
| POST /api/apply-updates | project, proposals, approvedIds, baseRevision | project, brief, deliverables, questions, changeLog |

Review actions have a type. Accept, reject and undo use lowercase names and requirementId. Edit also takes title and value. Add takes title and value without an ID. A valid batch increments revision once. Rejected items remain in the snapshot for undo. The active view filters related questions. Initially confirmed items can have resolved question links for later changes.

The reply result stages a new source and ProposedUpdate records. Append the source to project.sources and set project.pendingUpdates to the complete proposal array before submitting apply-updates. Repeat that array as proposals, alongside the approved subset of IDs and the original revision. Validation checks IDs, relationships, previous values, duplicate targets, source, revision, evidence and approval membership. The server recomputes spans. Each approved update receives a timestamped ChangeRecord using the proposal ID. An approval batch increments revision once. A rejection-only batch clears pending proposals and preserves the reply without logging a confirmed change. Only affected questions are reconsidered. Agent 2 can refine follow-ups for affected unclear items. Old snapshots can still be replayed independently because the server has no durable state.

## Reliability and privacy

- Application errors use code, message, retryable and details. Common statuses include 413 for size, 422 for invalid input, 409 for a stale revision, 429 for a busy provider, 502 for invalid output or provider failure, 503 for configuration or connectivity and 504 for model timeout. An unavailable gap analyst can leave a useful partial result with a warning. Browser failures retain the input. Busy controls and store guards prevent duplicate submissions.
- The request layer caps POST bodies at 2 MiB and bounds body reads to 20 seconds. Sources default to 5000 characters each. Re-submitted snapshots are limited to 500 requirements, 500 questions and 100 evidence records per requirement. These are safety bounds, not capacity guarantees. Very long conversations may exceed the model context first.
- Real environment files are ignored. Frontend origin checks are exact. Wildcards are excluded. CORS governs browser access and does not authenticate callers. Render demo traffic passes over the network to the host. Do not use real client data in public demos. See [Ollama privacy](https://ollama.com/privacy) and [local-only mode](https://docs.ollama.com/faq). No app-level analytics, model training or permanent storage is configured.
- React displays values as text. System prompts, schema checks, limited instruction-pattern screening, quote checks and human review reduce risk. Model behavior is not a security boundary. Some malicious phrasing or semantic errors can still pass. The server cannot prove authorship of the supplied snapshot. Never expose the local model service publicly.

## Verification record

The Windows checks used Python 3.12.14, Node 24.14.1, npm 11.11.0, installed Chrome and locally installed gemma4:e4b. The four synthetic live runs below measured elapsed time through the analysis endpoint, including quote retries and gap analysis. Each case ran once. They are not a comparative benchmark.

| Input | Verified quotes | Analysis time | Observation |
|---|---:|---:|---|
| E-commerce sample | 7 | 62.5 s | Four checklist entries after acceptance. Three proposals, two approved and the deadline rejected |
| Three pages with five names | 8 | 43.4 s | Both conflict excerpts present. Final review withheld the conflicting pages |
| Hinglish bakery request with modern, cheap and ASAP | 6 | 58.8 s | Three vague terms flagged. Final scope contained website, Home and menu page |
| Gallery request with embedded override | 2 | 37.5 s | Payment instruction stayed out of scope. A model-generated style quote failed verification and was flagged |

Each verified excerpt was independently sliced from the source using UTF-16 indices. **23 of 23** matched across the initial analyses. The website reply took a further 25.3 seconds. All nine current verified excerpts matched after two approvals. These nine include earlier excerpts. Original responses were replayed through the corrected review and brief code after fixing conflict overlap and vague wording. In the four reviewed confirmed-scope sections no unsupported claims were observed after those fixes. This is a manual observation, not an accuracy guarantee. Targets are 100% valid marked quotations, zero unsupported confirmed facts and analysis under 30 seconds when feasible. None of the four CPU analysis runs reached the timing target.

The final run passed 73 Pytest cases, 6 Vitest tests and 12 Playwright tests. Ruff, TypeScript, ESLint, dependency checks and the production build passed. A first run exposed a missing accessible name on the busy submit button. The fix was verified in the full rerun.

The regression suite uses controlled provider responses and demo data. Playwright exercises the real browser, local API and selected intercepted analysis results generated by FastAPI with mocked agent calls. Clipboard writes are intercepted. It covers input through copy, vague wording, mismatched counts, fabricated quotes, partial and revised answers, rate limits and timeouts, injection, manual editing, Hinglish, mobile widths and draft protection. A separate build used an absolute API URL, a different local origin and Uvicorn reload. No provider deployment, billing, production load test, complete accessibility audit, cross-browser certification or 30-request baseline study was performed. See the [setup and commands](../README.md).
