# cn-campus-net-rfc

> **Slow downloads, lag, or timeouts with Clash / Mihomo on campus Wi-Fi? Jump straight to your symptom.**  
> [English Website](https://wohuishuo.github.io/cn-campus-net-rfc/en/) · [中文网页版](https://wohuishuo.github.io/cn-campus-net-rfc/) · [中文 README](README.md) · [Templates](configs/) · [Submit an Issue](https://github.com/wohuishuo/cn-campus-net-rfc/issues/new/choose)

Practical troubleshooting notes for students and self-hosters on Chinese campus Wi-Fi and lossy cross-border links. Each RFC opens with the **cause, copy-paste fix, and before/after measurements**, followed by negative results, peer-reviewed references, and sanitized raw data.

---

## Find Your Fix by Symptom

| Symptom | Document | Fix / Measured Result |
| --- | --- | --- |
| Slow downloads or streaming (a few Mbps) | [RFC 0005](rfc/en/rfc-0005-hysteria2-brutal.md) | Enable Brutal negotiation on Hysteria2 server; write uppercase `Mbps` (`3.8 → 34 Mbps`) |
| Slow uploads or stalling file transfers | [RFC 0014](rfc/en/rfc-0014-v7-mtu-tuic-bbrv1.md) | Set TUIC client `congestion-controller` to `bbr_meta_v1` (`11.5 → 38.7 Mbps`) |
| Intermittent timeouts (small probes pass, large fail) | [RFC 0004](rfc/en/rfc-0004-grpc-poisoning-fix.md) | Add `max-connections: 2` and `ping-interval: 15` on gRPC (`0/5 → 5/5`) |
| Domestic sites slow down too | [RFC 0002](rfc/en/rfc-0002-campus-wifi-and-dns.md) | Direct-route domestic domains and use domestic IP-DoH (`260 → 13 ms`) |
| Phone offline on new Wi-Fi / stuck on slow node | [RFC 0006](rfc/en/rfc-0006-routing-groups-trap.md) | Add an independent direct TCP backup and use `fallback` over `url-test` |
| Fixed ~250 ms RTT or midnight slowdowns | [RFC 0007](rfc/en/rfc-0007-vps-routing-and-ipv6.md) | Run `mtr` to separate local Wi-Fi, VPS exit, and ISP return-path loss |
| Tuning made throughput worse | [RFC 0009](rfc/en/rfc-0009-negative-results.md) | Review 11 measured tweaks that regressed or had no effect |
| SSH over proxy drops during container restart | [RFC 0008](rfc/en/rfc-0008-safe-ops-and-deadman.md) | Detach with `systemd-run` after arming a 180 s auto-rollback timer |

## Quick Links

- **Searchable web index**: [English Site](https://wohuishuo.github.io/cn-campus-net-rfc/en/) / [中文站点](https://wohuishuo.github.io/cn-campus-net-rfc/)
- **Copy-paste config templates**: [`configs/desktop-v6-template.yaml`](configs/desktop-v6-template.yaml), [`configs/mobile-v6-template.yaml`](configs/mobile-v6-template.yaml), [`configs/minimal-check-commands.md`](configs/minimal-check-commands.md)
- **VPS deployment repo**: [wohuishuo/personal-proxy-setup](https://github.com/wohuishuo/personal-proxy-setup)
- **Sanitized raw data**: [`data/`](data/) (28 JSON captures from 2026-09 to 2026-12, redacted per RFC 5737 / 3849 / 2606)

## How to Submit an Issue

1. Open the **[New Issue page](https://github.com/wohuishuo/cn-campus-net-rfc/issues/new/choose)** and pick a form:
   - **Symptom Report**: report slow speed, drops, timeouts, or campus Wi-Fi issues with minimal diagnostics
   - **Doc Errata or Update**: flag errors, outdated settings, translation issues, or new measurements
2. You can also copy the template from the [Issues tab](https://github.com/wohuishuo/cn-campus-net-rfc/issues).
3. **Redact before posting**: never include real VPS/campus IPs, domains, passwords, UUIDs, private keys, or subscription URLs. Use `198.51.100.x`, `2001:db8::x`, and `example.com`.

## All 15 RFCs

| Number | Title | Category | Status |
| --- | --- | --- | --- |
| [RFC 0001](rfc/en/rfc-0001-overview-and-method.md) | Troubleshooting Order and Four Measurement Paths | Best Current Practice | ACTIVE |
| [RFC 0002](rfc/en/rfc-0002-campus-wifi-and-dns.md) | Campus Wi-Fi DNS and Domestic Direct Routing | Best Current Practice | ACTIVE |
| [RFC 0003](rfc/en/rfc-0003-protocols-and-chains.md) | 17-Node Benchmarks and Shared Dependencies | Informational | ACTIVE |
| [RFC 0004](rfc/en/rfc-0004-grpc-poisoning-fix.md) | Mihomo gRPC Failed-Connection Reuse and 5 s Handshake Timeout | BCP / Experimental | CONFIG + PATCH |
| [RFC 0005](rfc/en/rfc-0005-hysteria2-brutal.md) | Hysteria2 Brutal Configuration and Rate Sweep | Best Current Practice | ACTIVE |
| [RFC 0006](rfc/en/rfc-0006-routing-groups-trap.md) | `url-test` vs. `fallback` Groups and Mobile TCP Backup | Best Current Practice | ACTIVE |
| [RFC 0007](rfc/en/rfc-0007-vps-routing-and-ipv6.md) | Cross-Border Routing, IPv6, and Peak-Hour Changes | Informational | ACTIVE |
| [RFC 0008](rfc/en/rfc-0008-safe-ops-and-deadman.md) | Safe Container Restarts and Timed Rollback Over Proxied SSH | Best Current Practice | ACTIVE |
| [RFC 0009](rfc/en/rfc-0009-negative-results.md) | Negative Results and Ineffective Configurations | Informational | ACTIVE |
| [RFC 0010](rfc/en/rfc-0010-changelog-2026-09-12.md) | Change and Measurement Log (2026-09 to 2026-12) | Informational | ACTIVE |
| [RFC 0011](rfc/en/rfc-0011-github-known-bugs.md) | Known Client Bugs and Security Advisories | Informational | ACTIVE |
| [RFC 0012](rfc/en/rfc-0012-protocols-and-cc-matrix.md) | Protocol and Congestion Control Comparison | Informational | ACTIVE |
| [RFC 0013](rfc/en/rfc-0013-community-myths-and-midnight.md) | Common Causes, Midnight Drops, and Bad Advice | Informational | ACTIVE |
| [RFC 0014](rfc/en/rfc-0014-v7-mtu-tuic-bbrv1.md) | TUIC `bbr_meta_v1` and Hysteria2 `udp-mtu` Tests | Best Current Practice | ACTIVE |
| [RFC 0015](rfc/en/rfc-0015-academic-research-dpi-qos.md) | Peer-Reviewed Literature Survey (DPI, QoS, CC) | Informational | ACTIVE |

## Repository Layout

- `rfc/` and `rfc/en/`: 15 Chinese and 15 English RFC sources (mirrored to `docs/rfc/` and `docs/rfc/en/` with SHA-256 verification by `scripts/build_rfc_index.py`)
- `docs/`: GitHub Pages static site (Chinese `/`, English `/en/`, bilingual `reader.html`)
- `configs/`: Placeholder YAML templates and check commands
- `data/`: 28 sanitized JSON captures (2026-09 to 2026-12)
- `patches/`: [`gun-resilient-recovery.patch`](patches/gun-resilient-recovery.patch) and [`mihomo-phi-fallback.patch`](patches/mihomo-phi-fallback.patch) (opt-in, default off, verified with `git apply --check` and Linux `go test -race`)
- `.github/ISSUE_TEMPLATE/`: Structured symptom-report and doc-errata issue forms
- `AUDIT_248_STATUS.md`: External code review remediation ledger
- `scripts/verify_no_secrets.py`: Pre-commit sanitization check

MIT License.
