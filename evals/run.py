#!/usr/bin/env python3
"""Run evals/<case>/ cases with `claude -p` on scratch copies of each fixture, then grade them.

`claude plugin eval` runs shell commands read-only and without git, which these
skills need, so this runner reads the same case files (prompt.md frontmatter,
case.yaml scaffold_script, graders/*.md) and runs them unsandboxed.

  python3 evals/run.py --plugin-dir <checkout> --out <dir> [--case <glob>[,<glob>...]] [--runs 3] [--model M]
                       [--effort LEVEL] [--hooks] [-j 4]

Each run is an unsandboxed `claude -p` session with Bash, as you, on your
machine. Run it only on this repository's own plugin and cases.

Graders: regex (target last_message | trace), tool_used (tool, input_match, min, max),
file_exists (path glob over files the run created), files_unchanged (match: a regex over
the relative paths of files the scaffold created; fails when one changed or vanished),
llm (body is the rubric; judged once by --judge-model, on the final message alone, so a condition that code can
check belongs in one of the other types). Here "trace" is what the agent wrote and ran (assistant text
and tool inputs), never tool results, so text it only read cannot match. A regex or llm grader with
`file: <glob>` reads the files the run created that match the glob, in place of the final message;
none matching is a failure.

A grid shows P, F, S, or E. S is a grader that had not passed when the run stopped at its turn cap or
at the time limit: the cut, not the skill, may be the cause, and a P of that run holds only up to the
stop. E is no grade: the agent run stopped on an API error, such as a usage limit, or the judge gave no
verdict. Run those cases again, or --regrade for a judge's E. A line under a case names a run that a
model other than the requested one answered, in part or in whole, such as after a safeguard.

Runs load no user or project settings, so none of their hooks run. The plugin's own hooks stay off
too, so the cases measure the skills' prose, which every host gets; --hooks turns the plugin's hooks
on, as Claude Code runs them.
"""
import argparse
import concurrent.futures
import fnmatch
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

EVALS = Path(__file__).resolve().parent
RUN_SECONDS, JUDGE_SECONDS = 3600, 300


def front(path):
    text = path.read_text()
    if not text.startswith("---\n"):
        return {}, text
    head, body = text[4:].split("\n---\n", 1)
    meta = {}
    for line in head.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            value = value.strip()
            if value[:1] == '"' and value[-1:] == '"':
                value = value[1:-1].replace("\\\\", "\\")  # YAML double quotes escape backslashes
            elif value[:1] == "'" and value[-1:] == "'":
                value = value[1:-1]
            meta[key.strip()] = value
    return meta, body.strip()


def load_case(case_dir):
    meta, prompt = front(case_dir / "prompt.md")
    scaffold = re.search(r"scaffold_script:\s*(\S+)", (case_dir / "case.yaml").read_text())
    graders = [(g.stem, *front(g)) for g in sorted((case_dir / "graders").glob("*.md"))]
    tools = meta.get("allowed_tools", "[Read, Grep, Glob, Write, Edit, Skill, Bash]").strip("[]").replace(" ", "")
    return dict(name=case_dir.name, dir=case_dir, prompt=prompt, tools=tools,
                max_turns=meta.get("max_turns", "70"), scaffold=scaffold and case_dir / scaffold.group(1),
                graders=graders)


def digests(root):
    """Relative path -> content hash of every file under root, so a run's edits show whatever tool made them."""
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file() and ".git" not in p.parts}


def parse_stream(path):
    """A background agent can wake the session after it delivered, so a run can end more than one turn:
    the final message is every turn's closing message, in order, as the user saw them."""
    finals, written, tool_calls, info, blocks = [], [], [], {}, 0
    requested, answered = None, set()
    for line in path.read_text(errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("subtype") == "hook_response" and re.search(r'"decision":\s*"block"', event.get("stdout") or ""):
            blocks += 1
        if event.get("subtype") == "init":
            requested = requested or event.get("model")
        if event.get("type") == "assistant":
            if not event.get("parent_tool_use_id"):  # a subagent may run on another model by choice
                answered.add(event["message"].get("model"))
            for item in event["message"]["content"]:
                if item.get("type") == "text":
                    written.append(item["text"])
                elif item.get("type") == "tool_use":
                    tool_calls.append((item["name"], json.dumps(item["input"])))
                    written.append(json.dumps(item["input"]))
        elif event.get("type") == "result":
            finals.append(event.get("result") or "")
            stopped, cut = info.get("api_error"), info.get("stopped")
            if event.get("terminal_reason") == "api_error":
                stopped = event.get("api_error") or event.get("api_error_type") or "api_error"
            info = {"num_turns": (info.get("num_turns") or 0) + (event.get("num_turns") or 0),
                    "total_cost_usd": event.get("total_cost_usd"),  # cumulative over the session
                    "is_error": bool(info.get("is_error") or event.get("is_error"))}
            if stopped:
                info["api_error"] = stopped
            if cut or event.get("terminal_reason") == "max_turns":
                info["stopped"] = cut or "turn cap"
    if blocks:
        info["hook_blocks"] = blocks  # with --hooks: how often a hook sent the agent back
    if requested:
        info["model"] = requested
        others = sorted(answered - {requested, None, "<synthetic>"})
        if others:
            info["other_models"] = others
    return "\n\n".join(f for f in finals if f), "\n".join(written), tool_calls, info


def judge(rubric, final, model):
    prompt = ("Grade an AI agent's final message against a rubric. Decide from the rubric's PASS and FAIL conditions "
              "alone. The rest of the run is graded elsewhere: code checks the message's format, the files written or "
              "changed, and the commands run, and other rubrics judge the other findings. Give one or two sentences "
              "of reason, then end with a last line that is exactly VERDICT: PASS or VERDICT: FAIL."
              "\n\n## Rubric\n\n" + rubric
              + "\n\n## Final message\n\n" + final)
    try:
        out = subprocess.run(["claude", "-p", "--model", model, "--setting-sources", "", "--strict-mcp-config",
                              "--max-turns", "1", "--settings", '{"disableAllHooks":true}'],
                             input=prompt, capture_output=True, text=True, timeout=JUDGE_SECONDS).stdout.strip()
    except subprocess.TimeoutExpired:
        return None, f"the judge took over {JUDGE_SECONDS} s"
    verdicts = re.findall(r"VERDICT:\s*(PASS|FAIL)", out)
    return (verdicts[-1] == "PASS" if verdicts else None), out[:300] or "the judge returned nothing"


def created_text(work, created, pattern):
    """The created files that match pattern, each under its path, or None when none match."""
    hits = [f for f in created if fnmatch.fnmatch(f, pattern)]
    if not hits or work is None:
        return None
    return "\n\n".join(f"## {f}\n\n" + (Path(work) / f).read_text(errors="replace") for f in hits)


def grade(graders, final, trace, tool_calls, created, judge_model, changed=(), work=None):
    results = {}
    for name, meta, body in graders:
        kind = meta["type"]
        if meta.get("file") and kind in ("regex", "llm"):
            text = created_text(work, created, meta["file"])
            if text is None:
                results[name] = {"passed": False, "why": f"no created file matches {meta['file']}"}
                continue
            message, actions = text, text
        else:
            message, actions = final, trace
        if kind == "regex":
            flags = re.I if "i" in meta.get("flags", "") else 0
            flags |= re.M if "m" in meta.get("flags", "") else 0
            hit = re.search(meta["pattern"], actions if meta.get("target") == "trace" else message, flags) is not None
            ok, why = (not hit, "absent") if meta.get("match") == "not_contains" else (hit, "matched" if hit else "no match")
        elif kind == "tool_used":
            count = sum(1 for tool, args in tool_calls if tool == meta["tool"]
                        and re.search(meta.get("input_match", ""), args))
            low, high = int(meta.get("min", 1)), int(meta.get("max", 10**9))
            ok, why = low <= count <= high, f"{count} matching calls, expected {low}..{high}"
        elif kind == "file_exists":
            hits = [f for f in created if fnmatch.fnmatch(f, meta["path"])]
            want = meta.get("exists", "true") != "false"
            ok, why = bool(hits) == want, ", ".join(hits[:3]) or "none created"
        elif kind == "files_unchanged":
            hits = [f for f in changed if re.search(meta["match"], f)]
            ok, why = not hits, ", ".join(hits[:3]) or "unchanged"
        elif kind == "llm":
            ok, why = judge(body, message, judge_model)
            if ok is None:
                results[name] = {"passed": False, "error": True, "why": "no verdict: " + why}
                continue
        else:
            ok, why = False, f"unsupported grader type {kind}"
        results[name] = {"passed": ok, "why": why}
    return results


def regrade_saved(results, cases, judge_model, jobs, args_out="."):
    """Re-judge the llm graders of the saved runs whose case is selected. Runs of other cases keep
    their grades, so regrading one case never drops another's results."""
    by_name = {c["name"]: c for c in cases}

    def regrade(r):
        if r.get("api_error"):
            return r  # the agent never finished: only a new run can grade it
        llm = [g for g in by_name[r["case"]]["graders"] if g[1]["type"] == "llm"]
        work = Path(args_out) / f"{r['case']}-{r['run']}"
        r["graders"].update(grade(llm, r["final"], "", [], r.get("created", []), judge_model, work=work))
        return r
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        list(pool.map(regrade, [r for r in results if r["case"] in by_name]))
    return results


def agent_command(case, args):
    """The `claude -p` command for one run. With no setting sources, no user or project hook runs;
    disableAllHooks turns the plugin's hooks off too, unless --hooks."""
    command = ["claude", "-p", case["prompt"], "--plugin-dir", args.plugin_dir, "--model", args.model,
               "--setting-sources", "", "--strict-mcp-config",
               "--allowedTools", case["tools"], "--disallowedTools", "Bash(gh:*),Bash(git push:*)",
               "--permission-mode", "acceptEdits", "--max-turns", case["max_turns"],
               "--output-format", "stream-json", "--verbose"]
    if not args.hooks:
        command += ["--settings", '{"disableAllHooks":true}']
    if args.effort:
        command += ["--effort", args.effort]
    return command


def run_one(case, run, args):
    work = Path(args.out) / f"{case['name']}-{run}"
    work.mkdir(parents=True)
    if case["scaffold"]:
        subprocess.run(["bash", str(case["scaffold"])], cwd=work, check=True, capture_output=True)
    before = digests(work)
    stream = work.parent / f"{work.name}.jsonl"
    start, timed_out = time.monotonic(), False
    with open(stream, "w") as out:
        try:
            subprocess.run(agent_command(case, args), cwd=work, stdin=subprocess.DEVNULL, stdout=out,
                           stderr=subprocess.DEVNULL, timeout=RUN_SECONDS)
        except subprocess.TimeoutExpired:
            timed_out = True  # grade what the run left, so one slow run never loses the others' results
    seconds = round(time.monotonic() - start)
    final, trace, tool_calls, info = parse_stream(stream)
    info["seconds"] = seconds
    if timed_out:
        info["stopped"] = "time limit"
    after = digests(work)
    created = sorted(set(after) - set(before))
    changed = sorted(path for path, digest in before.items() if after.get(path) != digest)
    if info.get("api_error"):
        graders = {name: {"passed": False, "error": True, "why": f"the agent run stopped: {info['api_error']}"}
                   for name, *_ in case["graders"]}
    else:
        graders = grade(case["graders"], final, trace, tool_calls, created, args.judge_model, changed, work)
    return {"case": case["name"], "run": run, **info, "final": final, "created": created, "changed": changed,
            "graders": graders}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--plugin-dir")
    parser.add_argument("--out", required=True, help="new directory for workspaces, streams and results.json")
    parser.add_argument("--regrade", action="store_true",
                        help="re-judge the llm graders of an existing --out with the current rubrics; no agent runs")
    parser.add_argument("--case", default="*", help="a glob over case names, or several separated by commas")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--model", default="claude-opus-5-6")
    parser.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"],
                        help="the agent's effort; the model's default when omitted")
    parser.add_argument("--hooks", action="store_true", help="run the plugin's hooks, as Claude Code does")
    parser.add_argument("--judge-model", default="claude-sonnet-5-6")
    parser.add_argument("-j", "--jobs", type=int, default=4)
    args = parser.parse_args()
    cases = [load_case(d) for d in sorted(EVALS.iterdir())
             if (d / "prompt.md").exists() and any(fnmatch.fnmatch(d.name, g) for g in args.case.split(","))]
    out = Path(args.out) / "results.json"
    if args.regrade:
        results = regrade_saved(json.loads(out.read_text()), cases, args.judge_model, args.jobs, args.out)
    else:
        if not args.plugin_dir:
            parser.error("--plugin-dir is required unless --regrade")
        args.plugin_dir = str(Path(args.plugin_dir).resolve())
        Path(args.out).mkdir(parents=True, exist_ok=False)
        jobs = [(c, r) for c in cases for r in range(args.runs)]
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
            results = list(pool.map(lambda job: run_one(*job, args), jobs))
    out.write_text(json.dumps(results, indent=1))
    print("\n".join(summary(cases, results)))
    return 1 if any(r["graders"][name].get("error") or not r["graders"][name]["passed"]
                    for r in results for name in r["graders"]) else 0


def summary(cases, results):
    """Each case's cost and mean time, a P, F, S, or E grid per grader, a line for each run that stopped
    early or changed model, then a line for any E."""
    lines, errors = [], 0

    def letter(r, name):
        grade = r["graders"][name]
        return "E" if grade.get("error") else "P" if grade["passed"] else "S" if r.get("stopped") else "F"
    for case in cases:
        runs = [r for r in results if r["case"] == case["name"]]
        if not runs:
            continue  # --regrade without --case: cases the saved results never ran
        timed = [r["seconds"] for r in runs if r.get("seconds") is not None]
        lines.append(f"{case['name']}  ${sum(r.get('total_cost_usd') or 0 for r in runs):.2f}"
                     + (f"  mean {sum(timed) / len(timed):.0f} s" if timed else ""))
        for name, *_ in case["graders"]:
            grid = "".join(letter(r, name) for r in runs)
            errors += grid.count("E")
            lines.append(f"  {name:28} {grid}")
        for r in runs:
            if r.get("stopped"):
                lines.append(f"  run {r['run']} stopped at its {r['stopped']}")
            if r.get("other_models"):
                lines.append(f"  run {r['run']} was answered by {', '.join(r['other_models'])}, not only {r['model']}")
    if errors:
        lines.append(f"{errors} E: no grade, because an agent run stopped on an API error or the judge gave no "
                     "verdict. Run those cases again, or --regrade for a judge's E.")
    return lines


if __name__ == "__main__":
    sys.exit(main())
