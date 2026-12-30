# Line comments

Read when the user asks for line comments: comments anchored to the diff that the reviewer posts as a pending review. Write them after the report passes its check, so each comment repeats a checked claim.

1. **Choose the items.** Each attention item and bug card whose evidence points at a changed line gets one comment. An item with no changed line stays in the report only. An item the reviewer decides, such as *you decide*, reads as a question to the author, not a verdict.
2. **Anchor each comment at the pinned head.** `path` is relative to the repository root, `line` is the line number at the head, and `side` is `"RIGHT"`; add `start_line` and `start_side` for a range. The line must lie inside a hunk of the diff between the pinned base and head: GitHub rejects the whole review when one comment falls outside the diff. Move such a comment to the changed line it concerns, or leave the item in the report only.
3. **Write each body for the author.** State the problem, its consequence, and the question or suggested action, in the report's words, shortened. Link the evidence or give the command that shows it. Leave out the report's internal labels.
4. **Write `review-comments.json` beside the report:** `{"commit_id": "<pinned head SHA>", "body": "<one line on what the review covers>", "comments": [...]}`. Leave out `event`: GitHub then creates the review as pending.
5. **Check before handover.** A [second reader](../../setup-tools/shared/FRESH-REVIEW.md) compares each comment with its evidence, as [asking](../../setup-tools/shared/ASKING.md) says for anything that leaves the machine.
6. **Hand over the command,** `gh api -X POST repos/<owner>/<repo>/pulls/<number>/reviews --input review-comments.json`. Say that it creates a pending review, which GitHub shows only to its author until they submit it from the pull request page, where they can edit or delete each comment. Creating it is a write to GitHub: run it only with authorization for that write, as the PR comment rule in [pr-review-guide](../SKILL.md) says.

For a host other than GitHub, write the same comments to `review-comments.md`, each as `path:line` followed by its body, and say that the host's own review tool posts them.
