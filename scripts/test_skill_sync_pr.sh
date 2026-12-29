#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORKFLOW="$ROOT/.github/workflows/sync-skills.yml"
CI_WORKFLOW="$ROOT/.github/workflows/ci.yml"
TMP="$(mktemp -d)"
trap 'mkdir -p "$HOME/.trash" && mv "$TMP" "$HOME/.trash/"' EXIT
mkdir -p "$TMP/project/scripts" "$TMP/bin"
cp "$ROOT"/scripts/{sync_skills.sh,sync_skills.py,fix_skill_frontmatter.py,update_skills_index.py,maintain.py,hub.js} "$TMP/project/scripts/"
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
node scripts/hub.js sync demo > "$TMP/preview"
grep -q 'skills/notebooklm/SKILL.md' "$TMP/preview"
test ! -e skills/notebooklm
for command in sync outdated; do
    uv run --no-project python -B scripts/maintain.py "$command" demo > "$TMP/preview"
    grep -q 'skills/notebooklm/SKILL.md' "$TMP/preview"
    test ! -e skills/notebooklm
done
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
mkdir -p mcp archived/mcp
printf '%s\n' '{"mcpServers":{}}' > .mcp.json
cp .mcp.json archived/mcp/servers.json
printf '%s\n' '{"version":1,"servers":{"demo":{"tier":"optional","description":"test","config":{"type":"local","enabled":false,"command":["demo"]}}}}' > mcp/manifest.json
uv run --no-project python -B scripts/maintain.py mcp:check
sed 's/false/true/' mcp/manifest.json > "$TMP/enabled.json"
cp "$TMP/enabled.json" mcp/manifest.json
if uv run --no-project python -B scripts/maintain.py mcp:check; then exit 1; fi
uv run --no-project python -B scripts/maintain.py validate
printf '[]\n' > skills_index.json
if uv run --no-project python -B scripts/maintain.py validate; then exit 1; fi
grep -Fxq '[]' skills_index.json
cp "$TMP/original-index.json" skills_index.json
git add -- skills
bash scripts/sync_skills.sh demo
git diff --exit-code -- skills
test -z "$(git ls-files --others --exclude-standard -- skills)"
test ! -e sync-summary.md
expect_failure() {
    if "$@" > "$TMP/expected-failure.log"; then
        echo "Unexpected success: $*" >&2
        exit 1
    fi
}
expect_failure bash scripts/sync_skills.sh unknown
expect_failure bash scripts/sync_skills.sh offline
grep -q 'No enabled source could be checked' "$SYNC_SUMMARY_FILE"

# A parent repository's status may list only the nested repo, not its files.
cp skills_sources.json "$TMP/original-sources.json"
for kind in repo gitfile ignored link parent-link; do
    parent="archived/skills/$kind"
    target="$parent/deeper/LICENSE"
    mkdir -p "$parent"
    case "$kind" in
        repo) git init -q "$parent" ;;
        gitfile) git init -q --separate-git-dir="$TMP/metadata" "$parent" ;;
        ignored) printf '/%s/\n' "$parent" >> .git/info/exclude ;;
        parent-link) mkdir "$TMP/local-dir"; ln -s "$TMP/local-dir" "$parent/deeper" ;;
    esac
    mkdir -p "$parent/deeper"
    if [[ "$kind" == link ]]; then ln -s "$TMP/local-file" "$target"; fi
    printf 'keep local\n' > "$target"
    jq --arg dir "$parent/deeper" '.[2].copy_rules = [{source:"LICENSE",dest:$dir}]' \
        "$TMP/original-sources.json" > skills_sources.json
    if [[ "$kind" == repo || "$kind" == gitfile || "$kind" == ignored ]]; then
        bash scripts/sync_skills.sh demo --preview > "$TMP/preview"
        grep -Fq "$target" "$TMP/preview"
        grep -Fxq 'keep local' "$target"
    fi
    expect_failure bash scripts/sync_skills.sh demo
    grep -Eq 'local changes|unsafe link|nested repository' "$SYNC_SUMMARY_FILE"
    grep -Fxq 'keep local' "$target"
done
cp "$TMP/original-sources.json" skills_sources.json
printf 'old copy\n' > skills/notebooklm/SKILL.md
expect_failure uv run --no-project python -B scripts/maintain.py sync demo --apply
grep -q 'local changes' "$SYNC_SUMMARY_FILE"
grep -q 'old copy' skills/notebooklm/SKILL.md
uv run --no-project python -B scripts/maintain.py diff > "$TMP/diff"
grep -q 'skills/notebooklm/SKILL.md' "$TMP/diff"
if grep -q 'old copy' "$TMP/diff"; then exit 1; fi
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

verify_block=$(awk '/- name: Verify candidate changes/{flag=1} /- name: Create or update sync pull request/{flag=0} flag' "$WORKFLOW")
grep -Fq 'has_changes' <<<"$verify_block"
for command in 'npm test' 'npm run validate' 'npm run mcp:check'; do
    grep -Fq -- "$command" <<<"$verify_block"
done
if grep -Eq 'skills/|archived/|secrets\.|curl |wget |bash ' <<<"$verify_block"; then exit 1; fi
verify_line=$(grep -nF -- '- name: Verify candidate changes' "$WORKFLOW" | cut -d: -f1 | head -n1)
pr_line=$(grep -nF -- '- name: Create or update sync pull request' "$WORKFLOW" | cut -d: -f1 | head -n1)
test -n "$verify_line" && test "$verify_line" -lt "$pr_line"
grep -Fq 'VERIFY_RESULT: ${{ steps.verify.outcome }}' "$WORKFLOW"

test -f "$CI_WORKFLOW"
grep -Eq '^  pull_request:' "$CI_WORKFLOW"
grep -Eq '^  workflow_dispatch:' "$CI_WORKFLOW"
grep -Eq '^  push:' "$CI_WORKFLOW"
grep -A2 '^  push:' "$CI_WORKFLOW" | grep -Fq -- '- main'
grep -Fq 'contents: read' "$CI_WORKFLOW"
grep -Fq 'persist-credentials: false' "$CI_WORKFLOW"
for command in 'npm test' 'npm run validate' 'npm run mcp:check'; do
    grep -Fq -- "$command" "$CI_WORKFLOW"
done
if grep -Eq 'contents: write|pull-requests: write|pull_request_target|secrets\.' "$CI_WORKFLOW"; then exit 1; fi

jq -r '.scripts.test' "$ROOT/package.json" | grep -Fq "unittest discover -s scripts/mcp/tests -p 'test_*.py' -v"

jq -e '[.[] | select(.enabled == false) | .name] == ["pdfkit-py"]' "$ROOT/skills_sources.json" >/dev/null
jq -e '.[] | select(.name=="minimax-skills") | .sparse_checkout and .branch=="main" and .repo_url=="https://github.com/MiniMax-AI/skills.git"' "$ROOT/skills_sources.json" >/dev/null
# Exercise the real copy rules against a small, non-executable upstream fixture.
mkdir -p "$TMP/mini/skills" "$TMP/consumer"
cd "$TMP/mini"
git init -q -b main
printf 'MIT fixture\n' > LICENSE
for name in minimax-docx minimax-xlsx minimax-pdf pptx-generator unrelated; do
    mkdir -p "skills/$name"
    printf '%s\n' '---' "name: $name" 'description: example' 'metadata:' '  version: "1"' '---' 'body' > "skills/$name/SKILL.md"
done
printf 'Word licence\n' > skills/minimax-docx/LICENSE
printf 'script fixture\n' > skills/minimax-docx/example.sh
chmod +x skills/minimax-docx/example.sh
for project in MiniMaxAIDocx.Cli MiniMaxAIDocx.Core; do
    dir="skills/minimax-docx/scripts/dotnet/$project"
    mkdir -p "$dir"
    printf '<TargetFramework>net8.0</TargetFramework>\n' > "$dir/$project.csproj"
done
git add LICENSE skills
git -c user.name=Fixture -c user.email=fixture@example.invalid commit -qm fixture
git config uploadpack.allowFilter true
cd "$TMP/consumer"
git init -q -b main
jq --arg url "file://$TMP/mini" '[.[] | select(.name=="minimax-skills") | .repo_url=$url]' "$ROOT/skills_sources.json" > skills_sources.json
bash "$ROOT/scripts/sync_skills.sh" minimax-skills
test ! -e skills/unrelated
test -x skills/minimax-docx/example.sh
cmp skills/minimax-docx/LICENSE "$TMP/mini/skills/minimax-docx/LICENSE"
for name in minimax-xlsx minimax-pdf pptx-generator; do cmp "skills/$name/LICENSE" "$TMP/mini/LICENSE"; done
for name in minimax-docx minimax-xlsx minimax-pdf pptx-generator; do
    grep -Fxq '  opencode/autoinvoke: false' "skills/$name/SKILL.md"
    grep -Fxq 'disable-model-invocation: true' "skills/$name/SKILL.md"
done
for file in skills/minimax-docx/scripts/dotnet/*/*.csproj; do grep -Fq '<TargetFrameworks>net8.0;net10.0</TargetFrameworks>' "$file"; done
git add skills
bash "$ROOT/scripts/sync_skills.sh" minimax-skills
git diff --exit-code -- skills
printf 'local edit\n' >> skills/minimax-pdf/SKILL.md
expect_failure bash "$ROOT/scripts/sync_skills.sh" minimax-skills
grep -Fxq 'local edit' skills/minimax-pdf/SKILL.md
entry=skills/minimax-xlsx/SKILL.md
for field in '"disable-model-invocation": false' "  'opencode/autoinvoke': true"; do
    printf '%s\n' '---' 'name: minimax-xlsx' 'metadata:' '  version: "1"' "$field" '---' 'body' > "$TMP/mini/$entry"
    git -C "$TMP/mini" -c user.name=Fixture -c user.email=fixture@example.invalid commit -qm 'change upstream invocation' -- "$entry"
    expect_failure bash "$ROOT/scripts/sync_skills.sh" minimax-skills --preview
    grep -Fq 'minimax-xlsx: review changed upstream frontmatter' "$TMP/expected-failure.log"
done
jq -e '.[] | select(.name=="sn-md-to-html-report") | .sparse_checkout == true' "$ROOT/skills_sources.json" >/dev/null
if grep -q '"baoyu-image-cards"' "$ROOT/skills_sources.json"; then exit 1; fi
test -f "$ROOT/LICENSE-MIT"
grep -q 'NCRL-1.0' "$ROOT/LICENSE"
grep -Fq '[NCRL-1.0](LICENSE)' "$ROOT/README.md"
grep -Fq '(LICENSE-MIT)' "$ROOT/README.md"
grep -q 'SEE LICENSE IN LICENSE' "$ROOT/package.json"

echo "skill sync PR checks passed"
