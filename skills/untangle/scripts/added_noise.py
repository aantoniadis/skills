#!/usr/bin/env python3
"""List the comments, type escapes, and log calls a change adds: leads to slop.

Three kinds of added line often make no decision of their own. A comment that narrates the
change, such as "now calls the helper" or "changed from the old client", describes the edit,
not the code, and is stale once the change merges. A type escape, such as `as any`, `cast(...)`,
`!!`, or a non-null assertion, silences the type checker instead of fixing the type. A log
call, a print, or a debugger statement that nothing reads adds output and cost. Each line is a
lead to read, not a defect: a comment can state a reason the code cannot, a cast can be the
only way through an untyped library, and a log line can feed an alert. Comments that use
change words, such as now, added, changed, instead of, or no longer, are listed apart from
the others. Suppressions such as `# type: ignore` and `@ts-ignore` are left to
special_cases.py. String contents are ignored. Patterns cover common Python, JavaScript,
TypeScript, Java, Kotlin, Go, Ruby, Rust, and C# idioms and find leads, not every case. The
change runs from --base to --head, or to the working tree with its untracked files when --head
is not given. Test files are left out unless --tests is given. Run from the repository root,
or pass --repo. Exit 2 for invalid inputs or failed Git operations. No files are written.
"""
import argparse
from collections import Counter, defaultdict
import os
from pathlib import PurePosixPath
import re
import subprocess
import sys

HASH = {".py", ".rb", ".rake"}
SLASH = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".java", ".kt", ".go", ".rs", ".cs", ".php", ".swift", ".scala"}
SOURCE = HASH | SLASH
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|spec|testdata|fixtures)/|(^|/)test_[^/]+$|[._-](test|spec)\.\w+$|Tests?\.\w+$")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
STRING = re.compile(r""""(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|`(?:[^`\\\n]|\\.)*`""")
# A line that is a tool directive, not prose: shebang, encoding, attribute, preprocessor, or suppression.
DIRECTIVE = re.compile(r"^(?:#!|#\[|#\s*-\*-|#\s*(?:region|endregion|if|else|elif|endif|pragma|define|include|nullable)\b|//go:|//\s*\+build"
                       r"|.*(?:type:\s*ignore|noqa|pylint:|mypy:|pyright:|@ts-|eslint-|prettier-ignore|biome-ignore|istanbul ignore"
                       r"|c8 ignore|pragma: no cover|nosec|NOLINT|rubocop:|frozen_string_literal|SPDX-))", re.I)
CHANGE_WORDS = re.compile(r"\b(?:now|added|changed|updated|removed|replaced|refactored|moved|renamed|fixed|instead of|no longer"
                          r"|previously|used to|this (?:change|commit|PR|patch)|new (?:code|version|logic|approach|implementation))\b", re.I)
ESCAPES = {
    "ts": re.compile(r"\bas\s+(?:any|unknown)\b|:\s*any\b|<any>|\bany\[\]|[\w\])]!(?=[.\[);,])"),
    "py": re.compile(r"\b(?:typing\.)?cast\(|:\s*Any\b|->\s*Any\b|\[Any\b"),
    "kt": re.compile(r"!!|\bas\s+[A-Z]\w*"),
    "java": re.compile(r"\(\s*[A-Z]\w*(?:<[^()]*>)?\s*\)\s*[\w(]"),
    "go": re.compile(r"\.\((?!type\))[\w.*\[\]]+\)|\binterface\{\}"),
    "rs": re.compile(r"\bunsafe\b|\btransmute\b"),
}
LANGUAGE = {".ts": "ts", ".tsx": "ts", ".py": "py", ".kt": "kt", ".java": "java", ".cs": "java", ".go": "go", ".rs": "rs"}
LOG = re.compile(r"\b\w*(?:log|logger|logging)\.(?:debug|info|warn|warning|error|exception|critical|fatal|trace|verbose|log)\s*\("
                 r"|\bconsole\.\w+\s*\(|\bprint(?:ln)?!?\s*\(|\bfmt\.(?:Print|Fprint)\w*\s*\(|\bSystem\.(?:out|err)\.print"
                 r"|\bConsole\.Write|\bdbg!\(|\bdebugger\b|\bbreakpoint\(\)|\bpdb\.set_trace\(|\bbinding\.pry\b", re.I)
RUBY_LOG = re.compile(r"^\s*(?:puts|pp|p)\s+(?![\s=]|[-+*/%|&^<>!]=)")
KINDS = ("comment with change words", "other added comment", "type escape", "log or debug output")


def git(repo, *args, ok=(0,)):
    # Read the requested checkout, not a repository selected by inherited Git state.
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    result = subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=off", *args], env=env, capture_output=True, text=True)
    if result.returncode not in ok:
        raise ValueError(result.stderr.strip() or f"git failed with exit {result.returncode}")
    return result.stdout


def added_text(diff):
    """(path, line number, text) for each line a unified diff with no context adds."""
    rows, path, number = [], None, 0
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = None if line == "+++ /dev/null" else line[4:].removeprefix("b/")
        elif line.startswith("@@"):
            match = HUNK.match(line)
            number = int(match.group(1)) if match else 0
        elif line.startswith("+") and path:
            rows.append((path, number, line[1:]))
            number += 1
    return rows


def split_comment(line, suffix):
    """(code, comment) for one line, with string contents blanked so a marker in a string is not a comment."""
    blank = STRING.sub(lambda match: match.group(0)[0] * 2, line)
    stripped = blank.lstrip()
    if suffix in SLASH and stripped.startswith(("/*", "*")) and not stripped.startswith("*/"):
        return "", line.strip()
    markers = ("#",) if suffix in HASH else ("//", "#") if suffix == ".php" else ("//",)
    cut = min((at for at in (blank.find(marker) for marker in markers) if at >= 0 and (at == 0 or blank[at - 1] in " \t;,){")),
              default=-1)
    if cut < 0:
        return blank, ""
    return blank[:cut], line[cut:].strip()


def kinds(text, suffix):
    """The kinds of lead one added line gives."""
    code, comment = split_comment(text, suffix)
    found = []
    if comment and not DIRECTIVE.match(comment) and comment.strip("#/* -"):
        found.append("comment with change words" if CHANGE_WORDS.search(comment) else "other added comment")
    escape = ESCAPES.get(LANGUAGE.get(suffix, ""))
    if code.strip() and escape and escape.search(code) and not code.lstrip().startswith(("import ", "export {", "from ")):
        found.append("type escape")
    if code.strip() and (LOG.search(code) or suffix in {".rb", ".rake"} and RUBY_LOG.match(code)):
        found.append("log or debug output")
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("paths", nargs="*", help="limit to these paths; default is the whole repository")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--base", required=True, help="the commit the change starts from")
    parser.add_argument("--head", help="the commit that holds the change; default is the working tree")
    parser.add_argument("--tests", action="store_true", help="include test files, which are left out by default")
    parser.add_argument("--top", type=int, default=40, help="lines to list for each kind")
    args = parser.parse_args()
    try:
        revisions = [args.base, args.head] if args.head else [args.base]
        rows = added_text(git(args.repo, "diff", "-U0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", *revisions, "--", *args.paths))
        if not args.head:  # a file Git does not track yet is added as a whole
            for path in git(args.repo, "ls-files", "--others", "--exclude-standard", "--", *args.paths).splitlines():
                try:
                    with open(os.path.join(args.repo, path), encoding="utf-8", errors="replace") as handle:
                        rows += [(path, number, text) for number, text in enumerate(handle.read().splitlines(), 1)]
                except OSError:
                    continue
    except ValueError as error:
        print(f"added_noise: {error}", file=sys.stderr)
        return 2
    listed, files = defaultdict(list), Counter()
    for path, number, text in rows:
        suffix = PurePosixPath(path).suffix
        if suffix not in SOURCE or (not args.tests and TEST_FILE.search(path)):
            continue
        for kind in kinds(text, suffix):
            listed[kind].append((path, number, text.strip()))
            files[path] += 1
    target = f"{args.base} to {args.head}" if args.head else f"{args.base} to the working tree"
    print(f"Comments, type escapes, and log calls added from {target}: {sum(files.values())} leads in {len(files)} files. "
          "Each is a line to read, not a defect.\n")
    for kind in KINDS:
        print(f"{len(listed[kind])}\t{kind}")
    for kind in KINDS:
        if listed[kind]:
            print(f"\n## {kind} ({len(listed[kind])})\n")
            for path, number, text in listed[kind][:args.top]:
                print(f"{path}:{number}\t{text[:160]}")
            if len(listed[kind]) > args.top:
                print(f"… {len(listed[kind]) - args.top} more; raise --top to list them")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:  # the reader, such as `head`, closed the pipe
        sys.exit(0)
