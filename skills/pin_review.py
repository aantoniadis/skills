#!/usr/bin/env python3
"""Pin a review: print the head, the merge base, the base tip, and the files that differ between merge base and head.

  python3 pin_review.py [--repo <checkout>] [--head <ref>] [--base <ref>]

`head:` and `base:` are the report's front matter lines; `base` is the merge base, the commit the head is compared
with. The file list is the one `render_page.py --check --review` compares the report with. The script reads the
clone only: it fetches nothing and changes nothing, so fetch the head and the base first.
"""

import argparse
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import source_peek  # noqa: E402


def text(result):
    return result.stdout.decode("utf-8", errors="replace").strip()


def pin(repo, head, base):
    """The output lines. ValueError names what stops the pin and what the caller does next."""
    root = source_peek.repository_root(repo)
    if root is None:
        raise ValueError(f"{repo} is not inside a git checkout.")
    if base is None:
        default = source_peek.git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
        if default.returncode != 0:
            raise ValueError("No --base, and refs/remotes/origin/HEAD does not name the default branch. Pass --base <ref>: "
                             "the pull request's base branch, or the branch the user names.")
        base = text(default)
    commits = {}
    for name, ref in (("head", head), ("base", base)):
        commits[name] = source_peek.resolve(root, ref)
        if commits[name] is None:
            raise ValueError(f"The {name} {ref} does not resolve to a commit in {root}. Fetch it, then run again; "
                             "for a GitHub pull request: git fetch origin pull/<number>/head")
    merge_base = source_peek.git(root, "merge-base", commits["base"], commits["head"])
    if merge_base.returncode != 0:
        shallow = text(source_peek.git(root, "rev-parse", "--is-shallow-repository")) == "true"
        raise ValueError(f"{head} and {base} share no merge base in {root}."
                         + (" The clone is shallow: deepen it, then run again." if shallow else ""))
    merge_base = text(merge_base)
    changed = source_peek.changes(root, merge_base, commits["head"])
    if changed is None:
        raise ValueError(f"git could not compare {merge_base} with {commits['head']} in {root}.")
    checked_out = source_peek.resolve(root, "HEAD")
    status = source_peek.git(root, "status", "--porcelain", "-z")
    paths = None
    if status.returncode == 0:
        fields, paths, index = status.stdout.split(b"\0"), 0, 0
        while index < len(fields):
            if fields[index]:
                paths += 1
                index += bool(set(fields[index][:2]) & set(b"RC"))  # a rename or a copy carries its old path as one more field
            index += 1
    lines = [f"head: {commits['head']}",
             f"base: {merge_base}",
             f"base-tip: {commits['base']} ({base})",
             f"checkout: {root}",
             f"checked-out: {checked_out or 'no commit'}, {'the head' if checked_out == commits['head'] else 'not the head'}",
             "uncommitted: " + ("not read" if paths is None else "none" if not paths
                                else f"{paths} path{'s' if paths != 1 else ''}, outside the comparison"),
             f"changed: {len(changed)} file{'s' if len(changed) != 1 else ''}"]
    lines += [f"{status}\t{old} -> {path}" if old else f"{status}\t{path}" for status, path, old in changed]
    lines.append("diff: " + shlex.join(["git", "-C", str(root), "diff", "--no-ext-diff", "--no-textconv", "--no-color", "-M",
                                        merge_base, commits["head"], "--"]))
    return lines


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="git checkout that holds both commits (default: the current directory)")
    parser.add_argument("--head", default="HEAD", help="the reviewed commit or ref (default: HEAD)")
    parser.add_argument("--base", help="the base branch or commit (default: the branch refs/remotes/origin/HEAD names)")
    args = parser.parse_args()
    try:
        print("\n".join(pin(args.repo, args.head, args.base)))
    except ValueError as error:
        parser.exit(1, f"pin_review: {error}\n")
