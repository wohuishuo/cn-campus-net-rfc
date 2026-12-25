```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0007                           cn-campus-net-rfc
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0007: VPS Return-Path Routing, Missing IPv6 Default Routes, and Nighttime Throughput Drops

## Abstract

Even when a VPS has ample egress capacity, congested cross-border return-path interconnects prevent client-side tuning from eliminating high baseline RTT and packet loss. This document provides path-isolation diagnostic commands, bidirectional `MTR` measurements, evening-peak packet-loss captures, ingress VPS pricing references, and measurement caveats.

## 1. Symptoms, Root Causes, and Diagnostic Commands

- **Symptoms**: VPS egress speed tests reach hundreds of Mbps, yet client RTT stays near `254 ms` with elevated packet loss, or throughput drops sharply after `00:00` and during evening peak with direct-TCP timeouts.
- **Root Causes**: IPv4 return traffic traverses congested commodity interconnects (e.g., NTT → 163/4837), or the client lacks an IPv6 default route `::/0` and cannot attempt a lower-latency IPv6 path. During severe loss (`p >= 0.25`), throughput is dominated by packet loss rather than the `254 ms` propagation delay alone.

Run the following commands on the client and VPS respectively to isolate the fault segment:

```powershell
# Client (Windows PowerShell): check for an IPv6 default route and domestic public DNS loss
Get-NetRoute -AddressFamily IPv6 -DestinationPrefix "::/0"
ping -n 8 223.5.5.5
```

```bash
# VPS side: verify container restart count and observe IPv4 / IPv6 routing toward the client
docker inspect <proxy-container> --format '{{.RestartCount}}'
mtr -rwzc 10 <CLIENT_IPV4_OR_REF_IP>
mtr -6 -rwzc 10 <CLIENT_IPV6_OR_REF_IP>
```

## 2. Bidirectional `MTR` and Physical Routing Baseline

Bidirectional `MTR` measurements collected on 2026-12-25 for the same Tokyo VPS (`Path C`: IPv4 egress **`703.0 Mbps`**, IPv6 egress **`948.5 Mbps`**):

| Direction / Target Network | Interconnect Path | Measured RTT | Packet Loss |
| --- | --- | --- | --- |
| Campus IPv4 client → VPS | Commodity cross-border transit | `254 ms` | `25%` |
| VPS → Shanghai Telecom | NTT → `202.97` (163 commodity) | `258.6 ms` | `40–80%` |
| VPS → Beijing Unicom | NTT → `219.158` (4837 commodity) | `333.6 ms` | `40%` |
| VPS → China Mobile | CMI direct to Tokyo | `54.8 ms` | `0.0%` |
| VPS → Tsinghua CERNET | CMI direct to Tokyo | `51.9 ms` | `0.0%` |
| VPS → Campus client `CERNET2 IPv6` | IPv6 direct | `133.0 ms` | `0.0%` |
| VPS → Alibaba IPv6 | IPv6 direct | `49.8 ms` | `0.0%` |

Baseline RTT and loss vary sharply by carrier return path. Tuning congestion-control parameters on the proxy client cannot remove the physical latency floor introduced by transoceanic routing detours.

## 3. Missing IPv6 Default Gateway

The sample client's `WLAN` interface received a campus `CERNET2 IPv6` address (redacted as `2001:db8:cernet::1`), and reverse `MTR -6` from the VPS measured **`133.0 ms / 0%`** loss. However, `Get-NetRoute -AddressFamily IPv6 -DestinationPrefix "::/0"` returned empty, preventing the client from initiating outbound IPv6 connections. Once the `::/0` default route is restored and VPS IPv6 listening is enabled, end-to-end comparative tests can be executed.

## 4. Evening Peak (`21:29 CST`) and Cross-Window Observations

- **VPS runtime status**: Inspection of `metrics.1.jsonl` and `metrics.2.jsonl` shows container `jp-proxy-mihomo-1` recorded `restarts=0` over the full 24-hour window with `load` between `0.01–0.70`. The certificate renewal timer `jp-proxy-renew.timer` (`23:27 CST`) does not restart the container when the certificate is not due for renewal.
- **Cross-window throughput variation**: Under the same original BBR baseline, `02:01 CST` (`v3-p0-17nodes.json`) achieved only `5.11 Mbps DL / 3.39 Mbps UL` with multiple direct-TCP timeouts, whereas `19:47 CST` (`v5-brutal-knee-8m.json`) reached `14–18 Mbps`.
- **2026-12-25 `21:29 CST` live capture** ([`v7-peak-41pct-loss-capture.json`](../../data/2026-12/v7-peak-41pct-loss-capture.json)):
  - Domestic segment `WLAN → 223.5.5.5`: `8/8` (`0%` loss), `avg = 8 ms` (rules out local Wi-Fi).
  - VPS direct egress to Cloudflare: `679.4 Mbps`, `load 0.01`, all `UDP` error counters `0` (rules out server bottleneck).
  - Cross-border IPv4 loss rose from afternoon `25%` to **`41%`** (`7/12`, `avg = 255 ms`). On reverse `MTR`, `CERNET` hop 6 reached `858.5 ms`, China Telecom showed `20–60%`, China Unicom `40–80%`, and China Mobile rose to `40%` loss.

Same-second protocol comparison (retaining original JSON node names):

| Dataset Node / Mode | Download (Mbps) | Upload (Mbps) | Notes |
| --- | --- | --- | --- |
| `ANYTLS-DIRECT` / `GRPC-DIRECT` | Timeout | Timeout | Direct TCP unresponsive |
| `HY2 BBR` | `9.60` | `10.23` | Standard BBR |
| `TUIC bbr_v2` | `6.72` | `7.96` | Default `bbr` |
| `TUIC bbr_meta_v1` | `8.09` | `18.94` | Upload `2.38×` vs. `bbr_v2` |
| `HY2 Brutal 150/180` | `23.57` | `24.56` | `ttfb 237 ms` |

Automated captures at `23:50 / 00:15 / 01:00 CST` remain pending to distinguish campus midnight policy changes from late-night cross-border return-path congestion.

## 5. Ingress VPS Reference Options (2026-12 Public Pricing, No Affiliate Links)

When the existing exit VPS has sufficient egress capacity (e.g., `703/948 Mbps`), a `1C/1G` optimized-route ingress VPS can be placed in front of it:

| Option | Reference Price | Notes |
| --- | --- | --- |
| AWS Lightsail Tokyo | `$5/month` / `$0.00672/h` | Hourly billing; test during `00:00–02:00` before deciding to keep or delete |
| GreenCloudVPS Tokyo | `$25/month` | Advertised three-carrier optimized routing (CN2 GIA / 9929 / CMIN2) |
| GoMami Tokyo | `$29/month` | Same as above |
| DMIT Tokyo | `$29.90/month` | Same as above |
| BandwagonHost Osaka/Tokyo | `$49.99–$89.99/month` | Same as above |
| Alibaba Cloud / Tencent Cloud International Lightweight `200M` | `¥25–¥39` | Officially labeled "BGP, not China-optimized"; do not use as an optimized ingress |

Test candidate providers via their Looking Glass during evening peak and after midnight before purchasing.

## 6. Errata and Measurement Limitations (2026-12-25 Review)

- **Reverse `MTR` and ICMP rate limiting** (#169, #172): Telecom/Unicom targets in Section 2 are out-of-region public reference IPs rather than the sample campus network's actual return path. Intermediate-hop `40%–80%` loss may reflect router control-plane ICMP rate limiting. The `133 ms / 0%` figure for `CERNET2 IPv6` is one-way reverse measurement subject to asymmetric BGPv6 routing and does not establish that bidirectional end-to-end RTT is halved.
- **Cause of missing IPv6 default route** (#173): Besides upstream omission, a missing `::/0` route can result from local firewall or TUN rules dropping ICMPv6 RA (Type 134) until the route ages out. Verify via packet capture with the proxy virtual interface both enabled and disabled.
- **Cross-window confounders and host metrics** (#170, #171, #176, #177): Section 4's comparison between `02:01 CST` (BBR) and `19:47 CST` (Brutal `8m`) confounds time of day with congestion control, and did not collect hypervisor `%st` CPU steal, `NET_RX` softirq drops, or continuous `1 Hz` dual-track probes (pre-established long-lived vs. newly opened short-lived connections) during `01:00–02:00`. At high loss (`p >= 0.25`), packet loss—not the `254 ms` propagation delay—is the primary bottleneck.
- **Hourly cloud tests and two-hop forwarding boundaries** (#174, #175): Hourly public-cloud instances may land in polluted IP pools or lightly loaded ECMP queues; test across multiple time windows and subnets. A front-end `1C/1G` ingress VPS should use kernel Layer-4 forwarding with MSS clamping to avoid double-encrypted encapsulation triggering MTU fragmentation and TCP-in-TCP retransmission resonance.

## References & Standards

- [1] Fang R., Wang X., Chen Y., Han G., Bao C., Li X. (Fudan University / Tsinghua University CERNET). *Speeding Up IPv4 Connections via IPv6 Infrastructure (iFudan6)*. ACM SIGCOMM Demo, 2021. [PDF](http://user.informatik.uni-goettingen.de/~ychen/papers/IVI-SIGCOMM21_demo.pdf) (Compares CERNET IPv4 vs. CERNET2 IPv6 inside campus networks; see [RFC 0015](rfc-0015-academic-research-dpi-qos.md) Section 5 for cross-border extrapolation boundaries.)
- [2] Zhou M., Sun Z., Wang X., Chen Y. (Fudan University). *Demo: Enhancing the Networking Performance of IPv6 IoT Devices Using Machine Learning and IVI*. ACM SenSys Demo, 2024. [DOI](https://doi.org/10.1145/3666025.3699408)
- [3] Zhuang S., Wang J. H., Wang J., Zhang P. (Tsinghua University / BUPT). *Understanding the latency to visit websites in China: an infrastructure perspective*. Computer Networks, 2020. [PDF](https://jessiehuiwang.github.io/files/2020CN_MeasureChina.pdf)
- [4] Almutairi S., Harfoush K., Viniotis Y. (NC State). *Server, Client, or Relay? Dual-Role Detection of Circumvention Relays*. FOCI, 2026. [PDF](https://www.petsymposium.org/foci/2026/foci-2026-0008.pdf)
- [5] Heitmann N., Niere N., Lange F. G., Somorovsky J. (Paderborn). *On Russia's Early Introduction of QUIC SNI Censorship*. FOCI, 2026. [PDF](https://www.petsymposium.org/foci/2026/foci-2026-0010.pdf) (Reference for cross-carrier throttling and evening-peak packet-loss heterogeneity.)
