```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0005                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE
```

# RFC 0005: Hysteria2 Brutal Congestion Control Negotiation and High-Loss Link Throughput Optimization

## Abstract

This specification explains how to switch a Hysteria2 server from forced BBR mode to backward-compatible Brutal negotiation, and documents the `up`/`down` direction mapping and uppercase `Mbps` validation rules. On a `254 ms / 25%` loss cross-border IPv4 link, 3-round p50 single-stream `8 MiB` download effective goodput increased from `3.77 Mbps` to `34.06 Mbps` (`9.0×`), 8-stream concurrent download peaked at `59.06 Mbps`, and single-stream upload reached `88.02 Mbps` (peak `101.32 Mbps`).

## 1. Problem, Cause, and Direct Configuration

- **Problem**: On a high-loss cross-border link, Hysteria2 achieved only `3.77 Mbps` single-stream download effective goodput and `3.17 Mbps` concurrent throughput, with frequent video buffering.
- **Cause**: Setting `ignore-client-bandwidth: true` on the server forces fallback to BBR (along with `bbr_meta_v2` degradation caused by its `2% LossThresh`), which shrinks the sending window under `25%–40%` random loss and high RTT. In addition, lowercase `mbps` values on either client or server silently parse to `0`.
- **Direct Configuration**:

Server (enables backward-compatible Brutal negotiation; legacy clients without bandwidth hints still use BBR automatically):

```yaml
ignore-client-bandwidth: false
up: "250 Mbps"    # Limits client DOWNLOAD
down: "180 Mbps"  # Limits client UPLOAD
```

Client (Mihomo / Clash Verge / FlClash; choose values based on measured link capacity):

```yaml
# Desktop reference tier
down: "150 Mbps"
up: "180 Mbps"

# Mobile conservative tier
# down: "50 Mbps"
# up: "25 Mbps"
```

> Configuration notes (MUST verify):
> 1. **Reversed direction**: Server `up` limits client download; server `down` limits client upload.
> 2. **Uppercase `Mbps` is required**: `common/utils/mbps.go:9` regex `^(\d+)\s*([KMGT]?)([Bb])ps$` requires an uppercase `M`; `StringToBps` silently returns `0` without error for invalid formats such as lowercase `mbps`.
> 3. **Mutual exclusion of modes**: When an official server enables `ignore-client-bandwidth: true` to force BBR, clients that still specify `up`/`down` receive handshake `404`.
> 4. **Do not copy high tiers blindly**: On weak or shared mobile links, you MUST NOT copy `150/180` directly; sweep parameters against the actual link first.

## 2. Congestion Control Differences and Backward-Compatible Source

- **Hysteria2 Fallback BBR**: On cross-border links with `25%–40%` random loss and `254 ms` RTT, fallback BBR misinterprets loss as congestion and collapses its sending window.
- **Hysteria2 Brutal**: Paces at a constant rate derived from the client-declared bandwidth ceiling and compensates using the ACK/loss ratio over a trailing `5`-second window (`sing-quic/hysteria2/congestion/brutal.go:17` sets `minAckRate = 0.8`, capping compensation at `1.25×`).

Verified against `sing-quic/hysteria2/service.go:282-297`:

```go
} else if !(s.receiveBPS == 0 && s.ignoreClientBandwidth) && request.Rx > 0 {
    rx := request.Rx
    if s.sendBPS > 0 && rx > s.sendBPS {
        rx = s.sendBPS
    }
    s.quicConn.SetCongestionControl(hyCC.NewBrutalSender(rx, s.brutalDebug, s.logger))
} else {
    if s.setBBRCongestion != nil {
        s.setBBRCongestion(s.quicConn)
    }
    rxAuto = true
}
```

- Legacy clients that omit `up/down` send `Rx==0`, enter the `else` branch, and remain on BBR without disrupting existing connections.
- Updated clients that declare `down/up` receive `min(client_rx, server_up)` on the server and switch to `BrutalSender`.

## 3. Sweep Data and Tier Knee

Measured on the `254 ms / 25%` loss cross-border IPv4 link:

| Client Tier (`down / up`) | `8 MiB` DL p50 (Mbps) | `8×2 MiB` Concurrent p50 | `8 MiB` UL p50 | `OVH 10 MiB` p50 | bloat p50 (ms) |
| --- | --- | --- | --- | --- | --- |
| Legacy default BBR *(n=3)* | 18.17 *(eff 3.77, `2/3`)* | 3.17 *(4×1M)* | 14.06 *(4M)* | 14.16 (`2/2`) | +30.6 |
| `50 / 25` *(mobile conservative)* | 22.77 *(eff 22.25, `3/3`)* | 15.23 *(4×1M)* | 17.43 *(4M)* | 15.06 (`2/2`) | +2.2 |
| `75 / 30` *(desktop low)* | 21.22 (`3/3`) | 29.79 (`8/8`) | 26.08 (`3/3`) | 13.70 (`3/3`) | +167.9 |
| `100 / 60` | 34.41 (`2/2`) | 42.31 (`8/8`) | 47.46 (`2/2`) | — | -3.0 |
| `120 / 100` | 27.74 (`2/2`) | 50.07 (`8/8`) | 57.12 (`2/2`) | — | +684.8 |
| `150 / 140` | 35.16 (`2/2`) | 44.16 (`8/8`) | 82.01 (`2/2`) | — | -888.2 |
| `150 / 180` *(desktop reference)* | 34.06 *(peak 38.66)* | 43.34 *(peak 59.06)* | 88.02 *(peak 96.79)* | 18.01 (`3/3`) | -1.0 |
| `200 / 180` | 29.99 *(peak 42.04)* | 46.86 (`8/8`) | 62.23 (`2/2`) | — | -4.5 |
| `250 / 180` | 29.84 (`2/2`) | 46.00 (`8/8`) | 98.68 *(peak 101.32)* | — | +12.8 |

VPS-side checks: `InErrors=0`, `RcvbufErrors=0`, `SndbufErrors=0`, `MemAvailable=465.45 MiB`, `load_1m=0.095`.

## 4. Desktop and Mobile Tier Selection

- **Desktop**: On the test link, the download knee lies around `120–150 Mbps`; higher targets yield negligible single-stream gains while increasing redundant transmissions. Uplink remains near `100 Mbps` at `180 Mbps`.
- **Mobile**: Cellular links fluctuate heavily and are battery-sensitive; high fixed Brutal targets waste data and power. Mobile keeps `50/25` (verified offline with `FlClash 0.8.93` parsing).

## 5. Limitations and Errata

- **Scope of BBR Degradation**: The BBR throughput drop above refers specifically to the Hysteria2 fallback path and `bbr_meta_v2` behavior with `2% LossThresh`, **not to all BBR implementations**. On the same link, classic BBRv1 (`bbr_meta_v1`) reached `38.71 Mbps` on uplink (see `RFC 0014`).
- **Over-Provisioned Brutal Redundancy and Receive-Window Confounding**: Setting `down: 150 Mbps` and `up: 180 Mbps` on a link whose 8-stream concurrent download peaked around `59.06 Mbps` (with measured uplink `88–101 Mbps` exceeding downlink) causes `minAckRate=0.8` to inject redundant packets at a constant `1.25×` rate when packet loss reaches `≥20%`. In addition, these tests did not raise `max-stream-receive-window` (default `6 MiB`), so the `34 Mbps` single-stream knee confounds QUIC flow-control window limits with RTT retransmission head-of-line blocking.
- **Mode Mutual Exclusion and Silent Zeroing**: On an official server with `ignore-client-bandwidth: true`, clients specifying `up`/`down` fail the handshake with `404`. Upstream `StringToBps` silently returns `0` without error for invalid formats such as lowercase `mbps`.

## 6. References

- `data/2026-12/v5-brutal-sweep-4m.json` · `data/2026-12/v5-brutal-knee-8m.json` · `data/2026-12/v5-ovh-10m.json`
- `data/2026-12/v6-high-brutal-sweep.json` · `data/2026-12/v6-confirm-3round.json`

## References & Standards

- [1] Wang W., Xue D., Kumar P., Ensafi R., Mishra A. (UMich / ETH Zürich). *Is Custom Congestion Control a Bad Idea for Circumvention Tools?* FOCI, 2025. [PDF](https://petsymposium.org/foci/2025/foci-2025-0001.pdf) (Shows that Brutal can misinterpret rate limiting as packet loss and increase sending rate, so targets should not exceed actual link capacity.)
- [2] Shan D., Jiang L., Zhang P., Li H., Tang Y., Jiang W., Ren F. (Xi'an Jiaotong University / Central South University / Tsinghua University). *Enforcing Fairness in the Traffic Policer Among Heterogeneous Congestion Control Algorithms*. IEEE/ACM ToN, 2024. [DOI](https://doi.org/10.1109/TNET.2023.3276410) (Fairness between BBR/Brutal and standard CUBIC flows under bufferless token-bucket policing.)
- [3] IETF. *RFC 9002: QUIC Loss Detection and Congestion Control*, 2021. [RFC 9002](https://www.rfc-editor.org/info/rfc9002)
- [4] Abrol A., Mohan P. M., Truong-Huu T., Gurusamy M. (SIT / A*STAR). *BBR Congestion Control Algorithms: Evolution, Challenges and Future Directions*. ACM Computing Surveys, 2026. [DOI](https://doi.org/10.1145/3793537)
- [5] Mishra A., Joshi R., Leong B., Rastogi L. (NUS / IIT Kanpur). *Keeping an Eye on Congestion Control in the Wild with Nebby*. ACM SIGCOMM, 2024. [DOI](https://doi.org/10.1145/3651890.3672223)
