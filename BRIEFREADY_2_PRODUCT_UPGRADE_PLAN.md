# BriefReady 2.0 product upgrade plan

**Historical planning baseline.** The local implementation now includes private workspaces and verified client invitations. See [current setup and limits](README.md#freelancer-and-client-workflow).

Build a private freelancer workspace and a verified client questionnaire around the current review engine. First prove that a real recipient can answer a small set of questions, the right freelancer can review them, and both can understand what will be saved. Add business intelligence and visual ranking only after this workflow is safe.

**Reading key.** Section 1 records the current working tree. The remaining sections are proposals. Time limits, effort estimates, thresholds and defaults are suggested product decisions for review. No accounts, tables, design assets, services or migrations have been created. P0–P3 below refer to **2.0** priorities. The earlier reliability and deployment work remains the baseline.

## 1. Existing codebase audit

Reviewed [BriefReady.md](BriefReady.md), [the original master prompt](docs/master-prompt.md), [architecture and verification notes](docs/architecture.md), [the reliability audit](BRIEFREADY_ARCHITECTURE_UPGRADE.md), [the multi-model plan](MULTI_MODEL_ARCHITECTURE_PLAN.md), [the cloud guide](CLOUD_DEPLOYMENT_GUIDE.md), implementation, configuration and tests. The audited baseline is `04ccd37` on `briefready/cloud-inference` plus local frontend changes. See [cloud configuration](CLOUD_SETUP.md) and [the frontend status report](FRONTEND_IMPLEMENTATION_STATUS.md). The earlier frontend milestone delivered styling and controls. Product M1 below means private accounts and data isolation, which are still pending.

| Verified in the repository | What to reuse | What is missing |
|---|---|---|
| `frontend/src/pages/Entry.tsx`, `workspace.ts`, `components/layout/Navbar.tsx` | Panther introduction, demo registration, login, workspace naming and logout | The browser remembers a name. It never verifies credentials or grants server permissions. A saved name must never unlock private data. |
| `frontend/src/pages/HomePage.tsx`, `AnalysisPage.tsx`, `BriefPage.tsx` and `store/projectStore.ts` | One tab workspace, previous review, manual entry, evidence, draft comparison, checklist, reply review and copy | Account routes, multi-project dashboard, client-only screens and saved versions |
| `services/api.ts` and `contracts.ts` | Runtime response checks, typed errors and stale-state protection | Fetch explicitly omits credentials. The private API needs a separate session-aware client. |
| `backend/app/main.py`, `routes/` and `schemas/` | Seven public routes, strict Section 9 models, size limits and configured origins | No identity, ownership checks, tenant database or background deletion. Today the browser submits the entire project. |
| `agents/`, `core/orchestrator.py`, `core/verifier.py`, `core/claim_guard.py` and `core/state_validator.py` | Extraction, targeted repair, exact source offsets, ambiguity checks, gap analysis, reply proposals and revision checks | A valid snapshot proves internal consistency, never who owns a project. Context checks remain heuristic. |
| `checklists/general.json`, `website.json` and `agents/gap_analyst.py` | Existing questions on objectives, deliverables, cost, timing, revision and acceptance, plus website decisions | No business-specific decision graph, round history, classifier or visual retrieval |
| `core/brief_builder.py` and `templates/project_brief.jinja2` | Deterministic technical draft, manual notes, outstanding decisions and deliverables | Separate business and design outputs, independent versioned editing and privacy controls |
| `services/inference.py`, `sequential.py`, `hosted.py`, `cloud.py`, `llm_client.py` | Typed tasks, bounded sequential recovery, Groq and Cloudflare adapters, optional hosted transport and local development | Live failover was not verified in this audit. A failed request cannot recover unsent work after a process crash. |
| `render.yaml`, `frontend/vercel.json`, dependency manifests and test suites | Distinct frontend/API builds, demo mode, mobile and outage checks | No SQLAlchemy, Alembic, PostgreSQL driver, identity service or verified email delivery configured |

**Test evidence.** The integration report records 151 Python, 26 frontend unit and 19 browser tests passing before the latest entry flow. The subsequent opening and foundation checks covered demo access, not real identity. No new tests were run in this planning update. Keep the approval, outage, evidence, mobile and inference regression suites. The private platform needs the new tests in section 19.

### Where the requested features stand

| What the freelancer wants | Available today | Where it belongs in the proposed app |
|---|---|---|
| Return to a private account | A local demo that accepts test credentials | M1 · Sign in → Create Workspace → My Projects |
| Reopen a client project | One temporary project that clears on refresh | M2 · My Projects → Client → Project |
| Send each client a private link | Copy questions and share them manually | M3 · Project → Invite client → Verify recipient → Copy link |
| Ask precise follow-ups | Questions about gaps in the request | M3 pilot and M5 expansion · Client questionnaire, three to five decisions per round |
| Compare relevant sample sites | Text suggestions only | M4 manual examples, M6 ranked previews, M7 model evaluation |
| Revisit submitted replies | Paste a reply and review changes in the current tab | M4 · Project → Conversations, ordered by submission time |
| Control what is retained | Reset clears the current tab. No saved chat archive exists. | M2 sets the policy. M3 enforces it on submission. M4 adds conversation deletion and history controls. |

The private workspace and client pages are separate. A freelancer opens an invite through the project editor. A client opens only the published questionnaire using the link and a code sent to the intended address. Never trust a workspace name, URL parameter or browser flag to identify the owner. Demo work stays outside private accounts unless the owner explicitly imports it.

## 2. Revised product requirements

| Previous rule | 2.0 decision and boundary |
|---|---|
| No accounts or authentication | Explicitly superseded for freelancers. Clients receive narrow, temporary access without an account. |
| No permanent database and refresh clears work | Explicitly superseded for authorized saved content. Retain the original temporary workflow, including its reset warning. Refresh restores only data the owner chose to save. |
| Stateless API and client-supplied snapshots | Keep interchangeable FastAPI workers. PostgreSQL owns saved revisions, permissions and session state. Browser data is a proposed edit. |
| No messaging integrations or autonomous outreach | Use transactional verification and recovery only. Freelancers choose when to share links. Do not auto-send proposals, questions or reminders. Confirm a permitted delivery channel before launch. |
| Preserve sources and change history indefinitely within a project | Retention and deletion take precedence. Remove copied evidence and invalidate affected facts when their source is removed. Never invent replacement quotes. |
| No vector database, training or website generation | Compare classifiers on approved examples. Begin with rules and metadata. Postpone trained classifiers until a separately approved evaluation. Recommend existing original or licensed previews. No website generator or vector service required. |
| Three agents, source-grounded facts, Section 9 and Section 17 | Preserve these. Business classification and ranking are ordinary services. New private operations use additive routes and separate schemas. |

**Release boundary.** The first release must support a verified invitation, a reviewable answer, privacy-aware delivery, explicit approval, four editable outputs and deletion. For an unknown business or an inference outage, the freelancer can choose a category, edit the questionnaire and complete the brief manually.

## 3. Freelancer journey

1. Register, verify email and sign in. Choose **Create Workspace** and name the first workspace. On later sign-ins open the existing workspace. Repeated clicks must never create duplicate workspaces. Show current retention choices before the first project.
2. Create or select a client. Enter a project name and original request. Choose temporary analysis or explicitly save the request. Correct suggested business fields and leave unknowns blank.
3. Review existing claims and conflicts. Preview the exact client-facing introduction, question order, options, reference designs and storage notice. Internal notes remain private.
4. Select the recipient, expiry and delivery policy. Publish a version, copy the invitation and share it personally. Monitor issued, verified, in progress, submitted, expired, replaced and revoked states.
5. Open the authorized conversation. Compare suggestions side by side with verified answers. Approve or decline each scope change. Add private notes separately. A new client response never overwrites approved work.
6. Edit, compare, copy and optionally save the four outputs. Review what will expire. Revoke access, delete a conversation or close the account from settings.

### First end-to-end example for approval

A freelancer receives “I need a website for my bakery.” The first round asks four questions. Suppress any decision already answered by the original request.

1. What should visitors be able to do first? Choose browse cakes, request a quote, place an order, or another goal.
2. Who do you most want to reach? Choose individual buyers, event planners, businesses, or another audience.
3. Do you accept custom cake orders? Choose yes, no or unsure.
4. How do customers receive orders? Choose pickup, delivery, both, or no online orders.

For a yes on custom orders, ask separately which sizes are offered, which flavours are available, whether customers can add a message, whether they can submit a reference image and how much notice is needed. For no, skip all five. For unsure, leave the decision open. If the owner already specified 48 hours of notice, ask only the other four questions. Use stable IDs when the order changes.

Show three original or licensed bakery previews with distinct purposes. A gallery emphasizes custom cakes, a menu emphasizes everyday pickup, and an inquiry page emphasizes event bookings. The client can select the gallery layout and menu colours together. Do not infer a font choice or an order system. A client who rejects the gallery should not see it again unless they undo the rejection.

With saved history enabled, a completed submission appears once in the chosen project conversation, even after a network retry. Reopening it on another device shows the actual questions and replies. Approval changes the brief separately. Deleting the conversation removes access to its messages and flags any affected evidence. Turning history off stops new saves and leaves earlier chats available for separate deletion. Test this journey with a second freelancer and a second client who must see none of the first project.

## 4. Client journey

The first screen shows only BriefReady and a verification action. After recipient verification, show the freelancer's approved display name, project introduction, purpose, time estimate, privacy summary and expiration. Do not show the original internal request by default.

The client answers three to five relevant questions at a time, can go back, compare visual references and mark uncertain answers. Before sending, display an editable summary of their words, explicit choices, skipped questions, design attributes and retention terms. Ask for an affirmative submission. Show a receipt with time and status, plus a warning if delivery expires. A submitted link becomes read-only for its short confirmation window and cannot reopen the conversation.

**Example.** A bakery owner chooses custom cake orders and likes the colours of reference A and the gallery of B. The next round asks about cake options. The designer sees those two explicit preferences and the unanswered lead-time decision. A preference for either reference's fonts remains unknown.

## 5. Updated technical architecture

```mermaid
flowchart TD
  F[Freelancer dashboard] -->|Owner session| W[Private workspace routes]
  C[Client questionnaire] -->|Verified invitation session| V[Restricted client routes]
  F -->|Optional temporary use| L[Existing stateless routes]
  W --> I[Identity and authorization]
  V --> I
  I --> S[Project and discovery services]
  S --> D[(PostgreSQL via SQLAlchemy)]
  S --> K[Decision rules and design catalogue]
  S --> O[Existing orchestrator]
  L --> O
  O --> A[Extractor, gap analyst, reply matcher]
  A --> T[Sequential inference interface]
  O --> B[Verifier, Claim Guard and brief builder]
  B --> W
  J[Scheduled expiry and deletion command] --> D
```

Keep a single FastAPI application with separate routers, request schemas and permission dependencies. Keep React, TypeScript, Zustand, Vite, Pydantic and Jinja2. Introduce a SQLAlchemy 2 session per transaction and Alembic migrations. The identity provider and mail channel are external capabilities subject to eligibility. No microservices, message broker or fourth agent.

**Trust boundary.** Load a saved project using the authenticated owner and database revision. Prepare a minimal input, release the database connection, run permitted inference, validate evidence, then reopen a short transaction. Recheck ownership, deletion state, policy version and revision before committing. Discard stale results. The invitation path returns an explicit client-safe projection. It never serializes a full Project.

**Failure boundary.** Payment for hosting is outside this plan. When identity or PostgreSQL fails, private routes fail closed. Preserve unsent work in the active tab and offer retry. Keep independent temporary mode available without auto-copying private content into it.

## 6. Database schema and relationships

Use PostgreSQL UUID primary keys and UTC timestamps. Store Section 9 string IDs separately with project-scoped uniqueness. Each tenant row carries `workspace_id`. Each project child also carries `project_id`. Composite foreign keys enforce that parents belong to the same workspace and project. Where a column is optional, document the allowed null state in the migration.

| Table | Key fields and integrity | Lifetime |
|---|---|---|
| `users` | Unique identity issuer and subject pair, verified email, display name, state, session generation | Until account deletion |
| `workspaces` | Unique owner user ID, name, created time. One owner per workspace. | Follows account |
| `clients` | Workspace, name, protected recipient address, verified contact version | Explicit deletion or workspace removal. Require confirmation for linked projects. |
| `projects` | Workspace, client FK, public project ID, title, status, revision, business fields with provenance, original source reference | Until deletion, with independent source expiry |
| `invitations` | Project, questionnaire version, recipient binding, unique token digest, generation, expiry, status and revocation/submission times | Revoke at replacement or deletion. Purge secrets on terminal state. |
| `questionnaires` | Project, version, published introduction, rule version, policy version and state. Unique project/version. | Published versions immutable while referenced |
| `responses` | Questionnaire question FK, invitation, round, answer state, structured choice, optional expiring text, submission key | Follows disclosed answer policy |
| `conversations` | Project, invitation, channel, status, policy snapshot, expiry | Delete as a unit or expire |
| `messages` | Conversation, sequence, author kind, content, original source link, expiry. Unique conversation/sequence. | Same or shorter lifetime than parent |
| `design_templates` | Shared catalogue, template version, metadata, preview path, author, license, attribution, release status | Versioned catalogue. No private client material. |
| `design_preferences` | Project, template version, attribute, choice, explicit feedback, provenance, approval and expiry | Independent preference setting. Free text obeys raw-message restrictions. |
| `requirements` | Project, stable Section 9 ID, category, title, value, status, review status, origin, reason and current revision | Approved structured facts under project policy. Purge dependent raw text. |
| `project_briefs` | Project, kind, version, base revision, edited content, provenance references, expiry. Unique project/kind/version. | Independent output policy |
| `change_logs` | Project, revision, event ID, actor kind, target, changed fields and evidence references | Retain minimum event metadata. Never duplicate raw answers in audit payloads. |
| `privacy_settings` | Workspace defaults and optional project override, policy version, history mode, durations, brief/design switches and update time | Versioned while applicable. No conversation content. |

**Additional supporting tables.** `sessions` and `verification_challenges` hold revocable session or challenge digests, purpose, grant, expiry and attempts. `sources` holds immutable original text only when allowed. `requirement_evidence` references a source plus UTF-16 interval, with exact quote reconstructed on read. `questions` and `question_requirements` preserve many-to-many links. `questionnaire_items` freezes client wording, stable key, round and ordered choices. `proposed_updates` records base revision and pending decisions. `submissions` enforces one final receipt per invitation. `delivery_envelopes` isolates short-lived encrypted content. A small delivery/deletion job table carries IDs and deadlines only.

**Integrity and performance.** Index owner, workspace/client, project/revision, active invitations, conversation sequence and expiry columns. Enforce valid state literals, nonnegative revisions and no evidence or value for missing decisions. Use an atomic update conditioned on the expected revision. Require unique idempotency keys per actor, project and operation. Resubmitting the same key and payload returns the same receipt. Reject a reused key with different content.

**Isolation.** The application derives ownership from a validated session. Apply owner filters on every list, detail, search, export and mutation. Add PostgreSQL row-level policies for tenant tables, with transaction-local scope and a restricted non-owner runtime role. The client role has access only to dedicated discovery queries. Use a separate migration role. Test with pooled connections and no scope set. [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) explains why table owners and privileged roles require special care.

**Deletion graph.** Cascade owned child rows from a project or workspace. Restrict accidental client deletion until the owner confirms linked project removal or reassignment. Deleting a conversation must never cascade into the entire project. Remove its source links, derived raw fields and copies under section 14 in one transaction. Shared catalogue assets survive tenant deletion.

**Migration plan.** Add tables and constraints in small Alembic revisions. Test upgrades on empty and seeded PostgreSQL, including role policies. No old server projects exist to backfill. Offer a deliberate “Save this project” action after login. Validate the legacy snapshot, remap IDs, recompute evidence and preview what will be stored. Never ingest an open tab without consent.

## 7. Authentication architecture

Use an eligible OpenID Connect identity service with hosted registration, verified email, login and password recovery. Integrate through [Authlib's Starlette client](https://docs.authlib.org/en/latest/oauth2/client/web/starlette.html) in FastAPI. No provider has been selected. Require support for the intended users, verified email claims, revocation and a documented account deletion process before adoption.

- Use the authorization code flow with PKCE, exact redirect registration, state and nonce. Validate issuer, audience, signature, expiry and email verification. Identify accounts by issuer plus subject. Never merge users because email strings match.
- Create the local user, workspace and default privacy settings in one idempotent transaction. A failed or unverified registration cannot read project data.
- Store an opaque random session ID in a Secure, HttpOnly, host-only cookie. Keep the digest and expiration server-side. Proposed freelancer idle timeout is 30 minutes with a 12-hour absolute cap. Rotate after login and sensitive changes. Logout revokes the session. Offer device listing and sign-out everywhere. Follow [OWASP session guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
- Prefer HTTPS app and API hosts under one controlled site, or a reviewed same-origin proxy. Default Vercel and Render domains are different sites. Test cookie behavior in browsers that block third-party cookies before launch. Permit credentialed requests only from explicit origins. Use backend-issued CSRF tokens and Origin checks on writes, following [OWASP CSRF guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).
- Profile changes use a field allowlist. Reauthenticate for email changes and deletion. Verify replacement email before switching. Use generic registration and reset messages, request throttling and single-use expiring recovery actions. Invalidate sessions after reset through provider events or an equivalent verified mechanism. See [OWASP recovery guidance](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html).
- On account deletion, disable access immediately, revoke sessions and invitations, then erase owned data and track identity-service deletion. Never claim external deletion before confirmation. Clear private tab state on logout, including drafts, selections and pending requests.

## 8. Private invitation architecture

**A link alone is insufficient.** The freelancer picks an existing client address and a published questionnaire. Store a digest of a cryptographically random 32-byte link token. Display the full link once for copying. If lost, replace it. Proposed validity is 72 hours by default, selectable from one hour to seven days.

1. Use an invitation landing page with the token in the URL fragment. Immediately clear it from browser history after reading it into memory. Exchange through a POST body. No third-party scripts, referral headers, analytics, URL-token logs or cached responses on this page.
2. Before verification, return generic instructions without names, business details, email hints or project data. Passive link previews never redeem invitations. On deliberate request, send a fresh code only to the prebound address. No recipient entry or redirection by the visitor.
3. Use an established secure token utility, a server-protected code digest, ten-minute expiry, five attempts, resend cooldown and per-recipient, invitation and network rate limits. Invalidate previous challenges on resend. Introduce stronger verification for sensitive projects if mailbox access is inadequate.
4. Successful verification consumes the challenge and issues a separate short-lived client cookie scoped in the database to one invitation, generation, project and questionnaire version. Proposed idle limit is 15 minutes, bounded by invitation expiry. A different browser must verify again. Never reuse the freelancer cookie as a client grant.
5. Every question, preview, answer and submit request checks active status, recipient version, grant, expiry and policy. Derive project and client from the grant. Ignore guessed IDs by rejecting the request. Use [OWASP authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) for permission checks on every operation.
6. Revoke, replace, change the recipient or delete the project in a transaction that invalidates existing grants and challenges. Replacement creates a new secret and generation. Lock the invitation during final submission and recheck validity. A concurrent revoke must win if it commits first. Idempotent retries return the original receipt without duplicate messages.

A forwarded link cannot supply the second code. A compromised or shared mailbox remains a risk. Revocation prevents new access but cannot recall a screenshot or a previously copied answer.

## 9. Business classification methodology

Produce a separate BusinessProfile with category, subcategory, audience, goals, purpose and journeys. Each field carries a value or null, evidence reference if available, source kind, confidence when measured and review state. Distinguish unknown from a confirmed negative. An inferred category may suggest questions. It cannot authorize a feature.

1. Use direct client selections and explicit phrases first. Match business context, handle negation and keep exact source spans. “I photograph restaurants” is a photography service with restaurant clients. “I design software architecture” needs clarification before suggesting buildings.
2. Compare the request with curated examples and exclusions for each category. If scores are weak, close or out of domain, ask the freelancer. General business is a legitimate category, separate from unknown.
3. Extract audience, goals and purpose only when stated. Represent a journey as ordered steps with evidence or mark it as a candidate question. A bakery does not automatically sell online. Avoid sensitive inferences or collection of patient details.
4. Allow manual correction with attribution. Preserve prior approvals. Recompute only unanswered questions and rankings that depend on the changed field. A freelancer's correction remains distinct from client confirmation.

## 10. ML model comparison

| Candidate | What it adds | Cost and failure mode | Recommendation |
|---|---|---|---|
| Explicit selections and deterministic phrase rules | Transparent, quick, works offline | Misses paraphrases and mixed businesses | P0 baseline and permanent fallback |
| Word and character TF-IDF with cosine similarity | Matches weighted terms against labeled category descriptions, handles spelling variants | Literal overlap can favor incidental words | P1 first comparison. Use [scikit-learn text features](https://scikit-learn.org/stable/modules/feature_extraction.html). |
| TF-IDF with logistic regression or linear SVM | Learns combinations of terms | Requires labeled examples, consent and separate training approval. Scores need calibration. | P2 experiment only if simple retrieval fails |
| Lightweight multilingual sentence embeddings | Captures related phrases with little shared vocabulary | More memory and CPU. Similarity is not a probability. | P2 compare a candidate such as [multilingual MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) against the same baseline |
| Metadata filters and explicit preference weights | Interpretable design matching and exclusions | Weak or inconsistent tags reduce relevance | P1 design default |
| [CLIP](https://github.com/openai/CLIP) image and text representations | Compares visual previews with descriptions in a common space | Image processing and model memory. Can confuse visual style with business semantics. | P2 offline catalogue experiment. Never infer approval. |

**Evaluation protocol.** Start with a proposed 30 independently labeled examples per category plus unknown, multi-business and multilingual cases. Use original synthetic or permitted examples only. Split by business and paraphrase family before tuning. Include Hinglish, negation, short requests and labels that should be left open. Reserve a blind test set. Compare the same examples with the same category definitions. Use cosine similarity only within a single embedding space.

Measure macro F1, per-category precision/recall, unknown rejection, wrong confident predictions, freelancer corrections, latency and peak memory. Report both accuracy on classified examples and the fraction left unanswered. Choose thresholds on validation data and freeze before testing. Prefer the simplest candidate that improves missed or wrong decisions without increasing unsupported confirmations. No classifier, benchmark or design model has been run here.

## 11. Adaptive question generation

Extend Agent 2. A deterministic selector owns eligibility, ordering and stopping. The existing analyst can refine wording or propose a missing conflict question. Validate its output against allowed decision keys and fall back to approved copy if inference fails. Avoid sending private notes or unrelated histories.

### Proposed knowledge base

Use versioned JSON, loaded beside the existing checklists. Each entry contains a stable decision key, applicability, prerequisites, exclusions, answer type, options with stable codes, custom-answer policy, priority, source of the rule and approved plain-language wording. Validate references and reject cyclic rule sets at startup.

| Business | Example question | Conditional next decision |
|---|---|---|
| Bakery | Do you take custom cake orders? | If yes, ask about flavours, sizes, personal messages, reference images and booking notice. |
| Restaurant | How should guests request a table, if at all? | If reservations are offered, clarify confirmation and party size. |
| Fashion | How do customers choose the right size? | If sizes vary, ask where sizing guidance comes from. |
| Education | What should a prospective learner do after reading about a course? | For applications, ask about deadlines and who receives them. |
| Real estate | How should people express interest in a listing? | If viewings are offered, ask how requests are arranged. |
| Photography | What kinds of work should visitors see first? | If galleries are private, ask how access is granted. |
| Architecture | What information should accompany each completed project? | If plans are shown, confirm publication permission. |
| Healthcare | What general information should visitors find before contacting the practice? | If appointments are requested, ask about approved contact channels. Do not request patient histories. |
| Salon | How should visitors choose a service? | If bookings are offered, clarify staff selection and availability. |
| General business | What is the main action visitors should take? | If inquiries matter, ask who handles them and how. |

### Shared decision library

| Decision | Client-facing prompt | Example options |
|---|---|---|
| Objective | What would make the site useful to your business? | Inquiries, purchases, information, another outcome |
| Customers | Who should find it most useful? | New customers, returning customers, both, describe another group |
| Offer | What should appear first? | Products, services, examples of work, another priority |
| Functionality | What should people be able to do on the site? | Browse only, contact you, request a service, describe it |
| Journey | After someone gets in touch, what happens next? | Call, written reply, visit, other |
| Design | Which part of these examples feels right? | Colours, layout, typography, none |
| Content | Who will provide the text and images? | Client, freelancer, shared, decide separately |
| Budget | Do you have a spending limit or range? | Exact amount, range, discuss first, prefer not to say |
| Deadline | Is there a fixed launch date? | Specific date, preferred period, flexible |
| Acceptance | How will you decide the work is ready? | Review agreed pages, try key tasks, specify another check |

Every applicable question offers Other with text, Unsure, Skip and Not applicable as appropriate. Avoid presuming a store, online payment, reservation or other feature. A negative answer can resolve a decision. Skip and Unsure do not count as confirmation.

### Selection and stopping

- Build the decision set from the original request, accepted requirements, client answers, business corrections, design choices, conflicts and unresolved dependencies. Use stable project decision IDs and separate immutable published item versions. Display numbers may change without altering identity.
- Suppress resolved, already presented, rejected or inapplicable items. Rank blockers first, then questions that unlock relevant branches. Select three to five at a time. When only one or two remain, show them as optional final clarifications on the review screen. Do not pad the round.
- After explicit answers, traverse only changed dependencies. Use explicit client choices for routing immediately, while scope still awaits freelancer approval. An edited parent makes child answers inactive and triggers a review notice. Never silently erase an approved requirement.
- Proposed cap is six rounds or 30 questions, whichever comes first. Stop earlier when no eligible decision remains, the client chooses Finish, or a round yields no new information. Park unresolved items for human review. Reopen a skipped question only by explicit choice.
- Preserve three distinct suggested interpretations for vague wording in the existing review flow. A bare yes cannot settle an either/or question. Never treat an option letter as proof of wording when the published choice mapping is unavailable.

**Bakery walkthrough.** Round one asks about the main goal, normal ordering channel and custom cake availability. Yes unlocks five follow-ups covering flavour, size, personalization, reference images and advance notice. No suppresses all five. Unsure leaves the parent open without showing those children. If the request already states a 48-hour notice, omit that follow-up. If the client changes Yes to No, explain which dependent answers will be excluded before submission.

## 12. Design recommendation pipeline

**Catalogue first.** Curate an initial target of three original or permitted previews for each category. Use different compositions, such as a photo-led portfolio, a compact service list and a step-by-step inquiry flow. Reuse an asset across categories only when genuinely relevant. The plan creates no template assets.

Each version needs a stable ID, business tags, accessible thumbnail and enlarged preview, style, colour swatches, typography, layout, navigation, photography, features, author, provenance, license and attribution. Record rights for fonts and images as well as layout. Exclude unpublished, expired or unverified assets from retrieval.

1. Filter using permitted assets, explicit exclusions and relevant business context. Include general examples when the category is unknown.
2. Rank initially by explicit likes, requested attributes and business relevance. Penalize dislikes and diversify the first three results. Explain each recommendation with visible tags. If there is no evidence of preference, call these examples.
3. Show side-by-side comparison on desktop and a switchable single preview on mobile. Offer keyboard-accessible enlargement, zoom, attribute selection, dislike, undo and written feedback. A client can select a palette from one design and navigation from another.
4. Re-rank remaining references after feedback. Keep rejected items out unless restored. Conflicting choices become a clarification. Require the client to review the combined selections. Store approved attributes separately from ranking scores and freelancer interpretation.
5. Later compare metadata alone against optional text and image similarity. Precompute public template vectors offline. Never mix incomparable raw scores or store private preference vectors by default. Evaluate top-three relevance, ranking quality, diversity, disliked-item leakage and time to a useful choice with independent raters.

This is retrieval of existing references. A selected example grants no rights to unlicensed content and does not promise a functioning site or automatically generate a design.

## 13. Conversation history architecture

Keep a typed timeline with labels for Client message, System question, Freelancer note, AI suggestion and Approved decision. Store actor, timestamp, sequence, question version, source reference and visibility. Derive the actor from the session. The client API returns only the approved introduction, published questions and that grant's own permitted answers. Separate private notes from the client projection at the query and serialization layers.

**Submission to review**

1. Lock the invitation and verify version, expiry, policy acknowledgement and idempotency. Validate option IDs against the frozen question version. Reject stale, hidden or foreign questions.
2. Store or temporarily deliver only the permitted fields. Keep consented original text separate from structured choices. Acknowledge success only after the selected delivery method succeeds.
3. Preserve existing Section 9 source types. Free text becomes a `reply` source when reviewed. Validate exact quotes with the verifier and Claim Guard. Use Agent 3 for unstructured answers and use known links for explicit structured choices. Store option identity and displayed wording separately. Never fabricate a sentence as evidence for a click.
4. Agent 1 extracts genuinely new free-text scope. Agent 2 revisits affected gaps only. Present conflicts and pending updates. The freelancer selects approvals. Check the base revision, apply once and preserve unrelated approved decisions.
5. If inference fails, show real submitted answers, retained evidence and pending decisions. Allow manual review and deterministic outputs. Do not substitute the demo.

### Four editable deliverables

| Output | Content and approval boundary |
|---|---|
| Business brief | Stated business, audience, outcomes, goals and journeys with unresolved fields visible |
| Technical project brief | Existing Jinja2 scope, functions, responsibilities, timing, acceptance and open issues |
| Design preference brief | Explicitly selected references and individual attributes, dislikes and unresolved conflicts. No inferred preferences promoted. |
| Deliverables checklist | Approved deliverables with independent editable labels and completion state. Exclude rejected, uncertain and removed work. |

Generate from one validated revision. Label confirmed facts, open questions, freelancer additions and suggestions separately. Link each fact to a permitted source, question version or reviewed choice. Keep edited output separate from approved facts. Regeneration opens a comparison. Provide copy for each output even when saving is off. Never publish private notes in a client-facing export by default.

## 14. Privacy and deletion policies

**Proposed conservative defaults.** Account, client contact and project shell are operational records. Saving a raw original request requires an explicit choice. Conversation history, generated outputs and design preference storage start off. Show the effective policy and exact expiration time before the first response and again at submission. A change in purpose or retention requires renewed acknowledgement.

| Mode | What happens | What the client must know |
|---|---|---|
| Saved history | Save permitted questions, answers and messages for 7, 30 or 90 days from submission. Default to 30 days when enabled. | The authorized freelancer can read the conversation until deletion or expiry. |
| Temporary delivery | With history off, hold one encrypted response package for up to 24 hours or until acknowledged receipt, whichever is earlier. No durable transcript or server draft. | A temporary copy exists. If never collected it expires. The freelancer may need to request a new submission. |
| Strict no-content-storage | Keep answers in client memory, use deterministic local question rules and offer reviewed copy/export for direct handoff. No background delivery, hosted inference or server answer drafts. | Invitation, verification and minimal status metadata still exist. Refresh loses answers. Downloaded or copied files are outside the application's control. |

**Important trade-off.** Offline asynchronous delivery and a guarantee of zero server content storage cannot both be promised. A strict-mode receipt says “Prepared for sharing” until the freelancer actually receives it. Do not mark an export as delivered. If asynchronous receipt is required, the client must explicitly agree to temporary delivery or saved history.

**Independent controls**

- Brief storage and preference storage each have their own choice and expiry. With history off, allow only explicitly disclosed structured decisions and approved attributes that the client agreed may survive. Remove copied prose, quotes, free-text feedback and private image descriptions from saved derivatives. If safe separation is uncertain, disable saving that derivative. Offer copy instead.
- Do not place raw messages in change logs, analytics, retries, crash reports, mail bodies, persistent browser storage, search indexes or ML training data. Minimize metadata and set explicit expiration for challenges, drafts and delivery jobs. Keep temporary content out of long-lived backups using a separate ephemeral storage boundary or externally managed expiring encryption keys. If unavailable, disable temporary delivery.
- When the original source disappears, remove quote copies and linked raw values from proposals, history, generated text and previews. A separately authorized structured decision may remain in a 2.0 decision record with its provenance type. Never return it as verified Section 9 evidence without a surviving source. Require fresh confirmation where needed.
- Turning history off stops future saves immediately. Display an inventory of previously saved data and separate choices to delete it now or retain only through its existing expiry. Never silently extend expiry. Turning history on cannot recover earlier deleted submissions. Apply the more restrictive policy to pending work until acknowledged.
- Delete one conversation or all in the workspace after ownership and scope confirmation. Deny access immediately across lists, details, exports, caches and pending jobs. Purge related copies and revalidate saved derivatives. Delete account requires recent authentication and a clear impact summary. Revoke all grants and sessions before asynchronous cleanup.
- Enforce expiry at read and write time, even when the cleanup scheduler is down. Run idempotent cleanup at least hourly, alert on lag and retry failures without payload logs. For durable backups propose a maximum 30-day rotation subject to host capability. Reapply deletion records before restoring access. Disclose backup lag and legally required exceptions before launch. Never promise instant physical erasure.

**Example client notice for temporary mode.** “Your answers will be available to the invited freelancer until [date and time] or until they collect them, whichever comes first. Conversation history is off. [List any separately saved choices and dates.] You can review your answers before sending.” If an authorized inference service processes text, identify that processing and its retention before the client agrees.

## 15. API contract extensions

Keep the existing public routes and payloads intact for temporary use. `GET /api/health` and `/api/sample` retain their current responses. `POST /api/analyze`, `/api/review`, `/api/generate-brief`, `/api/process-reply` and `/api/apply-updates` retain the original Section 17 contracts. None may fetch or update a saved record by a submitted ID. Never attach private session credentials to the legacy client.

Add private paths under `/api/v2`. The following names are proposed, with tests required before adoption.

| Route group | Operations and permissions |
|---|---|
| `/auth/register`, `/auth/login`, `/auth/callback`, `/auth/recovery`, `/auth/logout` | Start hosted identity actions, verify callback and revoke session. Use POST for state-changing application actions. |
| `/me`, `/me/sessions`, `/me/privacy` | Read and edit profile and defaults, revoke selected or all sessions, delete the account after reauthentication. |
| `/workspace`, `/clients`, `/projects` | Owner-scoped lists, search, create, read, update and controlled deletion. Never trust a supplied owner ID. |
| `/projects/{p}/business`, `/questionnaires`, `/invitations` under the same project | Save corrections, preview, publish, issue, list status, revoke and replace. Return the share URL once. |
| `/discovery/challenge`, `/discovery/verify`, `/discovery/current` | Limited public entry, then a separate verified recipient session. No unverified project lookup. |
| `/discovery/rounds`, `/discovery/preferences`, `/discovery/review`, `/discovery/submit` | Only current grant, permitted items and declared retention. Strict mode reviews locally. |
| `/projects/{p}/conversations`, `/conversations/{id}`, `/workspace/conversations` | Owner timeline and single or bulk removal with scope confirmation. No private timeline through a client route. |
| `/projects/{p}/analysis`, `/review`, `/proposals`, `/apply` under the project | Server-loaded sources and base revision. Client sends intent and approved IDs. Reuse existing core validators and transitions. |
| `/projects/{p}/outputs/{kind}`, `/projects/{p}/privacy`, `/templates` | Read, compare, edit or delete allowed output versions, configure project overrides and list licensed catalogue entries. |

**Compatibility mapping**

| Existing structure | Additive 2.0 representation |
|---|---|
| `Project`, `Source`, `Evidence` | A private ProjectView wraps the unchanged validated snapshot where permitted. Operational IDs, BusinessProfile, permission summaries and privacy version sit beside it. When raw history is unavailable, use a separate redacted view. |
| `Requirement`, `Question` | Preserve status, reviewStatus, origin, evidence, suggestedOptions and linked IDs. Additional Decision and QuestionnaireItem records hold answer types, applicability, sent order and option IDs. |
| `ProposedUpdate`, `ChangeRecord` | Use the current contract for verified literal replies. Add separate reviewed structured-choice events and actor metadata. Do not change the meaning of `proposedValue` or `verified`. |
| `BriefResult` | Preserve brief, deliverables and questions. OutputVersion adds kind, edit layer, provenance, version, base revision and retention. |
| `ErrorResponse` | Retain code, message, retryable and details. Use safe messages for invalid grants and hidden resources. |

Private writes require a current session, CSRF check, validated input and optimistic concurrency. Use 401 for missing authentication, a uniform unavailable response for inaccessible objects, 409 for stale versions, 422 for invalid input and 429 for throttling. A stale write must never overwrite a newer draft. Expired client sessions may be reverified only while the invitation remains active. Return no-store responses and field allowlists.

## 16. Frontend screens

| Screen | Primary interaction | Essential states |
|---|---|---|
| Sign in and verification | Register, recover access, verify email | Pending, expired, retry and sign out |
| My Projects | Create a project, search by client, see status and next decision | Empty, active, awaiting client, needs review and complete |
| Clients | Manage contacts and linked projects | Recipient changes warn that invitations will be revoked |
| Conversations | Read role-labeled timeline, approve changes and delete | History off, temporary expiry countdown, deleted and unavailable |
| Design References | Filter catalogue, compare saved choices and view feedback | Empty, mixed preferences, rejected and storage off |
| Project Briefs | Switch between four editable outputs and compare versions | Unsaved, stale, restored and copy-only |
| Settings | Profile, sessions, retention, delete all and delete account | Clear impact summary and recent sign-in |
| Project discovery editor | Business correction, question preview, invitation controls | Unsaved, published, in progress, submitted, revoked and expired |
| Client discovery | Verify, read terms, answer, compare, review and submit | Invalid grant, back, unsure, branch change, retry and receipt |

Keep the existing visual language and review panels. Use a dedicated client layout with no owner navigation or private data preloaded. Proposed paths include `/workspace/projects`, `/workspace/projects/:id` and `/discover`. The current build has one root page. Add tested page routing and Vercel refresh handling for these paths without rewriting API calls or assets into HTML. A verified client on a shared device needs an explicit Exit action.

On mobile, display a single question card or a short scrollable round. Show “Round 2 · 3 decisions left in this round” instead of a misleading fixed completion percentage. Include keyboard navigation, visible focus, accessible names, text descriptions for palettes, responsive previews and screen-reader announcements. Preserve unsent input on recoverable errors. Warn before leaving unsaved or strict-mode work.

## 17. File-by-file implementation plan

All paths below are **future changes**. B means `backend/app/` and F means `frontend/src/`. Files listed as new are proposals, not files created in this task.

| Priority | Existing files to extend or retain | Proposed new files and purpose |
|---|---|---|
| P0 | `backend/requirements.txt`, B `config.py`, `main.py`, `backend/env.example` | B `db/session.py` for connection lifecycle, `db/base.py` for shared metadata, `backend/alembic.ini` and `backend/alembic/env.py` for migrations. Keep legacy routes usable separately. |
| P0 | B `schemas/project.py`, `schemas/replies.py` remain contract references | B `db/models/identity.py`, `projects.py`, `discovery.py`, `privacy.py` and `outputs.py` for section 6. `backend/alembic/versions/` for constraints, policy migrations and indexes. |
| P0 | B `main.py` and `core/request_limits.py` | B `services/identity.py`, `core/access.py`, `routes/auth.py`, `routes/profile.py` and `schemas/identity.py` for identity callbacks, sessions, CSRF and account lifecycle. |
| P0 | B `routes/review.py`, `routes/reply.py`, `core/state_validator.py` | B `repositories/projects.py`, `services/projects.py`, `routes/workspace.py` and `schemas/workspace.py` for owner-scoped loading, validated actions and concurrency. |
| P0 | Existing public API remains isolated | B `services/invitations.py`, `services/verification.py`, `routes/invitations.py`, `routes/discovery.py` and `schemas/discovery.py` for restricted recipient grants, challenges, responses and receipts. |
| P0 | B `core/orchestrator.py`, `agents/reply_matcher.py`, `core/verifier.py`, `core/claim_guard.py` | B `services/submissions.py` connects explicit responses to current evidence and approval logic. `services/conversations.py` and `routes/conversations.py` implement separate role projections. |
| P0 | B `config.py` and `main.py` | B `services/retention.py`, `routes/privacy.py`, `jobs/purge_expired.py` and `schemas/privacy.py` for policy checks, expiry, deletion and retry-safe cleanup. |
| P0 | B `core/brief_builder.py`, `templates/project_brief.jinja2` and `routes/brief.py` | B `services/outputs.py`, `routes/outputs.py`, `templates/business_brief.jinja2` and `templates/design_brief.jinja2`. Reuse the existing checklist and technical renderer. |
| P0 | F `main.tsx`, `pages/Entry.tsx`, `workspace.ts`, `App.tsx`, `pages/HomePage.tsx`, `components/layout/Navbar.tsx`, `store/projectStore.ts` | F `pages/AuthPage.tsx`, `WorkspacePage.tsx`, `ClientsPage.tsx`, `SettingsPage.tsx` and `store/sessionStore.ts` for navigation and workspace switching. |
| P0 | F `services/api.ts`, `services/contracts.ts` and `types/project.ts` remain the temporary path | F `services/privateApi.ts`, `services/discoveryApi.ts`, `types/workspace.ts`, `types/discovery.ts` and `services/privateContracts.ts` for separate trusted response boundaries. |
| P0 | F `pages/AnalysisPage.tsx`, `pages/BriefPage.tsx`, `components/reply/ChangeLog.tsx` | F `pages/ProjectPage.tsx`, `ConversationsPage.tsx`, `OutputsPage.tsx` and `components/workspace/RetentionControls.tsx` for review, version editing and deletion. |
| P0 | Existing input, copy and error patterns | F `pages/DiscoverPage.tsx`, `QuestionnaireEditor.tsx`, `components/discovery/VerifyRecipient.tsx`, `QuestionRound.tsx` and `SubmissionReview.tsx` for the private client flow. |
| P1 | B `agents/gap_analyst.py`, `checklists/general.json`, `checklists/website.json` | B `knowledge/business/*.json`, `services/business_profile.py` and `core/question_policy.py` for classification rules, branches and stopping. |
| P1 | F `components/analysis/OptionPicker.tsx` for shared accessible option interactions | F `pages/ReferencesPage.tsx`, `components/discovery/DesignCompare.tsx`, `frontend/public/templates/` and B `services/design_ranker.py`, `routes/templates.py`, `knowledge/templates.json` for licensed references. Keep private assets outside public files. |
| P2 | B `services/inference.py` and `services/sequential.py` retain task boundaries | `backend/evaluation/classification.py`, `retrieval.py` and `fixtures/` for offline comparisons. Optional embeddings remain outside the default web worker. |
| P0–P2 | `backend/tests/`, `frontend/src/tests/` and `frontend/tests/` | Add `test_access.py`, `test_invitations.py`, `test_retention.py`, `test_outputs.py`, `test_questions.py`, `test_designs.py`, `workspace.test.ts`, `discovery.spec.ts` and `isolation.spec.ts`. |
| P0 | `frontend/package.json`, `frontend/vercel.json`, `render.yaml`, `README.md`, `CLOUD_DEPLOYMENT_GUIDE.md` | `docs/privacy.md`, `docs/restore-and-deletion.md` and `docs/identity-setup.md`. Document release gates, test environments and rollback. |

## 18. Infrastructure requirements

Keep a static Vercel-compatible frontend, Render-compatible FastAPI, authorized managed PostgreSQL, approved identity and transactional email, and a scheduled cleanup command from the same Python package. Reuse the configured inference adapters for authorized live requests. Keep provider credentials on the server. Serve public licensed previews as optimized static assets. Defer private image uploads, object storage and always-on model workers.

| Resource | Planning estimate or constraint | Verification |
|---|---|---|
| API memory and CPU | Previous local measurement was about 65 MiB peak for one worker without 2.0 or a model. Database sessions, identity and concurrency add overhead. Start with a small bounded connection pool. | Measure peak resident memory, CPU time, connection wait and failures at 1, 5 and 20 concurrent sessions. |
| Latency | Interactive questions should not wait on inference. Proposed warm p95 target below one second for deterministic saves and next-round reads. | Separate cold start, email delivery, DB, agent and end-to-end times. Preserve total task deadlines. |
| PostgreSQL | Illustrative 1,000 projects × 30 stored answers × 1 KiB ≈ 29 MiB of answer content. Add indexes, sources, versions, logs, backups and safety margin separately. | Sample real serialized synthetic projects and measure table growth and purge lag. |
| Design catalogue | 30 previews × 200 KiB ≈ 5.9 MiB before thumbnails. Thirty 384-dimensional float32 vectors occupy about 45 KiB before overhead. Model weights are a separate cost. | Measure transfer on mobile, lazy-load thumbnails and compare optional memory impact. |
| Operations | Monthly cost equals static hosting and transfer, API compute, database plus backups, email volume, identity users, scheduler, storage and approved inference calls. | Request current quotes before provisioning. Set alerts and hard spending limits where available. No free or paid service assumed. |

[Render's free plan](https://render.com/docs/free) describes idle sleep and expiry of free PostgreSQL databases after 30 days. It cannot be the sole durable store for a lasting account platform. [Vercel Hobby](https://vercel.com/pricing) is restricted to eligible personal, non-commercial use. Confirm suitability for a freelancer product. Keep a local or isolated test database for development. Never use production personal data in previews. No uptime or zero-cost commitment is made.

Before a hosted pilot, verify TLS, exact CORS, session behavior across browsers, migration permissions, backups, restore with deletion replay, sender verification, scheduler availability, retention commitments and outage recovery. Test from a second device with the developer laptop off. Do not open a public live inference endpoint until abuse and cost controls are approved.

## 19. Testing strategy

Preserve the 165 existing tests. Add new cases in the milestone that introduces each behavior. Use disposable PostgreSQL with real roles, migration tests, mock identity and mail delivery, synthetic clients, controlled clocks and the existing offline model doubles. SQLite cannot demonstrate the proposed PostgreSQL policies.

| Test group | Essential checks and pass conditions |
|---|---|
| Identity | Unverified email cannot enter a workspace. Registration retry creates one workspace. Expired sessions, logout, reset, revoked devices and deleted identities cannot read data. No identity merging by email alone. |
| Ownership | Create freelancers A and B and two clients under A. Exercise every list, detail, update, search, export, nested route and deletion under the wrong principal. Return no foreign records, including counts or private notes. Reuse a pooled connection between tenants. |
| Invitations | Forwarded link without code, wrong code, resend, rate limit, expiration, revocation, replacement, old browser grant and changed recipient all fail safely. Race submit against revoke. One submitted receipt survives double-click and retry. |
| Client privacy | Inspect returned JSON and browser state for internal notes, other recipients, raw identity tokens and prior projects. Test back navigation, exit and mobile refresh with separate browser contexts. |
| Business and questions | Label all ten business types plus unknowns. Verify correction, irrelevant question suppression, stable IDs, three to five questions per round, custom answers, ambiguous yes, no duplicates, maximum rounds and branch reversals. |
| Designs | Filter unlicensed assets, compare rankings, change a preference, dislike and undo. Verify explicit attribute combinations, accessible enlargement and no invented approval. |
| History and expiry | Test saved, temporary and strict modes with each brief/preference switch. Inspect database, jobs, caches and captured logs using synthetic markers. Stop the cleanup job and verify the API still denies expired content. |
| Deletion | Delete one conversation, all conversations, a project and an account. Confirm related raw text is absent from ordinary endpoints, search, evidence, exports and output versions. Rehearse rollback and backup restoration without restoring deleted access. |
| Existing engine | Replay verified extraction, fake quotes, conditionals, conflicting amounts, Unicode offsets, failed gap stages, all adapters offline, manual review, partial approvals and edited draft comparisons. |
| Concurrency and resilience | Race two revisions, repeat a submission, reconnect after a network drop, fail mail and database operations, interrupt model work during account deletion. No duplicate delivery, lost approval or resurrection of deleted content. |
| Four outputs | Verify attribution, missing-evidence behavior, approval filters, independent edits, comparison, copy and separate storage switches. |

Run pytest, Ruff, TypeScript, ESLint, Vitest, the production build and full Playwright suite. Add migration, isolation, retention and credential scans as release gates. Record counts for the new version separately. Human reviewers grade relevance and omissions on held-out examples. No current test proves these future features.

## 20. Risks and mitigations

| Risk | Mitigation and remaining limit |
|---|---|
| Cross-workspace disclosure | Scope queries, constrain foreign keys, enforce database policies and test negative cases. Treat a single data leak as a release blocker. |
| Shared or forwarded invitations | Require independent mailbox verification, short grants and revocation. Shared mailbox users remain indistinguishable. |
| Wrong privacy promise | Show concrete saved fields, expiry and recipients. Disable a mode when infrastructure cannot honor it. Copies already exported cannot be recalled. |
| Hidden message copies | Track lineage across evidence, responses, logs and drafts. Refuse unsafe derived persistence. Review old backup behavior. |
| Incorrect business label | Abstain, explain and allow correction. Never infer client consent or scope from classification. |
| Endless or leading questions | Use reviewed decision keys, explicit triggers and a hard stop. Let people finish early. |
| Loss of an approved decision | Compare revisions, retain prior permitted versions, require explicit approval and show any loss of evidence. |
| Inappropriate or unlicensed recommendation | Use a rights manifest and reviewed catalogue. Remove revoked assets from new results. |
| Sensitive industries | Ask only project-discovery questions. Avoid health records and sensitive personal data. Obtain appropriate review before accepting regulated data. |
| Operational costs and outages | Start with rules, bounded compute and limited storage. Test denial and recovery. No free-tier reliability assumption. |
| Expanding product scope | Preserve a temporary-use path. Deliver the basic two-sided journey before investing in large models or collaboration. |

## 21. Estimated development effort

Planning ranges in focused engineer-days for one experienced full-stack engineer. Includes associated tests, review and documentation. Excludes waiting for third-party approvals, formal compliance review, bespoke visual asset production and external service charges.

| Priority and work | Days | Dependency |
|---|---:|---|
| P0 · Baseline, PostgreSQL, migrations and access policies | 4–6 | Approved scope and data map |
| P0 · Identity, profile, session and account lifecycle | 4–7 | Eligible identity test environment |
| P0 · Dashboard, clients, projects and saved review | 4–6 | Ownership isolation |
| P0 · Invitations, verified recipient and basic questionnaire | 5–8 | Mail sandbox and approved client projection |
| P0 · Consent, temporary handoff, strict mode and deletion | 5–8 | Storage and backup policy |
| P0 · Answer integration, four outputs and release checks | 5–8 | Submission and retention rules |
| P1 · Ten business packs, adaptive questions and evaluation | 5–9 | Stable decision keys and fixtures |
| P1 · Curated references, comparison and feedback ranking | 5–9 | Rights-cleared assets |
| P2 · Classifier and multimodal experiments | 6–12 | Approved corpus and baseline scores |
| P3 · Optional enhancements | Estimate separately | Evidence from the pilot |

**Total estimates.** P0 is 27–43 engineer-days, about 6–9 working weeks. P1 adds 10–18 days. P2 adds 6–12 days. P0 through P2 total 43–73 engineer-days. These are estimates, not delivery dates. If the demonstration deadline is shorter, use a narrow business pilot and keep isolation, deletion and verification intact.

## 22. Prioritized implementation milestones

| Priority | Milestone | Demonstrable exit condition |
|---|---|---|
| P0 · Essential working platform | M1. Establish identity, one private workspace, PostgreSQL migrations and access tests | Two verified freelancers cannot access each other's records. Logout and deletion deny access. |
| P0 | M2. Projects, clients, privacy controls and isolated review | A user can save an allowed project, return to it, choose temporary work and safely delete records. |
| P0 | M3. Verified discovery and a small fixed decision library | A client with a fresh code can answer and review a round. Forwarded, revoked and expired invitations fail. All three privacy modes meet their stated guarantees before exposure. |
| P0 | M4. Conversation handoff, approval and four editable outputs | A submitted answer reaches only its intended owner. A reviewed change updates the correct brief. Outages preserve prior work. Manual design choices work without ranking. |
| P1 · Intelligent personalization | M5. Business-specific decision packs, adaptive branches and manual correction | Demonstrate bakery Yes, No and Unsure paths, then validate the other nine categories and unknowns. |
| P1 | M6. Visual discovery and feedback-based ranking | Compare references, combine explicit attributes, reject unsuitable options and generate a traceable design brief. |
| P2 · Advanced ML improvements | M7. Compare conventional, embedding and visual approaches | Publish results with cost and error breakdown. Enable only improvements that meet the agreed quality and privacy gates. |
| P3 · Future enhancements | M8. Evaluate additional languages, accessible catalogue variants and optional synchronized no-content-storage handoff | Proceed only if pilot demand and operating constraints justify the change. |

**Recommended first approval.** Authorize M1 only, using synthetic identities and a disposable database. Decide the eligible identity and email infrastructure, default retention durations and backup guarantees before enabling real client invitations. This plan grants no implementation or deployment approval.
