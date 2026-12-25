```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0009                           cn-campus-net-rfc
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0009: Negative Results and Degraded Configurations (2026-12 Controlled Experiments)

## Abstract

In high-loss cross-border environments, several common proxy-tuning parameters degrade throughput, inflate latency, or trigger connection failures under single-factor interleaved comparisons. This document catalogs 11 rejected, falsified, or superseded changes with their raw JSON evidence paths and notes the statistical-power limits of small sample sizes.

## 1. Symptoms, Root Causes, and Direct Recommendations

- **Symptoms**: After applying common community tuning tweaks, throughput drops, concurrent speeds fall, retransmissions rise, or extra timeouts appear.
- **Root Causes**: Mistaking small-packet response latency (0-byte HTTP 204, 0-RTT handshake time) for sustained throughput, enlarging client burst windows on server-paced paths, or raising `udp-mtu` enough to trigger fragmentation loss.

Direct recommendations:

```yaml
# Hysteria2: keep default receive window and default udp-mtu (1197); omit aggressive / cwnd: 128
# Cap down/up at 150/180 Mbps on the sample path to avoid wasted retransmissions
type: hysteria2
down: "150 Mbps"
up: "180 Mbps"

# TUIC: disable reduce-rtt and use bbr_meta_v1 instead of default bbr (bbr_meta_v2)
type: tuic
congestion-controller: bbr_meta_v1
reduce-rtt: false

# AnyTLS: do not set min-idle-session: 2
# Policy groups: use fallback—not url-test—across nodes with different throughput tiers
```

## 2. Rejected or Degraded Configurations (NR-1 through NR-11)

Dataset node names `JP-HY2`, `JP-TUIC`, `JP-QUIC-FAST`, and `JP-ANYTLS-DIRECT` match the raw JSON files under `data/2026-12/` for traceability.

| ID | Attempted Change | Expected Benefit | Measured Result (Raw JSON) | Verdict |
| --- | --- | --- | --- | --- |
| NR-1 | Client `JP-HY2` with `bbr-profile: aggressive` + `cwnd: 128` | Faster download ramp-up | `4 MiB` DL `8.88 → 1.85 Mbps`; `cwnd=128` gave `4×1M` `0/4` (`v5-ceiling-sweep.json`) | Rejected (downlink is server-paced; aggressive client bursts fill queues) |
| NR-2 | `JP-TUIC` with `reduce-rtt: true` (0-RTT) | Lower cold-connect latency, higher speed | Cold TLS `-37%`, but DL `8.77 → 2.67 Mbps`, `bloat` rose to `+458 ms` (`v5-brutal-sweep-4m.json`) | Rejected |
| NR-3 | `JP-HY2` custom `8 MiB` client QUIC receive window (`win8M`) | Remove default window limit | 3-round p50 `8 MiB` DL `34.06 → 26.57 Mbps`; `OVH 10 MiB` `18.01 → 15.79 Mbps` (`v6-confirm-3round.json`) | Rejected (keep default window) |
| NR-4 | `JP-HY2` client `down` raised to `200–250 Mbps` | Break past `34 Mbps` single stream | Single-stream median fell to `29.8–30.0 Mbps` with extra wasted retransmissions (`v6-high-brutal-sweep.json`) | Rejected (cap at `150/180`) |
| NR-5 | Promote `phi-fallback` kernel patch to production default | Faster failover | 5 independent random injections all scored `5/5` on first request, but `p95` recovery latency regressed `1093 → 2082.5 ms` (~`2×` worse) (`v4-fault-injection-5ev.json`) | Rejected for default (research only) |
| NR-6 | `JP-QUIC-FAST` using `url-test` across `HY2` and `TUIC` | Automatically pick fastest node | 0-byte ping misrouted to slower `TUIC`: `PAR8` `38.49 → 25.47`, `OVH10` `17.90 → 9.65` (`v6-live-e2e-urltest-bug.json`) | Rejected (use `fallback`) |
| NR-7 | Hypothesis: "gRPC/H2 framing is the sole primary cause of direct-TCP timeouts" | Replacing H2 fixes timeouts | Non-H2 `JP-ANYTLS-DIRECT` on the same path also hit `0/2` DL timeouts with repeated `3002 ms SSLEOFError` (`v4-g006-discriminate.json`) | Falsified |
| NR-8 | "International Lightweight 200M" VPS as optimized ingress | Low-cost, low-latency direct hop | Official docs specify "BGP, not China-optimized"; return path still detours with loss | Rejected |
| NR-9 | `JP-HY2` raised `udp-mtu` to `1250/1280/1350` | Lower header overhead | 3-round confirmation degraded monotonically as MTU grew: `1197` **`32.45/98.77/18.85`** → `1350` **`16.89/44.67/10.11`** (`v7-confirm-mtu-tuic.json`) | Rejected (keep default `1197`) |
| NR-10 | `JP-ANYTLS-DIRECT` with `min-idle-session: 2` | Fewer cold handshakes | R2 failed both `DL1` and `UL1`; default passed all (`v7-proto-alg.json`), matching `mihomo#1891` | Rejected |
| NR-11 | `JP-TUIC` default `bbr` (actually `bbr_meta_v2`) | Newer algorithm performs better | Trailed `bbr_meta_v1` in 5-round screen (3-round confirm: UL `11.54` vs. **`38.71 Mbps`**, DL `2/3` vs. **`3/3`**) (`v7-confirm-mtu-tuic.json`) | Superseded in production |

## 3. Attribution Notes

1. Lower small-packet response latency does not imply higher sustained download bandwidth (see NR-2 and NR-6).
2. Ten consecutive requests after a single fault injection are not ten independent fault events; counting by independent events exposed the `p95` regression in NR-5.
3. `JP-GRPC` forwarded over outer QUIC and direct `JP-GRPC-DIRECT` traverse different paths; do not mix conclusions across them.

## 4. Errata and Statistical Power Notes (2026-12-25 Review, #196–#202, #216)

- **Low small-sample power** (#196–#198): With `n=3`, the lower bound of the exact two-sided Mann-Whitney p-value is `0.10 > 0.05` (`0%` statistical power). Fisher's exact test yields `p = 1.000` for both `2/3 vs. 3/3` and `4/5 vs. 5/5`. Computing empirical `p95` at `n=5` places `80%` of the weight on the single maximum outlier. Treat the `n=2/3/5` verdicts above as engineering screening heuristics; formal conclusions require independent time windows scaled to power `>=0.8` (`n>=15–30`, and `n>=60` for `p95` tails).
- **Multiple comparisons and early-stopping bias** (#199, #200): No Holm-Bonferroni or Benjamini-Hochberg correction was applied across 11 configurations and 17 nodes. Adaptive stopping ("5-round screen + 3-round confirm then ship") carries winner's-curse risk.
- **Token-bucket drain and interaction effects** (#201, #202): Insert a quiet drain window of `>=90 s` between interleaved stress rounds to prevent backlog carryover. For NR-7, observing timeouts on a non-H2 protocol falsifies only "sole primary cause," not whether H2 multiplexing state machines amplify fault duration.
- **`phi-fallback` model mismatch** (#216): Gaussian `φ-accrual` assumes stationary heartbeat intervals, whereas a single spike in heavy-tailed bimodal cross-border RTT inflates standard deviation `σ` and blunts subsequent detection slope (a robust MAD scale estimator can be used instead). In addition, [`patches/mihomo-phi-fallback.patch`](../../patches/mihomo-phi-fallback.patch) now includes the complete `phi_fallback.go` and fixes the missing `onDialFailed` in `ListenPacketContext`, empty-slice handling, and `NaN` guards (#063).

## References & Standards

- [1] Wang W., Xue D., Kumar P., Ensafi R., Mishra A. (UMich / ETH Zürich). *Is Custom Congestion Control a Bad Idea for Circumvention Tools?* FOCI, 2025. [PDF](https://petsymposium.org/foci/2025/foci-2025-0001.pdf) (Explains NR-4: Brutal misinterprets policing drops and accelerates into loss.)
- [2] Zeynali D., Weyulu E. N., Fathalli S., Feldmann A., Chandrasekaran B. (MPI / VU). *Promises and Potential of BBRv3*. PAM, 2024 (Best Paper). [PDF](https://pam2024.cs.northwestern.edu/pdfs/paper-59.pdf) (Explains NR-11: BBRv2/v3's `2%` loss threshold is overly conservative under higher loss.)
- [3] Binkle J., Raghavajosyula V., Heinrich T., Feldmann A., Zirngibl J., Fiebig T. (Saarland / MPI / TU Wien). *The Internet's Path MTUs: How Big Can You Go?* ACM IMC, 2026. [PDF](https://zirngibl.github.io/files/binkle2026pmtu.pdf) (Explains NR-9: `20.6%` of access-edge paths have PMTU below 1500 B.)
- [4] Hayashibara N. et al. (JAIST). *The φ Accrual Failure Detector*. IEEE SRDS, 2004. [DOI](https://doi.org/10.1109/RELDIS.2004.1353004) (Basis for the NR-5 prototype and detection blunting under heavy-tailed RTT.)
