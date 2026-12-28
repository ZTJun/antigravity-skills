"""Repository checks; only sync --apply writes skill files."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from sync_skills import load_sources, main as sync
from update_skills_index import build_index


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raise ValueError(f'Cannot read valid JSON: {path}') from None


def check_mcp():
    if read_json('.mcp.json') != {'mcpServers': {}}:
        raise ValueError('Expected empty root mcpServers')
    archive = read_json('archived/mcp/servers.json')
    if not isinstance(archive, dict) or not isinstance(archive.get('mcpServers'), dict):
        raise ValueError('Invalid archived mcpServers')
    manifest = read_json('mcp/manifest.json')
    servers = manifest.get('servers') if isinstance(manifest, dict) else None
    if not isinstance(servers, dict) or not servers or manifest.get('version') != 1:
        raise ValueError('Expected non-empty MCP manifest v1')
    for i, (name, entry) in enumerate(servers.items(), 1):
        config = entry.get('config') if isinstance(entry, dict) else None
        if (not name.strip() or not isinstance(config, dict)
                or entry.get('tier') not in ('recommended', 'optional', 'local')
                or not isinstance(entry.get('description'), str) or not entry['description'].strip()
                or config.get('type') not in ('local', 'remote') or config.get('enabled') is not False):
            raise ValueError(f'Invalid or enabled MCP entry #{i}')
    print(f'MCP: {len(servers)} disabled entries')


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest='command', required=True)
    for cmd in ('doctor', 'validate', 'diff', 'mcp:check', 'outdated', 'sync'):
        sub = commands.add_parser(cmd)
        if cmd in ('outdated', 'sync'):
            sub.add_argument('source', nargs='?')
        if cmd == 'sync':
            sub.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    if args.command == 'doctor':
        missing = [tool for tool in ('git', 'rsync', 'jq', 'bash', 'uv') if not shutil.which(tool)]
        if missing:
            raise ValueError('Missing: ' + ', '.join(missing))
        subprocess.run(['git', 'rev-parse', '--show-toplevel'], stdout=subprocess.DEVNULL, check=True)
        hooks = subprocess.run(['git', 'config', '--get', 'core.hooksPath'], capture_output=True)
        if hooks.stdout.strip():
            print('Warning: custom Git hooks configured; review post-merge before pulling.')
        print('Git workspace and maintenance tools available')
    elif args.command == 'validate':
        sources = load_sources(None)
        index = build_index()
        if index != read_json('skills_index.json'):
            raise ValueError('Stale skills_index.json; review skills before rebuilding')
        print(f'{len(index)} skills, {len(sources)} sources')
    elif args.command == 'diff':
        subprocess.run(['git', '--no-optional-locks', 'status', '--short', '--untracked-files=all'], check=True)
    elif args.command == 'mcp:check':
        check_mcp()
    else:
        return sync(args.source, preview=args.command == 'outdated' or not args.apply)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
