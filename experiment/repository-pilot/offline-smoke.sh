#!/bin/sh
set -eu

if [ "$#" -ne 1 ]; then
    printf '%s\n' "Usage: sh experiment/repository-pilot/offline-smoke.sh OUTPUT_DIRECTORY" >&2
    exit 2
fi
fixture=experiment/fixtures/repository_pilot
prompt=experiment/prompts/repository_pilot_v1.txt
python=${PYTHON:-python3}
out=$1
mkdir -p "$out/source-repo"
repo="$out/source-repo"
cp -R "$fixture/tree/." "$repo"

export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
git -C "$repo" init -q --object-format=sha1
git -C "$repo" add src
tree=$(git -C "$repo" write-tree)
GIT_AUTHOR_NAME=Fixture GIT_AUTHOR_EMAIL=fixture@example.invalid \
GIT_COMMITTER_NAME=Fixture GIT_COMMITTER_EMAIL=fixture@example.invalid \
GIT_AUTHOR_DATE=2000-01-01T00:00:00Z GIT_COMMITTER_DATE=2000-01-01T00:00:00Z \
    git -C "$repo" commit-tree "$tree" -m "Repository pilot fixture" > "$out/source-commit.txt"

pilot() { "$python" -m experiment.src.repository_pilot "$@"; }

pilot prepare --repo "$repo" --snapshot "$fixture/snapshot.json" --corpus "$out/corpus"
cmp "$fixture/manifest.json" "$out/corpus/manifest.json"
pilot plan --corpus "$out/corpus" --config experiment/configs/repository-pilot-fixture.json \
    --prompt "$prompt" --plan "$out/plan.json"
pilot run --corpus "$out/corpus" --plan "$out/plan.json" --prompt "$prompt" \
    --reference "$fixture/reference.json" --run-dir "$out/run" --fixtures "$fixture/responses.json"
pilot export --corpus "$out/corpus" --plan "$out/plan.json" --prompt "$prompt" \
    --reference "$fixture/reference.json" --run-dir "$out/run" --output "$out/blind-review.json"
pilot export --corpus "$out/corpus" --plan "$out/plan.json" --prompt "$prompt" --validity "$fixture/validity.jsonl" \
    --reference "$fixture/reference.json" --run-dir "$out/run" --output "$out/private-match.json"
pilot import --corpus "$out/corpus" --plan "$out/plan.json" --prompt "$prompt" \
    --reference "$fixture/reference.json" --run-dir "$out/run" --validity "$fixture/validity.jsonl" \
    --matches "$fixture/matches.jsonl" --output "$out/reviews.json"
pilot report --corpus "$out/corpus" --plan "$out/plan.json" --prompt "$prompt" \
    --reference "$fixture/reference.json" --run-dir "$out/run" --reviews "$out/reviews.json" --output "$out/report"
cmp "$fixture/expected-report.md" "$out/report/report.md"
printf '%s\n' "$out/report/report.md"
