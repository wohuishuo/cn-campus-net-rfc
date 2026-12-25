```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0001                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE
```

# RFC 0001: China Campus Network and Cross-Border Proxy Troubleshooting Guide and Four-Path Measurement Specification

## Abstract

This specification defines a general troubleshooting workflow, a four-path separated measurement model, statistical reporting definitions, and redaction rules for China university campus networks and high-loss cross-border proxy scenarios. It applies to deployments using Clash, Mihomo, FlClash, or Clash Mi, and can be paired with [personal-proxy-setup](https://github.com/wohuishuo/personal-proxy-setup) to build a baseline environment.

## 1. Quick Localization and Direct Actions

Before tuning any proxy parameters, isolate the fault layer using the following sequence:

1. Test domestic IP-DoH and direct sites directly over the host physical NIC, bypassing TUN and proxies (Path A).
2. Test public egress throughput directly from the VPS (Path C).
3. Measure RTT and packet loss directly from the client to the VPS port (Path D).
4. Test proxy nodes over an isolated loopback port bound to `interface-name: WLAN` or the corresponding physical NIC (Path B).

Command to verify that public configurations or logs contain no real secrets or IP addresses:

```bash
python3 scripts/verify_no_secrets.py
```

### Symptom Lookup Table

> The table below is a single-step heuristic entry point. Before switching to QUIC or enabling Brutal, you SHOULD run a dual-protocol comparison probe to rule out high DNS latency and targeted UDP throttling.

| Symptom | Common Cause | Reference | Direct Action |
| --- | --- | --- | --- |
| Domestic sites (WeChat, Bilibili, Taobao, Baidu) are slow | Insufficient split-routing rules; domestic traffic detours through an overseas VPS | [RFC 0002](rfc-0002-campus-wifi-and-dns.md) | Expand the zero-dependency domestic direct-domain list and `fake-ip-filter` |
| Campus Wi-Fi spins indefinitely, resolution times out, DNS fails | Campus network blocks outbound UDP/53 or direct `1.1.1.1:443` | [RFC 0002](rfc-0002-campus-wifi-and-dns.md) | Use cross-ASN domestic IP-DoH and restrict `+.edu.cn` to `system` |
| First page load is slow; established connections behave normally | Cold direct TCP SYN/TLS packet loss triggers roughly 1s RTO | [RFC 0003](rfc-0003-protocols-and-chains.md) | Prefer QUIC (`HY2` / `TUIC`) while keeping an independent TCP fallback |
| gRPC passes small payloads but times out consecutively on large payloads | `gun.go` reuses a faulty connection and truncates handshakes at 5s | [RFC 0004](rfc-0004-grpc-poisoning-fix.md) | Set `grpc-opts: {max-connections: 2, ping-interval: 15}` |
| Downloads stall at 3–9 Mbps; video buffers | Hysteria2 server disables Brutal, and BBR shrinks its window under loss | [RFC 0005](rfc-0005-hysteria2-brutal.md) | Allow bandwidth negotiation on the server and configure uppercase `Mbps` on the client based on measurements |
| Actual throughput drops roughly in half despite fast nodes in the group | `url-test` checks only 0-byte latency and switches to a slower node | [RFC 0006](rfc-0006-routing-groups-trap.md) | Replace with `fallback [HY2, TUIC]` for QUIC groups with large throughput variance |
| Complete outage after switching to public Wi-Fi | Subscription contains only UDP/QUIC nodes with no TCP fallback | [RFC 0006](rfc-0006-routing-groups-trap.md) | Add an independent direct TCP fallback node (such as `AnyTLS-direct`) |
| Latency stays above 250 ms | VPS IPv4 return path detours with loss via NTT, 163, or 4837 | [RFC 0007](rfc-0007-vps-routing-and-ipv6.md) | Check direct IPv6 connectivity or switch to an optimized-route ingress |
| Slowdowns or disconnects after 00:00 | Nighttime campus network policy changes or cross-border public congestion | [RFC 0007](rfc-0007-vps-routing-and-ipv6.md) | Compare access-side and return-path samples before adjusting the VPS |
| SSH drops after modifying remote config and restarting | The SSH session traverses the proxy container being recreated | [RFC 0008](rfc-0008-safe-ops-and-deadman.md) | Switch via `systemd-run` detached from SSH with a 180s automatic rollback |

## 2. Four-Path Separated Measurement Model

All performance troubleshooting MUST separate the following four paths to avoid mixing results:

```text
  [Client Physical NIC] ── Path A (Direct domestic sites / 1.1.1.1) ──────> Target
           │
           ├── Path D (Direct TCP/TLS to VPS port, no proxy protocol) ─> [VPS]
           │                                                               │
           └── Path B (End-to-end VPN: proxy core -> VPS -> target) ──────> Target
                                                                           │
                                        Path C (VPS direct egress) ────────┘
```

1. **Path A (Client Direct)**: Determines whether local UDP/53 is blocked and whether domestic direct egress works (reference baseline: `223.5.5.5:443` `5/5`, `82.89 ms`; direct `1.1.1.1:443` `0/5`).
2. **Path C (VPS Egress Ceiling)**: Rules out bandwidth bottlenecks on the server itself (reference baseline: `speed.cloudflare.com` IPv4 `703.0 Mbps`, IPv6 `948.5 Mbps`).
3. **Path D (Client-to-VPS Bare Transport)**: Measures raw TCP/TLS connection setup, ICMP/MTR routing, and packet loss (reference baseline: direct `254 ms / 25%` loss).
4. **Path B (End-to-End Proxy)**: Uses an isolated loopback port bound to the physical NIC (for example, `interface-name: WLAN`) so test traffic does not traverse an existing host TUN interface.

## 3. Terminology and Statistical Definitions

- **Separate ICMP Ping and HTTP Latency**: Record `NA` when ICMP is unavailable. For HTTP probes, record `proxy_connect_ms`, `tls_ms`, `ttfb_ms`, and `complete_ms` separately using a fixed total deadline and an explicit idle timeout.
- **Effective Goodput**: Defined as `total confirmed bytes across all successful attempts × 8 ÷ sum of elapsed durations across all attempts`. Timed-out attempts remain in the denominator and contribute `0` bytes. Do not report only the best run or mean of successful runs as overall performance.
- **Cold Connection vs. Warm Reuse**: Each newly established TCP+TLS tunnel counts as a cold connection (corresponding to first page load). Consecutive keep-alive requests over the same TLS tunnel count as warm reuse (corresponding to sustained transfers after connection setup).
- **Verification Labels**:
  - `NETWORK VERIFIED`: Verified end-to-end on a live network
  - `SOURCE VERIFIED`: Verified line-by-line against source code
  - `EMULATOR PARSED`: Passed offline configuration parser validation
  - `SIMULATED`: Passed synthetic fault testing in an isolated environment
  - `NOT TESTED`: Not yet tested

Speed-test data that lacks same-window comparative controls MUST NOT be used as the sole basis for claiming a speedup or fix.

## 4. Redaction and Safety Guidelines

Public JSON datasets and configuration templates MUST use reserved documentation ranges:

- IPv4 (RFC 5737): `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`
- IPv6 (RFC 3849): `2001:db8::/32`
- Domains (RFC 2606): `example.test`

Before committing changes, you MUST run `python3 scripts/verify_no_secrets.py` and confirm it passes.

## 5. Methodological Limitations and Errata

- **Right Censoring and Fail-Fast Bias**: Setting timed-out bytes to zero while keeping the full timeout duration in the denominator introduces a discontinuity in the ratio estimator `∑B_i / ∑T_i` at the deadline `T_max`. In addition, a fast reset error yields a smaller denominator and therefore a higher score than a silent timeout. Follow-up experiments SHOULD stratify and report the per-round mean `(1/n)∑(B_i/T_i)`, confirmed prefix bytes `B_partial(T_max)`, and separate failure-mode counts.
- **Link and Queue Isolation Limitations**:
  - Carriers may police queues independently by TCP/UDP or 5-tuple, so asynchronously sampled Path D and Path B measurements cannot be linearly subtracted. Short handshake probes do not trigger dual-rate token buckets with large burst capacity; comparisons against Path D SHOULD use saturated flows of the same byte size as Path B.
  - Binding `WLAN` and using an isolated loopback port does not fully eliminate contention from host background `HealthCheck` traffic on a half-duplex wireless medium. Background traffic outside the test SHOULD be frozen during measurement, or high-noise windows excluded.
  - When a proxy core reuses an outer long-lived tunnel, a client-side cold connection may mix an outer warm tunnel with an inner new connection. When comparing against a direct TCP cold connection, you MUST explicitly destroy outer session tickets.
  - Upstream `tcpTracker.WriteBuffer`/`ReadBuffer` exhibit pre-write accounting and double-counting of reused buffer prefixes; uplink effective goodput SHOULD be measured from bytes actually received and verified by the remote endpoint.

## 6. References

- [RFC Editor](https://www.rfc-editor.org/)
- 2026-09 baseline data: `data/2026-09/baseline.json`, `data/2026-09/directional.json`
- 2026-12 multi-node four-path baseline: `data/2026-12/v3-p0-17nodes.json`

## References & Standards

- [1] Zhuang S., Wang J. H., Wang J., Zhang P. (Tsinghua University / BUPT). *Understanding the latency to visit websites in China: an infrastructure perspective*. Computer Networks, 2020. [PDF](https://jessiehuiwang.github.io/files/2020CN_MeasureChina.pdf) (Basis for decomposing access latency into DNS, link, and egress segments.)
- [2] Shmeis Z., Abdullah M., Nikolopoulos P., Argyraki K., Choffnes D., Gill P. (EPFL / Northeastern / Google). *Localizing Traffic Differentiation (WeHeY)*. ACM IMC, 2023. [DOI](https://doi.org/10.1145/3618257.3624809) (Method for distinguishing local access throttling from upstream cross-network throttling and its `>20%` loss validity boundary.)
- [3] Li F., Choffnes D., Mislove A., Niaki A. A., Gill P. (Northeastern / UMass). *A large-scale analysis of deployed traffic differentiation practices*. ACM SIGCOMM, 2019. [PDF](https://www.khoury.northeastern.edu/home/amislove/publications/Differentiation-SIGCOMM.pdf)
- [4] Arp D., Quiring E., Pendlebury F., Warnecke A., Pierazzi F., Wressnegger C., Cavallaro L., Rieck K. *Dos and Don'ts of Machine Learning in Computer Security*. USENIX Security, 2022. [PDF](https://www.usenix.org/system/files/sec22-arp.pdf) (Evaluation guidelines for avoiding sampling bias and base-rate fallacies.)
