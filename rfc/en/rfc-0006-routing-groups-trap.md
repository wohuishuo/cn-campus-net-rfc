```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0006                           cn-campus-net-rfc
Category: Best Current Practice                          December 2026
Status: ACTIVE
```

# RFC 0006: Avoiding `url-test` Misrouting, TCP Fallback Ordering, and Tiered Mobile `fallback` Groups

## Abstract

When protocols with markedly different sustained throughput are placed in the same Clash / Mihomo `url-test` group, 0-byte HTTP 204 probe latency can misroute traffic to slower nodes. Mobile configurations containing only UDP/QUIC nodes lose connectivity entirely on networks that block UDP. This document specifies a tiered `fallback` configuration, reports measured direct-TCP fallback rankings, and records known upstream limitations.

## 1. Symptoms, Root Causes, and Direct Fix

- **Symptom 1**: A high-throughput Hysteria2 node is configured, yet concurrent download throughput remains low.
- **Symptom 2**: A mobile device loses external connectivity on public Wi-Fi or campus networks that block UDP.
- **Root Cause 1**: `url-test` measures only 0-byte `generate_204` response latency and does not account for congestion-control behavior or sustained bandwidth.
- **Root Cause 2**: The subscription lacks independent direct-TCP fallback nodes.

Convert the policy groups to tiered `fallback` groups, bind `dns.nameserver` to the top-level selector group, and retain `DIRECT` in `GLOBAL` (full redacted template: [`configs/mobile-v6-template.yaml`](../../configs/mobile-v6-template.yaml)):

```yaml
proxy-groups:
  - name: MOBILE-SELECT
    type: select
    proxies:
      - MOBILE-AUTO
      - GROUP-QUIC
      - GROUP-TCP
      - HY2-NODE
      - TUIC-NODE
      - ANYTLS-TCP
      - TROJAN-TCP
      - SS-TCP
      - GRPC-TCP

  - name: MOBILE-AUTO
    type: fallback
    proxies:
      - GROUP-QUIC
      - GROUP-TCP
    url: https://www.gstatic.com/generate_204
    expected-status: "204"
    interval: 45
    timeout: 5000
    lazy: true
    max-failed-times: 2

  - name: GROUP-QUIC
    type: fallback
    proxies:
      - HY2-NODE
      - TUIC-NODE
    url: https://www.gstatic.com/generate_204
    expected-status: "204"
    interval: 15
    timeout: 5000
    lazy: true
    max-failed-times: 2

  - name: GROUP-TCP
    type: fallback
    proxies:
      - ANYTLS-TCP
      - TROJAN-TCP
      - SS-TCP
      - GRPC-TCP
    url: https://www.gstatic.com/generate_204
    expected-status: "204"
    interval: 30
    timeout: 5000
    lazy: true
    max-failed-times: 2

  - name: GLOBAL
    type: select
    proxies:
      - MOBILE-SELECT
      - MOBILE-AUTO
      - GROUP-TCP
      - DIRECT

dns:
  nameserver:
    - https://1.1.1.1/dns-query#MOBILE-SELECT
```

The node names above are generic placeholders. Measurement tables below retain the original dataset node names from the raw JSON files for traceability.

## 2. Controlled Comparison: `url-test` vs. `fallback`

Comparison data come from `data/2026-12/v6-live-e2e-urltest-bug.json` and `data/2026-12/v6-live-final-fallback.json`. The only difference between runs is the policy group type (dataset group name `JP-QUIC-FAST`, members `JP-HY2` and `JP-TUIC`):

| Group Type | Selected Node | `8 MiB` DL | `8×2 MiB` Concurrent DL | `8 MiB` UL | `OVH 10 MiB` DL |
| --- | --- | --- | --- | --- | --- |
| `url-test` (`tolerance: 120`) | `JP-TUIC` (misrouted) | 31.43 Mbps | 25.47 Mbps | 76.49 Mbps | 9.65 Mbps |
| `fallback [JP-HY2, JP-TUIC]` | `JP-HY2` (expected) | 27.52 Mbps | **38.49 Mbps (+51%)** | **80.09 Mbps** | **17.90 Mbps (+85.5%)** |

Use `url-test` only when candidate nodes have comparable sustained throughput. Because Brutal HY2, BBR TUIC, and direct TCP differ substantially in throughput, use tiered `fallback` instead.

## 3. Direct TCP Fallback Ranking (`n=3` Randomized Interleaving)

Source: `data/2026-12/v5-tcp-rank.json` (payload: `2 MiB` DL / `1 MiB` UL; dataset node `JP-GRPC-DIRECT` configured with `max-connections: 2, ping-interval: 15`):

| Rank | Dataset Node Name | `2 MiB` DL Success | DL p50 / Effective (Mbps) | `1 MiB` UL Success | UL p50 (Mbps) |
| --- | --- | --- | --- | --- | --- |
| 1 | `JP-ANYTLS-DIRECT` | `3/3` | 1.52 / 1.48 | `3/3` | 5.35 (peak 16.23) |
| 2 | `JP-TROJAN-DIRECT` | `2/3` | 1.44 / 0.74 | `2/3` | 4.12 |
| 3 | `JP-SS-DIRECT` (`shadow-tls`) | `1/3` | 1.47 / 0.30 | `2/3` | 4.47 |
| 4 | `JP-GRPC-DIRECT` (`pool2/ping15`) | `1/3` | 1.12 / 0.28 | `2/3` | 2.66 |

If an existing policy places Shadowsocks or Trojan ahead of AnyTLS, reorder them according to measured stability and effective throughput.

## 4. Six-Node Tiered Mobile Topology and UDP-Blocked Verification

The previous subscription included only two UDP nodes (dataset names `JP-TUIC` and `JP-HY2`) and failed completely on UDP-blocked networks. The updated layout uses six nodes (two QUIC nodes plus four independent TCP fallbacks):

```text
JP-MOBILE (select)
  └── JP-MOBILE-AUTO (fallback, interval: 45, lazy: true, max-failed-times: 2)
        ├── JP-MOBILE-QUIC (fallback, interval: 15, lazy: true)
        │     ├── JP-HY2   (Brutal 50/25 Mbps)
        │     └── JP-TUIC  (bbr_meta_v1, secondary QUIC)
        └── JP-MOBILE-TCP  (fallback, interval: 30, lazy: true)
              ├── JP-ANYTLS-DIRECT
              ├── JP-TROJAN-DIRECT
              ├── JP-SS-DIRECT
              └── JP-GRPC-DIRECT (max-connections: 2, ping-interval: 15)
```

Note: the initial rollout used parent `interval: 30, lazy: false` and child `interval: 45, lazy: true`. The current template [`configs/mobile-v6-template.yaml`](../../configs/mobile-v6-template.yaml) applies the intervals and `lazy` settings shown above per the Section 5 review.

- **UDP-blocked simulation** (`data/2026-12/v5-live-verify.json`): Under simulated 100% UDP-blocked Wi-Fi, the old subscription achieved `0%` availability; the six-node tiered configuration failed over to TCP in **`5.04 s`** and completed `HTTPS 204` and a `256 KiB` download (`100%` availability).
- **Offline client parsing**: `FlClash-0.8.93-android-arm64-v8a.apk` installed on the Android emulator `medium_phone` parsed the template with zero `logcat` errors (offline environment; physical-device data plane remains `NOT TESTED`).

## 5. Errata and Known Limitations (2026-12-25 Review)

- **Template revisions**: [`configs/mobile-v6-template.yaml`](../../configs/mobile-v6-template.yaml) updates the parent group to `lazy: true, interval: 45` and child groups to `QUIC: interval: 15` and `TCP: interval: 30` to preserve hierarchical monotonicity and reduce cellular radio wakeups (#131/#132); binds `dns.nameserver` to top-level `#JP-MOBILE` so manual node switching does not decouple DNS from data egress (#138); adds `DIRECT` to `GLOBAL` as an escape hatch (#140); adds `max-udp-relay-packet-size: 1250` to `JP-TUIC` (#129); aligns `client-fingerprint: chrome` across `JP-ANYTLS-DIRECT` and `JP-TROJAN-DIRECT` (#134); and disables bare `udp` on `JP-SS-DIRECT` (#130).
- **Upstream `fallback` limitations** (#085–#089, #136, #137): Upstream Mihomo `fallback.go` evaluates only boolean liveness and ignores `LastDelay` (a primary degraded to `4900 ms` continues to preempt a `25 ms` backup), lacks a recovery hysteresis window, and omits calling `onDialFailed` when `ListenPacketContext` returns an error. Under high packet loss, `timeout: 5000` trades off cold-TLS jitter against staying pinned to a high-latency primary.
- **Shared port and persisted selection** (#133, #139): In the template, `JP-TUIC` (UDP) and `JP-ANYTLS-DIRECT` (TCP) share port `8443`; a firewall rule blocking both protocols on `(IP, 8443)` takes out both nodes simultaneously. `store-selected: true` persists a manually selected leaf node, requiring manual switchback to the automatic `fallback` group upon entering a UDP-blocked network.

## References & Standards

- [1] Hayashibara N., Défago X., Yared R., Katayama T. (JAIST). *The φ Accrual Failure Detector*. IEEE SRDS, 2004. [DOI](https://doi.org/10.1109/RELDIS.2004.1353004) (Continuous-suspicion failure-detection model contrasted with fixed-timeout probes.)
- [2] Zohaib A., Zao Q., Sippe J., Alaraj A., Houmansadr A., Durumeric Z., Wustrow E. (UMass / GFW Report / Stanford / CU Boulder). *Exposing and Circumventing SNI-based QUIC Censorship of the Great Firewall of China*. USENIX Security, 2025. [PDF](https://www.usenix.org/system/files/usenixsecurity25-zohaib.pdf) (Explains why mobile configs require independent direct-TCP fallbacks alongside UDP/QUIC.)
- [3] Related upstream issues: [MetaCubeX/mihomo#1758](https://github.com/MetaCubeX/mihomo/issues/1758), [#3337](https://github.com/MetaCubeX/mihomo/issues/3337) (`url-test` failure lock-in).
- [4] Mishra A., Leong B. (NUS). *Containing the Cambrian Explosion in QUIC Congestion Control*. ACM IMC, 2023. [PDF](https://www.comp.nus.edu.sg/~bleong/publications/imc2023-quic.pdf) (Documents wide throughput divergence across QUIC implementations, motivating selection beyond 0-byte RTT.)
