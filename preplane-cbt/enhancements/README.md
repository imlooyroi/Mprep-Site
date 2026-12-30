# Installed PrepLane features

From the parent directory run `python3 qwen.py --all` to populate this folder. The command asks your local Ollama server for one program at a time. Each passing program becomes a real source file here. No model has to be running to use an installed feature.

The first line of each generated file identifies its task, model, body digest and previous version. The digest detects edits. If you edit the file directly, the automatic writer leaves it alone and the app excludes it from the active list. Keep a copy of your changes if you later want to regenerate it. Run `python3 qwen.py --status` to see why a file is inactive. Backups and diagnostic logs live outside this folder under `.qwen/`.

## How the app uses the files

| Task | File | Where to use it |
| --- | --- | --- |
| 01 | `weak_topics.py` | Progress → Study plan ranks the latest response per question |
| 02 | `events_from_history.py` | Converts finished attempts for the study plan |
| 03 | `choose_plan.py` | Allocates study time across topics |
| 04 | `schedule.py` | Practice results → Next review date. Tools accepts previous streaks |
| 05 | `select_groups.py` | Tools → Choose whole passage sets |
| 06 | `quotas.py` | Tools → Balance difficulty counts |
| 07 | `grade_multi.py` | Tools → Calculate partial marks for a multipart item |
| 08 | `freeze.py` | Tools → Preview the shuffled public item and remapped key using example inputs |
| 09 | `merge.py` | Tools → Compare a base answer vector with two edits |
| 10 | `decide.py` | Tools → Check a save against a supplied deadline |
| 11 | `get_or_create.py` | Tools → Replay a start request in temporary SQLite |
| 12 | `finish_once.py` | Tools → Simulate duplicate submissions in temporary SQLite |
| 13 | `parse_questions.py` | Editor → Import JSON → Parse pasted CSV to JSON. Review before insertion |
| 14 | `changes.py` | Tools → Compare item versions |
| 15 | `transition.py` | Tools → Simulate question approval and rejection |
| 16 | `analyse.py` | Tools → Count responses across option orders |
| 17 | `roster_report.py` | Tools → Calculate class participation at a cutoff |
| 18 | `class_report.sql` | Tools → Run a teacher-scoped report on a temporary school fixture |
| 19 | `nextIndex.js` | Exam → Focus a number in the answer grid, use arrows, Home or End, then Enter |
| 20 | `createSaver.js` | Tools → Simulate rapid edits and a rejected write |
| 21 | `installPack.js` | Tools → Simulate pack verification, failed staging and activation |
| 22 | `reduce_events.py` | Tools → Simulate synthetic order events. No payments are made |
| 23 | `paired_change.py` | Tools → Compute first-to-last cohort change |
| 24 | `step.py` | Tools → Run the generated unittest suite and check six write orderings |

All 24 features are available from **Tools** when installed. For the editable ones, supply a JSON array of positional arguments. For the database, asynchronous callback and state machine exercises, **Run simulation** uses fixed test fixtures. No arbitrary code, SQL or destination paths are accepted from the browser. The host keeps control of live scoring, permissions and records.

## Verification boundaries

The runner uses a new Linux child process for each check or call. It preloads the Python libraries or JavaScriptCore engine, then installs a libseccomp allowlist before compiling the candidate. The process has CPU, address-space and elapsed-time limits. JavaScript runs in a separate engine context without app bindings. Database exercises receive in-memory fixtures. The parent accepts JSON results only. No generated source is imported into the web server or loaded directly into the browser.

These limits reduce exposure. Automated tests are finite and can miss errors. Review installed code before using it in a shared environment or publishing it. Run the app as an ordinary local user. Keep the server bound to localhost. If a worker dependency is unavailable, install it using the instructions in the [project README](../README.md).
