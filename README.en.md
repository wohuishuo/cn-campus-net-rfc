# cn-campus-net-rfc

Online index: [https://wohuishuo.github.io/cn-campus-net-rfc/en/](https://wohuishuo.github.io/cn-campus-net-rfc/en/) ([中文](README.md) · [中文站点](https://wohuishuo.github.io/cn-campus-net-rfc/))  
Deployment repo: [https://github.com/wohuishuo/personal-proxy-setup](https://github.com/wohuishuo/personal-proxy-setup)

Troubleshooting notes and configuration references for Clash / Mihomo over Chinese campus Wi-Fi and lossy cross-border links, organized as numbered RFCs. Each document starts with the symptom, cause, and copy-paste configuration or command, followed by measurements and sanitized JSON links.

## Lookup by Symptom

| Symptom | Document | Fix |
| --- | --- | --- |
| Domestic websites load slowly | [RFC 0002](rfc/en/rfc-0002-campus-wifi-and-dns.md) | Add direct rules for domestic domains and `fake-ip-filter` |
| DNS timeouts or hanging pages | [RFC 0002](rfc/en/rfc-0002-campus-wifi-and-dns.md) | Use domestic IP-DoH instead of overseas plaintext UDP/53 |
| Slow first page load, fine afterward | [RFC 0003](rfc/en/rfc-0003-protocols-and-chains.md) | Prefer QUIC over direct TCP paths with heavy cold-start retransmits |
| gRPC passes small probes, times out on transfers | [RFC 0004](rfc/en/rfc-0004-grpc-poisoning-fix.md) | Add `max-connections: 2` and `ping-interval: 15` under `grpc-opts` |
| Hysteria2 downloads stuck at a few Mbps | [RFC 0005](rfc/en/rfc-0005-hysteria2-brutal.md) | Enable server negotiation and write uppercase `Mbps` rates |
| `url-test` picks a slow or dead node | [RFC 0006](rfc/en/rfc-0006-routing-groups-trap.md) | Use layered `fallback` when protocols have different speeds |
| Phone loses internet on a new Wi-Fi | [RFC 0006](rfc/en/rfc-0006-routing-groups-trap.md) | Keep an independent direct TCP backup node alongside QUIC |
| Fixed 230–260 ms RTT or midnight slowdowns | [RFC 0007](rfc/en/rfc-0007-vps-routing-and-ipv6.md) | Run `mtr` on the return path; consider a different entry or IPv6 |
| SSH over proxy drops during container restart | [RFC 0008](rfc/en/rfc-0008-safe-ops-and-deadman.md) | Detach restart with `systemd-run` and arm an auto-rollback timer |
| Tuning made throughput worse | [RFC 0009](rfc/en/rfc-0009-negative-results.md) | Check the 11 measured configs that regressed or had no effect |
| Known client bugs or CVEs | [RFC 0011](rfc/en/rfc-0011-github-known-bugs.md) | Issues and workarounds for Mihomo / FlClash / Clash Mi / Xray |
| Comparing newer protocols and CC algorithms | [RFC 0012](rfc/en/rfc-0012-protocols-and-cc-matrix.md) | Mieru / ShadowQUIC / XHTTP / AnyTLS / BBR / Brutal |
| Slow TUIC uploads under packet loss | [RFC 0014](rfc/en/rfc-0014-v7-mtu-tuic-bbrv1.md) | Set client `congestion-controller` to `bbr_meta_v1` |

## All Documents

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

- `rfc/`: 15 Chinese RFC sources; `rfc/en/`: 15 English RFC sources (mirrored into `docs/rfc/` and `docs/rfc/en/` by `scripts/build_rfc_index.py`)
- `configs/`: Placeholder templates ([`desktop-v6-template.yaml`](configs/desktop-v6-template.yaml), [`mobile-v6-template.yaml`](configs/mobile-v6-template.yaml)) and check commands
- `data/`: 28 sanitized JSON captures from 2026-09 to 2026-12 (addresses and domains replaced per RFC 5737 / 3849 / 2606)
- `patches/`: [`gun-resilient-recovery.patch`](patches/gun-resilient-recovery.patch) and [`mihomo-phi-fallback.patch`](patches/mihomo-phi-fallback.patch) (opt-in, default off, verified with `git apply --check` and Linux `go test -race`)
- `AUDIT_248_STATUS.md`: External code review remediation ledger
- `scripts/verify_no_secrets.py`: Pre-commit sanitization check

MIT License.
