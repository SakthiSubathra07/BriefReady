# BriefReady architecture upgrade

**Decision requested · Planning only · Baseline `66368cc`**

Keep the three agents and the current review workflow. First make every proposed change safe to accept or decline, even when the model gives a convincing but incorrect answer. Keep the last good project usable while a new operation is in progress. Then add the tools that help a freelancer spot omissions and scope changes.

Sections 1–3 describe repository evidence and risks. Sections 4–14 describe proposed behavior and future files. Section 15 lists limits and assumptions. No upgrade described here has been implemented.

## 1. Current implementation audit

Reviewed [BriefReady.md](BriefReady.md), the [master prompt](docs/master-prompt.md) including sections 8, 9, 17 and 20, [architecture notes](docs/architecture.md), [README](README.md) and the tracked application, test, configuration and deployment tree. The master prompt sets the layout and public contracts. The implementation determines what works today.

| Milestone | Verified implementation | Boundary of that evidence |
|---|---|---|
| 1 · Foundation | React and TypeScript call FastAPI through `frontend/src/services/api.ts`. `backend/app/main.py` handles origins and errors. `config.py` defaults to demo and names `gemma4:e4b` for local live use. `agents/extractor.py` produces typed claims. | Health reports API status and mode. It does not run a model request. The tracked Render configuration explicitly selects demo. This says nothing about any running deployment. |
| 2 · Analysis | `Pipeline` assigns IDs, verifies quotes, tries up to two targeted quote repairs in live mode, supplements vague terms and asks Agent 2 for gaps and conflicts. Website and general JSON lists, a page-count rule, conflict checks and three-option handling already exist. The browser checks source slices before highlighting. | The verifier checks unique literal matches first, then normalized punctuation, whitespace and Unicode with original positions. Certainty, full numbers and negation require separate checks. |
| 3 · Review and draft | `routes/review.py` supports accept, reject, undo rejection, edit and add. Manual edits stay unclear. `core/brief_builder.py` rechecks the project and uses Jinja2. Confirmed scope requires accepted, confirmed, verified, nonmanual, nonconflict items. Draft, copy, checks and comparison are present. | Accepting an unclear item does not confirm it. Review changes increment revision but do not create full historical snapshots. |
| 4 · Reply loop | Agent 3 uses question labels and current ordinals as context. Demo matches numbered lines directly. Live calls inference. `process_reply` stages verified proposals. `validate_batch` checks links, latest reply, previous value, IDs and revision. Applying approved items writes change records and increments once. | `reassess` updates directly linked questions and sends touched unclear items to Agent 2 with an empty checklist. A newly confirmed feature can have unresolved downstream decisions. |
| 5 · Quality and release preparation | Bounded inputs, strict Pydantic models, instruction and conflict overlap checks, timeouts, error responses, busy controls, mobile tests and deployment files exist. | Demo and mocked tests establish specific workflows. They cannot establish live model quality, availability or production uptime. |

### Checks run on this baseline

| Working directory | Command | Result |
|---|---|---|
| `backend` with project virtual environment | `python -m pytest` | 73 passed |
| `backend` | `ruff check .` | Passed |
| `frontend` | `npm.cmd run typecheck` and `npm.cmd run lint` | Both passed |
| `frontend` | `npm.cmd run test` | 6 passed in 3 files |
| `frontend` | `npm.cmd run e2e` | 12 Chrome cases passed against temporary demo servers |

Backend suites cover API, hardening, orchestration, verifier, brief and replies. Frontend suites cover UI, review, draft, demo, quality and multiple reply rounds. Browser cases include injected failures. No fresh live inference benchmark or deployed outage test was performed.

**Additional read-only probes.** Calling `verify_evidence` on “No online payments.” returned verified for “online payments” at [3,18). On “Budget $5000.” it returned verified for “$500” at [7,11). Calling `incomplete` with a style category and “Yes” returned false. The helper receives no question text. These probes demonstrate specific checks that are missing. They do not show that a live agent generated these claims or that a user approved them.

## 2. Existing architecture diagram

```mermaid
flowchart TD
  UI[React pages and controls] <--> Z[Zustand project, choices, draft, preview, reply]
  Z <--> API[Fetch and TypeScript assertions]
  API <--> F[FastAPI routes and Pydantic]
  F --> O[Analysis and reply orchestrator]
  O --> A[1 Extractor]
  A --> V[Python quote verifier and repair loop]
  V --> G[2 Gap analyst with checklists]
  O --> R[3 Reply matcher]
  R --> P[Verify latest evidence and stage proposals]
  F --> H[Review or apply approved IDs]
  H --> S[Snapshot and transition checks]
  S --> B[Brief builder and Jinja2]
  H --> T[Reassess touched reply items]
  T --> G
  A & G & R --> L[Live generate or agent-specific demo logic]
  L --> M[Local Ollama in live mode]
```

Arrows summarize control paths. Review and brief generation are separate requests. The browser sends project state back to the server. The server has no durable original against which to authenticate a submitted snapshot.

## 3. Identified technical limitations

| Verified observation | Risk inferred from the code |
|---|---|
| Agents import `generate` and inspect mode. The service handles transport, model options, parsing and failures. Core code imports its `Failure`. | Transport changes can affect business decisions and test setup. A valid JSON shape can still carry the wrong meaning. |
| `snapshot` re-verifies evidence, then `validate_state` verifies again. Apply also calls the builder which takes another snapshot. | Repeated normalization and prefix encoding may add CPU cost. Its actual share is unmeasured. |
| `Pipeline.ask` collapses normalized question text. Several rules infer topics from titles and categories. `describe` can fall back to an excerpt. | Similar words may merge distinct decisions or place a negative statement in deliverables. A quote alone may omit a condition. |
| `call<T>` asserts `data as T`. Browser and server maintain parallel contracts. `makeDraft` splits rendered Markdown on a heading. | A malformed success response or template change can damage the working view. |
| `lines` sorts current questions. `processReply` overlays draft wording by ID. Follow-up can change wording and options in place. | Old ordinals and option letters may acquire different meanings. |
| `projectStore` holds one working project. A reply source is staged before apply. `changeLog` describes approved reply changes. | Older review decisions, unsaved edits and rejected suggestions cannot all be reconstructed from this log. Refresh loses tab state. |
| `RequestInput` checks health on mount and offers Reconnect. GET timeout is 8 seconds. Live extraction can fail before there is a project to review. | A sleeping API, wrong URL, origin mismatch or stopped server can look alike. A reachable API can still have unavailable inference. The screenshot alone cannot identify which happened. |

## 4. Root causes and proposed solutions

| Root cause | Proposed rule | Plan |
|---|---|---|
| Representation, truth and approval are separate decisions | Validate structure, then evidence, then meaning, then user intent at each write boundary. | A, B, C |
| A request may fail or complete after the view changed | Commit only a checked successor of the current state. Keep a working copy during recovery. | D, E |
| Matching uses mutable display context | Bind replies to a frozen set of questions. Compare changes with accepted scope. | F, H |
| No independent view of omissions or related decisions | Derive coverage from spans and questions from explicit rules. | G, I |
| Work repeats without per-stage measurements | Count first. Reuse validated work only within a safe lifetime. | J, K, L, M |

## 5. Revised architecture diagram

```mermaid
flowchart TD
  UI[Existing React views] <--> W[Tab workspace, history, sent questions and draft]
  W <--> C[Runtime response checks and revision gate]
  C <--> API[Same seven FastAPI endpoints]
  API --> O[Orchestrator and request budget]
  O --> D[Deterministic spans, rules, tickets and scope diff]
  D -->|Uncertain language only| A[Extractor, gap analyst or reply matcher]
  A <--> I[Typed inference interface and strict output parser]
  I <--> T[Local transport or explicit demo]
  D --> V[Evidence verifier and Claim Guard]
  A --> V
  V --> P[Validated candidates or open questions]
  P --> U[Human review via existing UI and routes]
  U --> S[Validate transition and affected dependencies]
  S --> B[Deterministic brief and checklist]
  B --> C
  O -->|Failure| X[Safe partial result or typed error]
  X --> C
  O -.-> N[Aggregate counters and timings]
```

The human step spans requests. No server process waits for a user. Coverage, ticket history and prior drafts live in tab memory. The server independently recomputes every check needed for confirmation.

## 6. Complete revised data flow

1. **Connect.** Fetch health, read the current limit and show the declared mode. Allow typing during reconnect. A successful health check proves only that the API answered. Never substitute the sample for a submitted request.
2. **Capture.** Keep exact source text including whitespace. Capture the active tab generation, operation, project ID and revision before submitting. Validate size and shape on both sides. An edited request is a new candidate, never permission to replace an approved project.
3. **Extract.** Build a request-local source index. Find explicit amounts, dates, counts and page conflicts. Agent 1 handles unresolved language. Merge candidates by source, span, topic and value. Keep disagreeing values separate. The server allocates IDs.
4. **Check.** Parse strictly. Verify a unique quote in its original source. Repair only failed quote candidates within the current retry and time budgets. Check the full surrounding clause and sentence. Preserve suspicious evidence and explain uncertainty. A missing decision has null value and no evidence.
5. **Find gaps.** Select website or general rules. Run explicit dependency rules and Agent 2 for unresolved meaning. Verify both sides of conflicts. Merge only equivalent questions with compatible links. Keep three distinct tentative choices per vague term. Validate the entire project before displaying it.
6. **Review.** Show coverage and source highlights. Users can accept, reject, undo rejection, edit or add. Preserve the previous state until the validated response arrives. Keep manual content separate. Compute affected decisions after each review.
7. **Build and send.** Recheck scope before rendering. Retain the editable draft, checklist state and preview. Freeze the exact questions and options the user marks as sent. Copying alone cannot prove delivery.
8. **Match.** Preserve the reply verbatim. Resolve safe explicit tickets using the sent context. Agent 3 may propose matches for remaining language. Verify all excerpts against the latest reply. Compare proposals to accepted scope. Show unmatched lines, suspicious changes and old versus new values.
9. **Apply.** Submit the existing full batch and selected IDs. Recompute checks against the supplied base. Fail the batch on invalid transitions. Append the reply once, record only approved changes, recompute affected questions and render a preview. Zero approvals leave revision and confirmed values unchanged. Retain the reply source according to current apply behavior.
10. **Publish to the tab.** Validate response structure, unchanged IDs, source prefix, expected revision and operation generation. Swap atomically. Compare dirty drafts before replacement. Invalidate affected derived results. On error retain the prior working state and unsent text. Reset clears all tab data after confirmation.

## 7. Component responsibilities

| Owner | May do | Must leave to others |
|---|---|---|
| Agent 1 | Suggest claims, classifications and verbatim excerpts | IDs, positions, truth and approval |
| Agent 2 | Suggest questions, options and possible contradictions | Confirming implied features or rewriting accepted decisions |
| Agent 3 | Suggest links for unstructured answers | Authorizing changes or guessing ticket meanings |
| Inference interface | Accept task, instructions, untrusted data, expected schema and deadline. Return a typed candidate or categorized failure. | Project mutation, retries that change the task, silent mode switching |
| Verifier and Claim Guard | Locate original spans, check context and flag risk | Proving unrestricted natural language understanding |
| Orchestrator and state validator | Own budgets, links, transitions, revision and affected items | User approval and draft replacement |
| Browser workspace | Own working copies, sent context, coverage, history and response validation | Authoritative server evidence flags |
| Brief builder | Render eligible facts, notes, checklist and open questions deterministically | Inference and policy changes |


## 8. File-by-file implementation plan

All paths in this section are **proposed edits or additions**. `B/` means `backend/app/` and `F/` means `frontend/src/`. Test paths use the repository root. Each card gives its priority, dependencies, intended benefit, risk and completion test. Small means one local change, medium spans related modules, large crosses validation or UI boundaries. No new runtime package is assumed.

### A · P0 · Separate inference from decisions · Medium

**Problem and impact.** Agent code knows the local client and demo policy. One injectable interface lets the same rules run on every set of candidate outputs.

- **Existing.** `B/services/llm_client.py` keeps only local transport, request settings and transport error mapping. `B/config.py` and `B/main.py` select the configured implementation once. `B/agents/extractor.py`, `gap_analyst.py` and `reply_matcher.py` build their own typed tasks. `B/core/orchestrator.py` supplies the interface and remaining time. Migrate service-specific error imports in `B/core/state_validator.py` and `B/routes/review.py` while preserving error responses.
- **New.** `B/services/inference.py` defines a Python Protocol, strict typed parser and common failure classes. `B/services/demo.py` isolates existing explicit sample behavior. Keep ordinary Python rules callable without demo mode.
- **Dependencies and risk.** Existing Pydantic schemas and async transport. Preserve prompt separation, configured timeout, cancellation and current quote repair cap. Moving branches can accidentally change demo behavior or multiply retries.
- **Test and accept.** Extend `backend/tests/test_api.py` and `test_orchestrator.py` with scripted valid, malformed, empty, busy, timeout and unavailable results. Equivalent candidate sets must yield equivalent decisions after ignoring generated IDs and times. No agent imports the transport. A failed live call never invokes demo.

### B · P0 · Validate every state transition · Large

**Problem and impact.** Strict server models already catch many errors. Browser casts, client-supplied history and duplicated checks still allow inconsistent state. Reject bad results before they replace good ones.

- **Existing.** Keep `B/schemas/project.py` and `B/schemas/replies.py` as the wire reference. Centralize invariants in `B/core/state_validator.py`. Invoke from `B/routes/review.py` and `B/core/orchestrator.py` before and after mutations. `F/services/api.ts` parses unknown JSON, `F/types/project.ts` supplies type targets and `F/store/projectStore.ts` checks the requested transition.
- **New.** `F/services/contracts.ts` provides narrow runtime validators for every response and envelope. `backend/tests/test_contract_parity.py` and `F/tests/contracts.test.ts` exercise shared synthetic examples in `frontend/tests/fixtures/contracts.json`.
- **Rules.** Reject malformed JSON, extra or missing fields, wrong primitive types, illegal literals, blank or duplicate IDs, orphan links and inconsistent missing items. Check agent decision keys against the supplied checklist or item set. Unknown free-form categories stay unclassified for routing. Do not narrow public string fields to a new enum. Validate question links, pending IDs, evidence, history order and revisions. Do not trust a submitted verified flag.
- **Transitions.** Review adds one revision per valid batch. Edits stay manual and unclear. Only undo can restore rejected items. Matching cannot mutate scope. Apply requires exact pending batch, one decision per target, correct prior value, fresh source and approved subset. Preserve untouched requirements and prior records. Surface unexpected downgrades for review and block replacement of the saved copy.
- **Dependencies and risk.** Current contracts only. Parallel validators may drift or reject legitimate partial content. Use examples from both runtimes.
- **Test and accept.** Mutate one field at a time including malformed HTTP 200, replay, fabricated evidence, deleted approved ID and stale revision. Each invalid result leaves the prior project and draft intact. Existing legal actions still pass.

### C · P0 · Claim Guard · Large

**Problem and impact.** True excerpts can give false impressions. Check meaning before confirmation and again before generating scope.

- **Existing.** `B/core/verifier.py` retains exact and normalized matching and UTF-16 offsets. `B/core/orchestrator.py` evaluates candidates from extraction and replies. `B/core/state_validator.py` repeats eligibility checks on inbound snapshots and apply. `B/core/brief_builder.py` uses the same eligibility rule for scope and deliverables. `F/components/analysis/RequirementCard.tsx` displays the reason with the surrounding passage.
- **New.** `B/core/claim_guard.py` returns internal pass, suspicious or insufficient decisions. `B/core/source_spans.py` maps sentences, clauses, tokens and Python indices to original UTF-16 boundaries. `backend/tests/test_claim_guard.py` supplies paired examples.
- **Method.** Compare subject, polarity, whole numeric tokens, units, currency, bounds, date and certainty in the containing sentence. Check both title and value. Preserve “up to”, “per month”, ranges and exclusions. Treat ambiguous dates, mixed currencies and unclear negation scope conservatively. Check conflicts across verified evidence. A model cannot override a failed rule. Require direct support for positive scope. Keep excluded work out of the deliverables checklist.
- **Dependencies and risk.** B and the existing verifier. Segmentation and language cues can overflag legitimate work. Show reasons via existing `reason` and `warnings`. Keep `verified` about location. Suspicious new items stay `unclear`. Protect earlier approvals by holding conflicting changes for comparison.
- **Test and accept.** “No checkout” cannot confirm checkout. “$5000” cannot confirm “$500”. “Up to ₹20,000” cannot confirm a fixed price. “After June 5” cannot confirm “by June 5”. “If approved” and “might” cannot become promises. Include positive controls, quoted corrections, emoji, repeated strings and mixed-language examples. No seeded reversal reaches agreed scope via analysis, review, reply or direct brief submission.

### D · P0 · Preserve working state and revisions · Large

**Problem and impact.** A single mutable view cannot explain every previous decision. Protect manual edits, old sources and review history across retries.

- **Existing.** `F/store/projectStore.ts` owns atomic commits. `F/pages/BriefPage.tsx` and `F/components/brief/BriefEditor.tsx` compare versions. `F/components/reply/ChangeLog.tsx` distinguishes server-approved updates from local review history. `F/components/request/RequestInput.tsx` stages new input independently.
- **New.** `F/store/workspace.ts` holds immutable baseline plus per-revision deltas, local review events, prior drafts and checklist edits. `F/tests/workspace.test.ts` covers reconstruction.
- **Method.** Capture before successful replacement, including question text, options, source references, review actions, approved replies and dirty draft. Store each source once. Key by project, revision and local edit sequence because a draft may change without a server revision. Keep staged replies separate. Ignore late results after reset or edit. Restore an older draft into comparison only. Never roll the server revision backward. Warn and pause new history writes before a tab memory ceiling is exceeded. Offer copy and explicit reset.
- **Dependencies and risk.** B. Memory growth and ambiguous checklist mapping are risks. Preserve checks only for uniquely unchanged items and show changed ones for comparison.
- **Test and accept.** Two rounds, edit, reject, undo, partial approval, timeout and stale response retain reconstructable earlier views. No dirty draft is replaced without consent. Reset removes all references including cache and tickets.

### E · P0 · Continue through inference failure · Large

**Problem and impact.** Failure before extraction can strand a user. Keep genuine manual work available while distinguishing an unreachable API from failed inference.

- **Existing.** `B/core/orchestrator.py` preserves verified partial results and existing gap warnings. `B/routes/review.py` and `B/routes/brief.py` remain model-free. `F/services/api.ts` preserves typed error codes and retryability. `F/components/request/RequestInput.tsx`, `F/pages/HomePage.tsx`, `F/pages/AnalysisPage.tsx`, `F/pages/BriefPage.tsx` and `F/store/projectStore.ts` expose the available actions.
- **New.** `F/store/recovery.ts` implements reconnect and manual-start state. `frontend/tests/recovery.spec.ts` injects outages.
- **Method.** Retry only transient health GET failures with a bounded schedule such as 1, 2 and 4 seconds, one request at a time. Cancel on unmount or success. Leave manual reconnect available. Never auto-replay a POST. On extraction failure offer explicit manual start using a fresh revision-zero Project with exact request source, empty collections, general type and a warning. Validate through existing review on first add. On gap failure keep deterministic questions. On reply failure keep the pasted reply and unmatched lines. On follow-up failure keep approved updates and open questions.
- **Dependencies and risk.** A, B, D. A manual workspace must never look like completed analysis. If the API itself is unavailable, keep local draft edits, checklist ticks, existing verified highlights, history, copy and unsent manual edits available. Defer server validation, commits and new Jinja rendering until reconnect. Show a comparison before resubmitting.
- **Test and accept.** Disable inference at every stage with API up. Add, edit, review, generate, check, copy and inspect history without any model call for those actions. Then disconnect the API and verify the distinct limitations above. No synthetic answer, reset or duplicate POST occurs.

### F · P1 · Reply Tickets · Large

**Problem and impact.** Order changes and option edits can misroute short replies. Stable labels reduce inference and prevent ambiguous closures.

- **Existing.** `F/components/brief/ClientQuestions.tsx` renders and copies stable IDs and letters. `F/store/projectStore.ts` prevents overlay of stale draft questions. `B/agents/reply_matcher.py` delegates structured lines first. `B/core/orchestrator.py` and `B/core/state_validator.py` enforce the same answer rules on match and apply. `F/components/reply/ProposedUpdate.tsx` shows raw answer, interpretation and target.
- **New.** `F/store/tickets.ts` freezes project, revision, question ID, wording, linked IDs, priority order and ordered options at explicit send confirmation. `B/core/tickets.py` parses lines and validates answer types. `backend/tests/test_tickets.py` covers the grammar.
- **Method.** Preserve existing Q IDs across sorting. Label three choices A/B/C. Prefer `Q07: B` or `[Q07] B`. Retain ordinal support when order is unambiguous. Require a single active target and unique valid answer. Reject duplicate labels, stale mappings, unknown letters, multi-target questions and “yes” to either/or or open questions. Only a known binary question may resolve yes/no. Never let free-text inference override rejected structured lines.
- **Compatibility.** The API requires proposed value to equal the verified reply quote. Display “B → blue” locally when the sent mapping is current. Preserve the actual quote. A letter alone cannot prove the historic option mapping to the stateless server. Keep it tentative and request explicit option wording for confirmed scope. Do not fabricate “blue” evidence. For a full answer with a stable link, show the proposal and require approval.
- **Dependencies and risk.** B, C, D. A changed option order can silently invert an answer. Unavailable sent context requires user clarification for ambiguous shorthand.
- **Test and accept.** Extend `frontend/tests/reply.spec.ts` for reorder, old drafts, a missing sent snapshot and second round. Structured lines require zero inference when all are deterministically handled. No ambiguous response closes a question or changes approved scope.

### G · P1 · Coverage Map · Medium

**Problem and impact.** A list of extracted items can hide omitted instructions. Help users inspect gaps directly in the source.

- **Existing.** `F/utils/evidence.ts` checks original slices. `F/components/analysis/OriginalRequest.tsx` and `EvidenceHighlight.tsx` expose keyboard-accessible navigation between spans and linked cards for each source.
- **New.** `F/utils/coverage.ts` computes sentence and clause intervals. `F/components/analysis/CoverageMap.tsx` shows labels, remaining text and links. `F/tests/coverage.test.ts` supplies boundary fixtures.
- **Method.** Segment original text without rewriting it. Use half-open UTF-16 positions and merge overlapping verified intervals for the selected source, excluding rejected items. Count meaningful tokens fully covered. Used means all are covered, partially used means some overlap with uncovered content, unused means none. Skip whitespace-only segments. Show unresolved and disputed links separately. Coverage measures text overlap only. Allow manual add from a selection with no automatic confirmation.
- **Dependencies and risk.** B, C. Broad quotes can conceal omissions. Expose raw spans and claim reasons alongside labels.
- **Test and accept.** Check multiline lists, emoji, combining marks, decimals, repeated words, overlaps, rejected claims and multiple sources. Every displayed span slices back to the exact input. Changing source or review status recomputes coverage without inference.

### H · P1 · Scope change detection · Large

**Problem and impact.** Existing proposals require known links. A new or removed deliverable could be overlooked or described as work to perform.

- **Existing.** `B/core/orchestrator.py` compares incoming lines to the accepted baseline before staging. `B/core/state_validator.py` checks the decision again. `F/components/reply/ReplyInput.tsx`, `ProposedUpdate.tsx` and `ChangeLog.tsx` display warnings, prior scope and decisions.
- **New.** `B/core/scope_diff.py` derives changes from verified spans and normalized topics. `backend/tests/test_scope_diff.py` exercises changed and unchanged scope.
- **Method.** Compare accepted, confirmed requirements by ID first, then use explicit topics as candidate links. Detect new pages or services, functionality, changed date, budget, revision count and explicit removal. Distinguish corrections from additions. Silence is never removal. Preserve unresolved lines through `unmatchedAnswers` and `warnings`. Existing one-to-one changes use proposals. New targets require explicit manual addition and clarification. Removal requires a separate reviewed rejection with history. Never convert “drop checkout” into a positive checklist entry.
- **Dependencies and risk.** C, D, F. Topic collisions can misidentify a target. Ambiguous links stay unmatched.
- **Test and accept.** Exercise all six change types, “keep the price”, two budgets for different phases, a mixed reply and rejection. No scope change before approval. Each selected linked update produces exactly one record. Unrelated decisions remain identical.


### I · P1 · Requirement dependencies and incremental updates · Large

**Problem and impact.** Reassessing only touched unclear items misses follow-up decisions after a feature is confirmed. Restrict work to the affected part of the project.

- **Existing.** `B/checklists/website.json` and `general.json` supply decision keys. `B/agents/gap_analyst.py` receives only affected unresolved items with relevant context. `B/core/orchestrator.py` and `B/routes/review.py` invoke the same incremental routine after accepted changes.
- **New.** `B/core/dependencies.py` defines explicit trigger rules and forward and reverse links. `backend/tests/test_dependencies.py` checks incremental equivalence.
- **Method.** For example, accepted online selling prompts payment and fulfillment questions. Revision rounds prompt a limit question. Build old and new graphs from known topics and links. Seed changes from value, status, review, evidence or topic differences. Walk both graphs with a visited set. Reuse existing question IDs by decision and linked targets. Add missing items with null values and empty evidence only when unresolved. Keep approved dependent decisions. Flag conflicts or obsolete questions for review. Do not delete on a removed trigger.
- **Dependencies and risk.** B, C, H. Cycles and broad topics can cause excessive work. Deduplicate and bound traversal. For unknown relationships offer a full comparison on a copy, never a silent reset.
- **Test and accept.** Confirm selling, change only budget, then remove selling. Test cycles and shared dependencies. Compare with a full deterministic recomputation. Unaffected IDs, values, evidence and reviews remain unchanged. No model request for a change with no unresolved language. No inferred fact is confirmed.

### J · P0 · Private quality measurements · Medium

**Problem and impact.** Current test outcomes do not explain latency or missed claims. Measure changes before optimizing.

- **Existing.** `B/main.py`, `B/core/orchestrator.py`, `B/services/llm_client.py` and `F/services/api.ts` time operation and stage boundaries.
- **New.** `B/core/metrics.py` holds request-local counters and bounded aggregate buckets. `backend/tests/test_metrics.py` checks redaction and error paths.
- **Dependencies and risk.** Existing clocks and test harness. Avoid accidental payload logging, unbounded labels and double counting retries. Use section 12.
- **Test and accept.** Force retries, validation failure and recovery with synthetic canary text. Assert exact counts, finite durations and absence of canaries, exception bodies and identifiers from captured output. Metrics failures cannot block a user action.

### K · P2 · Deterministic processing and reuse · Medium

**Problem and impact.** Repeated verification and model calls for explicit facts may waste CPU. Reduce duplicate work where tests demonstrate parity.

- **Existing.** `B/core/pages.py`, `verifier.py`, `state_validator.py` and `orchestrator.py` share a request-local source index. `B/agents/extractor.py` receives outstanding language with enough surrounding context. `B/agents/gap_analyst.py` uses deterministic checklist rules first. `B/core/brief_builder.py` retains deterministic template rendering.
- **New.** `B/core/facts.py` extracts explicit counts, currency and ranges using decimal arithmetic and detects comparable conflicts. `backend/tests/test_facts.py` checks ambiguous units and deduplication.
- **Method.** Use full tokens, original spans and compatible units. Keep currency symbols ambiguous where needed. Do not convert exchange rates, assume relative dates or equate deposits with total price. Compare only like subjects and time periods. Share exact-match, normalization and UTF-16 lookup results keyed by source identity, exact text and quote within one request. Always recheck eligibility after state changes. Deduplicate by meaning and location, never by normalized wording alone.
- **Dependencies and risk.** C, F, I, J. Overaggressive skipping can lose context. Retain Agent 1 for mixed or uncertain requests and Agent 2 for uncertain gaps.
- **Test and accept.** Compare indexed versus original quote locations, seeded conflicts and distinct similar requirements. Verify no inference for pure rendering, exact lookup, list selection or safe structured matching. Require measured work reduction on duplicate fixtures without losing expected decisions.

### L · P2 · Temporary validated analysis cache · Medium

**Problem and impact.** Equivalent repeat actions can recompute a successful analysis. Reuse only when freshness can be established.

- **Existing.** `F/services/api.ts` coordinates identical in-flight calls. `F/store/projectStore.ts` invalidates on edits, reset and mode changes. `F/components/request/RequestInput.tsx` offers explicit reuse of the current unchanged validated result.
- **New.** `F/store/analysisCache.ts` keeps one immutable result in the current tab. `F/tests/analysisCache.test.ts` checks isolation and eviction.
- **Method.** Match exact request including whitespace, current workspace generation, operation, mode, contract and known rules, prompt and model configuration epoch. Use exact equality in memory. No persistent storage, server cache or shared browser worker. Evict on any relevant change, new analysis attempt, review, reply, reset, page exit, failure, unknown version or short expiry. Cache only fully validated successful analysis with no degraded stage. Never replace a reviewed project from cache. A fresh run always bypasses reuse.
- **Dependencies and risk.** B, D, J. Health exposes no complete configuration epoch. Until a coordinated static build version can establish freshness, restrict reuse to in-flight deduplication and viewing the existing validated workspace. Never answer a new request using an unverifiable cache hit.
- **Test and accept.** Simultaneous identical actions issue one request. Two tabs share nothing. An extra space, new revision, unknown epoch, expired entry, error or reset forces a miss. Mutating a working copy leaves its baseline unchanged.

### M · P3 · Expand the regression corpus · Small

**Problem and impact.** English rules and small fixtures leave mixed-language, compound and indirect requests underexplored. Improve confidence in later rule changes.

- **Existing.** `backend/tests/browser_cases.py`, `frontend/tests/quality.spec.ts` and `docs/architecture.md` describe and exercise more edge cases.
- **New.** `backend/tests/fixtures/claim_cases.json` stores synthetic inputs, expected spans, decision labels and allowed uncertainty. `backend/tests/test_claim_cases.py` replays them.
- **Dependencies and risk.** C, G, J, K. Avoid overfitting by keeping separate evaluation examples and recording disputed labels.
- **Test and accept.** Include English, Hinglish, mixed currency, conditional clauses and multiple reply rounds. Report both missed supported claims and unsupported confirmations by group. Every fixture has a reviewed expected outcome and contains no real client text.

## 9. Dependencies and integration points

Keep the section 8 directory layout, React, TypeScript, Zustand, FastAPI, Pydantic, existing local inference client and Jinja2. Use plain Python and TypeScript for the proposed helpers. No new service, database, authentication, additional agent or public endpoint is required.

| Existing endpoint under `/api` | Keep request and response unchanged | Integration point |
|---|---|---|
| GET `/health` | `status, mode` and existing limit header | Connectivity only |
| GET `/sample` | `client_request` | Explicit sample action only |
| POST `/analyze` | `client_request` → `project, warnings` | Strict candidates, evidence and coverage |
| POST `/review` | `project, reviewActions` → Project | Check transition, then dependencies |
| POST `/generate-brief` | `project` → `brief, deliverables, questions` | Deterministic snapshot and preview |
| POST `/process-reply` | `project, replyText` → `source, proposals, unmatchedAnswers, warnings` | Latest-source verification, tickets and diff |
| POST `/apply-updates` | `project, proposals, approvedIds, baseRevision` → `project, brief, deliverables, questions, changeLog` | Atomic checked successor |

Keep `ErrorResponse` fields `code`, `message`, `retryable` and `details`. Preserve HTTP error meanings. Display safe messages and retain the typed failure for recovery decisions.

**Section 9 compatibility rules.** Keep Project fields `projectId`, `revision`, `projectType`, `sources`, `requirements`, `questions`, `pendingUpdates`, `changeLog` and `warnings`. Preserve Source, Evidence, Requirement, Question, ProposedUpdate and ChangeRecord field names and literal sets in [project.py](backend/app/schemas/project.py) and [project.ts](frontend/src/types/project.ts). Evidence uses original `sourceId`, `quote`, `start`, `end` and `verified`. Failed locations remain -1 and -1. Requirements use `confirmed`, `unclear` or `missing` independently of `pending`, `accepted`, `rejected` or `edited`. Keep `suggestedOptions` as strings. A conflict remains a category. No new status for a suspicious claim, removed item, coverage label or ticket.

Do not encode hidden metadata in IDs, reason strings or warnings. Keep derived views local or recomputable. Where server proof would require information absent from the contract, retain the uncertainty. Preserve [the template](backend/app/templates/project_brief.jinja2) headings and test the browser's Markdown splitting as an integration boundary.

## 10. Feature prioritization

| Priority | Work | Exit condition |
|---|---|---|
| P0 · Essential reliability | J measurements, A inference boundary, B contracts, C Claim Guard, D revision safety, E recovery | Invalid, unsupported or failed operations cannot silently replace the last good work in the tested flows. |
| P1 · Hackathon features | G Coverage Map, F Reply Tickets, H scope changes, I dependency analysis | A user can inspect omissions, disambiguate replies and approve a limited change with relevant follow-ups. |
| P2 · After correctness checks | K deterministic reuse, L session cache | Demonstrable time or operation savings with equivalent decisions and tested invalidation. |
| P3 · Future | M wider evaluation | More difficult language cases are independently scored and reproducible. |

If time is short, finish P0 before adding features. Coverage Map is the first demonstration feature because it makes existing evidence visible without changing approvals.

## 11. Testing strategy

1. **Freeze the baseline.** Run the section 1 commands. Capture synthetic cases for all seven routes and every current review action. Compare exact public keys, literals, empty arrays, nulls, offsets and error envelopes.
2. **Unit and invariant checks.** Use parameterized pytest and Vitest cases from the cards. Round-trip original source slices in Python and JavaScript. Generate combinations of whitespace, emoji, repeated phrases, contradictory values and unsupported certainty. Every accepted fact must retain eligible evidence.
3. **Inference independence.** Script two implementations with equivalent data in different orders, paraphrases, invalid JSON, missing fields, fabricated IDs, malformed options and timeouts. Compare supported facts by source and meaning. Differences in genuinely ambiguous cases must stay visible. Test a valid first stage followed by a failed second stage.
4. **Stateful API tests.** Run analyze → review → generate → match → partial apply → revised reply. Try duplicate clicks, stale batches, unknown source, changed prior value, repeated reply, empty approval, manually edited requirement and unexpected removal. Verify old snapshots remain unchanged.
5. **Browser tests.** Use existing Playwright demo setup, mobile and desktop sizes, keyboard selection, clipboard failure, dirty-draft comparison, offline API, live-mode error mocks, reconnect, out-of-order responses and two isolated tabs. Confirm reset cancellation preserves data and confirmed reset clears it.
6. **Separate live evaluation.** When implementation is approved, run synthetic requests against the configured local model separately from demo. Include a simple website, a general project, a conditional deadline, a page-count contradiction, mixed language and multi-round scope change. Record failures as failures. Only labeled evidence supports quality claims.

## 12. Performance evaluation methodology

No new model benchmark is claimed. The following is a proposed measurement protocol.

| Measure | Definition |
|---|---|
| Total processing time | Browser submit to usable result or displayed failure using `performance.now()`. Separately time backend entry to completed response using `perf_counter()`. Do not add overlapping clocks. |
| Stage latency | Time extraction, verification, repair, gaps, reply matching, validation, dependency traversal and rendering separately. Record retry time and failed stages. |
| Inference operations | Count actual transport attempts by task, including repair and retries. Report calls per completed and failed operation. Demo calls are separate. |
| Schema failures | Count parse, shape, link and transition failures separately over attempted validations, including invalid success responses. |
| Evidence failures | Failed unique location checks over candidate excerpts, split by missing, ambiguous and incomplete match. Separately count contextual flags and repair success. |
| Duplicate work prevented | Count coalesced requests, index hits, validated cache hits and deterministic bypasses separately. Compare actual calls with a matched baseline. |
| Recovery | For each injected failure type, count attempts that preserve state and allow the intended manual or retried task to finish over total injected attempts. Report partial saves separately. |
| Incremental effectiveness | Compare touched and traversed items to all eligible items, calls and time versus full recomputation, plus any changed unrelated decisions. |
| Unsupported confirmations | Independently label each confirmed claim against its full source, then report unsupported divided by confirmed. Repeat for accepted brief facts. Report missed supported facts too, so suppressing every claim cannot look successful. |

Use a fixed synthetic corpus and the same hardware, input lengths, local model settings and software revisions before and after. Separate cold from warm runs and demo from live. Alternate baseline and candidate order. Predeclare repeat counts, show sample size, median, range, failure count and p95 only with enough observations. Report zero denominators as unavailable. Never infer semantic accuracy from the percentage of located quotes. Review disagreements manually.

**Privacy.** Keep bounded numeric counters and durations in memory. Allow only fixed stage, mode, outcome and error categories. Exclude prompts, source text, drafts, quotes, replies, amounts, credentials, IDs, hashes, request bodies, raw exceptions and screenshots. Use synthetic data for test artifacts. Do not introduce analytics services or persistent client logs.

## 13. Regression prevention strategy

- Keep commits independently reviewable in the future. Compare the OpenAPI shapes and frontend fixture outcomes at each step. Block unintended contract or template drift.
- Retain all existing tests. Add the failing example before each fix. Run Python tests and Ruff, typecheck, lint, Vitest, production build and Playwright before accepting an implementation series.
- Compare normalized project snapshots while ignoring only freshly generated IDs and timestamps. Within a revision chain require exact stable IDs and unchanged historical source bytes. Stop on unexpected approval, disappearance, duplicate change record or manual draft overwrite.
- Treat privacy leaks, silent demo substitution and unsupported seeded confirmations as release blockers. Disable optional reuse first if results diverge. Keep the ordinary uncached validated path available.
- Roll back a failing optional feature independently. Preserve current drafts before any reload. No migration of stored client projects is assumed.

## 14. Recommended implementation sequence

1. **Establish controls.** Freeze fixtures, add J and B, and verify parity before changing decision behavior.
2. **Isolate inference.** Introduce A behind the current agents. Re-run transport errors, offline behavior and prompt separation tests.
3. **Guard decisions.** Implement C and D, then E. Demonstrate a failed initial extraction, a failed follow-up and a dirty draft surviving both.
4. **Expose overlooked work.** Add G, then F. Review copy wording, ticket ambiguity and the limitation of bare letters with a user.
5. **Handle changing scope.** Add H and I. Compare a second client reply against a full deterministic reference and inspect unchanged requirements.
6. **Optimize only measured costs.** Add K, then enable L only where version freshness is provable. Re-run quality and isolation tests. Expand M as a separate future task.

Each step depends on the preceding safety checks. This document requests approval for a direction only. It does not start implementation.

## 15. Remaining technical limitations

**Verified constraints.** A browser refresh loses in-memory state. Server validation checks internal consistency of client-supplied snapshots. Both the pending batch and submitted proposals come from the browser. The server cannot independently establish the original text, prior approvals or sent wording when the entire history is supplied by the caller. Revision comparisons cannot prevent independent tabs from diverging. Existing request and snapshot limits constrain long projects.

**Assumptions to validate.** One active workspace per tab is acceptable. Users can identify which question set they sent. Manual clarification is preferable to guessing an ambiguous answer. The expected benefit of deterministic extraction, indexing and caching depends on workload and hardware. No speedup is guaranteed.

**Residual risks.** Rules can miss sarcasm, indirect language, multilingual negation, dates and implicit dependencies. A broad excerpt can cover text without representing its meaning. Different inference outputs can produce different candidate sets even with identical validation. An unavailable API prevents new server-rendered briefs. Full offline generation, durable history, tamper-proof provenance and guaranteed interpretation of historic option letters exceed the present constraints.

**Recommended approval boundary.** Start with P0 only after approval. Leave all optional features, deployment and external integrations untouched until separately authorized.
