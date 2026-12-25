```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0013                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0013: Community Troubleshooting Reference, Overnight Disconnect Taxonomy, and Common Misconfigurations

## Abstract

This document compiles public technical community reports from 2025–2026 regarding proxy failures on Chinese campus networks and CERNET/CERNET2, categorizing overnight disconnect root causes, ISP routing traits, and common misconfigurations. It also discloses the public search-index visibility limits across social platforms.

## 1. Platform Search Visibility Disclosure

| Platform | Public Search Visibility | Actual Retrieval Outcome |
| --- | --- | --- |
| GitHub / V2EX / NodeSeek / Zhihu / CSDN / Cnblogs | High | Retrieved substantial verifiable Issues, PRs, campus control experiments, and technical postmortems. |
| Bilibili | Medium | Retrieved multiple videos, posts, and articles (`opus`, `BV`, `cv`) covering Clash Verge troubleshooting, DNS leaks, disabling Chrome QUIC, XHTTP, and Hy2 packet-loss mitigation for gaming. |
| Douyin | Very low (closed index) | Only a few generic keyword hits (system proxy vs. TUN, 23:00 cutoff, jitter concepts); no full parameter-tuning articles. |
| Xiaohongshu | Very low (closed index) | No direct long-form troubleshooting posts retrieved; primarily referenced indirectly via V2EX / GitHub Issues documenting fixes for Xiaohongshu media loading failures. |
| Kuaishou | Zero | No verifiable Kuaishou creator video IDs returned by public search. |

## 2. Five Root-Cause Categories for Overnight Disconnects and Slowdowns

| Category | Mechanism & Symptoms | Remediation |
| --- | --- | --- |
| 1. Scheduled campus cutoff | Mandatory shutdown windows such as 23:00–06:00 or 00:00–06:00. | Client tuning has no effect; switch to a 4G/5G hotspot. |
| 2. Portal session expiry kick (e.g., Srun) | Forced re-authentication around 01:00–02:00; captive-portal hijacks return HTTP `200` portal HTML instead of a `302` redirect. | Auto-login scripts must match response body signatures rather than checking only for `302`. |
| 3. Multi-device quota eviction | Accounts limited to 1–2 devices cause dorm routers, phones, and laptops to periodically kick each other offline. | Audit online sessions and consolidate behind one egress device. |
| 4. Switch DHCP snooping / binding fault | `udhcpc` receives no reply overnight. | Bounce the interface or reseat the Ethernet cable. |
| 5. Stale connection cache and evening congestion | After re-authentication, the proxy core holds stale connections until timeout, or China Telecom `163` / China Unicom `4837` packet loss rises during peak hours (see [RFC 0007](rfc-0007-vps-routing-and-ipv6.md)). | Flush active connections or switch to a less congested route. |

## 3. ISP and CERNET2 Routing Characteristics

| Network | Typical ASN / Hops | Routing Characteristics & Guidance |
| --- | --- | --- |
| China Telecom standard 163 | `AS4134` (`202.97`) | Heaviest evening-peak congestion; dual-stack Telecom users on CN2 GIA should pin IPv4 to avoid falling onto detoured IPv6 paths. |
| China Telecom CN2 GIA | `AS4809` (`59.43`) | High peak-hour stability at higher cost; watch for datacenter access-layer ECMP hashing into congested queues (often missed by single pings). |
| China Unicom AS4837 / AS9929 | `219.158` / `218.105` | 4837 has large capacity (`BBR+fq` recommended); 9929 approaches GIA stability during evening peak. |
| China Mobile CMI / CMIN2 | `AS58453` / `AS58807` | Strong direct Asia-Pacific paths; in some provinces IPv4 UDP black-holes during evening peak while IPv6 UDP remains reachable (NodeSeek 2026-12 report). |
| CERNET / CERNET2 | `AS4538` / `AS23910` | IPv6 commonly exits via Tsinghua to `HKIX-CNGI-BJIX` directly to Hong Kong; Android lacks DHCPv6, so when prefixed RAs are issued, avoid `DROP` rules that trigger 7–8 second stalls; multiple universities deployed `/16` egress blacklists in 2026. |

## 4. Common Misconfigurations and High-Risk Settings

| Common Misconfiguration | Risk & Failure Mode | Recommended Practice |
| --- | --- | --- |
| Enabling `skip-cert-verify: true` globally | Exposes traffic on shared campus Wi-Fi to MITM and credential theft, while masking expired certificates or bad SNI values. | Verify system clock, domain, and SNI; keep `skip-cert-verify: false`. |
| Blindly setting Hysteria2 `up: 500 mbps / down: 1000 mbps` | Brutal paces at the target rate multiplied by loss compensation; tests pushed a 100 Mbps link to `85.1 Mbps` at `10.06×` packet volume, risking UDP throttling or blocking. | Leave unset to use BBR when capacity is unknown; set conservative values strictly from measurement. |
| Permanently disabling Windows Firewall / antivirus | Leaves the host exposed on untrusted dormitory LANs. | Verify official SHA-256 checksums and allow only `Clash-verge.exe` and `verge-mihomo.exe`. |
| Enabling System Proxy, TUN, and browser proxy extensions together | Causes double-proxying, loopback errors, and added latency. | Use one takeover mode at a time (System Proxy for browsers, TUN for CLI/games). |
| Setting MTU to `9000` on PPPoE / Wi-Fi / tunnels | Public paths typically carry only 1492–1500 B; oversized frames are silently dropped at L2. | Measure with `ping -M do -s`; if small packets pass and large transfers stall, test lowering to `1400`. |
| Running unverified modified BBR scripts or legacy `sysctl` tweaks | `tcp_tw_recycle` has been removed from modern kernels; disabling `timestamps`/`sack` degrades BBR estimation and increases retransmissions. | Use distribution mainline `BBR + fq` and confirm the active qdisc on the NIC. |
| Assuming `fake-ip` eliminates all DNS leaks | `GEOIP`/`IP-CIDR` rules without `no-resolve` still trigger local DNS resolution. | Configure `nameserver-policy`, `respect-rules: true`, and `no-resolve`; confirm via core logs. |
| Piping `curl -kfsSl ... | sh` or running unknown remote JS scripts | `-k` disables TLS verification while executing untrusted code; past CVEs include malicious `rule-providers` RCE (CFW / Clash Party v2.0.3). | Fetch only from trusted official repositories and never use `-k`. |
| Blaming all YouTube buffering on DNS, or assuming TUIC `quic` mode is TCP | YouTube buffering frequently correlates with Chrome QUIC throttling (community reports suggest testing `#enable-quic` disabled); TUIC `quic` mode still runs over UDP. | Run a 4G/5G hotspot A/B test first to separate UDP throttling from DNS issues. |

## 5. Key Sources

- Campus network control tests: [`ysunetlogin_openwrt` CAMPUS_PROXY_DIAGNOSIS.md](https://github.com/2667741708/ysunetlogin_openwrt/blob/main/docs/experiments/CAMPUS_PROXY_DIAGNOSIS.md) · [`OpenNetCN/freego` troubleshooting.md](https://github.com/OpenNetCN/freego/blob/main/troubleshooting.md)
- Bilibili indexed items: `opus/1041268267818156052`, `opus/1106037027465330692`, `read/cv33374150` (Chrome QUIC), `read/cv52502751` (FlClash fake-ip), `video/BV1DyjezMECM` (CVE notice), `video/BV1FPvrBvE5E` (Hy2 loss)
- Community test reports: [NodeSeek post-1087985-1](https://www.nodeseek.com/post-1087985-1) · [NodeSeek post-1132913-1](https://www.nodeseek.com/post-1132913-1) · [bufanche.com DNS leak test](https://bufanche.com/guides/dns-leak-clash-test) · [bufanche.com Brutal overshoot](https://bufanche.com/protocols/port-hopping-brutal)

## References & Standards

- [1] 戴显龙, 程光, 陆广垠, 金斌磊 (Dai Xianlong, Cheng Guang, Lu Guangyin, Jin Binlei; Southeast University / Purple Mountain Laboratories). *基于 TCP 流 RTT 测量的 Tethering 行为检测架构* (Tethering Behavior Detection Architecture Based on TCP Flow RTT Measurement). *北京航空航天大学学报* (Journal of Beijing University of Aeronautics and Astronautics), 2023. [DOI](https://doi.org/10.13700/j.bh.1001-5965.2021.0463) (Shows campus anti-tethering detection has moved toward TCP RTT timing features rather than solely inspecting TTL or User-Agent.)
- [2] Wu M., Sippe J., Sivakumar D., Burg J., Bock K., Levin D., Anderson P., Wang X., Houmansadr A., Wustrow E. (GFW Report / CU Boulder / UMD / UMass). *How the Great Firewall of China Detects and Blocks Fully Encrypted Traffic*. USENIX Security, 2023. [PDF](https://www.usenix.org/system/files/usenixsecurity23-wu-mingshi.pdf) (Passive exemption heuristics and ~0.6% false-positive rate across 1.7 billion replayed campus connections.)
- [3] 吕梦达, 胡晓艳, 卢俊羲, 李清昀, 吴桦, 袁亚丽, 张帆 (Lv Mengda, Hu Xiaoyan, Lu Junxi, Li Qingyun, Wu Hua, Yuan Yali, Zhang Fan; Southeast University / Purple Mountain Laboratories / Zhejiang University). *加密隧道审查规避技术及流量分析研究综述* (Survey of Encrypted Tunnel Censorship Circumvention and Traffic Analysis). *电子学报* (Acta Electronica Sinica), 2026. [DOI](https://doi.org/10.12263/DZXB.20251052)
- [4] Elmenhorst K., Schütz B., Aschenbruck N., Basso S. (Osnabrück / OONI). *Web censorship measurements of HTTP/3 over QUIC*. ACM IMC, 2021. [DOI](https://doi.org/10.1145/3487552.3487836)
- [5] Alice, Bob, Carol, Beznazwy J., Houmansadr A. (GFW Report / UMass). *How China Detects and Blocks Shadowsocks*. ACM IMC, 2020. [Link](https://gfw.report/publications/imc20/en/)
