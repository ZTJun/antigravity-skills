#!/usr/bin/env bash

set -uo pipefail

CONFIG_FILE="skills_sources.json"
TARGET_SOURCE="${1:-}"
SUMMARY_FILE="${SYNC_SUMMARY_FILE:-}"
failed_sources=()
updated_sources=()

if ! command -v jq >/dev/null 2>&1; then
    echo "Error: jq is required but not installed." >&2
    exit 2
fi
if ! command -v git >/dev/null 2>&1; then
    echo "Error: git is required but not installed." >&2
    exit 2
fi
if [ ! -f "$CONFIG_FILE" ]; then
    echo "Error: configuration file '$CONFIG_FILE' not found." >&2
    exit 2
fi

ACTIVE_CONFIG="$CONFIG_FILE"
if [ -n "$TARGET_SOURCE" ]; then
    ACTIVE_CONFIG="$(mktemp)"
    jq --arg name "$TARGET_SOURCE" '[.[] | select(.name == $name)]' "$CONFIG_FILE" > "$ACTIVE_CONFIG"
    if [ "$(jq 'length' "$ACTIVE_CONFIG")" -eq 0 ]; then
        echo "Error: source '$TARGET_SOURCE' not found in $CONFIG_FILE" >&2
        rm -f "$ACTIVE_CONFIG"
        exit 2
    fi
fi

TEMP_DIR="$(mktemp -d)"
cleanup() {
    rm -rf "$TEMP_DIR"
    if [ "$ACTIVE_CONFIG" != "$CONFIG_FILE" ]; then
        rm -f "$ACTIVE_CONFIG"
    fi
}
trap cleanup EXIT

write_summary() {
    [ -z "$SUMMARY_FILE" ] && return
    {
        echo "# Skill sync result"
        echo
        echo "- Updated sources: ${#updated_sources[@]}"
        echo "- Failed sources: ${#failed_sources[@]}"
        echo
        echo "## Updated"
        if [ "${#updated_sources[@]}" -eq 0 ]; then echo "- None"; else printf '%s\n' "${updated_sources[@]}" | sed 's/^/- /'; fi
        echo
        echo "## Failed"
        if [ "${#failed_sources[@]}" -eq 0 ]; then echo "- None"; else printf '%s\n' "${failed_sources[@]}" | sed 's/^/- /'; fi
    } > "$SUMMARY_FILE"
}

count="$(jq 'length' "$ACTIVE_CONFIG")"
echo "Found $count skill sources to sync."

for ((i=0; i<count; i++)); do
    name="$(jq -r ".[$i].name" "$ACTIVE_CONFIG")"
    repo_url="$(jq -r ".[$i].repo_url" "$ACTIVE_CONFIG")"
    branch="$(jq -r ".[$i].branch // \"main\"" "$ACTIVE_CONFIG")"
    skill_temp="$TEMP_DIR/$name"
    source_ok=true

    echo "Syncing $name from $repo_url ($branch)..."
    if ! git clone --quiet --depth 1 --branch "$branch" "$repo_url" "$skill_temp"; then
        echo "Failed to clone $name" >&2
        failed_sources+=("$name: clone failed")
        continue
    fi

    rule_count="$(jq ".[$i].copy_rules | length" "$ACTIVE_CONFIG")"
    for ((j=0; j<rule_count; j++)); do
        source_sub="$(jq -r ".[$i].copy_rules[$j].source // \".\"" "$ACTIVE_CONFIG")"
        dest_sub="$(jq -r ".[$i].copy_rules[$j].dest" "$ACTIVE_CONFIG")"
        clean_source_sub="${source_sub#./}"
        source_path="$skill_temp/$clean_source_sub"
        if [ "$dest_sub" = "null" ] || [ -z "$dest_sub" ] || [ ! -e "$source_path" ]; then
            echo "Invalid copy rule for $name: $source_sub -> $dest_sub" >&2
            source_ok=false
            continue
        fi

        mkdir -p "$dest_sub" || source_ok=false
        includes=()
        while IFS= read -r inc; do [ -n "$inc" ] && includes+=("$inc"); done < <(jq -r ".[$i].copy_rules[$j].include[]?" "$ACTIVE_CONFIG")
        excludes=()
        while IFS= read -r exc; do [ -n "$exc" ] && excludes+=("$exc"); done < <(jq -r ".[$i].copy_rules[$j].exclude[]?" "$ACTIVE_CONFIG")
        exclude_args=()
        for exc in "${excludes[@]}"; do [ -n "$exc" ] && exclude_args+=(--exclude "$exc"); done

        if [ -d "$source_path" ] && [ "${#includes[@]}" -gt 0 ]; then
            sources_to_copy=()
            for inc in "${includes[@]}"; do
                item_path="$source_path/${inc#/}"
                if [ -e "$item_path" ]; then sources_to_copy+=("$item_path"); else
                    echo "Included item not found for $name: $inc" >&2
                    source_ok=false
                fi
            done
            if [ "${#sources_to_copy[@]}" -gt 0 ] && ! rsync -a "${exclude_args[@]}" "${sources_to_copy[@]}" "$dest_sub/"; then
                source_ok=false
            fi
        elif [ -d "$source_path" ]; then
            rsync -a "${exclude_args[@]}" "$source_path/" "$dest_sub/" || source_ok=false
        else
            cp "$source_path" "$dest_sub/" || source_ok=false
        fi
    done

    if [ "$source_ok" = true ]; then
        updated_sources+=("$name")
        echo "Finished $name."
    else
        failed_sources+=("$name: one or more copy rules failed")
        echo "Finished $name with errors." >&2
    fi
done

echo "Fixing SKILL.md frontmatter..."
uv run --no-project python scripts/fix_skill_frontmatter.py skills || failed_sources+=("frontmatter: fix failed")
write_summary

if [ "${#failed_sources[@]}" -gt 0 ]; then
    exit 1
fi
exit 0
