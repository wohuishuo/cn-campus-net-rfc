```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0014                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE
```

# RFC 0014: Controlled Measurements of TUIC Congestion Control (`bbr_meta_v1`) and Hysteria2 `udp-mtu`

## Abstract

This document records controlled measurements of TUIC congestion control algorithms, Hysteria2 `udp-mtu`, `AnyTLS min-idle-session`, and `XHTTP` TLS fingerprints over a campus-to-Tokyo VPS path. Changing client `congestion-controller` from `bbr` (which routes to `bbr_meta_v2` in source) to `bbr_meta_v1` increased uplink throughput by `3.35×` (`11.54 → 38.71 Mbps`), while the `+77%` downlink change is not attributed to client configuration (see Section 1 erratum). Setting `Hysteria2 udp-mtu` above the default `1197` produced monotonic throughput degradation.

## 1. Erratum and Causal Boundaries (2026-12-25 Review)

| ID | Erratum Item | Boundary Statement |
| --- | --- | --- |
| `#078` | Client controls uplink direction only | QUIC/TUIC has no frame to negotiate the peer's congestion control algorithm. Setting client `congestion-controller: bbr_meta_v1` replaces only the local sender (uplink direction); the server remained on `bbr` (`bbr_meta_v2`). Accordingly, the `3.35×` uplink gain (`11.54 → 38.71 Mbps`) is causally attributable to the client change, whereas the `+77%` downlink difference at `n=3` (`3.93 → 6.96 Mbps`) must not be attributed to client `bbr_meta_v1` and requires an independent 2×2 paired test varying the server `tuic` listener. |
| `#079`, `#080`, `#120` | Initial-window confound and enum compatibility | Upstream `tuic/common/congestion.go` passes `cwnd=32` only to `bbr_meta_v1` and `bbr` (not `cubic`/`new_reno`), so 4 MiB short payloads at 254 ms RTT confound slow-start initial window differences. `bbr_meta_v1` is a Mihomo-private identifier (not portable to standard `sing-box`/TUIC cores), and `switch cc` lacks a `default` branch to reject typos. |
| `#081` | Scope of `udp-mtu` | In upstream `hysteria2.go`, `option.UdpMTU` (default `1197`) sets only the inner UDP datagram fragmentation threshold in `ListenPacketContext`; it is not passed to `quic.Config` to control outer UDP packet sizes for `DialContext` HTTPS `STREAM` transfers. Explaining why `8/10 MiB` HTTPS throughput declines with higher `udp-mtu` requires packet captures of inner UDP `>1200 B` fragmentation and an outer PMTU binary probe. |

## 2. TUIC Congestion Control Comparison (`bbr_meta_v1` / `bbr` / `cubic` / `new_reno`)

In `transport/tuic/common/congestion.go:43-52`, Mihomo's `congestion-controller: bbr` routes to `congestionv2.NewBbrSender` (BBRv2, with `2%` `LossThresh`), whereas `bbr_meta_v1` invokes classic `congestion.NewBBRSender` (BBRv1, ~`20%` loss threshold).

### 2.1 Initial Screening (`data/2026-12/v7-proto-alg.json`, `n=2`)

| Algorithm | `4 MiB` DL Success / p50 | `4 MiB` UL Success / p50 |
| --- | --- | --- |
| `bbr` (v2) | `1/2` (`7.38 Mbps`) | `2/2` (`9.56 Mbps`) |
| `bbr_meta_v1` | `2/2` (`6.53 Mbps`) | `2/2` (`38.59 Mbps`, `4.0×`) |
| `cubic` | `1/2` (`4.16 Mbps`) | `2/2` (`13.52 Mbps`) |
| `new_reno` | `1/2` (`7.12 Mbps`) | `2/2` (`8.25 Mbps`) |

### 2.2 Three-Round Randomized Interleaved Confirmation (`data/2026-12/v7-confirm-mtu-tuic.json`, `n=3`)

| Algorithm | `4 MiB` DL Success / p50 | `4 MiB` UL Success / p50 | Conclusion |
| --- | --- | --- | --- |
| `bbr` (v2) | `2/3` (`3.93 Mbps`) | `3/3` (`11.54 Mbps`) | Backs off proactively when loss exceeds `2%`. |
| `bbr_meta_v1` | `3/3` (`6.96 Mbps`, `+77%`) | `3/3` (`38.71 Mbps`, `3.35×`, peak `42.05`) | Enabled on desktop and mobile subscriptions; downlink difference is not attributed to client config (see `#078`). |

## 3. Hysteria2 (Brutal `150/180`) `udp-mtu` Three-Round Confirmation

In an initial `n=2` probe, `udp-mtu: 1280` outperformed the default (`37.31` vs. `24.59 Mbps`). Across three randomized interleaved rounds, settings above `1200 B` degraded monotonically (see `#081` for scope limits and `mihomo#3441`/`#3662` context).

| `udp-mtu` | `8 MiB` DL (`n=3`) | `8 MiB` UL (`n=3`) | `OVH 10 MiB` (`n=3`) | Conclusion |
| --- | --- | --- | --- | --- |
| Default `1197` (`1200-3`) | `3/3` · `32.45 Mbps` | `3/3` · `98.77 Mbps` (peak `102.08`) | `3/3` · `18.85 Mbps` | Keep default. |
| `1250` | `2/3` · `23.93 Mbps` | `3/3` · `66.98 Mbps` | `3/3` · `14.54 Mbps` | Do not adopt. |
| `1280` | `3/3` · `23.41 Mbps` | `3/3` · `87.38 Mbps` | `3/3` · `16.37 Mbps` | Do not adopt. |
| `1350` | `3/3` · `16.89 Mbps` | `3/3` · `44.67 Mbps` | `3/3` · `10.11 Mbps` | Severe degradation; do not adopt. |

## 4. Other Parameter Comparisons (`AnyTLS` and `XHTTP`)

| Test Item | Configuration | Measured Result | Conclusion |
| --- | --- | --- | --- |
| `JP-ANYTLS-DIRECT` `min-idle-session` | `2` vs. default `0` | R1: `DL1=0.85 / UL1=1.07` (default `0.82 / 3.93`); R2: both DL and UL failed (default passed both, `p2_tls=301.68 ms`). | Keep default `0` (consistent with `mihomo#1891`). |
| `JP-XHTTP-DIRECT` TLS fingerprint (`n=1`) | `chrome` / `randomized` / `firefox` / `safari` | `chrome` (`1.01 / 3.35 Mbps`) and `randomized` (`0.69 / 2.92 Mbps`, lowest cold connect `818 ms`) passed all checks; `firefox` and `safari` failed `DL1`. | Single-sample result; informational only. |

## 5. Raw Data

- `data/2026-12/v7-proto-alg.json`
- `data/2026-12/v7-confirm-mtu-tuic.json`

## References & Standards

- [1] Zeynali D., Weyulu E. N., Fathalli S., Feldmann A., Chandrasekaran B. (MPI / VU). *Promises and Potential of BBRv3*. PAM, 2024 (Best Paper). [PDF](https://pam2024.cs.northwestern.edu/pdfs/paper-59.pdf) (BBRv2/v3's `2%` loss threshold is more conservative under higher loss, aligning directionally with the `bbr_meta_v1` uplink result; see [RFC 0015](rfc-0015-academic-research-dpi-qos.md) Section 5 for kernel-TCP vs. user-space `quic-go` extrapolation bounds.)
- [2] Binkle J., Raghavajosyula V., Heinrich T., Feldmann A., Zirngibl J., Fiebig T. (Saarland / MPI / TU Wien). *The Internet's Path MTUs: How Big Can You Go?* ACM IMC, 2026. [PDF](https://zirngibl.github.io/files/binkle2026pmtu.pdf) (`20.6%` of access-edge paths fall below 1500 B.)
- [3] IETF. *draft-ietf-ccwg-bbr-07: BBR Congestion Control*, 2026. [Draft](https://datatracker.ietf.org/doc/html/draft-ietf-ccwg-bbr) · *RFC 8899: DPLPMTUD*, 2020. [RFC 8899](https://www.rfc-editor.org/info/rfc8899)
- [4] Muthuraj N., Eghbal N., Lu P. (University of Alberta). *Replication: "Taking a long look at QUIC"*. ACM IMC, 2024. [DOI](https://doi.org/10.1145/3646547.3688453) (QUICv1 BBR outperforms CUBIC under reordering and jitter.)
- [5] Völker T., Tüxen M., Rathgeb E. P. (FH Münster / UDE). *The Search of the Path MTU with QUIC*. ACM CoNEXT EPIQ, 2021. [DOI](https://doi.org/10.1145/3488660.3493805)
