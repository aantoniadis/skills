#!/usr/bin/env bash
# The project configures ruff, which no script or CI job runs, and a CI type-check job allowed to fail.
. "$(dirname "${BASH_SOURCE[0]}")/../notes-base.sh"
mkdir -p .github/workflows
cat > ruff.toml <<'EOF'
line-length = 100

[lint]
select = ["E", "F", "B"]
EOF
cat > .github/workflows/ci.yml <<'EOF'
name: ci
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 -m unittest discover -s tests
  typecheck:
    runs-on: ubuntu-latest
    continue-on-error: true
    steps:
      - uses: actions/checkout@v4
      - run: pip install mypy && mypy notes
EOF
git add -A && git commit -qm "Add CI and lint config"
