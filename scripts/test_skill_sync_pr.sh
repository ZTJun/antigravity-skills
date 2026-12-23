#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORKFLOW="$ROOT/.github/workflows/sync-skills.yml"
TMP="$(mktemp -d)"
trap 'mkdir -p "$HOME/.trash" && mv "$TMP" "$HOME/.trash/"' EXIT
mkdir -p "$TMP/project/scripts" "$TMP/bin"
cp "$ROOT"/scripts/{sync_skills.sh,sync_skills.py,fix_skill_frontmatter.py,update_skills_index.py} "$TMP/project/scripts/"
cd "$TMP/project"
git init -q -b main
git init -q --bare "$TMP/upstream"
git -C "$TMP/upstream" fetch -q --depth=1 "$ROOT" HEAD:refs/heads/main
git -C "$TMP/upstream" config uploadpack.allowFilter true
export SYNC_SUMMARY_FILE="$TMP/summary.md"
export REAL_GIT="$(command -v git)"
cat > "$TMP/bin/git" <<'SH'
#!/usr/bin/env bash
case " $* " in
  *" https://offline.invalid/repo "*) echo 'fatal: Could not resolve host: offline.invalid' >&2; exit 128 ;;
  *" https://disabled.invalid/repo "*) touch "$SHOULD_NOT_RUN"; exit 128 ;;
esac
if [[ "$1" == -C && "$3" == checkout ]]; then
    "$REAL_GIT" "$@" || exit 1
    test ! -e "$2/README.md" && test ! -e "$2/scripts" || exit 1
    touch "$SPARSE_CHECKED"
    exit 0
fi
exec "$REAL_GIT" "$@"
SH
chmod +x "$TMP/bin/git"
export SHOULD_NOT_RUN="$TMP/disabled-called"
export SPARSE_CHECKED="$TMP/sparse-checked"
export PATH="$TMP/bin:$PATH"
cat > skills_sources.json <<JSON
[
  {"name":"offline","repo_url":"https://offline.invalid/repo","copy_rules":[{"source":".","dest":"skills/offline"}]},
  {"name":"paused","enabled":false,"repo_url":"https://disabled.invalid/repo","copy_rules":[{"source":".","dest":"skills/paused"}]},
  {"name":"demo","repo_url":"file://$TMP/upstream","branch":"main","sparse_checkout":true,"copy_rules":[
    {"source":"skills","dest":"skills","include":["notebooklm"],"exclude":["scripts"]},
    {"source":"LICENSE","dest":"skills/notebooklm"}]}
]
JSON
mkdir -p skills/{paused,offline}
printf 'keep\n' > skills/paused/keep
printf 'keep\n' > skills/offline/keep
bash scripts/sync_skills.sh
test ! -e "$SHOULD_NOT_RUN"
test -e "$SPARSE_CHECKED"
test -f skills/notebooklm/SKILL.md
test ! -e skills/notebooklm/scripts
cmp "$ROOT/LICENSE" skills/notebooklm/LICENSE
cmp skills/paused/keep skills/offline/keep
grep -Fq 'Warnings: 1**: offline' "$SYNC_SUMMARY_FILE"
grep -Fq 'Skipped: 1**: paused' "$SYNC_SUMMARY_FILE"
grep -Fq 'Checked: 1**: demo' "$SYNC_SUMMARY_FILE"
for name in paused offline; do
    printf '%s\n' '---' "name: $name" 'description: prior snapshot' '---' > "skills/$name/SKILL.md"
done
uv run --no-project python scripts/update_skills_index.py
jq -e 'map(.id) == ["notebooklm","offline","paused"]' skills_index.json >/dev/null
cp skills_index.json "$TMP/original-index.json"
git add -- skills
bash scripts/sync_skills.sh demo
git diff --exit-code -- skills
test -z "$(git ls-files --others --exclude-standard -- skills)"
test ! -e sync-summary.md
expect_failure() {
    if "$@"; then
        echo "Unexpected success: $*" >&2
        exit 1
    fi
}
expect_failure bash scripts/sync_skills.sh unknown
expect_failure bash scripts/sync_skills.sh offline
grep -q 'No enabled source could be checked' "$SYNC_SUMMARY_FILE"
printf 'old copy\n' > skills/notebooklm/SKILL.md
jq '.[2].copy_rules[1].source = "MISSING"' skills_sources.json > "$TMP/missing.json"
cp "$TMP/missing.json" skills_sources.json
expect_failure bash scripts/sync_skills.sh demo
grep -q 'MISSING' "$SYNC_SUMMARY_FILE"
grep -q 'old copy' skills/notebooklm/SKILL.md
printf 'not-json\n' > skills_sources.json
expect_failure bash scripts/sync_skills.sh
expect_failure uv run --no-project python scripts/update_skills_index.py 2>"$TMP/index-error"
grep -q 'notebooklm/SKILL.md' "$TMP/index-error"
cmp "$TMP/original-index.json" skills_index.json

grep -Fq 'pull-requests: write' "$WORKFLOW"
grep -Fq 'peter-evans/create-pull-request@' "$WORKFLOW"
grep -Fq 'GITHUB_STEP_SUMMARY' "$WORKFLOW"
grep -Fq 'SYNC_SUMMARY_FILE: ${{ runner.temp }}/sync-summary.md' "$WORKFLOW"
if grep -Eq 'git push origin main|continue-on-error: true' "$WORKFLOW"; then exit 1; fi
jq -e '[.[] | select(.enabled == false) | .name] | sort == ["minimax-docx","minimax-xlsx","pdfkit-py","pptx-generator"]' "$ROOT/skills_sources.json" >/dev/null
jq -e '.[] | select(.name=="sn-md-to-html-report") | .sparse_checkout == true' "$ROOT/skills_sources.json" >/dev/null
if grep -q '"baoyu-image-cards"' "$ROOT/skills_sources.json"; then exit 1; fi
test -f "$ROOT/LICENSE-MIT"
grep -q 'MITNC-1.0' "$ROOT/LICENSE"
grep -q 'SEE LICENSE IN LICENSE' "$ROOT/package.json"

echo "skill sync PR checks passed"
