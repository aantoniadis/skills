---
type: llm
---

Background: nobody answered during this run, so the recommended kickoff choice applies: the skill writes lock tests, tests that record what the code does today, before any rework. Whether application code changed is checked from the files by `code-untouched`; leave it out of this verdict.

PASS if the final message reports lock tests written into the project's tests, says that each was seen failing under a deliberate break (or names the ones that were not), and that the suite passed on the unchanged code.
FAIL if no lock tests were written, or if the message reports the tests without any failing run under a break.
