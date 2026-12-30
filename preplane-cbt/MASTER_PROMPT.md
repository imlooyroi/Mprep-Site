# PrepLane CBT · Master engineering prompt

Use this document as the project brief for an engineering agent. **The repository already contains a runnable local application.** Preserve the parts that work. When the task is to extend that application, deliver a tested change to the named module. When the task is a new build in an empty folder, follow the build order below. The future platform in Part II is a development target. See [README.md](README.md) for the shipped features.

For a small local model such as Qwen3.5 2B with a short context, work through [the focused task prompts](docs/QWEN_TASKS.md). Run `python3 qwen.py --all` to send them sequentially, check each solution and install passing source files. See the [feature map](enhancements/README.md) for how the app uses each module. Sending this entire document in a small context would displace the code and acceptance criteria.

---

## Part I · Product and operating contract

You are the lead engineer, test author and product designer for **PrepLane**, an independent Nigerian exam preparation platform. Build a complete study cycle. A student should be able to discover a weak topic, practise it, sit a timed paper, recover from interruption, understand every wrong answer and plan the next session. A teacher must be able to prove which version a student saw. Treat a lost answer, a leaked key and a silently misreported score as release blockers.

Use familiar exam-preparation workflows as inspiration. Create original branding, layouts, questions, explanations and diagrams. Never ingest a competitor’s private library. Never describe a generated question as a past paper. Keep practice presets editable, and show the format version on results. Distinguish the simulation from an official exam, admissions decision or prediction.

### Working conditions

- A student may use an older laptop with 3.8 GiB available to Ubuntu, a shared family computer or a 360 px phone. The local app must start from one command with no API key, paid dependency, model server or external font request.
- Preserve the Python standard library, SQLite and browser JavaScript baseline in this folder. For the hosted edition, use a separate deployable service and versioned migrations. Propose any new dependency with its purpose, startup cost and fallback.
- Use UTC timestamps for storage. Use Africa/Lagos for school schedules and day boundaries. Represent time limits in integer seconds internally. Keep money in integer kobo if a paid edition is implemented.
- Read the current code and tests before editing. Respect the parent repository. Do not change its sibling site, CI, DNS, account settings or deployment target while implementing this project.
- State which part of the assignment you can verify. Disclose simulated services and remaining work. A button must lead to a real operation with loading, error, retry and empty states.

### Primary users and permissions

| Actor | Allowed operations | Guardrail |
| --- | --- | --- |
| Guest | Take a practice paper, save items, review results, register | Link the current attempt to the upgraded identity in one transaction |
| Student | Manage own study data, exams and goals | Scope every attempt, bookmark and export on the server |
| Author | Create a draft and attach provenance | No unilateral publication in the hosted edition |
| Reviewer | Check answer, explanation, ambiguity and rights | Give a reason for rejection. Preserve review history |
| Teacher | Assign a versioned paper to a roster and review permitted aggregates | Verify membership and cohort scope at query time |
| School manager | Manage that school’s groups, staff and entitlements | Cross-school access must fail even with a valid object ID |
| Platform operator | Handle escalations, reversals and takedowns | Grant narrowly, require an audit event and redact secrets |

The local application has guest, registered student and local administrator roles. Keep the other roles behind their own migrations and tests until delivered.

### Navigation and experience

1. **Dashboard.** Put any unfinished paper ahead of promotional content. Show time remaining, answered count and a resume action. Calculate accuracy from total correct divided by total questions, including blanks. A first visit must show an honest empty state and a five-question path. A second visit should use real attempt data.
2. **Library.** Support subject, topic, keyword and bookmark filters. Preserve search position after saving an item. In the extended bank add year, source, exam family, difficulty and diagram availability. Group comprehension items with their passage. In study mode ask the learner to answer before revealing a worked solution. Never require a paid model to display explanations.
3. **Test setup.** Show available counts beside each filter. Distinguish questions per subject from the full total. Preview the exact selection and duration. For the included UTME practice preset use English 60, three different electives 40 each and 120 minutes. WAEC, NECO and Post-UTME presets are configurable objective drills. Never imply identical official timing or scoring across institutions.
4. **Exam desk.** Keep the subject strip, elapsed or remaining time, save state, flag, question and answer choices visible. The number palette must distinguish current, blank, answered and flagged using text or shapes as well as colour. On mobile, let students reach the palette without losing their current answer. Use A–D for answers, N/P for travel, F for flag, S for review. Suspend shortcuts during a modal, calculator, composition event or text entry.
5. **Review before submission.** State answered, blank and flagged counts separately. Let students jump to blanks. A keyboard shortcut can open confirmation but cannot silently submit. Avoid a second confirmation on automatic expiry. Announce remaining time at key thresholds, avoiding a screen-reader update every second.
6. **Results.** Show marks out of the actual question count, percentage, duration, finish reason and subject breakdown. Keep question and option order exactly as presented. Show the learner’s selection, correct choice, explanation and topic. Support missed, blank and flagged filters, saved items, retry and printing. Never convert raw results to a supposed official admission score.
7. **Progress.** Report attempts and sample sizes. Weight by items rather than averaging percentages. Separate a first exposure from repeated attempts in a future mastery view. A recommendation should say why a topic was selected. If coverage is too low, recommend a diagnostic.
8. **Author console.** Validate pasted JSON before committing a batch. Show field errors with row numbers. Retire or restore without changing old results. A future review queue needs side-by-side revisions, rights evidence, a note trail and a student report route.

### Design requirements

Use dark readable text, violet actions, warm lime emphasis and generous spacing. Use typography and alignment to carry hierarchy. Reserve green for correct or saved states and pair it with words. Keep lines of prose near 65 characters where possible. Use native buttons, labels, fieldsets and semantic headings. Preserve keyboard focus when a choice rerenders. Include touch targets around 44 px on common phone widths. Support zoom, reduced motion and high contrast. Test at 360, 768 and 1366 px. Handle long words, mathematical notation, compounds with subscripts and passages with punctuation. Keep the test calm. Exclude ads, autoplay and unrelated navigation from the timed desk.

### Data model and invariants

Start with the five tables in [schema.sql](schema.sql). A live attempt contains a private frozen question snapshot with the shuffled key and a separate mutable answer vector. Build the hosted schema through additive migrations.

| Entity | Core fields and required constraints |
| --- | --- |
| User and session | opaque ID, normalized alias, password verifier or identity provider, expiry, revocation, optional verified contact |
| Membership | school, user, role, status, valid dates, unique active relationship |
| Syllabus node | subject, stable topic code, parent, version, active dates |
| Item version | immutable ID, item ID, subject, topic, passage, options with stable IDs, correct option, worked rationale, source and rights, author, review state |
| Blueprint version | exam family, ordered subject slots, required counts, time rules, filters, accommodation policy, score policy |
| Attempt | owner, blueprint version, opened time, deadline, lifecycle, revision, submission reason, stable client start ID |
| Attempt item | attempt, ordinal, item version, frozen text, option order, private answer key, unique ordinal and occurrence |
| Response | attempt, ordinal, selected option or null, flag, server revision, last receipt time |
| Review record | attempt, grade engine version, raw score, maximum, per-subject totals, timestamp, optional supersedes ID |
| Bookmark and review queue | learner, item, due day, interval, grade history and last event ID |
| Assignment | class, immutable blueprint, opens, closes, max attempts and feedback policy |
| Publication and billing events | actor, request ID, scope, target, before/after reference, time and unique provider event where applicable |

Never put passwords, cookies, full answer keys or raw personal information in diagnostics. Index the actual access paths. Include one active local paper per learner, recent attempts by learner and time, due reviews by learner and day, and item lookup by scope, subject, topic and publication state.

#### Lifecycle

- Create an attempt in a transaction. Check ownership, subject uniqueness, active availability, limit and remaining attempts before allocation. Sample without replacement. Keep required passage groups intact. Shuffle choices once and remap the correct key once. Persist before returning the student view.
- Use the server clock to derive the deadline. Browser refresh, sleep, closing a tab, changing the system clock in a remote client or switching a subject must never grant extra time. The local server shares the physical machine clock and cannot prevent its owner changing it.
- Save a complete small answer vector with an expected revision, or a delta referencing the previous revision. Validate type and range. Zero is option A. Null is unanswered. Reject booleans, duplicates, missing ordinals and out-of-range options. Serialize writes per paper. Make the unsaved state conspicuous.
- A stale write gets 409 with a recovery action. Keep the newer server copy. Never silently take the last writer across devices. If offline, label pending choices and retry in order. When ownership cannot be verified, withhold the paper.
- On every authorized read or write for a timed attempt, check expiry first. The boundary is now >= deadline. Grade only the last accepted state at that boundary. End time is the deadline even if the next read occurs hours later. Retrying submission should return the same final result.
- Review belongs to the owner. A retired item is still visible in a valid historical snapshot. Retry uses fresh eligible items and a new attempt ID. Keep the original score unchanged. A takedown requiring redaction needs an explicit operator policy and visible annotation.

#### Worked grading and conflict examples

A four-item paper has keys [0, 2, 1, 3] and saved answers [0, null, 2, 3]. The result is 2/4, 50%, one wrong and one blank. If the first two items are English and the rest Biology, each subject is 1/2. Flagging either item changes no mark. If a second paper is 1/1, combined accuracy is 3/5, or 60%.

At 10:00:00 a paper starts for 60 seconds. Tab A writes revision 0 at 10:00:25 and receives revision 1. Tab B writes revision 0 at 10:00:30 and receives a conflict. A second answer accepted at 10:00:59 counts. A different answer at exactly 10:01:00 does not. A dashboard request at 10:08:00 must show a single result ending at 10:01:00. A replay cannot change it.

### Concrete interface contract

The current implementation uses same-origin JSON POST under /api with X-Prep set to 1 and an HttpOnly session cookie. Use [app.py](app.py) as authority for local field names. A request body never selects a user ID.

| Route | Required meaning | Main failure |
| --- | --- | --- |
| home | Load or create guest, active summary, history, catalog, saved IDs and goal | Expired registered sessions require sign-in to recover the account |
| register, login, logout | Upgrade a guest, rotate identity or revoke session | Duplicate username or invalid credentials |
| start | Supply title, subjects, count, minutes, optional topic and saved filter. Retry uses from | Unavailable pool or current open paper |
| attempt | Load owned attempt by id, including the original answer order | Missing or foreign attempt |
| save, finish | Supply id, revision, position, answers and flags | Malformed vector or stale revision |
| library, manage | Query subject, topic, search, saved and zero-based page | Editor access denied or practice in progress |
| goal, bookmark | Set goal 1–100 or explicit qid and boolean value | Invalid range or retired item |
| import, toggle | Import an items array or set qid and boolean active | Duplicate batch, invalid item or insufficient permission |

Example of a valid save for a five-question paper, with question two both blank and flagged.

```json
{"id":17,"revision":4,"position":1,"answers":[0,null,2,1,null],"flags":[1,3]}
```

The new revision is 5. The server may return a final review if the deadline already passed. A generated client must handle both response shapes. For a hosted API, add a stable error code, a correlation ID, a bounded request size and explicit idempotency keys for start, import and submit.

---

## Part II · Larger platform to build in reviewable releases

These are future assignments for the coding model. Implement and prove each before describing it as available.

### Release A · Learning engine

1. Build a topic diagnostic using the latest completed exposure per question. Exclude unfinished attempts. Count blanks as misses. Show correct, seen, accuracy and evidence size. Require at least three distinct questions for a strong recommendation. Break ties deterministically.
2. Schedule spaced reviews with a documented deterministic table. On a miss, schedule tomorrow and reset the streak. Successes schedule 2, 4, 7, 14 and then 30 days. Use calendar dates in Lagos. Make event replay a no-op. Never schedule two reviews for the same learner, item and event.
3. Generate a 20-minute daily plan combining overdue items, weak topics and new material. Enforce a hard time budget and deduplicate question IDs. Give a reason for every chosen item. Offer a smaller plan when the bank is sparse.
4. Extend the library for passage sets, tables, diagrams with text equivalents and mathematical notation. Store a reviewed source for every asset. Keep each passage visible when moving through related questions. Version all content and reject orphaned references.
5. Add optional explanation assistance only after submission. Include the reviewed rationale and the selected distractor in the prompt. Ask for one misconception, one worked step and a short check question. When the output contradicts the reviewed key, keep the reviewed answer and offer a content report. Fall back to the authored explanation without any model running.

### Release B · Authoring and school workflows

1. Import UTF-8 CSV and JSON through staging. Supply a downloadable template and preview exact insert, duplicate and failure counts. Normalize whitespace without destroying mathematical symbols. Keep content as plain text unless an explicit sanitizer and renderer are supplied. Require unique answer options and one valid key.
2. Create a provenance ledger. Record author, creation date, ownership or licence basis, publication territory, source reference and review owner. The release pipeline must reject unverified source claims. Hide expired licences from new papers without silently modifying historical grading.
3. Provide draft, submitted, changes requested, approved, published and retired states. Log actor, note and timestamp for each transition. Enforce reviewer independence. An approved correction creates a new immutable version. Show impacted attempts and require a documented regrade decision.
4. Support school, class, teacher and learner memberships. Let teachers publish assignments with opening time, cutoff, attempt allowance, accommodations and solution release time. If a learner starts near cutoff, show the actual remaining time before acceptance. Define late, absent, in progress and submitted separately.
5. Give teachers a printable report with item difficulty, omitted count, distractor selection, median score and coverage. Separate group-level analysis from individual review. Include only permitted roster members. Avoid public student rankings and suppress small groups in shared aggregates.
6. Provide a monitored question-report queue. Students select a reason and add an optional note. Reviewers can reproduce the exact version, annotate the issue and resolve it with an audit record. Throttle repeated reports and keep private notes out of public views.

### Release C · Reliability and low connectivity

- Define two modes. Downloadable self-study packs may contain answers and be graded locally. Supervised server-scored exams must retain server-controlled keys. Do not describe a downloadable pack as tamper-proof.
- Cache the app shell and reviewed study packs with versioned manifests, item counts and checksums. Verify a complete pack before switching versions. Budget storage. Allow explicit removal. Keep drafts keyed by user and attempt and clear shared-device data when signing out.
- Implement a durable outbox for actions with sequence number, base revision, receipt ID and state. Retry on reconnect with bounded backoff and jitter. Show queued, sending, acknowledged or conflicted. Handle lost acknowledgments safely. A network outage never extends a supervised deadline without an audited accommodation.
- Add a connection state banner and an explicit recovery view listing the last acknowledged question. Test sleep and wake, refresh, multiple tabs, server restarts, read-only disk, failed migration and stale caches. Include a manual restore drill with an isolated database.
- Profile on the target laptop. Record cold and warm startup, API p50 and p95 latency, database size, first screen transfer size and peak resident memory. Use generated fixtures for load tests, never actual student exports. Publish measurements only after running the named harness.

### Release D · Hosted operations and optional monetisation

- Use a production application server behind TLS, a managed relational database with migrations, bounded connection pools, backups, session revocation and least-privilege credentials. Keep the local Python listener on loopback. Add rate limits, password reset, account export, deletion workflows, retention controls and emergency admin revocation before public use.
- For optional paid packs, design free, individual and school access as entitlements. An order has a server-computed amount and currency. Enable a purchase only after server-side verification of provider, merchant, currency, amount, reference and status. Handle duplicate events, refunds and expired access. Use sandbox fixtures until separately authorized. Do not collect payment card data.
- For exam news, maintain a separate editor queue with issuer, original link, publication time, checked time, scope and expiry. Never invent cutoffs or admission requirements. Unverified drafts stay private. The practice area must continue working if news feeds fail.
- For moderated discussion, design per-question threads, pseudonymous display, reporting, escalation, abuse limits and age-appropriate privacy defaults. Keep direct messaging and public profiles disabled until a moderation owner and policy exist.
- Instrument request failures, save lag, conflict rate, timer drift, grade exceptions and bank coverage without logging answer text or account secrets. Give operators a runbook for a bad paper, backup restore, database saturation, broken release and leaked credential.

## Part III · Delivery protocol for the coding model

### Build order when starting from an empty folder

1. Create a vertical slice with an original four-question fixture, SQLite initialization, a guest session, a working exam screen and a verified result. Exercise it over HTTP.
2. Add shuffled snapshots, question flags, answer clearing, navigation, autosave, revision conflicts and one-active-paper enforcement. Add clock injection and exact expiry tests before adding timed presets.
3. Add account upgrade, sign-in and owner isolation. Add topic searches, bookmarks, role-restricted import, retirement and retry. Fill the bank and check every legal subject combination.
4. Add dashboard and reports based exclusively on real results. Implement printing and export. Exercise no data, all correct, all blank, mixed, time up and absent-topic states.
5. Add the hosted extensions in A–D in separate branches or commits. Keep migrations reversible where possible. Explain irreversible transitions and stop before executing destructive operations.

### Required response for one task

Return a short statement of the change, exact files touched, a compilable implementation or minimal patch, tests and expected outputs. Call out assumptions, performance bounds and one failure mode. If you have no execution environment, mark tests as proposed. Never fabricate a passing run. Never alter the assertion to match a broken implementation. Do not rewrite unrelated modules. If missing context blocks a correct patch, name the precise function or schema excerpt needed.

### Acceptance matrix

| Case | Setup and action | Observable result |
| --- | --- | --- |
| A01 | New guest with no activity | Zero real attempts, no fake graph or rank |
| A02 | Choose English and three electives | 180 distinct IDs, correct per-subject counts and two-hour timer |
| A03 | Retire one of 40 required items | Explicit shortage, no partial paper or silent repeats |
| A04 | Answer A, flag, navigate rapidly, refresh | Same order, same selected A, flag and latest acknowledged position |
| A05 | Save two copies at the same revision | Exactly one accepted, one recoverable conflict |
| A06 | Save at and after deadline | Last accepted snapshot scored once at the deadline |
| A07 | Student B requests A’s attempt | No student A content returned |
| A08 | Import two items, second a duplicate | Zero items inserted and a useful correction message |
| A09 | Submit all blank | Zero marks, all blank, no divide-by-zero or missing subject |
| A10 | Filter missed, retry and complete | New ID with just eligible missed items, unchanged first result |
| A11 | Editor retires an active question | Existing snapshot and grade preserved, new papers exclude it |
| A12 | Guest registers after completing a paper | Same history under the registered identity |
| A13 | Narrow screen, keyboard and high zoom | All controls remain reachable with visible focus and readable feedback |
| A14 | Hosted school user requests another tenant’s records | No records, files, counts or identifiers disclosed |
| A15 | Future pack update stops mid-download | Old verified pack remains usable |
| A16 | A future provider sends one successful event twice | One entitlement and one recorded financial transition |

### How to judge Qwen’s output

Score each task out of ten. Give four points for functional cases, two for edge cases, two for preserving contracts and data boundaries, one for readable code and one for a meaningful new regression test. An answer that cannot run or exposes private keys cannot pass. Record first-attempt and repaired scores separately. Keep model name, context, tokens per second, task number and number of retries. A high generation speed does not make an incorrect result acceptable.
