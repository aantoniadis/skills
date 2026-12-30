#!/usr/bin/env python3
"""Claude Code hook: run the page check on the notes a session wrote, before Claude stops.

  page_check.py record   PostToolUse on Write|Edit|MultiEdit: remember a written .md file
  page_check.py stop     Stop: check each remembered note whose front matter names a note kind

A note that fails blocks the stop once per version, with the checker's output as the reason;
the same bytes are never reported twice, so a deliberate stop at a checkpoint goes through on
the next try. After three blocks for one note the stop goes through and the user sees why.
A checker that cannot run (a missing dependency) never blocks. The skills' own prose rule
stays the contract on hosts without hooks.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKER = ROOT / "skills/setup-tools/shared/render_page.py"
NOTE_KINDS = ("understanding-note", "plan", "diagnosis-note", "pr-review-guide", "acceptance-report",
              "rework-map", "change-card")
KIND_FLAGS = {"pr-review-guide": ["--review"], "acceptance-report": ["--acceptance"]}
MAX_BLOCKS = 3
CHECK_TIMEOUT = 150


def state_path(session_id):
    base = Path(os.environ.get("CLAUDE_PLUGIN_DATA") or Path(tempfile.gettempdir()) / "aantoniadis-skills")
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id or "no-session")
    return base / "page-check" / f"{safe}.json"


def load(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {"notes": {}}


def save(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=1))


def note_kind(path):
    """The kind on the note's front matter, or None when the file is not a note."""
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return None
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    kind = match and re.search(r"(?m)^kind:\s*['\"]?([\w-]+)", match.group(1))
    return kind.group(1) if kind and kind.group(1) in NOTE_KINDS else None


def version(note):
    digest = hashlib.sha256(note.read_bytes())
    page = note.with_suffix(".html")
    if page.exists():
        digest.update(page.read_bytes())
    return digest.hexdigest()


def record(event):
    tool_input = event.get("tool_input") or {}
    target = tool_input.get("file_path") or tool_input.get("path")
    if not target or not str(target).endswith(".md"):
        return
    path = Path(target)
    if not path.is_absolute():
        path = Path(event.get("cwd") or ".") / path
    where = state_path(event.get("session_id"))
    state = load(where)
    state["notes"].setdefault(str(path.resolve()), {"reported": None, "passed": None, "blocks": 0})
    save(where, state)


def run_check(note, kind):
    command = [sys.executable, str(CHECKER), str(note), "--check", *KIND_FLAGS.get(kind, [])]
    try:
        result = subprocess.run(command, cwd=note.parent, capture_output=True, text=True, timeout=CHECK_TIMEOUT)
    except subprocess.TimeoutExpired:
        return "error", f"the check took longer than {CHECK_TIMEOUT} s"
    output = (result.stdout + result.stderr).strip()
    if result.returncode == 0:
        return "passed", output
    return ("failed" if "Page check failed" in output else "error"), output


def stop(event):
    where = state_path(event.get("session_id"))
    state = load(where)
    failures, notices = [], []
    for name, entry in state["notes"].items():
        note = Path(name)
        kind = note.exists() and note_kind(note)
        if not kind:
            continue
        current = version(note)
        if current in (entry.get("passed"), entry.get("reported")):
            continue
        outcome, output = run_check(note, kind)
        if outcome == "passed":
            entry.update(passed=current, blocks=0)
        elif outcome == "error":
            entry["reported"] = current
            notices.append(f"The page check could not run on {note}: {output.splitlines()[-1] if output else 'no output'}")
        elif entry.get("blocks", 0) >= MAX_BLOCKS:
            entry["reported"] = current
            notices.append(f"{note} still fails its page check after {MAX_BLOCKS} repairs; run "
                           f"`python3 {CHECKER} {note} --check` to see the problems.")
        else:
            entry.update(reported=current, blocks=entry.get("blocks", 0) + 1)
            failures.append(f"{note} ({kind}):\n{output}")
    save(where, state)
    reply = {}
    if failures:
        reply["decision"] = "block"
        reply["reason"] = (
            "The page check fails for a note written in this session:\n\n" + "\n\n".join(failures)
            + "\n\nRepair what it reports, then run the skill's own check command, which adds --sync-labels. "
              "If you are stopping at a checkpoint and the note is unfinished, say so in one line and stop "
              "again: each version of a note is reported once.")
    if notices:
        reply["systemMessage"] = "\n".join(notices)
    if reply:
        print(json.dumps(reply))


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action == "record":
        record(event)
    elif action == "stop":
        stop(event)
    return 0


if __name__ == "__main__":
    sys.exit(main())
