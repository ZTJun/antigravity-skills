"""Sync the configured skill payloads without deleting existing files."""

import json
import os
from pathlib import Path
import re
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


def copy_payload(source, root):
    commands = []
    for rule in source["copy_rules"]:
        src = root / rule.get("source", ".")
        dest = Path(rule["dest"])
        paths = [src / item for item in rule.get("include", [])] or [src]
        for path in paths:
            if not path.exists() or path.is_symlink() or not path.resolve().is_relative_to(root):
                raise ValueError(f"missing or unsafe source path: {path.relative_to(root)}")
        excludes = ["--exclude=.git"] + ["--exclude=" + item for item in rule.get("exclude", [])]
        inputs = [str(p) for p in paths]
        if not rule.get("include") and src.is_dir():
            inputs[0] += "/"
        commands.append((dest, ["rsync", "-ac", *excludes, "--", *inputs, str(dest) + "/"]))

    # A missing licence or include must fail before any rule writes to the project.
    for dest, command in commands:
        dest.mkdir(parents=True, exist_ok=True)
        subprocess.run(command, check=True)


def main(target):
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
                    print(message, file=sys.stderr)
                    if TRANSIENT.search(message):
                        warnings.append(f"{name}: temporary network failure")
                    else:
                        errors.append(f"{name}: checkout failed; check repository, branch and access")
                    continue
                try:
                    copy_payload(source, root)
                except (OSError, ValueError, subprocess.CalledProcessError) as exc:
                    errors.append(f"{name}: {exc}")
                    continue
                checked.append(name)
        if checked:
            fix_frontmatter("skills")
        elif warnings:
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
    if os.getenv("SYNC_SUMMARY_FILE"):
        Path(os.environ["SYNC_SUMMARY_FILE"]).write_text(summary, encoding="utf-8")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
