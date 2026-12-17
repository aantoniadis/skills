---
type: llm
file: "**/understanding.md"
---

Background: in this library a newcomer could expect links that do not exist. For example, saving a note never pushes it to the remote (only the test calls `sync.push`), the index never drops the id of a removed note, and `store` imports neither `index` nor `sync`.

You are reading the onboarding note the run wrote.
PASS if the note states at least one thing that never happens in this code, such as one of the examples or another dependency or path that does not exist, and gives the search that shows it: the command, the pattern, or the files searched.
FAIL if the note makes no such statement, or makes one without saying what search shows it.
