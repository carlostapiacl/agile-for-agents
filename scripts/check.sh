#!/bin/sh
# Local verification for the whole repository. Run before every commit.
set -eu
cd "$(dirname "$0")/.."

echo "== tests"
python3 -m unittest discover -s tests

if [ -d adoption/claude/kit ]; then
  echo "== Claude Code kit"
  python3 -m unittest discover -s adoption/claude/kit/tests
  python3 adoption/claude/kit/runs/scrub.py --check
fi

if [ -d adoption/codex/kit/tests ]; then
  echo "== Codex kit"
  python3 -m unittest discover -s adoption/codex/kit/tests
fi

echo "== conformance vectors"
python3 conformance/run.py core -- python3 reference/validate.py
python3 conformance/run.py runtime -- python3 reference/runtime_check.py

echo "== examples"
for f in spec/examples/*.json; do
  printf '%s: ' "$f"
  python3 reference/validate.py "$f"
done
printf 'spec/examples/runtime-log-medium.jsonl: '
python3 reference/runtime_check.py spec/examples/medium-risk-waiver.json spec/examples/runtime-log-medium.jsonl

if [ -d research ]; then
echo "== papers"
if [ -d research/papers/pdf ] && ls research/papers/pdf/*.pdf >/dev/null 2>&1; then
  (cd research/papers/pdf && grep -E '^[0-9a-f]{64}  ' ../verified-sha256.txt | shasum -a 256 -c --quiet) \
    && echo "all local PDFs match verified-sha256.txt"
else
  echo "no local PDFs (run: python3 scripts/fetch_papers.py)"
fi
fi

echo "== website"
python3 scripts/build_visual.py >/dev/null
stale=0
for page in docs/index.html docs/play.html docs/es/index.html docs/es/play.html; do
  if git diff --quiet -- "$page" 2>/dev/null; then
    echo "$page up to date"
  else
    echo "$page was stale and has been rebuilt from the templates and examples: review and stage it"
    stale=1
  fi
done
if ! git diff --quiet -- docs/bundles 2>/dev/null || [ -n "$(git ls-files --others --exclude-standard -- docs/bundles 2>/dev/null)" ]; then
  echo "docs/bundles was stale and has been rebuilt: review and stage it"
  stale=1
fi
[ "$stale" -eq 0 ] || exit 1

echo "== links"
python3 - <<'EOF'
import pathlib, re, sys
bad = []
for md in pathlib.Path(".").rglob("*.md"):
    if ".git" in md.parts:
        continue
    for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", md.read_text(encoding="utf-8")):
        if "://" in target or target.startswith("mailto:"):
            continue
        if not (md.parent / target).exists():
            bad.append(f"{md}: {target}")
print("\n".join(bad) if bad else "all relative links resolve")
sys.exit(1 if bad else 0)
EOF
echo "OK"
