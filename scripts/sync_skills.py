"""Sync the configured skill payloads without deleting existing files."""

import argparse
import filecmp
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from fix_skill_frontmatter import main as fix_frontmatter


TRANSIENT = re.compile(
    r"could not resolve (host|proxy)|failed to connect|connection (reset|refused)|"
    r"timed out|timeout was reached|network is unreachable|temporary failure|"
    r"requested URL returned error: (408|429|5\d\d)\b|early EOF",
    re.IGNORECASE,
)


def load_sources(target):
    sources = json.loads(Path("skills_sources.json").read_text(encoding="utf-8"))
    if not isinstance(sources, list) or not sources:
        raise ValueError("expected a non-empty list of sources")
    names = set()
    for source in sources:
        name = source["name"]
        if not name or name in names or not source["repo_url"] or not source["copy_rules"]:
            raise ValueError(f"invalid or duplicate source: {name}")
        names.add(name)
        for option in ("enabled", "sparse_checkout"):
            if option in source and not isinstance(source[option], bool):
                raise ValueError(f"{name}: {option} must be a boolean")
        for rule in source["copy_rules"]:
            dest = Path(rule["dest"])
            src = Path(rule.get("source", "."))
            if not dest.is_relative_to("skills") and not dest.is_relative_to("archived/skills"):
                raise ValueError(f"{name}: invalid destination {dest}")
            if ".." in dest.parts or src.is_absolute() or ".." in src.parts or not rule.get("source", "."):
                raise ValueError(f"{name}: invalid copy path")
            if source.get("sparse_checkout") and src == Path("."):
                raise ValueError(f"{name}: sparse checkout requires explicit source paths")
            for key in ("include", "exclude"):
                if not isinstance(rule.get(key, []), list):
                    raise ValueError(f"{name}: {key} must be a list")
            if "include" in rule and not rule["include"]:
                raise ValueError(f"{name}: empty include list")
            for item in rule.get("include", []):
                if not item or Path(item).is_absolute() or ".." in Path(item).parts:
                    raise ValueError(f"{name}: invalid include item")
    if target and target not in names:
        raise ValueError(f"unknown source: {target}")
    return [s for s in sources if not target or s["name"] == target]


def checkout(source, root):
    def git(*args):
        subprocess.run(
            ["git", *args], check=True, stderr=subprocess.PIPE, text=True, timeout=180,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"},
        )

    sparse = source.get("sparse_checkout", False)
    options = ["--filter=blob:none", "--no-checkout"] if sparse else []
    git("clone", "--quiet", "--depth", "1", "--branch", source.get("branch", "main"),
        *options, "--", source["repo_url"], root)
    if sparse:
        # Set the exact paths before the first checkout so unrelated LFS files
        # (including root-level files) never trigger the smudge filter.
        patterns = ["/" + Path(rule["source"]).as_posix() for rule in source["copy_rules"]]
        git("-C", root, "sparse-checkout", "set", "--no-cone", "--", *patterns)
        git("-C", root, "checkout", "--quiet", "HEAD")


def copy_payload(source, root, stage):
    commands = []
    for rule in source["copy_rules"]:
        src = root / rule.get("source", ".")
        dest = stage / rule["dest"]
        paths = [src / item for item in rule.get("include", [])] or [src]
        for path in paths:
            if not path.exists() or path.is_symlink() or not path.resolve().is_relative_to(root):
                raise ValueError(f"missing or unsafe source path: {path.relative_to(root)}")
        excludes = ["--exclude=.git"] + ["--exclude=" + item for item in rule.get("exclude", [])]
        inputs = [str(p) for p in paths]
        if not rule.get("include") and src.is_dir():
            inputs[0] += "/"
        commands.append((dest, ["rsync", "-rpc", *excludes, "--", *inputs, str(dest) + "/"]))

    # A missing licence or include must fail before any rule writes to the project.
    for dest, command in commands:
        dest.mkdir(parents=True, exist_ok=True)
        subprocess.run(command, check=True)


def prepare_minimax(stage):
    """Apply the repository's invocation and runtime policy before comparing files."""
    skills = stage / 'skills'
    invocation_key = re.compile(
        r'''^[ \t]*['"]?(?:disable-model-invocation|opencode/autoinvoke)['"]?[ \t]*:''',
        re.MULTILINE,
    )
    for name in ('minimax-docx', 'minimax-xlsx', 'pptx-generator', 'minimax-pdf'):
        entry = skills / name / 'SKILL.md'
        if not (entry.parent / 'LICENSE').is_file():
            raise ValueError(f'{name}: missing LICENSE')
        text = entry.read_text(encoding='utf-8')
        header, sep, body = text.partition('\n---\n')
        if (not sep or not header.startswith('---\n') or header.count('\nmetadata:\n') != 1
                or invocation_key.search(header)):
            raise ValueError(f'{name}: review changed upstream frontmatter')
        header = header.replace('\nmetadata:\n', '\ndisable-model-invocation: true\nmetadata:\n  opencode/autoinvoke: false\n')
        entry.write_text(header + sep + body, encoding='utf-8')

    for project in ('MiniMaxAIDocx.Cli', 'MiniMaxAIDocx.Core'):
        path = skills / 'minimax-docx/scripts/dotnet' / project / f'{project}.csproj'
        old = b'<TargetFramework>net8.0</TargetFramework>'
        new = b'<TargetFrameworks>net8.0;net10.0</TargetFrameworks>'
        data = path.read_bytes()
        if data.count(old) != 1 or data.count(b'<TargetFramework') != 1:
            raise ValueError(f'{project}: review changed upstream target framework')
        path.write_bytes(data.replace(old, new))


def compare_payload(stage, preview):
    fix_frontmatter(stage / 'skills')
    changes = []
    for path in sorted(stage.rglob('*')):
        dest = path.relative_to(stage)
        if path.is_symlink() or any(p.is_symlink() for p in (dest, *dest.parents)):
            raise ValueError(f'unsafe link: {dest}')
        if path.is_dir():
            continue
        if dest.is_file() and filecmp.cmp(path, dest, shallow=False) and not (
                (path.stat().st_mode ^ dest.stat().st_mode) & 0o111):
            continue
        changes.append(dest)
        print('M' if dest.exists() else 'A', dest)
    if preview or not changes:
        return
    status = subprocess.check_output([
        'git', 'status', '--porcelain', '-z', '--no-renames', '--ignored',
        '--untracked-files=all', '--', 'skills', 'archived/skills'])
    dirty = {os.fsdecode(row[3:]) for row in status.split(b'\0') if row}
    for dest in changes:
        # Git may report only a nested checkout's directory or gitlink.
        for parent in dest.parents:
            if parent == Path('.'):
                break
            if os.path.lexists(parent / '.git'):
                raise ValueError(f'nested repository: {parent}')
        if str(dest) in dirty or (dest.exists() and not dest.is_file()):
            raise ValueError(f'local changes: {dest}')
    for dest in changes:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(stage / dest, dest)


def main(target, preview=False):
    checked, skipped, warnings, errors = [], [], [], []
    try:
        sources = load_sources(target)
        for source in sources:
            name = source["name"]
            if not source.get("enabled", True):
                skipped.append(name)
                print(f"Skipped {name} (disabled)")
                continue
            print(f"Checking {name}", flush=True)
            with tempfile.TemporaryDirectory(prefix="skill-sync-") as tmp:
                root = Path(tmp).resolve() / "upstream"
                try:
                    checkout(source, root)
                except subprocess.TimeoutExpired:
                    warnings.append(f"{name}: checkout timed out")
                    continue
                except subprocess.CalledProcessError as exc:
                    message = exc.stderr.strip()
                    if TRANSIENT.search(message):
                        warnings.append(f"{name}: temporary network failure")
                    else:
                        errors.append(f"{name}: checkout failed; check repository, branch and access")
                    continue
                try:
                    stage = root.parent / 'payload'
                    copy_payload(source, root, stage)
                    if name == 'minimax-skills':
                        prepare_minimax(stage)
                    compare_payload(stage, preview)
                except (OSError, ValueError, subprocess.CalledProcessError) as exc:
                    errors.append(f"{name}: {exc}")
                    continue
                checked.append(name)
        if not checked and warnings:
            errors.append("No enabled source could be checked")
    except (OSError, KeyError, TypeError, ValueError) as exc:
        errors.append(f"Configuration or sync error: {exc}")

    lines = ["## Skill sync", ""]
    for label, items in (("Checked", checked), ("Skipped", skipped),
                         ("Warnings", warnings), ("Errors", errors)):
        lines.append(f"- **{label}: {len(items)}**" + (": " + ", ".join(items) if items else ""))
    summary = "\n".join(lines) + "\n"
    print(summary)
    if os.getenv("GITHUB_ACTIONS") == "true":
        for message in warnings:
            print(f"::warning::{message}")
    if not preview and os.getenv("SYNC_SUMMARY_FILE"):
        Path(os.environ["SYNC_SUMMARY_FILE"]).write_text(summary, encoding="utf-8")
    return 1 if errors else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('target', nargs='?')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args()
    sys.exit(main(args.target, args.preview))
