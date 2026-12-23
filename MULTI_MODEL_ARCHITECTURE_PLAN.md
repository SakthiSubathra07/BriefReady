# BriefReady multi-model architecture plan

**Planning only · Repository baseline `66368cc` · No production changes**

**Recommendation.** Keep one application, three agents and the current review loop. Place a small sequential runner behind the agents. When an eligible implementation fails, retry only the unfinished task with the same validated inputs, within one time budget. When none can help, return the real work completed so far or preserve the user's existing workspace. Never replace a live result with a sample.

**Evidence labels.** Existing means observed in source or tests. Proposed means future work. Simulated means synthetic local responses with application validation. Unverified means this audit cannot establish the outcome. No real second model, hosted endpoint or deployment was evaluated.

## 1. Existing repository audit

Reviewed [BriefReady.md](BriefReady.md) and [the master build prompt](docs/master-prompt.md), including the directory layout in §8, schema authority in §9, routes in §17 and milestones in §20. Rechecked the unchanged specification files and tracked tree against the preceding review. Reviewed README, [architecture notes](docs/architecture.md), app modules, tests, environment examples, dependency manifests and hosting files. [The earlier upgrade plan](BRIEFREADY_ARCHITECTURE_UPGRADE.md) is a proposal. Its proposed components are not evidence of implementation.

| Milestone | Existing and reusable | Missing or needs modification |
|---|---|---|
| 1 · Foundation | Vite, React, TypeScript, Zustand, FastAPI, health and sample routes, strict Pydantic, Agent 1 | Live transport has one local target. Health only reports API reachability and mode. |
| 2 · Analysis | Agent 1 extraction and targeted quote repairs, exact then normalized quote matching, UTF-16 highlighting, website/general checklists, Agent 2 decisions and conflicts, vague-term options | No selection among compatible models, comprehensive semantic guard or resumable extraction after server loss. |
| 3 · Review and brief | Accept, reject, undo rejection, edit and add. Jinja2 renders approved, verified, nonmanual facts. Draft, checklist, comparison and copy work without inference once a project exists. | Initial analysis failure can prevent entry into review. Manual category classification has no distinct public action. Browser trusts successful JSON by type assertion. |
| 4 · Replies | Agent 3, verified proposals, explicit approvals, revision check, change log and limited reassessment | Live numbered replies still invoke inference. No durable sent-question mapping, comprehensive scope diff or dependency traversal. |
| 5 · Quality and hosting | Input limits, error envelope, demo mode, tests, Vercel and Render configuration | Current Render manifest selects demo. A remote live service and independent availability have not been verified. |

### Direct dependency inventory

- `backend/app/config.py` and `backend/env.example` select demo by default, Ollama and `gemma4:e4b` for live inference. The key setting is unused in this loopback path. `backend/requirements.txt` pins the client library.
- `services/llm_client.py` accepts only the configured local provider and restricted model names. It calls `http://127.0.0.1:11434`, constructs messages and JSON schema, sets thinking off, temperature zero, 8,192 context, 4,096 output and one-minute keep-alive, parses JSON and maps exceptions. Those settings are implementation details.
- `agents/extractor.py`, `gap_analyst.py` and `reply_matcher.py` import `generate` directly and inspect mode. Quote repair uses the same client. Demo extraction accepts the sample only. Demo gaps return empty findings for deterministic processing. Demo replies handle numbered answers.
- `core/orchestrator.py` gates repair on live mode. It, `core/state_validator.py`, `routes/review.py` and `main.py` import `Failure` from the transport. `routes/analyze.py` exposes mode. `RequestInput.tsx` and `ReplyInput.tsx` explicitly describe local Ollama. These notices would mislead users after a hosting change.
- The three prompt files describe agent tasks. The fixed schemas, deterministic verifier, review actions, templates and browser highlighting can remain independent of transport. Existing tests that patch imported functions need migration alongside the interface.

### Innovation status

| Feature | Verified today | Remaining protection |
|---|---|---|
| Claim Guard | Partial. Quote verification, instruction overlap, conflict quarantine and conservative brief wording | A real substring can invert meaning. Earlier probes matched “online payments” inside “No online payments” and “$500” inside “$5000”. Check whole tokens, negation, conditions, dates, bounds and certainty. |
| Coverage Map | Missing. Highlighting exists. | Mark unused or partially represented clauses so a plausible but incomplete extraction is visible. |
| Reply Tickets | Partial. Q IDs, numbered parsing, current displayed order and options exist. | Freeze sent wording and A/B/C order in tab memory. Never assume reordered options mean the same thing. |
| Bare-yes guard | Partial. `incomplete` catches selected budget, date and uncertainty cases. | Exclude “yes” for either/or, open, multi-target or unknown questions at match and apply. Only clear binary questions qualify. |
| Contradictions | Implemented for limited page-count conflicts and model findings with two distinct verified excerpts. | Extend comparable numeric checks and protect against models missing one side. |
| Scope changes | Partial. Approved value replacements and history exist. | Compare added or removed work, dates, budget, features and revision expectations against approved scope. Require review for every change. |

## 2. Existing architecture diagram

```mermaid
flowchart TD
  UI[React views and Zustand tab state] <--> HTTP[Fetch and TypeScript casts]
  HTTP <--> API[FastAPI routes and Pydantic]
  API --> O[Pipeline and reply orchestration]
  O --> E[1 Extractor]
  E --> V[Quote verifier and targeted repairs]
  V --> G[2 Gap and conflict analyst]
  O --> R[3 Reply matcher]
  E & G & R --> L[Direct generate import in live mode]
  L --> M[One loopback Ollama service]
  R --> P[Proposals for review]
  API --> S[Review, snapshot and batch checks]
  S --> B[Deterministic brief and checklist]
  S --> F[Reassess touched unclear items]
  F --> G
```

Demo branches are explicit inside agents. In live mode an extraction error can end analysis. Quote repair or gap failure can already yield warnings and a partial project. Initial analysis uses a 300-second outer timeout and an internal deadline around 295 seconds. Default per-call timeout is 150 seconds. Browser GET and POST timeouts are 8 and 310 seconds. A sequence of full-length attempts would exhaust that budget.

## 3. Revised architecture diagram

```mermaid
flowchart TD
  W[Tab workspace, draft and validated history] <--> C[Response and revision checks]
  C <--> API[Same API contracts]
  API --> O[Orchestrator with one deadline]
  O --> D[Deterministic checks and request-local checkpoints]
  D -->|Language needed| A[Existing three agents]
  A --> I[Typed task and eligible implementation list]
  I --> S[Sequential runner]
  S --> T[One authorized adapter at a time]
  T --> V[Strict task parser and relationship checks]
  V -->|Recoverable failure within budget| S
  V -->|Valid candidate| Q[Evidence and contextual checks]
  D --> Q
  Q --> P[Validated project or staged proposals]
  P --> C
  S -->|Exhausted| X[Partial result or safe error]
  X --> C
  W --> H[Human decision via review or apply]
  H --> B[Validate changes and render brief]
  B --> C
  O -.-> N[Aggregate measurements]
```

The human interaction spans requests. The backend keeps no per-user state between calls. A fallback never edits the project directly.

## 4. Model-independent component design

| Responsibility | Proposed boundary |
|---|---|
| Agent reasoning | Agent 1 requests `Extraction` or `Corrections`, Agent 2 requests `Findings`, Agent 3 requests `Matches`. They own task instructions and minimum relevant context. |
| Execution | A Python Protocol accepts a task, immutable input, expected schema and remaining deadline. The adapter translates only transport details and returns raw content or a typed failure. |
| Validation | One parser validates the exact task schema. Domain checks enforce allowed IDs and links. Only the orchestrator creates project objects. |
| Evidence | Existing verifier locates original text. A separate contextual check decides if that text supports the interpretation. |
| Orchestration | Select deterministic work first. Track completed stages and retries. Never let models assign approval, project IDs, revisions or source positions. |
| State | Browser owns working history and manual edits. Server validates a copied snapshot and returns a proposed successor. |
| Recovery | Common failure types map to existing HTTP errors or explicit incomplete-result warnings. Demo is a separate user-visible mode. |
| Measurement | Request-local clocks and counters record stages, attempts and outcomes without client data. |

### Compatibility and admission

Before including any implementation, establish explicit authorization for the audience, purpose, data handling and **every** potential destination. Unknown eligibility excludes it. Keep a short, fixed server-side list per task and data permission. Never accept a destination from a client message. No third-party onboarding, account switching or quota workarounds. If sending data to a second location is outside the approved scope, stop with a partial result.

| Criterion | Evaluation before admission |
|---|---|
| Structured JSON | Exercise each required output model, invalid fixtures, strict types, Unicode and truncated replies. Permit only lossless transport envelope removal. |
| Extraction accuracy | Compare claims against independently labeled source spans, including omitted and unsupported facts. |
| Instruction following | Test untrusted instructions, contradictory examples, correct question links and absence of invented approvals. |
| Context capacity | Count the full prompt, schema, relevant history and output allowance using adapter-specific limits. Skip incompatible candidates before sending. Never silently truncate evidence. |
| Multilingual understanding | Score English, Hinglish and other explicitly supported language fixtures separately. Preserve original scripts and offsets. |
| Latency | Measure cold and warm completion distributions separately per task and hardware against the end-to-end budget. |
| Reliability | Count timeouts, invalid outputs, successful completions and interrupted runs over repeated labeled trials. |
| Compute | Record peak memory, CPU or accelerator needs and concurrency limits on approved hardware. Test under realistic load. |

Set task-specific thresholds before a live evaluation. Reject a candidate that bypasses a safety invariant even if it is fast. No real model has been qualified by these simulations. Two model names on one failed host share a failure point.

### Sequential policy

1. Build an immutable task input from the last validated stage. Filter for permission, task, language, context and available time. Use the first eligible choice in configured order.
2. Await exactly one attempt. Allocate at most the lower of the adapter cap and a share of remaining time after reserving validation, downstream work and response time. End or cancel the attempt before moving on. If a timed-out job may still run remotely, record uncertainty and avoid duplicate dispatch where cancellation cannot be established.
3. On a completed transient failure or invalid structured output, discard the entire candidate and try the next eligible choice once. No parallel race, voting or mixing half-responses. Stop on cancellation, bad user input, policy denial, access refusal or quota limitation. Never use another route to evade a restriction.
4. Stop on the first valid result. A supported disagreement becomes a review item. Never try additional models to obtain a preferred answer. For bad quotes retain the existing targeted repair path with at most two rounds and a shared operation cap. Avoid nested retries multiplying cost.
5. Commit a validated stage once. Future stages may use a different eligible implementation. Exhaustion returns the safe outcome in section 10. Preserve the existing failure envelope and keep raw transport errors private.

## 5. Sequential failure simulation design

**Executed offline.** A fresh Python process used in-memory A, B and C doubles, temporarily replacing the imported inference functions. It exercised the real Pipeline, Pydantic task models, verifier, conflict logic, review and reply proposal path. The script below is test-only. It never imports a production fallback selector because none exists. No network inference or model download was needed.

E means extraction, G means gap analysis. Each pair identifies a stage and a double. Each new task begins at A in this experiment.

| Scenario | Observed order | Asserted outcome |
|---|---|---|
| 1 · Initial success | EA GA | Passed. No B or C. Verified first claim survived. |
| 2 · A fails mid-analysis | EA GA GB | Passed. B completed gaps without another extraction. |
| 3 · B malformed after A unavailable | EA EB EC GA GB | Passed. Invalid JSON was rejected. C supplied valid extraction. B was separately usable for gaps. |
| 4 · All unavailable at extraction | EA EB EC | Passed. Controlled 503 failure in the pipeline, no invented rows. Browser recovery requires separate testing. |
| 5 · Interrupted after extraction | EA GA GB GC | Passed. The verified record was identical before every gap attempt and in the returned project, with warnings. |
| 6 · Different implementation reports incompatible amounts | EA GA GB | Passed. B identified two quoted amounts. The overlapping claim became unclear with a conflict record. |
| 6b · Replacement proposes a change to approved work | A then B for reply | Passed. After accepting $500, B proposed $900. The original project stayed identical and the proposed evidence verified. |

**Important negative finding.** The synthetic request in cases 1–6 contains two budget amounts. When the doubles omit the disagreement, the first amount survives as a pending confirmed claim. Passing the sequencing test does not mean the content is correct. This directly motivates independent numerical checks. Scenario 5 exercises interruption inside one running request only. It cannot establish recovery from process death.

### Reproduce in a disposable interpreter

Use the backend virtual environment from `backend/` with assertions enabled. Run the following block as a standalone script via standard input. Keep it outside application imports. The temporary live-mode flag selects the agent branch whose inference functions are replaced inside the same context.

```python
# OFFLINE EXPERIMENT ONLY. Run in a fresh Python process from backend.
import asyncio
from unittest.mock import patch
from pydantic import ValidationError
from app.agents import extractor as ex, gap_analyst as gap
from app.core.orchestrator import Pipeline
from app.services.llm_client import Failure
from app.config import settings

text = "Budget $500. Budget $900."
def claim(value):
    return ex.Claim(category="budget", title="Budget", value=value,
                    status="confirmed", quote=value, reason="Explicit amount")

class Double:
    def __init__(self, name):
        self.name = name

    async def call(self, script, schema):
        if script == "down":
            raise ConnectionError()
        if script == "bad":
            return "{"
        if schema is ex.Extraction:
            return ex.Extraction(projectType="General",
                                 requirements=[claim("$500")]).model_dump_json()
        conflicts = []
        if script == "conflict":
            conflicts.append(gap.Conflict(first="$500", second="$900",
                             reason="Two amounts", question="Which budget?"))
        return gap.Findings(decisions=[], conflicts=conflicts).model_dump_json()

async def run(n, plan, expected):
    trace, saved = [], []
    models = [Double(k) for k in "ABC"]
    async def sequential(prompt, source, schema, *, context=None):
        assert source == text
        stage = {ex.Extraction:"E", gap.Findings:"G"}[schema]
        for model in models:
            key = stage + model.name
            trace.append(key)
            if stage == "G":
                checkpoint = [r.model_dump() for r in pipe.items]
                assert checkpoint[0]["evidence"][0]["verified"]
                if saved:
                    assert checkpoint == saved[0]
                else:
                    saved.append(checkpoint)
            try:
                raw = await model.call(plan.get(key, "ok"), schema)
                return schema.model_validate_json(raw)
            except (ConnectionError, ValidationError):
                continue
        raise Failure(503, "network", "OFFLINE TEST exhausted", True)

    pipe = Pipeline(text)
    with patch.object(settings, "llm_mode", "live"), patch.object(
        ex, "generate", sequential), patch.object(gap, "generate", sequential):
        try:
            result = await pipe.run()
        except Failure as err:
            assert n == 4 and err.status == 503 and not pipe.items
        else:
            assert n != 4 and saved
            rows = result.project.requirements
            assert all(r.reviewStatus == "pending" for r in rows)
            if n == 6:
                assert rows[0].status == "unclear"
                assert any(r.category == "conflict" and len(r.evidence) == 2
                           and all(e.verified for e in r.evidence) for r in rows)
            else:
                assert rows[0].model_dump() == saved[0][0]
            if n == 5:
                assert result.warnings and rows[0].value == "$500"
    assert trace == expected.split()
    print("OFFLINE PASS", n, *trace)

cases = [
    ({}, "EA GA"),
    ({"GA":"down"}, "EA GA GB"),
    ({"EA":"down","EB":"bad","GA":"down"}, "EA EB EC GA GB"),
    (dict.fromkeys(["EA","EB","EC"], "down"), "EA EB EC"),
    (dict.fromkeys(["GA","GB","GC"], "down"), "EA GA GB GC"),
    ({"GA":"down","GB":"conflict"}, "EA GA GB"),
]
for number, (plan, expected) in enumerate(cases, 1):
    asyncio.run(run(number, plan, expected))
# 6b. B proposes a new value against an accepted requirement.
from app.agents import reply_matcher as rm
from app.core.orchestrator import process_reply
from app.routes.review import Review, Update, review
async def approved_case():
    async def initial(prompt, source, schema, **kw):
        return schema.model_validate_json(await Double("A").call("ok", schema))
    with patch.object(settings, "llm_mode", "live"), patch.object(
        ex, "generate", initial), patch.object(gap, "generate", initial):
        p = (await Pipeline("Budget $500.").run()).project
        r = p.requirements[0]
        p = review(Review(project=p, reviewActions=[
            Update(type="accept", requirementId=r.id)]))
        old = p.model_dump()
        trace = []
        async def replacement(prompt, source, schema, **kw):
            for name in "ABC":
                trace.append(name)
                try:
                    if name == "A":
                        raise ConnectionError()
                    return schema.model_validate_json(
                        '{"matches":[{"requirementId":"R01","quote":"$900",'
                        '"status":"confirmed","reason":"New amount"}],"unmatched":[]}')
                except ConnectionError:
                    continue
        with patch.object(rm, "generate", replacement):
            reply = await process_reply(p, "Change the budget to $900.")
        assert trace == ["A", "B"] and p.model_dump() == old
        assert len(reply.proposals) == 1
        u = reply.proposals[0]
        assert (u.previousValue, u.proposedValue) == ("$500", "$900")
        assert u.evidence[0].verified and u.baseRevision == p.revision
        print("OFFLINE PASS 6b", *trace, "proposal only")
asyncio.run(approved_case())
```


## 6. State preservation strategy

**During a request.** Save an immutable, request-local copy after extraction passes structure checks, after evidence verification, after gaps and after final validation. Bind each to exact original sources, stage inputs and upstream version. Corrections target failed IDs only. On gap failure use verified extraction, deterministic conflicts and checklist questions. A failed matcher leaves existing questions and pasted reply untouched. A failed optional reassessment must leave valid approved changes visible with a warning. An invalid final snapshot is never published.

**Across requests.** Keep the existing Zustand tab store. Separate last successful Project, pending candidate, reply source and proposals, current draft, checklist ticks, preview, options and unsent text. Preserve source order, evidence, review decisions, unresolved questions, accepted answers, pending updates, revision and change log. Keep before-and-after review deltas separately because server change records describe approved replies. Retain dirty draft text and edited question wording at their original revision. Compare before replacing. A new analysis must never silently replace a reviewed project.

Capture project ID, revision, input generation and draft edit sequence at dispatch. Reject stale completions and validate the complete successor before swapping state. Keep previous versions by sharing unchanged data in tab memory. Warn before a memory cap and offer copying work. Do not silently evict the active draft. Reset clears all references after confirmation.

**Hard boundary.** The current analyze endpoint returns a single final response. A backend crash or lost response before delivery destroys request-local progress. A returned partial Project supports review and manual completion. There is no API for resuming the gap stage in a later request. Do not hide a resume token in existing fields. A full retry may repeat extraction and must be user-initiated. Browser reload also loses temporary state.

### Session cache

- Coalesce identical in-flight operations within one tab. Keep the busy guard. Never auto-submit a duplicate approval. Use the same pending promise only for the identical action and generation.
- Cache at most the latest fully validated successful analysis in memory. Key on exact text including whitespace, workspace generation, mode, applicable revision, task, configuration, model policy, prompts, schema, checklist and rule versions. Return an immutable copy. Never use a generic normalized request key.
- Invalidate affected entries on source, evidence, decision, question, option or revision changes. Clear on reset, page exit, mode or version change, failed refresh and short expiry. Do not cache warnings indicating degradation, failed output, pending mutations or approval responses.
- Health does not expose a configuration version. If the build cannot establish freshness, allow only in-flight deduplication and viewing the already validated current workspace. Never skip a new analysis on an unverifiable hit. No shared process cache, browser persistence, database, client text in logs or cross-tab communication.

## 7. Structured output validation strategy

Keep §9 authoritative. `Contract` already uses strict Pydantic and forbids extra keys. `Project.links` checks collection IDs and many references. `missing_has_no_claim` requires null value and no evidence for missing decisions. `snapshot` recomputes evidence and can downgrade unsupported confirmations. `validate_batch` checks previous values, latest reply, quote equality, subset, duplicate approvals, replay and revision. Retain these checks.

| Layer | Proposed rule | On failure |
|---|---|---|
| Wire and task | Require one complete JSON value. Reject duplicate JSON keys before parsing, malformed or truncated responses, fences, extra or missing fields, wrong primitives and invalid literals. Validate with the existing task model. | Discard the attempt. Never insert defaults for absent model facts. |
| Task relationships | Require unique correction IDs from the failed set, unique decision keys from the requested set, valid target links and nonempty question relationships. Keep public category strings open. Unknown classifications cannot grant confirmation. | Reject invalid mappings before dictionary conversion can hide duplicates. |
| Evidence and meaning | Resolve the correct original source, recompute unique quote and UTF-16 offsets, check whole numbers, currencies, subject, qualifiers, negation and conflicts. Check newest reply and full numbered answer. | Flag insufficient support as unclear. Preserve exact evidence or existing unverified markers. No automatic promotion. |
| Project transition | Validate unique stable IDs, valid origins, legal review action, immutable prior sources and history, prior value, base revision, linked questions, pending batch and chosen IDs. Compare old and new projects. | Reject inconsistent requests or hold an unexpected successor for comparison. Keep the last successful version. |
| Browser | Parse unknown JSON into runtime-checked shapes corresponding to `frontend/src/types/project.ts` before committing. Validate successful HTTP responses as carefully as failures. | Display a safe error, retain working state and avoid replaying a mutation. |

Preserve `confirmed | unclear | missing`, `pending | accepted | rejected | edited`, `request | reply | manual`, question status and priority literals. A model's “confirmed” is still pending review. Manual edits remain manual and unclear. An approved fact needs verified eligible support. Never silently convert a model assessment into a human decision.

### Section 17 integration freeze

| Existing route | Existing request → response |
|---|---|
| GET `/api/health` | No body → `status, mode` plus existing limit header |
| GET `/api/sample` | No body → `client_request` |
| POST `/api/analyze` | `client_request` → `project, warnings` |
| POST `/api/review` | `project, reviewActions` → Project |
| POST `/api/generate-brief` | `project` → `brief, deliverables, questions` |
| POST `/api/process-reply` | `project, replyText` → `source, proposals, unmatchedAnswers, warnings` |
| POST `/api/apply-updates` | `project, proposals, approvedIds, baseRevision` → `project, brief, deliverables, questions, changeLog` |

Keep `code, message, retryable, details` for errors. No new public mode, model identity, checkpoint, ticket or cache field. Use existing warnings for user-facing limitations. Never parse human-readable warnings as hidden protocol metadata.

## 8. Inference dependency reduction

| Work | Reliable deterministic path | Escalate or review when |
|---|---|---|
| Counts | Parse complete tokens, units and subject, preserving spans. | “A couple”, ranges, multiple phases or uncertain subject |
| Dates and money | Recognize explicit dates, currency symbols, decimal values and bounds. Keep original form. | Ambiguous date order, relative time, unspecified currency, deposit versus total |
| Quotes | Retain unique exact then normalized lookup. Index normalization and UTF-16 positions once per source per request. | Repeated or incomplete excerpts, instructions or changed meaning |
| Duplicate detection | Compare source, interval, topic and value. Compare question text plus compatible links. | Similar wording concerns different targets |
| Numerical contradictions | Retain page-count checks. Compare like amounts, deadlines and counts in the same context. | Different units, optional extras or unclear revisions |
| Numbered replies | Match unique explicit Q IDs before Agent 3. Use ordinals only with known order. Freeze option letters at send time. | Duplicate IDs, changed mapping, ambiguous yes, multiple targets or bare letters without verifiable wording |
| Checklist | Existing JSON and explicit trigger rules supply standard missing decisions and three distinct tentative options for vague terms. | Interpretation depends on intent |
| Coverage | Merge verified intervals per source. Label used, partially used or unused by meaningful token overlap. | A broad excerpt may conceal omissions. Show the original. |
| Brief | Retain Jinja2 and reviewed eligibility filters. Reuse the validated request-local snapshot where safe. | Never ask a model to fill missing facts |

Agent 3 handles remaining unstructured language only. Preserve literal proposal evidence. A bare “B” may be displayed beside its sent interpretation, but substituting the expanded wording as a quote would violate the existing apply check. Keep ambiguous shorthand open.

## 9. Incremental processing design

1. Compare the accepted baseline with verified proposed changes. Distinguish an addition, replacement, removal, clarification or unresolved conflict. Silence never means deletion.
2. Use stable requirement IDs, question links and explicit checklist dependencies. Seed changed values, evidence, status or review changes. Visit old and new dependency edges once with a visited set. Keep related context read-only.
3. Reassess only affected open decisions. For example, accepting online ordering can open payment and fulfillment questions. A budget-only reply leaves delivery and design alone. Add implied decisions as missing with no evidence. Preserve resolved answers and flag inconsistencies.
4. Reuse question IDs for the same decision. If wording or option meaning changes, invalidate the sent mapping. Never renumber surviving questions after filtering. Preserve unrelated source links, approved values and draft edits.
5. A new deliverable without an existing target goes to unmatched review and explicit manual add. A removal requires a reviewed rejection. Avoid silently converting a negative instruction into a deliverable. Keep new manual items outside confirmed scope.
6. Revalidate the batch, apply only selected changes, increment revision once per approved batch and append one record per applied proposal. Zero approvals do not advance revision. Check unchanged records against the baseline. Regenerate a comparison preview for dirty drafts.

## 10. Graceful degradation workflow

| Failure | What the user should see and retain | Recovery |
|---|---|---|
| All inference fails before extraction | “Intelligent analysis is unavailable. Your request is still here.” Keep any previous analysis visible. | Offer an explicit new manual workspace using the exact original source and empty project collections. No fake extraction. |
| Quote repair or gap analysis fails | Verified items, unresolved items, checklist questions and warning identifying the missing stage | Continue review. Do not rerun completed extraction within the request. |
| Matching or optional follow-up fails | Current answers, pending proposals, reply text, draft and history | Keep uncertain answers open. Preserve verified approved updates when only optional follow-up failed. Retry matching explicitly. |
| Model unavailable, API reachable | Highlight, add, edit, accept, reject, undo, classify manually, generate deterministic brief and checklist, copy and inspect history | Use existing review and render endpoints. Manual classification is a proposed tab-local label for organizing work. It cannot assign client confirmation or silently change public category fields. |
| API unreachable | Existing displayed work, local draft edits, checklist ticks, copy, history and pending local notes | Bounded health retries and manual reconnect. No server-side generation, validation or commits until reconnection. Compare submitted changes before retry. |
| Late result, invalid response or stale revision | Previous successful snapshot and unsent edits | Discard stale output, explain the mismatch and ask the user to review the current version. |

The existing demo remains explicitly labeled and separate. A failed live operation can never activate it. Avoid auto-retrying POSTs. A health response proves that the API answered, not that any model is ready.

## 11. Technical limitations and mitigations

Apply each row to the affected components in section 12. These are design risks and proposed tests, not reliability guarantees.

| Limitation | Root cause | Potential impact | Proposed mitigation | Remaining risk | Testing method | Priority |
|---|---|---|---|---|---|---|
| Model inconsistency | Different reasoning and ordering | Changing decisions | Stable app IDs and typed task boundaries | Different valid candidates | Reorder and paraphrase fixtures | P0 |
| Different JSON formats | Wrappers, coercion, truncation | Corrupt state | Strict parser and discard invalid attempt | Repeated rejection | Malformed and duplicate-key corpus | P0 |
| Context loss | Limits and interrupted calls | Missing prior decisions | Minimum complete context and checkpoints | Process death loses unsent work | Kill stage and exceed capacity | P0 |
| Delays | Sequential attempts accumulate | Browser timeout | Shared deadline, reserved return time and cancellation | Remote job may continue | Fake clock and stalled transport | P0 |
| Failed inference | Service unavailable | Analysis ends early | One eligible attempt at a time and partial results | Shared host outage | Scenarios 2–5 | P0 |
| Hallucinations | Plausible but unsupported interpretation | False promises | Quote, context and human gates | Nuance can escape rules | Negation, units and modality pairs | P0 |
| Missing requirements | Extraction omission | Incomplete scope | Checklist and Coverage Map | Broad quote hides a clause | Labeled omitted sentences | P1 |
| Conflicting outputs | Different claims fit same source | Approved work overwritten | Compare scope, quarantine conflict and require approval | Implicit conflicts may remain | Cases 6 and 6b | P0 |
| Privacy | More potential destinations | Unapproved disclosure | Preauthorize every destination, minimize context, avoid persistent storage | Operator data handling requires verification | Reject unknown destination and inspect synthetic logs | P0 |
| Maintenance complexity | Adapters and parallel contracts drift | Partial compatibility | One interface, parity fixtures, task admission tests | More configurations to maintain | Same suite against each adapter | P1 |
| State corruption | Stale response or edited snapshot | Lost approvals | Copy, validate, compare and swap | A stateless API cannot authenticate full history | Replay, link mutations, dirty drafts | P0 |
| Duplicate processing | Repeated clicks and retries | Waste or double application | Busy guard and revision checks first, scoped cache later | Unknown remote completion | Double-click and invalidation fixtures | P0/P2 |
| Total unavailability | All models offline | No intelligent extraction | Manual start, deterministic tools and clear notice | API still required for rendering | Disable all adapters and finish manually | P0 |


## 12. File-by-file modification plan

**Future work only.** Paths below use B for `backend/app/` and F for `frontend/src/`. New modules follow §8. Keep the existing stack and dependencies unless an approved implementation later proves a specific need.

| Priority | Existing files | Proposed work and new files |
|---|---|---|
| P0 | B `config.py`, `main.py`, `services/llm_client.py` | Keep Ollama as one adapter. Wire a fixed eligible list, neutral exception types and parser in new `services/inference.py`. Put bounded selection in new `services/sequential.py`. Do not register any test double in app code. |
| P0 | B `agents/extractor.py`, `agents/gap_analyst.py`, `agents/reply_matcher.py` | Inject typed calls for all tasks including repair. Keep task prompts and schemas. Separate explicit sample behavior from live recovery. |
| P0 | B `core/orchestrator.py`, `core/state_validator.py`, `routes/review.py` | Own immutable stage results, budget and transition checks. Decouple imports from transport. Keep `schemas/project.py`, `schemas/replies.py` and `routes/analyze.py` public shapes fixed. |
| P0 | B `core/verifier.py`, `core/pages.py`, `core/brief_builder.py` | Add `core/claim_guard.py` for contextual and whole-token checks. Extend existing conflict path. Preserve `templates/project_brief.jinja2` and approval rules. |
| P0 | F `services/api.ts`, `types/project.ts`, `store/projectStore.ts` | Add `services/contracts.ts` for runtime checks and `store/workspace.ts` for protected revisions, pending updates and manual start. Retain existing public types. |
| P0 | F `components/request/RequestInput.tsx`, `components/reply/ReplyInput.tsx`, `pages/HomePage.tsx`, `pages/AnalysisPage.tsx`, `pages/BriefPage.tsx` | Replace inaccurate location assumptions with deployment-appropriate disclosure. Show accessible recovery states, manual organization and safe reconnect. |
| P0 | B `main.py`, `core/orchestrator.py` and F `services/api.ts` | Add B `core/metrics.py` with bounded numeric counters and timers. No payload telemetry. |
| P0 | `backend/tests/test_api.py`, `test_orchestrator.py`, `test_hardening.py`, `test_replies.py`, `frontend/tests/quality.spec.ts` | Add `backend/tests/test_sequential.py`, `frontend/src/tests/contracts.test.ts` and `frontend/tests/recovery.spec.ts`. Move the experiment into isolated fixtures only after approval. |
| P1 | F `utils/evidence.ts`, `components/analysis/OriginalRequest.tsx`, `components/analysis/EvidenceHighlight.tsx` | Add `utils/coverage.ts` and `components/analysis/CoverageMap.tsx`. Reuse exact slice checks. |
| P1 | F `components/brief/ClientQuestions.tsx`, `components/reply/ProposedUpdate.tsx`, B `agents/reply_matcher.py`, `core/state_validator.py` | Add F `store/tickets.ts` and B `core/tickets.py`. Share deterministic answer rules between match and apply. Ship essential bare-yes rejection with P0 validation. |
| P1 | B `core/orchestrator.py`, `agents/gap_analyst.py`, `checklists/general.json`, `checklists/website.json` | Add `core/scope_diff.py` and `core/dependencies.py` for old versus new decisions and selective follow-up. |
| P2 | B `core/verifier.py`, `core/orchestrator.py`, F `store/projectStore.ts` | Add request-local source indexing and F `store/analysisCache.ts` only after measurement and invalidation tests. |
| P0 readiness, P3 qualification | `backend/env.example`, `frontend/env.example`, `render.yaml`, `frontend/vercel.json`, `README.md`, `docs/architecture.md` | Document deployment assumptions first. Preserve demo defaults and disabled automatic deployment. Change actual settings only with authorization. Add a synthetic compatibility report for each later approved target. |

## 13. Deployment readiness assessment

**Verdict.** The frontend and API have independent build paths. The current repository does not demonstrate laptop-independent live inference.

| Verified dependency | Consequence and proposed check |
|---|---|
| `frontend/vite.config.ts` proxies `/api` to `127.0.0.1:8000` during development. `frontend/env.example` defaults to `/api`. `frontend/vercel.json` builds `dist` with no API rewrite. | For separate hosting, build with the actual approved HTTPS API base including `/api`, or supply a verified same-origin route. Test the built site without Vite. Never place private settings in frontend variables. |
| `FRONTEND_ORIGIN` defaults to `http://localhost:5173`. FastAPI uses an explicit origin list. | Set the exact hosted frontend origin and verify preflight, health, limit header and POST responses from it. Do not allow arbitrary origins. |
| `render.yaml` selects backend directory, Python 3.12.14, pinned dependencies, Uvicorn on `$PORT`, health path, demo mode and automatic deploy off. | Preserve startup independent of live inference. Verify the actual runtime supports the Python generic syntax and bundled dependencies. API health alone does not prove live readiness. |
| `llm_client.py` uses loopback only. | In a hosted process loopback means that host. It cannot reach a separate inference machine this way. An authorized colocated runtime or independently reachable authorized adapter is required. Changing only the model string cannot do this. |
| Prompts, checklist JSON and template are repository-relative files loaded at import. Test paths use local Chrome and a virtual environment. | Include runtime assets in the backend artifact. Smoke-test imports from a clean working directory. Keep browser tools and virtual environments out of runtime assumptions. |
| Browser and backend timeouts assume long-running requests. | Check the actual approved host's request deadlines, cold startup, capacity and network behavior before selecting budgets. Do not promise uninterrupted service. |

**Future verification.** From a separate device with the developer laptop off, confirm that the built frontend can reach the API, complete a synthetic live request, review, generate, match and apply. Disable inference in an authorized test environment and repeat manual completion. Verify destination disclosures and reset behavior. No deployment, paid resource, external inference call or live hosting check was performed.

## 14. Testing methodology

### Actual local checks

| Run | Result | What it establishes |
|---|---|---|
| Backend virtual environment, `python -m pytest -q` | 73 passed | Existing API, evidence, orchestration, hardening, brief and reply tests |
| Frontend `npm.cmd run test` | 6 passed | Existing Vitest component and state cases |
| `npm.cmd run typecheck` and `npm.cmd run lint` | Passed | TypeScript and lint checks |
| `npm.cmd run e2e` | 12 passed | Chrome against local demo servers including failure mocks, mobile and review flows |
| Section 5 offline experiment | Six scenarios plus 6b passed | Scripted sequencing, validation and preservation in the tested process |

The existing test runs produced **91 automated test passes** across the three test suites. Simulation assertions are counted separately. These runs give no live model score or cloud uptime estimate.

### Proposed measurements

Use a fixed synthetic corpus, independent expected labels, pinned app and model versions, identical hardware and matched input sizes. Report task, mode, sample count, failure count, cold and warm results separately. Compare a single candidate and a sequence under the same total budget. Use medians and tail percentiles where sample sizes support them. Keep simulated, demo and actual hosted results in separate reports.

| Metric | Calculation |
|---|---|
| Total processing | Browser submit to usable result or failure. Separately record backend elapsed time with a monotonic clock. |
| Agent and stage duration | Time each extraction, repair, gap, match, verification and rendering stage. Include failed attempts and record queue time separately. |
| Schema success | Valid task outputs divided by all returned outputs. Also show per-operation success after retry and transport failures separately. |
| Evidence success | Unique verified excerpts divided by attempted excerpts before and after repair. Score semantic support separately. |
| Inference work | Actual dispatched attempts per task and workflow, including failures and repairs. |
| Duplicate work prevented | Coalesced submissions, reused validated stages and cache hits by reason. Verify against call traces. |
| Recovery | Interrupted eligible operations completed through another implementation divided by interrupted eligible operations. Report partial and manual outcomes separately. |
| State preservation | Interruptions preserving every expected completed item, approval, revision, draft and pending action divided by interruptions tested. Compare synthetic snapshots directly. |
| Unsupported confirmations | Independently adjudicated unsupported confirmed claims divided by confirmed claims. Repeat for accepted brief facts. Track omissions as a separate count. |
| End-to-end completion | Sessions reaching the predefined reviewed brief or reply-application goal divided by started sessions, split by full, degraded and manual paths. |

Report zero denominators as unavailable. Use fixed stage labels and bounded aggregate counters. Do not log text, excerpts, amounts, raw exceptions, credentials, identifiers, hashes, prompts, drafts or screenshots of real projects. Avoid client data in traces and test artifacts. No performance gain is claimed.

## 15. Implementation priorities

| Priority | Scope | Dependency |
|---|---|---|
| P0 · Essential | Contract fixtures, failure categories, privacy and deployment checks, sequential runner, evidence and ambiguity gates, protected state, manual recovery and counters | Baseline and explicit authorization policy |
| P1 · High-value | Coverage, sent tickets, scope comparison and dependency-aware updates | Validated P0 transitions and source positions |
| P2 · Performance | Indexed verification, measured deterministic shortcuts and cache with proven freshness | Counters, parity and isolation tests |
| P3 · Future | Wider multilingual corpus and additional authorized model qualification | Suitable infrastructure and explicit permission |

## 16. Regression risks

- **Approval drift.** Compare pre/post project snapshots. Reject unexplained changes to accepted facts. Verify order changes cannot retarget approvals.
- **Latency multiplication.** Use a fake clock to prove one attempt in flight, a finite attempt count, prompt cancellation and no dispatch after exhaustion. Include repair and follow-up.
- **Parser changes.** Compare public schemas and fixtures in both runtimes. Exercise valid mixed-language inputs, missing values, unknown keys, duplicate IDs and malformed success responses.
- **Manual work loss.** Inject late responses, reset cancellation, rejected proposals, multi-round edits and dirty drafts. Check source slices, option mappings, checklist ticks and clipboard fallback.
- **False confidence.** Repeat case 1 with an explicit expected contradiction after adding numeric checks. A faster result with more unsupported approvals fails the release gate.
- **Rollback.** Keep one authorized implementation usable through the same checks. Disable optional cache or secondary selection independently. Never roll back to fake live output.

## 17. Acceptance criteria

- [ ] Existing automated suites, production build, interface fixtures and unchanged §9 and §17 contracts pass. Existing three agents, sample labeling and deterministic brief remain available.
- [ ] Each agent and repair task can run against an injected implementation without importing a specific transport. No test double can be selected in production.
- [ ] Repeat all six scenarios and 6b against the future real runner. Assert attempt order, no overlap, bounded deadlines, no repeated completed extraction and no automatic switch on policy or quota denial.
- [ ] Invalid shapes, stale revisions, broken links, unsupported claims, ambiguous yes and conflicting amounts cannot silently become agreed scope. Verified highlights retain exact positions.
- [ ] All-model outage with a reachable API permits manual creation, local classification, editing, review, deterministic checklist and brief, history and copying. API outage accurately limits actions and retains browser work.
- [ ] A later reply preserves unrelated approvals, stable question links, original messages, manual drafts and pending decisions. No revision change before approval of a proposed update.
- [ ] Two isolated tabs share no cached project content. Edits, reset, stale configuration and unknown freshness prevent reuse. No sensitive content appears in captured metrics.
- [ ] Before claiming hosted readiness, complete the independent-device checks in section 13 with explicit permission. Record actual measurements and outstanding failures.

## 18. Recommended development milestones

1. **Freeze behavior.** Add schema parity, negative fixtures, timing counters and data permission checks. Retain a single implementation initially.
2. **Separate execution.** Inject the neutral task boundary, introduce the bounded runner and move offline doubles into tests. Repeat section 5 against the actual runner.
3. **Protect continuity.** Deliver contextual verification, response checks, revision protection and manual recovery. Prove behavior during an outage before adding innovations.
4. **Improve review.** Add coverage, sent options, scope comparison and affected-decision traversal. Verify a second reply and a dirty brief together.
5. **Measure and qualify.** Optimize only proven duplicate work. Evaluate any separately authorized target on synthetic fixtures. Keep deployment a separate approval decision.

**Approval boundary.** This document and the isolated experiment complete planning. Implementation, configuration changes, external qualification, publication and deployment remain pending.
