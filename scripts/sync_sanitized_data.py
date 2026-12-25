"""Copy and strictly sanitize 2026-09 through 2026-12 raw JSON datasets into cn-campus-net-rfc/data/.

All host-specific literal mappings live in gitignored `.secrets-replacements.local.json`
(single source of truth shared with `verify_no_secrets.py`). Zero real infra literals
are stored in this public script.

Features:
- Strict word/address boundaries (prevents truncating unrelated public IPs/domains).
- Bijective deterministic pseudonymization for IPv4 & IPv6 prefixes (preserves hop
  cardinality and multi-client distinguishability in MTR/topology JSON).
- Bounded IPv6 regex matching that preserves trailing `:port` suffixes.
- Percent-decoded & JSON-unicode-unescaped sanitization for subscription tokens.
- Windows path regex matching single/double backslash and forward slash separators.
- Strict UTF-8 decoding (no silent U+FFFD replacement corruption).
- Two-phase staging commit (no partial mixed-epoch overwrites).
- Explicit non-zero exit if any source file is missing (unless `--allow-partial`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
ROOT_PARENT = ROOT.parent
RL_REP = ROOT_PARENT / 'relay-lab' / 'reports'
LAB = ROOT_PARENT / 'RelayTree-Lab'
DEST = ROOT
LOCAL_RULES_PATH = ROOT / '.secrets-replacements.local.json'

# Generic boundary-safe regexes (zero host-specific secrets)
SUB_TOKEN_RAW_RE = re.compile(
    r'/sub/(?!<TOKEN>)[A-Za-z0-9_-]{12,}(?=[/?#&"\'\s\\]|$)',
    re.IGNORECASE,
)
SUB_TOKEN_PCT_RE = re.compile(
    r'%2fsub%2f(?!<TOKEN>)[A-Za-z0-9_-]{12,}(?=%2f|%3f|%26|["\'\s\\]|$)',
    re.IGNORECASE,
)
SUB_TOKEN_JSON_ESC_RE = re.compile(
    r'\\u002fsub\\u002f(?!<TOKEN>)[A-Za-z0-9_-]{12,}(?=\\u002f|\\u003f|\?|["\'\s\\]|$)',
    re.IGNORECASE,
)
WIN_USER_PATH_RE = re.compile(
    r'(C:)(\\{1,2}|/)(Users)(\\{1,2}|/)(?!<USER>|Public|Default)[^\\/"\'\s]{2,}(\\{1,2}|/)',
    re.IGNORECASE,
)

# Bounded RFC-compliant IPv6 tail (up to 7 colon-hex groups) to avoid swallowing trailing :port
IPV6_TAIL_PATTERN = r'(?:[0-9a-f]{1,4}(?::[0-9a-f]{1,4}){0,6}|:(?:[0-9a-f]{1,4}(?::[0-9a-f]{1,4}){0,5})?)'
ADDR_BOUND_L = r'(?<![0-9A-Za-z_.-])'
ADDR_BOUND_R = r'(?![0-9A-Za-z_.-])'


class Pseudonymizer:
    """Deterministic prefix-preserving bijective pseudonymizer per prefix pool."""

    def __init__(self, salt: str = 'cn-campus-net-rfc') -> None:
        self.salt = salt
        self._v4_maps: dict[str, dict[str, str]] = {}
        self._v6_maps: dict[str, dict[str, str]] = {}

    def map_v4(self, match_prefix: str, target_prefix: str, start_octet: int, raw_ip: str) -> str:
        pool = self._v4_maps.setdefault(match_prefix, {})
        key = raw_ip.lower()
        if key in pool:
            return pool[key]
        # Deterministic offset within RFC 5737 /24 range [start_octet, 254], resolving collisions linearly
        digest = hashlib.sha256(f'{self.salt}:{match_prefix}:{key}'.encode('utf-8')).digest()
        span = max(1, 254 - start_octet + 1)
        used = set(pool.values())
        candidate_idx = digest[0] % span
        for step in range(span):
            octet = start_octet + ((candidate_idx + step) % span)
            addr = f'{target_prefix}.{octet}'
            if addr not in used:
                pool[key] = addr
                return addr
        # Fallback if >span distinct addresses in a single /24 (use 198.51.100.<idx> or keep deterministic)
        addr = f'{target_prefix}.{start_octet + (len(pool) % span)}'
        pool[key] = addr
        return addr

    def map_v6(self, match_prefix: str, target_prefix: str, raw_ip: str) -> str:
        pool = self._v6_maps.setdefault(match_prefix, {})
        key = raw_ip.lower()
        if key in pool:
            return pool[key]
        digest = hashlib.sha256(f'{self.salt}:{match_prefix}:{key}'.encode('utf-8')).hexdigest()
        used = set(pool.values())
        suffix_int = int(digest[:8], 16)
        while True:
            hi = (suffix_int >> 16) & 0xFFFF
            lo = suffix_int & 0xFFFF
            if hi == 0 and lo == 0:
                lo = 1
            addr = f'{target_prefix}{hi:x}:{lo:x}' if hi else f'{target_prefix}{lo:x}'
            if addr not in used:
                pool[key] = addr
                return addr
            suffix_int += 1


def load_local_rules() -> list[dict]:
    if not LOCAL_RULES_PATH.exists():
        return []
    data = json.loads(LOCAL_RULES_PATH.read_text(encoding='utf-8'))
    return list(data.get('rules', []))


def sanitize_text(s: str, rules: list[dict] | None = None, pseudo: Pseudonymizer | None = None) -> str:
    if rules is None:
        rules = load_local_rules()
    if pseudo is None:
        pseudo = Pseudonymizer()

    # 1. Generic rules (subscription tokens in raw/percent-encoded/JSON-escaped forms + Windows user paths)
    s = SUB_TOKEN_RAW_RE.sub('/sub/<TOKEN>', s)
    s = SUB_TOKEN_PCT_RE.sub('%2Fsub%2F<TOKEN>', s)
    s = SUB_TOKEN_JSON_ESC_RE.sub(lambda _: r'\u002fsub\u002f<TOKEN>', s)
    s = WIN_USER_PATH_RE.sub(lambda m: f'{m.group(1)}{m.group(2)}{m.group(3)}{m.group(4)}<USER>{m.group(5)}', s)

    # 2. Local host-specific rules loaded from gitignored `.secrets-replacements.local.json`
    for rule in rules:
        rtype = rule.get('type', 'boundary_literal')
        if rtype == 'ipv4_prefix_bijective':
            mp = rule['match_prefix']
            tp = rule['target_prefix']
            start = int(rule.get('start_octet', 1))
            pat = re.compile(rf'{ADDR_BOUND_L}({re.escape(mp)}\.\d{{1,3}}){ADDR_BOUND_R}', re.IGNORECASE)
            s = pat.sub(lambda m, mp=mp, tp=tp, start=start: pseudo.map_v4(mp, tp, start, m.group(1)), s)
        elif rtype == 'ipv6_prefix_bijective':
            mp = rule['match_prefix']
            tp = rule['target_prefix']
            pat = re.compile(
                rf'(?<![0-9A-Za-z_])({mp}{IPV6_TAIL_PATTERN})(?=/|\]|"|\'|\s|,|;|$|:\d{{2,5}}\b)',
                re.IGNORECASE,
            )
            # Only treat trailing :digits as a port when the prefix itself is followed by more hex/colons:
            # specifically match exact prefix + bounded hex groups, never eating a port after '::'.
            s = pat.sub(lambda m, mp=mp, tp=tp: pseudo.map_v6(mp, tp, m.group(1)), s)
        elif rtype == 'boundary_regex':
            pat = re.compile(rf'{ADDR_BOUND_L}(?:{rule["pattern"]}){ADDR_BOUND_R}', re.IGNORECASE)
            rep = rule['replacement']
            s = pat.sub(lambda _, r=rep: r, s)
        elif rtype == 'boundary_literal':
            pat = re.compile(rf'{ADDR_BOUND_L}{re.escape(rule["pattern"])}{ADDR_BOUND_R}', re.IGNORECASE)
            rep = rule['replacement']
            s = pat.sub(lambda _, r=rep: r, s)
    return s


def sanitize_json_obj(obj: object, rules: list[dict], pseudo: Pseudonymizer) -> object:
    """Recursively sanitize JSON string leaves, catching encoded forms after unescaping."""
    if isinstance(obj, str):
        out = sanitize_text(obj, rules, pseudo)
        # Check percent-encoded view; if unquoting reveals a token/secret, sanitize decoded value too
        decoded = out
        for _ in range(3):
            nxt = unquote(decoded)
            if nxt == decoded:
                break
            decoded = nxt
        if decoded != out:
            san_dec = sanitize_text(decoded, rules, pseudo)
            if san_dec != decoded:
                out = san_dec
        return out
    if isinstance(obj, list):
        return [sanitize_json_obj(item, rules, pseudo) for item in obj]
    if isinstance(obj, dict):
        return {
            sanitize_json_obj(k, rules, pseudo) if isinstance(k, str) else k: sanitize_json_obj(v, rules, pseudo)
            for k, v in obj.items()
        }
    return obj


def stage_sanitized(src: Path, staged_dst: Path, rules: list[dict], pseudo: Pseudonymizer) -> None:
    staged_dst.parent.mkdir(parents=True, exist_ok=True)
    raw = src.read_text(encoding='utf-8', errors='strict')
    if staged_dst.suffix == '.json':
        sanitized = sanitize_text(raw, rules, pseudo)
        parsed = json.loads(sanitized)
        parsed = sanitize_json_obj(parsed, rules, pseudo)
        txt = json.dumps(parsed, indent=2, ensure_ascii=False) + '\n'
    else:
        txt = sanitize_text(raw, rules, pseudo)
    staged_dst.write_text(txt, encoding='utf-8')


def main() -> None:
    ap = argparse.ArgumentParser(description='Sanitize and atomically sync datasets & patches.')
    ap.add_argument('--allow-partial', action='store_true', help='Continue even if some upstream source files are missing.')
    args = ap.parse_args()

    rules = load_local_rules()
    if not rules:
        print('WARNING: .secrets-replacements.local.json not found — running generic rules only.')
    pseudo = Pseudonymizer()

    mapping = [
        # 2026-09 (RelayLab baseline)
        (RL_REP / 'baseline.json', DEST / 'data/2026-09/baseline.json'),
        (RL_REP / 'directional.json', DEST / 'data/2026-09/directional.json'),
        # 2026-10 (stability & mobile connectivity)
        (RL_REP / 'connectivity-20261031.json', DEST / 'data/2026-10/connectivity-20261031.json'),
        (RL_REP / 'stability-20261031.json', DEST / 'data/2026-10/stability-20261031.json'),
        (RL_REP / 'mobile-v31-20261031.json', DEST / 'data/2026-10/mobile-v31-20261031.json'),
        (RL_REP / 'mobile-v33-20261031.json', DEST / 'data/2026-10/mobile-v33-20261031.json'),
        # 2026-11 (first-hop entry repair)
        (RL_REP / 'entry-repair-20261101.json', DEST / 'data/2026-11/entry-repair-20261101.json'),
        # 2026-12 (V3-V7 real measurements)
        (LAB / 'experiments_v2/v3_p0_real_baseline.json', DEST / 'data/2026-12/v3-p0-17nodes.json'),
        (LAB / 'experiments_v2/v3_real_mihomo_ab.json', DEST / 'data/2026-12/v3-mihomo-phi-ab.json'),
        (LAB / 'v4/raw/v4_r1_856fa8f4.json', DEST / 'data/2026-12/v4-grpc-repro-r1.json'),
        (LAB / 'v4/raw/v4_r1_diag2_b33627b7.json', DEST / 'data/2026-12/v4-grpc-ovh-diag2.json'),
        (LAB / 'v4/raw/v4_g006_disc_0b8db27f.json', DEST / 'data/2026-12/v4-g006-discriminate.json'),
        (LAB / 'v4/raw/v4_ab_3win_e5d12cda.json', DEST / 'data/2026-12/v4-ab-3win.json'),
        (LAB / 'v4/raw/v4_fault_inj_2d10fd55.json', DEST / 'data/2026-12/v4-fault-injection-5ev.json'),
        (LAB / 'v5/raw/v5_ceiling_fae7f226.json', DEST / 'data/2026-12/v5-ceiling-sweep.json'),
        (LAB / 'v5/raw/v5_brutal_sweep_b824dfd7.json', DEST / 'data/2026-12/v5-brutal-sweep-4m.json'),
        (LAB / 'v5/raw/v5_brutal_knee_80d6cfbc.json', DEST / 'data/2026-12/v5-brutal-knee-8m.json'),
        (LAB / 'v5/raw/v5_ovh10m_051ba8ab.json', DEST / 'data/2026-12/v5-ovh-10m.json'),
        (LAB / 'v5/raw/v5_tcp_rank_362ff0d0.json', DEST / 'data/2026-12/v5-tcp-rank.json'),
        (LAB / 'v5/raw/v5_live_verify_0e93dade.json', DEST / 'data/2026-12/v5-live-verify.json'),
        (LAB / 'v5/raw/v6_win_par_c870d99f.json', DEST / 'data/2026-12/v6-win-par.json'),
        (LAB / 'v6/raw/v6_high_brutal_b7fdcb56.json', DEST / 'data/2026-12/v6-high-brutal-sweep.json'),
        (LAB / 'v6/raw/v6_confirm_58ce952c.json', DEST / 'data/2026-12/v6-confirm-3round.json'),
        (LAB / 'v6/raw/v6_live_e2e_b8fd281b.json', DEST / 'data/2026-12/v6-live-e2e-urltest-bug.json'),
        (LAB / 'v6/raw/v6_live_final_416a0553.json', DEST / 'data/2026-12/v6-live-final-fallback.json'),
        (LAB / 'v6/raw/v7_proto_alg_1df25c9f.json', DEST / 'data/2026-12/v7-proto-alg.json'),
        (LAB / 'v6/raw/v7_confirm_e8079c61.json', DEST / 'data/2026-12/v7-confirm-mtu-tuic.json'),
        (LAB / 'v6/raw/live_lag_capture_0b2118a2.json', DEST / 'data/2026-12/v7-peak-41pct-loss-capture.json'),
        # Patches (directory created safely in staging & commit)
        (LAB / 'v4/patches/gun-resilient-recovery.patch', DEST / 'patches/gun-resilient-recovery.patch'),
        (LAB / 'runtime_v3/patches/mihomo-phi-fallback.patch', DEST / 'patches/mihomo-phi-fallback.patch'),
    ]

    missing = [s for s, _ in mapping if not s.exists()]
    if missing:
        for s in missing:
            print('MISSING:', s, file=sys.stderr)
        if not args.allow_partial:
            print(f'ABORT: {len(missing)} missing source file(s). No destination files modified.', file=sys.stderr)
            sys.exit(1)

    # Two-phase staging commit inside the destination filesystem for atomic replacement
    staged_pairs: list[tuple[Path, Path]] = []
    with tempfile.TemporaryDirectory(prefix='.sync_stage_', dir=DEST) as tmpdir:
        stage_root = Path(tmpdir)
        for s, d in mapping:
            if not s.exists():
                continue
            rel = d.relative_to(DEST)
            staged = stage_root / rel
            stage_sanitized(s, staged, rules, pseudo)
            staged_pairs.append((staged, d))

        # Phase 2: atomic replace after ALL files passed strict UTF-8 + JSON validation
        for staged, d in staged_pairs:
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(staged), str(d))

    print(f'COPIED_AND_SANITIZED={len(staged_pairs)} (missing={len(missing)})')


if __name__ == '__main__':
    main()
