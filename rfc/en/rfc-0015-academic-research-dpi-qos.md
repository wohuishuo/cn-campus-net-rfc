```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0015                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE (Peer-Reviewed Bibliography)
```

# RFC 0015: Literature Survey on Encrypted Traffic Classification, QoS Throttling, and Congestion Control

## Abstract

This document surveys peer-reviewed studies published between 2019 and 2026 in major security/networking conferences and Chinese core journals. Entries are grouped into encrypted traffic classification and false-positive bounds, QUIC and active probing, campus/ISP throttling, and congestion control and PMTU, followed by a dedicated section recording extrapolation-bound errata.

This bibliography is intended solely for measurement analysis and fault localization. All DOIs, URLs, and quantitative figures are taken directly from paper metadata or public PDFs.

## 1. Encrypted Traffic Classification, DPI, and False-Positive Bounds

| Paper / Institution / Venue | Core Mechanism | Key Quantitative Findings | Limitations & False-Positive Bounds |
| --- | --- | --- | --- |
| **Xue et al.** (UMich / UMass / Merit), **USENIX Security '24** ([PDF](https://www.usenix.org/system/files/usenixsecurity24-xue-fingerprinting.pdf)) | Matches nested TLS (TLS-in-TLS) handshake packet lengths, directions, and RTT signatures | `>70%` TPR against standard SS/VMess/VLESS/Trojan in a 110M-flow deployment | Upper-bound FPR of `0.054%–0.613%`; under low base rates, false positives can still outnumber true hits; 2-way multiplexing reduces TPR by `>70%` |
| **Xue et al.** (UMich), **NDSS '25** ([PDF](https://www.ndss-symposium.org/wp-content/uploads/2025-966-paper.pdf)) | Cross-layer RTT gap (transport terminates at proxy, application is end-to-end) with SHT testing | `>70%` detection rate after aggregating multiple flows | Limited single-flow separability; degrades sharply under NDSS '26 timing perturbations |
| **Ali et al.** (QCRI / NUS), **NDSS '26** ([PDF](https://www.ndss-symposium.org/wp-content/uploads/2026-f2086-paper.pdf)) | Transformer flow-correlation model `CorrTransform` | `>92%` F1 and `<0.2%` FPR for residential proxy detection | Pure RTT methods drop from `99%` to `8%` recall under timing perturbation |
| **Almutairi et al.** (NC State), **FOCI '26** ([PDF](https://www.petsymposium.org/foci/2026/foci-2026-0008.pdf)) | Dual-role single-IP relay behavior (inbound server + outbound client) | `0.18%` FPR on WIDE 17 TB backbone trace | Recall is only `23.2%` (`96/414`); fails with split ingress/egress or CDN-fronted deployments |
| **Burgetová et al.** (Brno), **Ann. Telecomm. '25** ([DOI](https://doi.org/10.1007/s12243-025-01114-z)) | Compares JA3/JA3S vs. JA4/JA4S | JA3 loses precision under TLS extension randomization | JA4 is more stable, but collision clusters average 3 extra applications, increasing attribution ambiguity |
| **Wickramasinghe et al.** (UNSW / UCI), **IEEE S&P '25 SoK** ([arXiv](https://arxiv.org/abs/2503.20093)) | 348 feature-masking experiments on leading ML traffic classifiers | Most models rely on outdated datasets or leaked plaintext cues | Heavy overfitting; performance drops substantially on real TLS 1.3/ECH traffic |
| **Xie et al.** (Tsinghua University / Quancheng Lab), **USENIX Security '23** ([PDF](https://www.usenix.org/system/files/usenixsecurity23-xie.pdf)) | `Rosetta` TCP-aware traffic augmentation | TCP segmentation, retransmissions, and congestion break packet-length-sequence DL classifiers | Heterogeneous real networks require distribution-invariant representations |
| **Qing et al.** (Tsinghua University / Zhongguancun Lab), **NDSS '24 / ACM CCS '25** ([NDSS](https://www.ndss-symposium.org/ndss-paper/low-quality-training-data-only-a-robust-framework-for-detecting-encrypted-malicious-network-traffic), [CCS](https://dl.acm.org/doi/10.1145/3719027.3765073)) | `RAPIER` robust detection under noisy labels and dynamic distribution shift | Real enterprise F1 is `0.773`, below lab `>98%` | Concept drift and label noise constrain real-world deployment |
| **Lin et al.** (IIE, CAS / UCAS), **WWW '22** ([arXiv](https://arxiv.org/abs/2202.06335)) | `ET-BERT` raw-byte pretrained Transformer | `98.9%` F1 on ISCX-VPN / `97.4%` F1 on CSTNET-TLS 1.3 | Raw-byte features easily capture dataset shortcuts; lacks cross-domain drift validation |
| **Zhao et al.** (Shanghai Jiao Tong University), **AAAI '23** ([PDF](https://ojs.aaai.org/index.php/AAAI/article/download/25674/25446)) | `YaTC` masked autoencoder traffic-matrix Transformer | Reduces quadratic attention cost | Subsequent 2026 evaluations note sensitivity to test-time preprocessing such as IP zeroing (11–13 pp drop) |
| **Zhang et al.** (Tsinghua SIGS / Peng Cheng Lab / IIE, CAS), **WWW '23** ([DOI](https://doi.org/10.1145/3543507.3583227)) | `TFE-GNN` byte-level graph neural network | Improved accuracy on WWT/ISCX benchmarks | Open-world backbone FPR not established |
| **吕梦达等** (Lv Mengda et al.; Southeast University / Purple Mountain Laboratories / Zhejiang University), ***电子学报*** (*Acta Electronica Sinica*), **2026** ([DOI](https://doi.org/10.12263/DZXB.20251052)) | Survey of encrypted tunnel analysis and censorship | Consolidates five open problems | Concept drift, mux/QUIC migration breaking flow definitions, lab-to-field gap, interpretability, and base-rate fallacy |

## 2. QUIC Measurement, Fully Encrypted Traffic, and Active Probing

| Paper / Institution / Venue | Core Findings & Measurement Mechanism | Quantitative Bounds |
| --- | --- | --- |
| **Zohaib et al.** (UMass / GFW Report / Stanford / CU Boulder), **USENIX Security '25** *Best Paper HM* ([PDF](https://www.usenix.org/system/files/usenixsecurity25-zohaib.pdf)) | Documents SNI-based QUIC blocking starting April 2024: decrypts QUIC Initial packets and matches a domain list separate from TCP | Decryption imposes state and CPU ceilings, creating collateral-damage and amplification risks |
| **Lee et al.** (Princeton / GFW Report), **PoPETs '26** ([PDF](https://petsymposium.org/popets/2026/popets-2026-0014.pdf)) | `QUICstep` evaluates QUIC connection migration | ~`22%` of measured domains globally support QUIC, and only ~`13%` of those support connection migration |
| **Heitmann et al.** (Paderborn), **FOCI '26** ([PDF](https://www.petsymposium.org/foci/2026/foci-2026-0010.pdf)) | Reconstructs Russia TSPU timeline for QUIC SNI decryption, packet drops, and throttling (predating 2024-04) | Throttling thresholds vary substantially across ISPs |
| **Wu et al.** (GFW Report / CU Boulder / UMD), **USENIX Security '23** ([PDF](https://www.usenix.org/system/files/usenixsecurity23-wu-mingshi.pdf)) | Passive detection of fully encrypted TCP relies on at least 5 exemption heuristics (bit popcount `[3.4, 4.6]`, printable ASCII in first 6 bytes, etc.) | ~`0.6%` false-positive rate across 1.7B replayed campus connections; applied only to ~`26%` of connections to specific datacenters |
| **Alice et al.** (GFW Report / UMass), **ACM IMC '20** ([Link](https://gfw.report/publications/imc20/en/)) | First-packet length/entropy pre-filtering paired with 7 active probe types (replay/random) | Active probing bounds passive false positives and cost; blocking is non-deterministic (3 of 33 hosts blocked) |
| **Frolov et al.** (CU Boulder), **NDSS '20** ([PDF](https://www.ndss-symposium.org/wp-content/uploads/2020/02/23087-paper.pdf)) | Evaluates probe-resistant proxies on a 10 Gbps campus tap | Complete silence is itself anomalous (94% of normal servers reply); `MTProto` mimicry never timed out, causing `0.56%` false positives |
| **Lv & Zhou** (Shanghai University), **Computers & Security '25** ([DOI](https://doi.org/10.1016/j.cose.2024.104147)) | `TrojanProbe` targets HTTP parsing and timeout differences across 5 Trojan implementations | Depends on version-specific default configurations |
| **张麟康等** (Zhang Linkang et al.; IIE, CAS / UCAS), ***通信学报*** (*Journal on Communications*), **2025** ([DOI](https://doi.org/10.11959/j.issn.1000-436x.2025210)) | Taxonomy of 18 QUIC security categories (protocol, implementation, ecosystem) | Metadata such as CIDs, versions, and ports remains observable despite end-to-end encryption |

## 3. Campus / ISP Throttling, Anti-Tethering, and CERNET / CERNET2

| Paper / Institution / Venue | Core Mechanism | Troubleshooting Relevance |
| --- | --- | --- |
| **Li et al.** (Northeastern / UMass), **ACM SIGCOMM '19** ([PDF](https://www.khoury.northeastern.edu/home/amislove/publications/Differentiation-SIGCOMM.pdf)) | 1.04M Wehe replays identify fixed-rate throttling across 30 ISPs (commonly `1.5 Mbps`, 25 YouTube cases) and delayed post-burst throttling | Explains token-bucket policing where speed tests start fast and then clamp to a flat rate |
| **Shmeis et al.** (EPFL / Northeastern / Google), **ACM IMC '23** ([DOI](https://doi.org/10.1145/3618257.3624809)) | `WeHeY` localizes throttling to the responsible ISP (`89.8%–98.2%` localization across 4 ISPs) | Distinguishes shared per-user throttling from per-flow throttling; unreliable at `>20%` loss |
| **Shan et al.** (Xi'an Jiaotong / Central South / Tsinghua), **IEEE/ACM ToN '24** ([DOI](https://doi.org/10.1109/TNET.2023.3276410)) | `FairPolicer` analyzes fairness across heterogeneous congestion controllers under bufferless token-bucket policing | Explains BBR/QUIC starving standard CUBIC TCP flows under bufferless policers |
| **Tahir et al.** (UIUC / MSR), **ACM SIGCOMM '24** ([DOI](https://doi.org/10.1145/3651890.3672267)) | `BC-PQP` phantom-queue burst control (`7×` more efficient than buffered shaping) | Policer burst parameters directly shape sawtooth throughput measurements |
| **戴显龙等** (Dai Xianlong et al.; Southeast University / Purple Mountain Laboratories), ***北京航空航天大学学报*** (*Journal of Beijing University of Aeronautics and Astronautics*), **2023** ([DOI](https://doi.org/10.13700/j.bh.1001-5965.2021.0463)) | Tethering detection from TCP flow RTT distributions (`97.50%` tethering / `85.6%` overall accuracy) | Shows detection has shifted from spoofable IP `TTL`/`User-Agent` checks to timing features |
| **Zhuang et al.** (Tsinghua / BUPT), **Computer Networks '20** ([PDF](https://jessiehuiwang.github.io/files/2020CN_MeasureChina.pdf)) | Multi-vantage domestic measurement of 638,000 websites (including Beijing CERNET) | DNS resolution is the largest single latency contributor; congested legacy IXPs induce detours |
| **Fang et al.** (Fudan University / Tsinghua CERNET), **ACM SIGCOMM '21 Demo** ([PDF](http://user.informatik.uni-goettingen.de/~ychen/papers/IVI-SIGCOMM21_demo.pdf)) | `iFudan6` stateless dual-IVI comparing CERNET IPv4 vs. CERNET2 IPv6 | `99.94%` translation overhead `<0.04 ms`; CERNET2 (100 Gbps) exhibits lower latency and loss (compare [RFC 0007](rfc-0007-vps-routing-and-ipv6.md) `133ms/0%` vs. `254ms/25%`; see Section 5 `#207`) |
| **Zhou et al.** (Fudan University), **ACM SenSys '24 Demo** ([DOI](https://doi.org/10.1145/3666025.3699408)) | Adaptive dual-stack load balancing on the Fudan campus network | Aggregate dual-stack throughput rose from `393` to `764 Mbps` (`1.9×`); congestion failures fell `27%` |

## 4. Congestion Control, PMTU Black Holes, and Failure Detection

| Paper / Standard | Key Quantitative Finding | Document Cross-Reference & Bounds |
| --- | --- | --- |
| **Zeynali et al.** (MPI / VU), **PAM '24** *Best Paper* ([PDF](https://pam2024.cs.northwestern.edu/pdfs/paper-59.pdf)) | BBRv2/v3 enforces a `2%` loss threshold and favors longer RTTs; BBRv2 reduces retransmissions in shallow buffers but is conservative under high loss | Relates to [RFC 0014](rfc-0014-v7-mtu-tuic-bbrv1.md) uplink `bbr_meta_v1` beating `bbr` by `3.35×` (bounds in `#209`) |
| **Wang et al.** (UMich / ETH Zürich), **FOCI '25** ([PDF](https://petsymposium.org/foci/2025/foci-2025-0001.pdf)) | When a policer drops from `100` to `50 Mbps`, BBR converges downward while Hysteria/Brutal misclassifies policing as random loss and sends harder | Relates to [RFC 0009](rfc-0009-negative-results.md) NR-4 (avoid oversized Brutal targets) |
| **Binkle et al.** (Saarland / MPI / TU Wien), **ACM IMC '26** ([PDF](https://zirngibl.github.io/files/binkle2026pmtu.pdf)) | Across 76,700 RIPE Atlas paths, `20.6%` of access-edge paths fall below 1500 B, `18.5%` disagree with MSS inference, and IPv6 frequently drops to `1280 B` | Relates to [RFC 0014](rfc-0014-v7-mtu-tuic-bbrv1.md) and `mihomo#3441/#3662` (bounds in `#208`) |
| **Zhang et al.** (UMich / USC / UMN), **ACM WWW '24** ([arXiv](https://arxiv.org/abs/2310.09423)) | User-space QUIC/H3 trails kernel TCP/TLS/H2 by up to `45.2%` on high-speed links | At gigabit rates, slower QUIC may reflect user-space CPU overhead (bounds in `#212–#215`) |
| **Xiao et al.** (Peng Cheng Lab / Tsinghua SIGS), **Computer Networks '24** ([DOI](https://doi.org/10.1016/j.comnet.2024.110836)) | `Themis` passive screening with targeted active localization | `≥95.63%` precision with `87.41%` lower bandwidth overhead |
| **Hayashibara et al.** (JAIST), **IEEE SRDS '04** ([DOI](https://doi.org/10.1109/RELDIS.2004.1353004)) | `φ-accrual` continuous-suspicion failure detector | Theoretical basis for `patches/mihomo-phi-fallback.patch` (bounds in `#216`) |
| **IETF Standards** | [RFC 8899](https://www.rfc-editor.org/info/rfc8899) (DPLPMTUD) · [RFC 9000](https://www.rfc-editor.org/info/rfc9000) · [RFC 9002](https://www.rfc-editor.org/info/rfc9002) · [RFC 9218](https://www.rfc-editor.org/info/rfc9218) · [draft-ietf-ccwg-bbr-07](https://datatracker.ietf.org/doc/html/draft-ietf-ccwg-bbr) | Protocol and congestion-control parameter definitions |

## 5. Literature Extrapolation Bounds Erratum (2026-12-25 Review, `#207–#216`)

The papers cited above provide mechanistic context only and must not be extrapolated directly into single-link causal proof.

| ID | Extrapolation Risk | Actual Boundary |
| --- | --- | --- |
| `#207` | On-campus translation vs. cross-border routing | `iFudan6` (SIGCOMM '21 Demo) measures on-campus stateless dual-stack translation overhead (`<0.04 ms`), whereas cross-border paths are dominated by international BGP peering, and local default IPv6 routing has not yet been restored for end-to-end testing. |
| `#208` | Hard PMTU cutoff vs. smooth degradation | Binkle et al. (IMC '26) report the fraction of global access paths below 1500 B. A deterministic PMTU black hole creates a hard step drop rather than the smooth `1197→1250→1350` decline observed locally, which may confound byte-bucket accounting or small-sample noise (see [RFC 0014](rfc-0014-v7-mtu-tuic-bbrv1.md) `#081`). |
| `#209` | Kernel TCP vs. user-space `quic-go` | Zeynali et al. (PAM '24) evaluate Linux kernel TCP, whereas the tested system uses a user-space `quic-go` port, and forward data-packet loss was not measured separately from return ACK loss. |
| `#210` | Wehe invalid regime | `WeHeY` (IMC '23) loses attribution accuracy above `20%` loss; when bare cross-border baseline loss is already `25%–41%`, results cannot be blamed on local campus token-bucket shaping. |
| `#211` | Quantitative base-rate fallacy example | At `TPR=70%`, `FPR=0.613%`, and prior prevalence `π=0.1%`, Bayes posterior `PPV = 10.25%` (nearly nine in ten alerts are false positives). Without synchronized dual-endpoint captures, macro detection rates cannot establish single-flow root cause. |
| `#212–#215` | Scale and topology mismatches | User-space QUIC CPU-bottleneck findings at gigabit scale (WWW '24) do not apply to single-to-tens-of-Mbps window-limited regimes; in NR-4, both `150` and `250 Mbps` over-provisioned physical capacity by `4–7×` without sweeping across the matched-to-overload transition; single-socket multiplexed tunnels mask the inner multi-device TCP handshake RTT spread required for tethering detection; enabling ~100 Mbps Brutal still warrants monitoring concurrent domestic direct TCP flows on the same host (`FairPolicer`). |
| `#216` | Failure-detector distribution assumption | The stationary Gaussian assumption of classic `φ-accrual` (SRDS '04) allows single spikes on heavy-tailed bimodal cross-border RTTs to inflate `σ` and blunt detection sensitivity. |
