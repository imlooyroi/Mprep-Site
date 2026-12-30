# Browser and release checklist

Use a fresh local copy, a test account and disposable practice data. Mark a row passed only after observing its result. Run the Python and JavaScript checks from the README first. They do not measure layout or replace this checklist.

| Scenario | Steps | Expected |
| --- | --- | --- |
| First run | Start the app with an empty database, open the local URL | Guest, eight subject cards, no invented scores |
| Desktop | At 1366 × 768 open each screen and tab through visible controls | Reasonable reading order, visible focus, no clipping |
| Small screen | At 360 × 800 try long text, calculator and question grid | No horizontal page scrolling, reachable submit and close controls |
| Account | Take a guest drill, register, sign out, sign back in | Same history under the registered account |
| Mock | Select English and three electives, start | Subject tabs, 180 positions, a timer near two hours, exactly one active attempt |
| Saving | Choose A, flag, move twice quickly, wait for saved state, refresh, resume | Answer A and flag remain, position returns to the last question viewed |
| Blank | Clear an answer, open submission review and choose first blank | Navigates to first unanswered item and does not submit |
| Modal | Open calculator, use 8 ÷ 2 =, press A while open | Display shows 4 and underlying selection stays unchanged |
| Conflict | Resume the same paper in two tabs, save in tab one, then change tab two | Tab two shows conflict, reload retrieves tab one’s copy |
| Lost service | With a paper open, stop the Python app, answer, start it again and retry save | Pending save is visibly reported, then accepted if before deadline and current |
| Timeout | Create a one-minute test, answer twice, leave, wait beyond cutoff and reopen | One final result with the saved answers and exact cutoff time |
| Finish | Submit a mixed paper, review blank, missed and flagged filters | Each filter matches the recorded responses |
| Repeat | Retry the mistakes, submit and review history | New paper excludes previously correct and retired questions |
| Study | Search for reluctant, choose an answer, bookmark, filter saved and retry | Explanation appears. Self-check does not change the scored history |
| Export | Use Progress → Export CSV and Print results from a review | CSV totals match history. Print includes review and explanations |
| Author | Import a duplicate batch, then a clean one as an administrator | Atomic rejection followed by successful import |
| Retirement | Retire an item from a 40-question subject, then request a full mock using it | Explicit shortage. Restore the item to recover full selection |
| Local isolation | Disconnect internet with the local server running, reopen the app | Static assets and the local bank still work |

## Local model scorecard

Use an empty row for each attempt, even when generation fails. Capture the model name, context size, task number, elapsed seconds, output tokens, generation tokens per second, tests passed, total tests, human corrections and the final verdict. Separate first-pass results from retries. Use deterministic fixtures before judging speed.

| Task | Model | Context | Attempt | Seconds | Tokens/s | Checks passed | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| 01 | qwen3.5:2b-q4_K_M | 2048 | 1 | | | /11 | |
| 01 | qwen2.5-coder:3b | 2048 | 1 | | | /11 | |
| 01 | qwen2.5-coder:1.5b | 2048 | 1 | | | /11 | |

For a failed case, give Qwen the signature, the smallest failing input, the expected result, the observed output and the previous code relevant to that failure. Ask for a replacement of one function with a test. Review and run the original tests again. Do not grant a pass for an answer that changes the project contract.
