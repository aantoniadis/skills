#!/usr/bin/env python3
"""Run one saved probe at the base and at the head, each in a disposable worktree, and write its run record.

    base_head_probe.py --base <rev> --head <rev> --out <dir> [--file <probe>]... [--reached <text>]
                       [--setup "<command>"] [--link <path>]... [--with-local-changes] [--repo <checkout>]
                       -- <probe command> [args...]

Each side gets a worktree of its commit; --with-local-changes adds the checkout's uncommitted
changes to the head side, tracked edits and untracked files that Git does not ignore, for a
working-tree review. --link names a path in the checkout that the probe needs beyond committed
files, such as node_modules or .venv, and links it into each worktree. --setup runs once in each
worktree first. The probe command runs from the worktree's root, without a shell, with
PROBE_SIDE set to base or head, PROBE_ROOT to the worktree, and PYTHONPATH starting with the
worktree, so a Python probe run by path imports the worktree's code rather than an installed
copy; `python3 -I` drops that. A --file probe that the worktree lacks, such as one in an
ignored scratch folder, runs from where it was saved: the command argument that names it, by
its path from where you ran this script or by its bare file name, becomes its absolute path. Check that the output names the worktree, not the checkout. The
checkout itself is never written, and the worktrees are removed at the end.

--file names each saved probe file: the record keeps its SHA-256, and a file that changed during
the run is reported, since the saved file must be the one that ran. --reached names a line the
probe prints once it reaches its assertion: a side whose output lacks it, a side that timed out,
and a side whose setup failed give no verdict, so a probe that never ran the code it targets
cannot pass for a result.

The record is <out>/probe.md, with the command, both revisions, each exit status, and the end of
each output; the full outputs are base.log and head.log beside it. An existing record is never
replaced. Redact secrets before you show or publish the logs. Exit 0 when both sides gave a
result, 1 when a side gave none, 2 for invalid inputs or failed Git operations.
"""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time

TAIL = 15


def clean_env():
    # Read the requested checkout, not a repository selected by inherited Git state.
    return {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}


def git(repo, *args):
    result = subprocess.run(["git", "-C", str(repo), *args], env=clean_env(), capture_output=True, text=True)
    if result.returncode:
        raise ValueError(result.stderr.strip() or f"git failed with exit {result.returncode}")
    return result.stdout


def copy_local_changes(root, worktree, skip):
    """Apply the checkout's tracked edits to the worktree and copy its untracked files, except those under `skip`."""
    patch = subprocess.run(["git", "-C", str(root), "diff", "HEAD", "--binary", "--no-ext-diff", "--no-textconv",
                            "--no-color", "--src-prefix=a/", "--dst-prefix=b/"], env=clean_env(), capture_output=True)
    if patch.returncode:
        raise ValueError(patch.stderr.decode(errors="replace").strip())
    if patch.stdout:
        applied = subprocess.run(["git", "-C", str(worktree), "apply", "--binary", "-"], env=clean_env(),
                                 input=patch.stdout, capture_output=True)
        if applied.returncode:
            raise ValueError(applied.stderr.decode(errors="replace").strip())
    for name in git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0"):
        source = Path(root) / name
        if not name or not source.is_file() or skip in source.resolve().parents:
            continue
        target = Path(worktree) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(command, cwd, env, timeout):
    """(exit code or None after a timeout, output, seconds). The command leads its own process group,
    so a timeout kills what it started too."""
    started = time.monotonic()
    process = subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, errors="replace", start_new_session=True)
    try:
        output, _ = process.communicate(timeout=timeout)
        code = process.returncode
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (AttributeError, ProcessLookupError, PermissionError):
            process.kill()
        try:
            output, _ = process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            output = "(output not collected: a process outside the group kept the pipe open)\n"
        code = None
    return code, output or "", round(time.monotonic() - started, 2)


def locate_probes(command, tree, files):
    """The command with each argument that names a --file probe the worktree lacks replaced by the
    probe's absolute path, and the (given, absolute) pairs it replaced."""
    by_name = {}
    for path in files:
        by_name.setdefault(Path(path).name, []).append(path)
    ran, moved = [], []
    for arg in command:
        target = None
        if arg and not os.path.isabs(arg) and not (tree / arg).exists():
            here = str(Path(arg).resolve())
            if here in files:
                target = here
            elif os.sep not in arg and len(by_name.get(arg, [])) == 1:
                target = by_name[arg][0]
        ran.append(target or arg)
        if target:
            moved.append((arg, target))
    return ran, moved


def side_result(side, reached):
    """The side's result, or why it gave none."""
    if side["setup"] is not None and side["setup"][0] != 0:
        return None, "setup " + ("timed out" if side["setup"][0] is None else f"failed with exit {side['setup'][0]}")
    if side["code"] is None:
        return None, "timed out"
    if reached and reached not in side["output"]:
        return None, f"did not print {reached!r}, so the probe never reached its assertion"
    return side["code"], f"exit {side['code']}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--out", required=True, help="directory for probe.md and the logs")
    parser.add_argument("--file", action="append", default=[], metavar="PATH", help="a saved probe file to fingerprint")
    parser.add_argument("--reached", metavar="TEXT", help="a line the probe prints once it reaches its assertion")
    parser.add_argument("--setup", help="a shell command to run once in each worktree first")
    parser.add_argument("--link", action="append", default=[], metavar="PATH",
                        help="a path in the checkout to link into each worktree, such as node_modules")
    parser.add_argument("--with-local-changes", action="store_true",
                        help="add the checkout's uncommitted changes to the head side")
    parser.add_argument("--timeout", type=int, default=600, help="seconds for each command")
    parser.add_argument("command", nargs="+", help="the probe command, after --")
    args = parser.parse_args(argv)

    out = Path(args.out).resolve()
    record = out / "probe.md"
    try:
        root = Path(git(args.repo, "rev-parse", "--show-toplevel").strip())
        revisions = {name: git(root, "rev-parse", "--verify", f"{rev}^{{commit}}").strip()
                     for name, rev in (("base", args.base), ("head", args.head))}
        files = {str(Path(f).resolve()): digest(f) for f in args.file}
        links = [(name, (root / name).resolve(strict=True)) for name in args.link]
    except (OSError, ValueError) as error:
        print(f"base_head_probe: {error}", file=sys.stderr)
        return 2
    if record.exists():
        print(f"base_head_probe: {record} exists; give a new --out so the earlier record stays intact", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)

    scratch = Path(tempfile.mkdtemp(prefix="base-head-probe-")).resolve()
    sides = {}
    try:
        for name in ("base", "head"):
            tree = scratch / name
            git(root, "worktree", "add", "--detach", str(tree), revisions[name])
            local = name == "head" and args.with_local_changes
            if local:
                copy_local_changes(root, tree, out)
            for linked, source in links:
                (tree / linked).parent.mkdir(parents=True, exist_ok=True)
                if not (tree / linked).exists():
                    (tree / linked).symlink_to(source, target_is_directory=source.is_dir())
            env = {**clean_env(), "PROBE_SIDE": name, "PROBE_ROOT": str(tree), "PYTHONDONTWRITEBYTECODE": "1",
                   "PYTHONPATH": os.pathsep.join(filter(None, [str(tree), os.environ.get("PYTHONPATH")]))}
            setup = run(["bash", "-c", args.setup], tree, env, args.timeout) if args.setup else None
            command, moved = locate_probes(args.command, tree, files)
            side = {"tree": "commit" + (" with the checkout's uncommitted changes" if local else ""),
                    "setup": setup, "command": command, "moved": moved}
            if setup is None or setup[0] == 0:
                side["code"], side["output"], side["seconds"] = run(command, tree, env, args.timeout)
            else:
                side["code"], side["output"], side["seconds"] = None, "", 0
            sides[name] = side
    except (OSError, ValueError) as error:
        print(f"base_head_probe: {error}", file=sys.stderr)
        return 2
    finally:
        for name in ("base", "head"):
            subprocess.run(["git", "-C", str(root), "worktree", "remove", "--force", str(scratch / name)],
                           env=clean_env(), capture_output=True)
        subprocess.run(["git", "-C", str(root), "worktree", "prune"], env=clean_env(), capture_output=True)
        shutil.rmtree(scratch, ignore_errors=True)

    command = shlex.join(args.command)
    results = {}
    for name, side in sides.items():
        log = f"$ {shlex.join(side['command'])}\n"
        if side["setup"] is not None:
            log = f"$ {args.setup}\nsetup exit {side['setup'][0]}\n\n{side['setup'][1]}\n" + log
        (out / f"{name}.log").write_text(log + f"exit {side['code']}\n\n{side['output']}")
        results[name] = side_result(side, args.reached)
    changed = [path for path, before in files.items() if not Path(path).exists() or digest(path) != before]

    if any(code is None for code, _ in results.values()):
        verdict = "No verdict: " + "; ".join(f"{name} {why}" for name, (code, why) in results.items() if code is None) + "."
    elif results["base"][0] == results["head"][0]:
        verdict = f"Same result at base and head: {results['head'][1]}."
    else:
        verdict = f"Base and head differ: base {results['base'][1]}, head {results['head'][1]}."
    if changed:
        verdict += " A probe file changed during the run, so the saved file may not be the one that ran."

    lines = ["# Probe at base and head", "", f"**Verdict:** {verdict}", "",
             f"Command, from each worktree's root: `{command}`", "",
             f"Repository: `{root}`", "",
             "| Side | Revision | Worktree | Result | Seconds | Output |", "| --- | --- | --- | --- | --- | --- |"]
    for name, side in sides.items():
        lines.append(f"| {name} | `{revisions[name]}` | {side['tree']} | {results[name][1]} | {side['seconds']} "
                     f"| [{name}.log]({name}.log) |")
    moved = dict(pair for side in sides.values() for pair in side["moved"])
    if moved:
        lines += ["", "Probe files the worktrees lack ran from where they were saved: "
                  + ", ".join(f"`{given}` as `{path}`" for given, path in moved.items())]
    lines += ["", f"Probe reached marker: `{args.reached}`" if args.reached else "Probe reached marker: none given", ""]
    if args.setup:
        lines += [f"Setup in each worktree: `{args.setup}`", ""]
    if args.link:
        lines += ["Linked from the checkout: " + ", ".join(f"`{name}`" for name in args.link), ""]
    if files:
        lines += ["Probe files:", ""] + [f"- `{path}` sha256 `{value}`" + (" (changed during the run)" if path in changed else "")
                                         for path, value in files.items()] + [""]
    lines += ["Each side ran with PROBE_SIDE, PROBE_ROOT, and PYTHONPATH starting with its worktree.", ""]
    lines += [f"Environment: {platform.platform()}, Python {platform.python_version()} for this script, "
              f"run at {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}.", ""]
    for name, side in sides.items():
        tail = "\n".join(side["output"].rstrip().splitlines()[-TAIL:])
        lines += [f"## End of the {name} output", "", "```text", tail or "(no output)", "```", ""]
    record.write_text("\n".join(lines))
    print(verdict)
    for name, side in sides.items():
        if results[name][0] is None:
            tail = "\n".join(side["output"].rstrip().splitlines()[-5:])
            print(f"End of the {name} output:\n{tail or '(no output)'}")
    print(f"Record: {record}")
    return 1 if any(code is None for code, _ in results.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
