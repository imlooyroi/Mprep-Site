# PrepLane CBT

An independent Nigerian exam-practice web app and a set of engineering challenges for a small local coding model. The app works without Ollama. The model runner works without an IDE.

**[Read the full master prompt](MASTER_PROMPT.md)** · **[Open the 24 Qwen tasks](docs/QWEN_TASKS.md)** · **[Run the acceptance checklist](docs/ACCEPTANCE.md)**

## Run on Ubuntu or WSL

Use Python 3.10 or newer with SQLite and scrypt support. From a directory that does not already contain the repository, run the following commands.

```bash
git clone https://github.com/imlooyroi/Mprep-Site.git
cd Mprep-Site/preplane-cbt
python3 app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. Leave the terminal running. Press Ctrl+C to stop. Use `python3 app.py --port 8010` if the default port is occupied, then open port 8010. For an existing clone, pull the latest changes and enter the project folder.

The Python server serves the interface and the JSON API. Opening the HTML directly or using GitHub Pages alone will not run the database. No pip, npm, Docker, API key or model download is required to practise. After checkout the app works without internet while the local server runs.

## Try a complete session

1. Select **English** and start a five-question drill. Choose an option, flag a question, move ahead, and wait for **All changes saved**.
2. Refresh the browser. Select **Resume paper**. The same shuffled questions, answers, flags and position should return.
3. Select **Submit paper** and confirm. Review missed questions, save one, and retry mistakes. Each retry creates a new result.
4. Open **Library** to search questions or practise without affecting your scored history. Choose **Progress** for weighted accuracy, subject breakdowns, session history and CSV export.
5. For a full mock, choose **Set up mock** and add three subjects alongside English. The practice format contains 60 English questions and 40 in each elective. The server starts the 120-minute timer when the test begins.

| Key | During an exam |
| --- | --- |
| A, B, C, D | Choose an answer |
| N, P | Next or previous question |
| F | Toggle a review flag |
| S | Open submission review |

The desk also has a calculator, answer palette, blank count, clear-answer action and a first-blank shortcut on the submission dialog. A timed paper keeps running after exit. When the time limit is reached the server grades the last saved answers, even if the next request happens hours later. An unsaved response cannot be recovered after closing the tab. Retry a failed save before leaving.

## Included material

| Subject | Original practice items |
| --- | ---: |
| English | 60 |
| Mathematics | 48 |
| Physics | 48 |
| Biology | 40 |
| Chemistry | 40 |
| Economics | 40 |
| Government | 40 |
| Literature | 40 |
| **Total** | **356** |

The bank includes authored questions, concept questions with same-topic distractors and several numerical variations per worked formula. Options are shuffled when the paper is created. New mocks can reuse the same items because the bank is intentionally compact. The WAEC, NECO and Post-UTME options are editable objective practice presets. This independent project makes no claim of affiliation, official past-paper status or predicted examination scores. A subject teacher should review content before classroom use.

## Local accounts and question editing

Guest sessions last up to 30 days in one browser. Register from **Guest** to preserve guest history under a username. Switching accounts, clearing cookies or letting a guest session expire can leave guest work inaccessible. Use a unique practice password. There is no email reset service.

To enable the question editor, first register a local username. Then run this in another terminal from this folder, substituting your actual username for `teacher1`.

```bash
python3 app.py --admin teacher1
```

Refresh the browser, open **Editor** and use **Import JSON**. Paste an array containing 1–100 original questions. Subjects must match the names in the table. The key is zero-based.

```json
[
  {
    "subject": "Mathematics",
    "topic": "Algebra",
    "stem": "Solve 3x + 2 = 20.",
    "choices": ["6", "5", "4", "7"],
    "correct": 0,
    "explanation": "Subtract 2 from 20, then divide 18 by 3."
  }
]
```

Each invalid or duplicate batch rolls back. Retiring a question removes it from new papers and keeps old snapshots intact. Restoring the question makes it available again. To remove editor privileges run `python3 app.py --revoke teacher1`.

The default database is `data/practice.sqlite3`. Set `PREPLANE_DB` to another path if needed. Stop the app before copying the complete data directory for backup. Keep it private. Do not commit it. The SQLite files contain account records, sessions, study history and private answer keys.

## Run staged assignments with your installed Qwen model

The full prompt describes the current product and larger hosted platform. The small-model runner sends only one focused assignment per request to Ollama on this Ubuntu instance. It never sends your database, repository contents or account details. It does not execute the returned code.

```bash
python3 qwen.py
python3 qwen.py 1
ollama list
python3 qwen.py 1 --ask
```

If `ollama list` shows `qwen3.5:2b-q4_K_M`, the runner selects it automatically. No other model is needed. It checks installed models only when you use `--ask`. To choose a specific installed model, copy its full name from the first column of `ollama list`.

```bash
python3 qwen.py 1 --ask --model qwen3.5:2b-q4_K_M
```

Selection prefers Qwen3.5 2B Q4_K_M, then Qwen3.5 2B, Qwen2.5-Coder 3B and Qwen2.5-Coder 1.5B in that order. If none match, a single remaining local Qwen model is selected automatically. Otherwise specify the model explicitly. The runner never pulls a model.

If Ollama is unreachable, run `ollama serve` in a separate Ubuntu terminal unless it is already running. Use the same local server at `127.0.0.1:11434`. Run one task at a time. The default context is 2,048 tokens. For Qwen3.5 the request sets `think` to `false` to keep the generation budget focused on the answer.

Read the timestamped Markdown answer in `drafts/` and its metrics JSON. The command records generation rate and elapsed time separately. If the reason is length, the reply may be incomplete. Review code before running it. For task 1 save only the reviewed Python code as `weak_topics.py` beside `check_qwen.py` and run the command below. The grader imports that module, so only use code you understand and trust.

```bash
python3 check_qwen.py
```

Target 11/11 on the first pass. Record failures, then ask Qwen for a minimal correction using the failing input, actual value and expected value. Track revised scores separately. Tasks 2–24 have individual contracts and test examples. They cover constrained scheduling, timeouts, conflicts, content review, class reports, offline packs and a deterministic fault model. Keep future experiments on a branch. The application does not import student-generated code.

## Verification

```bash
python3 -m unittest discover -s tests -v
# Optional front-end logic checks with Node.js 18+
node tests/ui.cjs
```

Python tests use temporary or in-memory databases and an ephemeral loopback port. The JavaScript test uses minimal DOM stubs and controlled saves. See [the acceptance checklist](docs/ACCEPTANCE.md) for browser checks.

## Where things live

| Path | Responsibility |
| --- | --- |
| `app.py` | Local HTTP service, accounts, cookies, routing and editor |
| `engine.py` and `schema.sql` | Question validation, frozen papers, answer state, expiry and grading |
| `bank/` | Source questions, templates and distractors |
| `web/` | Dashboard, practice setup, test desk, review, library and progress |
| `tests/` | Domain, HTTP, runner and JavaScript checks |
| `MASTER_PROMPT.md` | Product, engineering, quality and future platform specifications |
| `qwen.py` and `docs/QWEN_TASKS.md` | Local drafting and the 24 task prompts |
| `check_qwen.py` | First challenge grader |

## Scope

This is a local practice installation for a trusted computer. The loopback-only server and local files are designed for learning. A machine owner can read the bank or change the host clock. Use separate browser profiles on shared machines. School tenancy, payments, admissions feeds, offline synchronisation across devices, a reviewed historical archive and managed production hosting are future work described in the master prompt. Do not expose the development server to the internet.
