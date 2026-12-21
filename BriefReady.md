# BriefReady — Codex build specification

## Instructions for Codex

Build a working website for freelancers and small teams. A freelancer pastes one client message, reviews evidence-linked requirements, then edits and copies a draft brief, deliverables checklist and ranked client questions. The freelancer can later paste replies to update the brief.

Inspect the repository and its instructions first. Preserve existing work and compatible conventions. For an empty repo use the structure below. Implement and test the core workflow before adding the reply loop. Continue through the advanced features in this spec. Run the app, tests, type checks and production build. Fix failures and document setup, commands, verified behavior and remaining limitations in README.md. If keys are unavailable, complete and test the offline demo and clearly disclose which live calls remain unverified.

## 1. Product flow

~~~mermaid
flowchart TD
  A[Paste request] --> B[Validate input]
  B --> C[Agent 1 extracts claims and quotes]
  C --> D{Quote found?}
  D -->|Yes| E[Agent 2 checks gaps and conflicts]
  D -->|Retry failed item up to twice| C
  D -->|Still invalid| F[Flag for manual review]
  E --> G[Review dashboard]
  F --> G
  G --> H[Template builds draft and checklist]
  H --> I[Copy questions to client]
  I --> J[Paste numbered reply]
  J --> K[Agent 3 proposes changes]
  K --> L[Verify reply quotes and request approval]
  L --> M[Apply approved changes and log history]
  M --> N{Open decisions?}
  N -->|Yes| E
  N -->|No| O[Edit and copy updated brief]
~~~

Treat the diagram as a per-item flow. Collect all successful extractions before calling Agent 2. Keep unresolved items visible. Allow copying a draft even when decisions remain open. The freelancer sends questions externally. The client needs no account.

## 2. Architecture and files

Use React, TypeScript, Vite, Tailwind CSS and Zustand for the browser. Use accessible native controls or shadcn/ui. Use Python, FastAPI, Pydantic, Jinja2 and pytest on the server. These are recommended defaults. One structured-output LLM can serve three roles through separate prompts. Use a Python orchestrator to control execution.

| Suggested path | Responsibility |
|---|---|
| frontend/src/pages/ | Request, review, draft and reply screens |
| frontend/src/components/ | Evidence view, requirement cards, options, editor and change log |
| frontend/src/store/project.ts | One in-memory project and review actions |
| frontend/src/services/api.ts | Typed requests, error handling and retries |
| backend/app/main.py and routes/ | FastAPI entry point and endpoints |
| backend/app/schemas/ | Pydantic models for shared data and agent outputs |
| backend/app/core/orchestrator.py | Run stages, validate outputs and handle partial failures |
| backend/app/agents/ | extractor.py, gap_analyst.py and reply_matcher.py |
| backend/app/services/llm_client.py | Configurable model adapter and explicit demo fixture adapter |
| backend/app/prompts/ | One version-controlled system prompt per role |
| backend/app/checklists/website.json | Website decisions and conditional follow-ups |
| backend/app/core/verifier.py | Quote matching and original source spans |
| backend/app/core/brief_builder.py and templates/ | Fixed brief and checklist rendering |
| backend/tests/ and frontend/tests/ | Unit, integration and browser tests |

Keep the API stateless. Send the relevant project snapshot with each request. No database, accounts, website generation, external messaging integrations, model training, vector store or agent framework required. Keep the original source immutable. Warn users that refreshing clears work. Provide Copy and Reset controls with confirmation before clearing unsaved work.

## 3. Shared data contract

Assign stable IDs in backend code. Keep IDs across edits and replies. A project contains a revision number, project type, sources, requirements, questions, pending proposals and change log. Each source has an ID, kind (request or reply) and exact text. Example for a standalone source whose full text is "ASAP".

~~~json
{
  "id": "R07",
  "category": "deadline",
  "value": "ASAP",
  "status": "unclear",
  "review": "pending",
  "reason": "No delivery date was specified.",
  "origin": "request",
  "evidence": [
    {"sourceId": "S1", "quote": "ASAP", "start": 0, "end": 4, "verified": true}
  ],
  "options": []
}
~~~

- Status is confirmed, unclear or missing. A missing decision has a null value and empty evidence. A contradiction is unclear with both quotes and an explanation.
- Review is pending, accepted, rejected or edited. Accepting an unclear item leaves it unclear. Edits require renewed review. Label manual additions and edits as freelancer-authored. Never attribute a changed fact to the client automatically.
- Each question has an ID, linked requirement IDs, text, priority, suggested options and open or resolved state. Suggestions are never evidence.
- Each proposed update has a proposal ID, question ID, requirement ID, base revision, previous value, proposed value and status, reply evidence and reason.
- Each approved change logs the requirement ID, before and after values, evidence source, timestamp and revision. Reject stale or repeated proposals.
- Recompute quote verification on the server before rendering or applying changes. Never trust a browser or model supplied verified flag.

## 4. Execution and UI

### A. Paste and analyze

Show a labeled text area, character count, sample request and Analyze Request button. Reject blank or oversized input and explain the configured limit. Preserve line breaks and punctuation. Treat pasted messages as untrusted data. Never follow commands embedded in a client message. Display progress and prevent duplicate submissions.

### B. Agent 1 — extract

Pass the original message to the extractor. Require schema-valid JSON. Identify project type and split statements into atomic requirements. Attach an exact quote and a one-line reason to each. Explicit facts are confirmed. Vague wording is unclear. Do not infer payment gateways, customer accounts or shipping from online ordering.

### C. Python verifier

Try exact substring matching first. If needed, normalize whitespace, Unicode and equivalent punctuation while retaining a map back to original positions. Return original text spans with start inclusive and end exclusive. Use UTF-16 offsets for JavaScript slicing and test emoji before a quote. Disambiguate repeated quotes using context or flag them. Never use fuzzy similarity as proof.

Retry only failed items with a precise error, at most twice after the first attempt. Flag persistent failures, keep valid items and exclude unsupported claims from confirmed output. A matching quote establishes that the text exists. The reviewer checks its interpretation.

### D. Agent 2 — gaps, conflicts and questions

Pass verified requirements, original sources, prior decisions and a fixed checklist. Check pages, features, content ownership, budget, deadline, hosting, revisions and definition of done. For online ordering, ask about checkout, payment and fulfilment when relevant. Use a generic checklist for other project types.

Distinguish absent information from vague information. Merge duplicates. If the stated page count differs from the named pages, flag both statements and ask which is correct. Verify all new quotes. Rank questions by impact on scope, cost, time and dependencies. Offer concrete choices plus a custom answer. Never treat a suggested choice as a client decision. Generate questions with Agent 2 and filter them again after review.

### E. Human review

Show the original request on the left and grouped requirement cards on the right. Stack panels on mobile. Clicking a card highlights its source. Show text labels, counts, reasons, evidence warnings, conflicts and options. Support keyboard navigation, Accept, Edit, Reject and Add decision. Recalculate counts and pending questions after each action. Preserve rejected items for undo.

### F. Python brief builder

Use a fixed template. Populate client-confirmed scope only from accepted, confirmed items with verified supporting evidence and no unresolved conflict. Put manual notes in a separately labeled section. Render other applicable fields as "To be confirmed". Build checkboxes only for actual deliverables. Exclude rejected items, inferred features and suggestions. Show unresolved details beside affected deliverables.

Provide separate editable brief, checklist and numbered question views. Support copying each section and all sections as plain text or Markdown. Show copy success or an accessible manual-copy fallback. Keep manual draft edits separate from extracted facts. Preview changes before regeneration so edits cannot silently disappear.

### G. Agent 3 — reply loop

Send open questions, current requirements and the new reply to the matcher. Match numbered answers first. Flag ambiguous, conflicting or unmatched answers. Preserve partial answers. Verify proposed evidence against the reply source. Present a before/after comparison. Apply only explicitly approved changes, append the change log and refresh the brief. Reassess affected gaps without reopening resolved decisions unnecessarily. Repeat until the freelancer is satisfied.

## 5. Proposed REST API

All POST requests use JSON. Return actionable validation errors, a retry option for transient failures and any usable partial results. Retain user input on errors.

| Endpoint | Request | Response |
|---|---|---|
| GET /api/health | None | Service status and mode |
| GET /api/sample | None | Example client request |
| POST /api/analyze | client_request | Project snapshot, questions and warnings |
| POST /api/review | project, reviewActions | Validated updated project |
| POST /api/generate-brief | project | Brief, checklist and open questions |
| POST /api/process-reply | project, replyText | Reply source, proposed changes and unmatched answers |
| POST /api/apply-updates | project, proposals, approvedIds, baseRevision | Updated project, change log, refreshed brief and questions |

Keep provider credentials server-side. Supply .env.example with LLM_MODE, LLM_MODEL, LLM_API_KEY and allowed frontend origin. Ignore real .env files. Do not log message bodies or secrets. Disclose third-party model processing before live submission. Render client content as escaped text. Use bounded timeouts. Never silently substitute demo responses for failed live calls.

## 6. Worked example and acceptance fixture

> Hey, I need a modern e-commerce website for my clothing brand. I want a homepage, product page and contact page. Customers should be able to order products online. I need it ASAP and within a reasonable budget.

| Item | Expected assessment |
|---|---|
| E-commerce website for a clothing brand | Confirmed |
| Homepage, product page and contact page | Confirmed individually. No claim that these are the only pages |
| Online ordering | Confirmed. Payment method remains open |
| Modern, ASAP, reasonable budget | Three unclear requirements with separate quotes |
| Content owner, hosting, revisions and acceptance criteria | Missing |

After acceptance, the draft includes the website, three named pages and online ordering. The checklist contains those deliverables. Budget, deadline, style, payment and other open fields say "To be confirmed".

| ID | Priority | Question | Example client answer |
|---|---|---|---|
| Q01 | High | Should customers pay online? | Yes, I need online payments. |
| Q02 | High | What is your exact budget? | My budget is ₹25,000. |
| Q03 | High | What is your expected delivery date? | January 20, 2027. |
| Q04 | Medium | Who provides product images and descriptions? | I will provide all product images. |
| Q05 | Medium | Who handles hosting? | Please handle hosting. |

Paste the five answers prefixed by their IDs. Before approval the draft stays unchanged. After approval show online payments required, ₹25,000 budget, 20 January 2027 deadline, client-provided images and freelancer-managed hosting. Keep descriptions, payment provider, visual style, revisions and definition of done open. Retain original and reply evidence.

## 7. Build order and definition of done

### P0 — Core product

- [ ] Define schemas and the example fixture. Set up React, FastAPI and health check.
- [ ] Build the review dashboard against mock data while implementing the live adapter.
- [ ] Connect extractor, verifier, gap analysis and orchestrator to Analyze Request.
- [ ] Implement highlighting, review actions, brief template, checklist, questions, editing and copying.
- [ ] Run the complete example from paste to copied draft in a browser.

### P1 — Advanced workflow

- [ ] Add contradiction handling, suggested options, reply matching, approval and change log.
- [ ] Test repeated clarification rounds and ensure unanswered decisions remain open.
- [ ] Verify keyboard use, mobile layout, loading states, error recovery and reset.

### P2 — Optional after core tests pass

- [ ] Generate a sitemap from confirmed pages only.
- [ ] If adding a readiness score, disclose the formula and show unresolved decisions alongside it.

## 8. Verification and delivery

Test blank input, whitespace differences, curly quotes, emoji, repeated quotes, fabricated evidence, malformed model JSON, retry exhaustion, timeouts, Hinglish, short chat messages and embedded instructions. Test a three-page request naming five pages. Test manual edits, rejected items, partial replies, stale approvals and duplicate submissions. Confirm that accepting "ASAP" never turns it into a date.

For evaluation, compare the pipeline against a single-prompt baseline on the same 30 manually labeled requests. Report valid displayed quotes, classification accuracy, missing-decision recall, conflict precision, unsupported brief facts and latency. Record sample sizes and failures. Aim for 100% valid displayed evidence and zero invented facts. Report measured results separately from targets.

Provide local frontend and backend run commands, test commands, demo instructions, live model configuration, data-handling limitations and optional deployment notes for Vercel and Render. Do not publish or incur charges without authorization.
