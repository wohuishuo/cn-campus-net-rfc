"""Strict zero-secret / zero-PII gate for cn-campus-net-rfc (zero cleartext infra literals!).

All public rules are generic case-insensitive pattern detectors. Optional host-specific
rules are loaded dynamically from gitignored `.secrets-blocklist.local` (one regex per line)
and/or `.secrets-replacements.local.json` (single source of truth shared with sync_sanitized_data.py).

No tracked file is exempted from scanning.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]

# Generic rules only — zero real infrastructure literals in this public script.
GENERIC_FORBIDDEN: list[tuple[str, str]] = [
    ('private_pem_key', r'BEGIN [A-Z0-9 ]*PRIVATE KEY'),
    ('sub_token_raw', r'/sub/(?!<TOKEN>)[A-Za-z0-9_-]{8,}(?=[/?#&"\'\s\\]|$)'),
    ('sub_token_pct', r'%2fsub%2f(?!<TOKEN>)[A-Za-z0-9_-]{8,}(?=%2f|%3f|%26|["\'\s\\]|$)'),
    ('win_real_user_path', r'C:(?:\\{1,2}|/)Users(?:\\{1,2}|/)(?!<USER>|Public|Default)[^\\/"\'\s]{2,}(?:\\{1,2}|/)'),
    ('github_token', r'\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b'),
    ('openai_or_api_key', r'\bsk-[A-Za-z0-9_-]{20,}\b'),
    ('aws_access_key', r'\bAKIA[0-9A-Z]{16}\b'),
    # YAML/JSON credential field checks excluding known documentation placeholders
    (
        'yaml_json_secret_value',
        r'["\']?(?:password|auth-str|private-key)["\']?\s*[:=]\s*["\']'
        r'(?!PLACEHOLDER_|CHANGE_ME|<|[0]{8}-|""|\'\')([A-Za-z0-9+/=_-]{16,})["\']',
    ),
]

# Only exact root-relative gitignored local rule files are skipped — zero tracked files skipped!
SKIP_REL_PATHS = {
    '.secrets-blocklist.local',
    '.secrets-replacements.local.json',
}

JSON_UNICODE_ESC_RE = re.compile(r'\\u([0-9a-fA-F]{4})')


def load_patterns() -> list[tuple[str, re.Pattern[str]]]:
    raw_rules: list[tuple[str, str]] = list(GENERIC_FORBIDDEN)

    local_txt = ROOT / '.secrets-blocklist.local'
    if local_txt.exists():
        for i, ln in enumerate(local_txt.read_text(encoding='utf-8').splitlines(), 1):
            ln = ln.strip()
            if ln and not ln.startswith('#'):
                raw_rules.append((f'local_block_{i}', ln))

    local_json = ROOT / '.secrets-replacements.local.json'
    if local_json.exists():
        data = json.loads(local_json.read_text(encoding='utf-8'))
        for i, rule in enumerate(data.get('rules', []), 1):
            if not rule.get('gate_check', True):
                continue
            rtype = rule.get('type', 'boundary_literal')
            if rtype == 'ipv4_prefix_bijective':
                mp = re.escape(rule['match_prefix'])
                raw_rules.append((f'local_repl_{i}', rf'(?<![0-9A-Za-z_.-]){mp}\.\d{{1,3}}(?![0-9A-Za-z_.-])'))
            elif rtype == 'ipv6_prefix_bijective':
                mp = rule['match_prefix']
                raw_rules.append((f'local_repl_{i}', rf'(?<![0-9A-Za-z_]){mp}[0-9a-f:]+'))
            elif rtype == 'boundary_regex':
                raw_rules.append((f'local_repl_{i}', rf'(?<![0-9A-Za-z_.-])(?:{rule["pattern"]})(?![0-9A-Za-z_.-])'))
            elif rtype == 'boundary_literal':
                raw_rules.append((f'local_repl_{i}', rf'(?<![0-9A-Za-z_.-]){re.escape(rule["pattern"])}(?![0-9A-Za-z_.-])'))

    return [(label, re.compile(pat, re.IGNORECASE)) for label, pat in raw_rules]


def is_binary_file(p: Path) -> bool:
    try:
        with p.open('rb') as f:
            chunk = f.read(8192)
        return b'\x00' in chunk
    except OSError:
        return True


def build_scan_views(txt: str) -> list[tuple[str, str]]:
    """Return raw text plus normalized percent-decoded and JSON-unicode-unescaped views."""
    views = [('raw', txt)]
    unq = txt
    for _ in range(3):
        nxt = unquote(unq)
        if nxt == unq:
            break
        unq = nxt
    if unq != txt:
        views.append(('url_decoded', unq))
    if '\\u00' in txt.lower():
        jdec = JSON_UNICODE_ESC_RE.sub(lambda m: chr(int(m.group(1), 16)), txt)
        if jdec != txt:
            views.append(('json_unescaped', jdec))
    return views


def locate_line_col(text: str, pos: int) -> tuple[int, int]:
    line = text.count('\n', 0, pos) + 1
    last_nl = text.rfind('\n', 0, pos)
    col = pos + 1 if last_nl == -1 else pos - last_nl
    return line, col


def main() -> None:
    patterns = load_patterns()
    hits: list[tuple[str, str, int, int, str, int, str]] = []
    scanned = 0
    skipped_binary: list[str] = []

    for p in sorted(ROOT.rglob('*')):
        if not p.is_file() or '.git' in p.parts or '__pycache__' in p.parts:
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel in SKIP_REL_PATHS:
            continue
        if is_binary_file(p):
            skipped_binary.append(rel)
            continue
        scanned += 1
        txt = p.read_text(encoding='utf-8', errors='replace')
        views = build_scan_views(txt)
        for label, rx in patterns:
            for view_name, view_txt in views:
                m = rx.search(view_txt)
                if m:
                    line, col = locate_line_col(view_txt, m.start())
                    matched = m.group(0)
                    fp = hashlib.sha256(matched.encode('utf-8', errors='replace')).hexdigest()[:8]
                    hits.append((rel, label, line, col, view_name, len(matched), fp))
                    break

    if hits:
        print(f'SECRET_GATE=FAIL ({len(hits)} hits across {scanned} files, {len(skipped_binary)} binary skipped):')
        for rel, label, line, col, view_name, length, fp in hits[:40]:
            print(f'  {rel}:{line}:{col} [{label}/{view_name}] <len={length} sha256={fp}>')
        sys.exit(1)

    print(
        f'SECRET_GATE=PASS (0 hits across {scanned} files, '
        f'{len(patterns)} rules, {len(skipped_binary)} binary skipped)'
    )


if __name__ == '__main__':
    main()
