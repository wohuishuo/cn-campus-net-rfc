```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0012                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0012: Proxy Protocols and Congestion Control Technical Matrix

## Abstract

This document compares mainstream proxy protocols and QUIC/TCP congestion control algorithms as of `MetaCubeX/mihomo v1.19.36` (released 2026-12-24). It highlights documentation-versus-source discrepancies, random packet-loss thresholds, DPI/QoS boundaries, and selection rules.

## 1. Proxy and Transport Protocol Matrix

| Protocol / Transport | Core Mechanism | Underlying Transport | Loss Resilience | DPI / QoS Boundary | Mihomo `v1.19.x` Support | Known Limitations |
| --- | --- | --- | --- | --- | --- | --- |
| **VLESS + Vision + Reality** | Borrows a real TLS fingerprint; no self-issued certificate required | TCP | Medium (governed by TCP/OS congestion control) | High; unaffected by UDP QoS | Full | Missing empty-SNI mimicry on `<=v26.10.21`; large ClientHello truncation under high concurrency (`Xray-core#7306`) |
| **Hysteria2** (+ Salamander / Gecko / Port Hopping) | QUIC + RFC 9221 + Brutal/BBR; Salamander BLAKE2b obfuscation; Gecko handshake packet splitting | UDP/QUIC | High (Brutal holds constant rate up to 20% loss) | Resists QUIC SNI DPI and single-port QoS; does not bypass full UDP blocking or black holes | Full (Gecko `v1.19.26`) | 8× unit misconfiguration risk; opposite `ignore-client-bandwidth` semantics across cores; limited Gecko ecosystem compatibility |
| **TUIC v5** | QUIC v1 + BBR/CUBIC + native datagrams | UDP/QUIC | High (depends on congestion control algorithm) | Medium (no built-in obfuscation) | Full | `1280 B` Initial drops on campus networks (`mihomo#3662`); `reduce-rtt` can degrade throughput |
| **VLESS XHTTP (SplitHTTP)** | Split uplink/downlink HTTP; `packet-up`/`stream-up`/`stream-one`/`auto` + XMUX | TCP or H3 | Medium (H2 has HoL blocking; H3 avoids HoL) | High (traverses strict CDNs and asymmetric routing) | Full (XMUX `v1.19.23`) | No default XMUX (disabled unless configured); +1 RTT vs. Xray; must not be stacked with `smux` |
| **AnyTLS** | Session pooling + first `stop` packet padding/fragmentation against TLS-in-TLS | TCP (UDP via UoT v2) | Low–Medium (TCP) | Medium–High; unaffected by UDP QoS | Full (v2 `v1.19.4`) | No built-in HTTP fallback on listener; `padding-scheme` is server-side only; `min-idle-session` carries risk on Android |
| **Mieru (v3)** | XChaCha20-Poly1305 custom framing + contiguous port mux + `lowEntropy` shaping | TCP or UDP | TCP uses OS BBR; UDP source actually uses CUBIC | High (no TLS/QUIC wire signatures) | Full (through `v1.19.36`) | Hard ±4-minute clock-skew limit; docs claim UDP uses BBR, but `cubic.go` implements CUBIC (`#31`) |
| **ShadowQUIC** | QUIC + JLS certless SNI mimicry + Full Cone + 0-RTT | UDP/QUIC | High (BBR / private Brutal) | Resists active probing; no uTLS fingerprint | Full (`v1.19.29`) | Brutal is a Mihomo-private extension; upstream 0-RTT auth flaw; Go stdlib TLS fingerprint |
| **TrustTunnel** | AdGuard open-source HTTPS VPN; `CONNECT` + single `_udp2` stream | TCP(H2) / UDP(H3) | Weak on H2; Medium on H3 (UDP still has single-stream HoL) | High resistance to passive DPI; weak against inbound active probing | Full (`v1.19.21+`) | Inbound lacks fallback and returns `407`/`405` (`#3290`); `_udp2` lacks RFC 9221 unreliable datagrams |

## 2. Congestion Control Algorithm Comparison

| Algorithm | Core Mechanism | Random-Loss Behavior & Threshold | Shared-Link Fairness | Mihomo Status |
| --- | --- | --- | --- | --- |
| **NewReno** (RFC 9002) | Halves congestion window on loss (50%) | Usable at `<0.5%`; severe throughput collapse on high-BDP paths | Very high | TUIC / ShadowQUIC / TrustTunnel |
| **CUBIC** (RFC 9438) | Cubic function, `β=0.7` | Approx. `≤ 3 Mbps` at 100 ms RTT + `1%` loss | High (baseline) | Default for several protocols (including Mieru UDP) |
| **BBRv1** (2016) | Estimates `BtlBw` / `RTprop`, `1.25×` probing | ~`20%` loss threshold (`1.25×(1-p)≥1`) | Poor (crowds out CUBIC) | `bbr_meta_v1` (Mihomo-private identifier) / HY2 default BBR |
| **BBRv2 / BBRv3** (`draft-07`) | Explicit `LossThresh=2%` and ECN | `8×–17×` slower than BBRv1 at `>2%` loss (`COMSNETS'24`) | Substantially improved | `bbr3` limited to `mipstack` TUN stack |
| **Brutal** (Hysteria2) | Constant rate `R_target / ackRate`, 5 s window | `minAckRate=0.8` clamps gain to `1.25×`, sustaining rate up to 20% loss | Very poor (aggressively claims bandwidth) | Native HY2 / private in ShadowQUIC |

## 3. Scenario Selection Matrix

| Link Condition | Recommended Option | Notes |
| --- | --- | --- |
| Loss `≤ 1%`, stable path | CUBIC or BBRv1 / BBRv3 | Brutal is unnecessary. |
| Loss `1%–2%` | BBRv1 / BBRv3 | Below the `LossThresh=2%` backoff threshold. |
| Loss `2%–20%`, UDP reachable | Hysteria2 Brutal (target rate `≤` measured physical ceiling), then BBRv1 | Above `2%` loss, BBRv2/v3 backs off proactively and trails BBRv1. |
| Full UDP throttling / blocking / black hole | VLESS+Vision+Reality (TCP/443), AnyTLS, XHTTP (`packet-up` + explicit XMUX), or Mieru TCP | Obfuscation (Salamander/Gecko) and port hopping cannot bypass full UDP blocks. |

## 4. Primary References

- [RFC 9000](https://www.rfc-editor.org/rfc/rfc9000.html) · [RFC 9002](https://www.rfc-editor.org/rfc/rfc9002.html) · [RFC 9218](https://www.rfc-editor.org/rfc/rfc9218) · [RFC 9221](https://datatracker.ietf.org/doc/rfc9221/)
- [draft-ietf-ccwg-bbr-07](https://datatracker.ietf.org/doc/draft-ietf-ccwg-bbr-07/) · [COMSNETS'24 BBR Eval](https://www3.cs.stonybrook.edu/~arunab/econ/paper/comsnets24_bbr.pdf)
- [USENIX'25 GFW QUIC Censorship](https://gfw.report/publications/usenixsecurity25/en) · [PETS'26 QUICstep](https://gfw.report/publications/pets26a/en/)
- [MetaCubeX/mihomo Releases](https://github.com/MetaCubeX/mihomo/releases) · [enfein/mieru cubic.go](https://github.com/enfein/mieru/blob/main/pkg/congestion/cubic.go) · [apernet/hysteria brutal.go](https://github.com/apernet/hysteria/blob/master/core/internal/congestion/brutal/brutal.go)

## References & Standards

- [1] Abrol A., Mohan P. M., Truong-Huu T., Gurusamy M. (SIT / A*STAR). *BBR Congestion Control Algorithms: Evolution, Challenges and Future Directions*. ACM Computing Surveys, 2026. [DOI](https://doi.org/10.1145/3793537) (Survey of BBRv1/v2/v3 parameters and fairness.)
- [2] Ware R., Seshan S., Sherry J., Mukerjee M. K. (CMU / Nefeli). *Modeling BBR's Interactions with Loss-Based Congestion Control*. ACM IMC, 2019. [DOI](https://doi.org/10.1145/3355369.3355604) (Model showing a single BBRv1 flow captures ~40% of capacity under contention.)
- [3] Zeynali D. et al. (MPI / VU). *Promises and Potential of BBRv3*. PAM, 2024. [PDF](https://pam2024.cs.northwestern.edu/pdfs/paper-59.pdf)
- [4] Wang W. et al. (UMich / ETH Zürich). *Is Custom Congestion Control a Bad Idea for Circumvention Tools?* FOCI, 2025. [PDF](https://petsymposium.org/foci/2025/foci-2025-0001.pdf)
- [5] 李学兵, 陈阳, 周孟莹, 王新 (Li Xuebing, Chen Yang, Zhou Mengying, Wang Xin; Fudan University / Peng Cheng Laboratory). *互联网数据传输协议 QUIC 研究综述* (Survey of the QUIC Internet Transport Protocol). *计算机研究与发展* (Journal of Computer Research and Development), 2020. [PDF](https://mengyingzhou.github.io/research/Li_2020.pdf)
- [6] 张麟康, 程逸飞, 朱宇佳, 刘庆云 (Zhang Linkang, Cheng Yifei, Zhu Yujia, Liu Qingyun; IIE, CAS / UCAS). *QUIC 安全研究综述：协议、实现和生态* (Survey of QUIC Security: Protocol, Implementation, and Ecosystem). *通信学报* (Journal on Communications), 2025. [DOI](https://doi.org/10.11959/j.issn.1000-436x.2025210)
- [7] Lv L., Zhou P. (Shanghai University). *TrojanProbe: Fingerprinting Trojan tunnel implementations by actively probing crafted HTTP requests*. Computers & Security, 2025. [DOI](https://doi.org/10.1016/j.cose.2024.104147)
- [8] Lee S., Wang M., Jia W., Birge-Lee H., Wang L., Mittal P., Wu Q. (Princeton / GFW Report). *QUICstep: Evaluating connection migration based QUIC censorship circumvention*. PoPETs, 2026. [PDF](https://petsymposium.org/popets/2026/popets-2026-0014.pdf)
