```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0003                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0003: Multi-Protocol Proxy Cold/Warm Connection Measurements and Shared-Dependency Topology Analysis

## Abstract

This specification analyzes same-window baseline measurements across 17 multi-protocol proxy nodes (9 direct and 8 chained) hosted on the same cross-border VPS, quantifying why cold direct TCP connections are 4.9×–6.1× slower than warm reuse. It also identifies shared UDP first-hop dependencies among chained nodes and the single-host dependency across all nodes, and provides fallback group configuration to avoid a total outage when UDP is blocked.

## 1. Problem, Cause, and Recommended Group Configuration

- **Problem**: First page loads are noticeably slow (`1.08–1.73 s`), while established connections perform normally (`220–293 ms`). A subscription appears to expose many nodes, yet all become unreachable on a network that blocks UDP.
- **Cause**: On high-loss direct TCP paths, losing a SYN or ClientHello packet during cold start triggers an OS RTO retransmission of roughly `1,000 ms`. Chained nodes share a UDP first hop with direct QUIC nodes, and the legacy mobile subscription contained only UDP/QUIC nodes with no TCP fallback.
- **Recommended Group Configuration** (replace node names with your actual nodes; retain at least one independent direct TCP fallback):

```yaml
proxy-groups:
  - name: PROXY
    type: fallback
    url: http://www.gstatic.com/generate_204
    interval: 60
    proxies:
      - HY2             # Direct UDP/QUIC
      - TUIC            # Direct UDP/QUIC
      - AnyTLS-direct   # Independent direct TCP fallback; do not route over UDP via dialer-proxy
```

## 2. Topology and Shared-Dependency Analysis

The reference topology contains 17 nodes, all terminating on a single host VPS (shared single point of failure):

```text
[Client]
   ├── Direct UDP/QUIC (2): HY2 (443/udp), TUIC (8443/udp)  <── Legacy mobile sub had only these 2
   ├── Direct TCP (7):      REALITY-direct, AnyTLS-direct, Trojan-direct,
   │                        SS-direct (shadow-tls), XHTTP-direct, WS-direct,
   │                        gRPC-direct
   └── Chained TCP→QUIC (8):
         ├── via fallback[TUIC, HY2]: 7 protocol nodes
         └── via HY2: gRPC-over-HY2
                                │
                                ▼
                        [Single Host VPS]  <── Shared dependency of all 17 nodes
```

Structural conclusion: **Only 9 of the 17 nodes are transport-independent.** All 8 chained nodes depend on a UDP/QUIC first hop. When a network blocks UDP, all 8 chained nodes plus the 2 direct QUIC nodes (**10/17** total) fail simultaneously.

## 3. Same-Window Baseline Measurements (Path B)

- **Time and Environment**: 2026-12-24 to 2026-12-25 (`02:01 CST`), single VPS in Tokyo, Japan; `HY2` was running in BBR mode at the time.
- **Method**: Isolated `verge-mihomo.exe` bound to `interface-name: WLAN`; per node, 10 cold HTTPS probes, warm keep-alive reuse, single-stream `1 MiB` download, and single-stream `512 KiB` upload.
- **Raw Data and Node Traceability**: [`data/2026-12/v3-p0-17nodes.json`](../../data/2026-12/v3-p0-17nodes.json). The table below retains the original dataset node names for direct lookup against JSON fields.

| Dataset Node | Transport / Chain | Success (10 runs) | Cold p50 (ms) | Warm Reuse p50 (ms) | Jitter (ms) | DL `1M` (Mbps) | UL `512K` (Mbps) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `JP-TUIC` | UDP/QUIC (direct) | 100% | 537.84 | 258.60 | 103.41 | 12.66 | 10.92 |
| `JP-GRPC` | grpc → `JP-HY2` | 100% | 519.13 | 230.11 | 100.90 | 12.56 | 12.63 |
| `JP-ANYTLS` | anytls → `REPAIR` | 100% | 547.49 | 251.96 | 151.64 | 7.78 | 7.41 |
| `JP-XHTTP` | xhttp → `REPAIR` | 100% | 824.53 | 297.45 | 288.39 | 7.53 | 10.07 |
| `JP-WS` | ws → `REPAIR` | 100% | 1070.49 | 249.03 | 370.89 | 7.50 | 11.51 |
| `JP-SS` | shadow-tls → `REPAIR` | 100% | 1061.64 | 250.65 | 260.24 | 7.12 | 11.22 |
| `JP-GRPC-RECOVERED` | grpc → `REPAIR` | 100% | 542.98 | 257.62 | 92.60 | 6.87 | 10.63 |
| `JP-TROJAN` | trojan → `REPAIR` | 100% | 808.65 | 243.84 | 290.58 | 5.56 | 6.25 |
| `JP-HY2` *(legacy BBR)* | UDP/QUIC (direct) | 100% | 510.77 | 253.84 | 91.27 | 5.11 | 3.39 |
| `JP-ANYTLS-DIRECT` | TCP/anytls (direct) | 100% | 622.62 | 804.39 | 59.99 | 5.05 | 2.97 |
| `JP-REALITY` | vless → `REPAIR` | 100% | 783.81 | 246.82 | 98.90 | 3.50 | 2.92 |
| `JP-SS-DIRECT` | TCP/shadow-tls | 100% | 1436.09 | 280.45 | 1280.47 | 1.72 | 2.45 |
| `JP-XHTTP-DIRECT` | TCP/xhttp | 100% | 1725.60 | 292.57 | 691.76 | 1.52 | 2.14 |
| `JP-REALITY-DIRECT` | TCP/vless | 100% | 1081.25 | 220.24 | 1383.92 | 1.43 | TIMEOUT |
| `JP-TROJAN-DIRECT` | TCP/trojan | 100% | 1274.84 | 247.58 | 1146.70 | 1.16 | 2.24 |
| `JP-WS-DIRECT` | TCP/ws | 90% | 1446.85 | 270.80 | 1371.74 | 0.90 | 1.94 |
| `JP-GRPC-DIRECT` | TCP/grpc | 100% | 1625.25 | 266.60 | 830.96 | TIMEOUT | TIMEOUT |

## 4. Cold/Warm Latency Gap and Path Equivalence

- **Cold vs. Warm Gap**: Direct TCP nodes measure `1081–1726 ms` cold versus `220–293 ms` over warm reuse (`4.9×–6.1×` gap). With a base RTT of roughly `250 ms`, losing a single SYN or ClientHello packet during cold start triggers an OS RTO retransmission of roughly `1,000 ms`.
- **Non-Equivalence of Same-Name Protocols**: In the table above, `JP-GRPC` (chained over `JP-HY2`) achieves `12.56 / 12.63 Mbps`, whereas `JP-GRPC-DIRECT` (direct TCP) times out in both directions. This isolates the issue to the underlying TCP transport path, but chained `gRPC-over-HY2` is not a fix for direct gRPC. Root-cause localization and remediation for direct gRPC over TCP are documented in [RFC 0004](rfc-0004-grpc-poisoning-fix.md).

## 5. References

- [`data/2026-12/v3-p0-17nodes.json`](../../data/2026-12/v3-p0-17nodes.json)

## References & Standards

- [1] Xue D., Kallitsis M., Houmansadr A., Ensafi R. (UMich / UMass / Merit). *Fingerprinting Obfuscated Proxy Traffic with Encapsulated TLS Handshakes*. USENIX Security, 2024. [PDF](https://www.usenix.org/system/files/usenixsecurity24-xue-fingerprinting.pdf) (Analyzes how nested TLS handshakes and multiplexing in SS/VMess/VLESS/Trojan affect flow characteristics.)
- [2] Xue D., Stanley R., Kumar P., Ensafi R. (UMich). *The Discriminative Power of Cross-layer RTTs in Fingerprinting Proxy Traffic*. NDSS, 2025. [PDF](https://www.ndss-symposium.org/wp-content/uploads/2025-966-paper.pdf) (Compares transport-layer RTT against end-to-end application-layer RTT.)
- [3] Zhang X., Jin S., He Y., Mao Z. M., Hassan A., Qian F., Zhang Z.-L. (UMich / USC / UMN). *QUIC is not Quick Enough over Fast Internet*. ACM WWW, 2024. [arXiv](https://arxiv.org/abs/2310.09423) (Overhead boundaries between userspace QUIC and kernel TCP on high-speed links.)
- [4] Muthuraj N., Eghbal N., Lu P. (University of Alberta). *Replication: "Taking a long look at QUIC"*. ACM IMC, 2024. [DOI](https://doi.org/10.1145/3646547.3688453) (Comparison of QUICv1 NACK, CUBIC, and BBR under jitter and reordering.)
- [5] IETF. *RFC 9000: QUIC*, 2021. [RFC 9000](https://www.rfc-editor.org/info/rfc9000) · *RFC 9002: QUIC Loss Detection and Congestion Control*, 2021. [RFC 9002](https://www.rfc-editor.org/info/rfc9002)
