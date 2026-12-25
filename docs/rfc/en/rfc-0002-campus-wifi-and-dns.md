```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0002                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE
```

# RFC 0002: China Campus Wi-Fi Characteristics, Anti-Stall DNS, and Zero-Dependency Routing Policy

## Abstract

This specification addresses outbound UDP/53 blocking on China university campus networks and domestic traffic detours caused by sparse proxy routing rules. It defines a Clash / Mihomo configuration combining domestic IP-DoH with embedded rules requiring zero remote dependencies. In the reference test environment, this approach eliminated startup stalls caused by failed remote rule fetches and reduced domestic `www.baidu.com` TTFB from `260 ms+` to `13.08 ms`.

## 1. Problem, Cause, and Direct Configuration

- **Problem**: Name resolution times out or stalls after joining campus Wi-Fi; domestic sites incur `260–500 ms` of extra latency; subscription updates or cold starts hang when remote `rule-providers` fail to fetch.
- **Cause**: The campus gateway blocks outbound plaintext UDP/53 and direct `1.1.1.1:443`; insufficient routing rule coverage sends domestic domains through an overseas proxy.
- **Direct Configuration** (for Mihomo / Clash Verge / FlClash; replace `PROXY` below with your proxy group name):

```yaml
unified-delay: true
tcp-concurrent: true
ipv6: false

dns:
  enable: true
  enhanced-mode: fake-ip
  fake-ip-range: 198.18.0.1/16
  cache-algorithm: lru
  prefer-h3: false
  respect-rules: true
  default-nameserver:
    - system
    - https://223.5.5.5/dns-query#DIRECT
    - https://223.6.6.6/dns-query#DIRECT
  proxy-server-nameserver:
    - system
    - https://223.5.5.5/dns-query#DIRECT
    - https://223.6.6.6/dns-query#DIRECT
  direct-nameserver:
    - https://223.5.5.5/dns-query#DIRECT
    - https://223.6.6.6/dns-query#DIRECT
  nameserver:
    - https://1.1.1.1/dns-query#PROXY
    - https://8.8.8.8/dns-query#PROXY
```

> Security hardening note: The published templates [`configs/desktop-v6-template.yaml`](../../configs/desktop-v6-template.yaml) and [`configs/mobile-v6-template.yaml`](../../configs/mobile-v6-template.yaml) further harden the baseline above (see Section 5). New configurations SHOULD prefer cross-ASN IP-DoH (`223.5.5.5` + `1.12.12.12`) and `store-fake-ip: true` from those templates, restricting `system` to `+.edu.cn`.

## 2. Campus Network DNS and Direct-Egress Measurements

Measured directly bound to the Windows `WLAN` interface (bypassing host TUN):

| Probe Target | Protocol / Port | Success Rate | p50 Latency | Finding |
| --- | --- | --- | --- | --- |
| Domestic public DNS `223.5.5.5:53` | UDP/53 | `0%` | Timeout | Campus network blocks outbound plaintext UDP/53 |
| Domestic IP-DoH `https://223.5.5.5/dns-query` | TCP/443 HTTPS | `5/5` (100%) | `82.89 ms` | Viable domestic resolver path bypassing UDP/53 blocking |
| Campus DHCP DNS (`192.0.2.53`, etc., placeholder) | Local UDP/53 | Available | — | Required for intranet domains and campus authentication |
| Direct `1.1.1.1:443` (`/generate_204`) | TCP/443 HTTPS | `0/5` (`0%`) | Timeout | Cannot be placed directly in `direct-nameserver` |
| Direct `node.example.test:2087` | TCP/2087 HTTPS | `5/5` (100%) | `1400.46 ms` | Cross-border direct handshake suffers high RTT and loss |
| Split-routed direct `www.baidu.com:443` | TCP/443 HTTPS | `1/1` | `13.08 ms` | Domestic access returns to normal with proper routing rules |

## 3. Classification of Rate-Limiting Mechanisms

Wireless controllers and gateways can enforce differentiated rate limits solely by authenticated user, SSID, VLAN, direction (uplink/downlink), and L4 protocol (TCP/UDP) (see `relay-lab/docs/campus-network.md`), without decrypting TLS. This alone can make QUIC faster than direct TCP on the same Wi-Fi network. Troubleshooting SHOULD distinguish three mechanisms:

- **Shaping**: Queues and smooths excess traffic; queuing delay increases once traffic exceeds the target rate.
- **Policing**: Immediately drops excess packets, triggering TCP retransmissions and `cwnd` collapse (in `ss -ti`, direct TCP dropped to `cwnd=1` with 367 retransmissions).
- **RF Contention and Shared Egress**: AP channel interference and peak-hour user contention can cause throughput to vary several-fold across time windows.

## 4. Zero-Remote-Dependency Split Routing and Results

Failed fetches of remote `rule-providers` frequently cause configuration update timeouts, DNS loops, or cold-start failures. For personal and mobile deployments, embedded rules are more reliable:

- Early slim subscription (21 rules): Most domestic domains detoured through the Japan proxy (adding `260–500 ms`).
- 104-rule zero-dependency embedded baseline (covering `.cn`, `.edu.cn`, `.gov.cn`, Tencent, Alibaba, ByteDance, Bilibili, NetEase, JD, Meituan, Zhihu, Xiaohongshu, Trip.com/Ctrip, 12306, Apple CN, Microsoft, and other high-frequency domains plus private CIDRs): Total resolution time `25–32 ms`, and `www.baidu.com` TTFB `13.08 ms` (see `cn_baidu_ttfb_ms` in `data/2026-12/v6-live-final-fallback.json`).

## 5. Configuration Security Hardening Errata

The published templates `configs/desktop-v6-template.yaml` and `configs/mobile-v6-template.yaml` have been updated to `111` embedded rules, fixing the following baseline issues:

- Removed plaintext `system` from `proxy-server-nameserver` and `default-nameserver`, replacing it with cross-ASN IP-DoH (`223.5.5.5` + `1.12.12.12`). Only `+.edu.cn` uses `system`.
- Changed `fake-ip-filter` to use `+.lan`, `+.local`, `+.home.arpa`, and `+.internal`, fully aligned with the domestic direct-routing domains.
- Enabled `store-fake-ip: true` and added a `198.18.0.0/15` anti-leak block rule.
- Added `100.64.0.0/10` CGNAT and IPv6 private direct-routing rules.
- Ordered rules by descending domain specificity so broad prefixes do not shadow subdomain policies.
- Removed overly broad direct domains or domains prone to session splitting: `microsoft.com`, `cm.steampowered.com`, `mzstatic.com`, `trip.com`.
- Added direct-routing rules for mobile OS captive-portal probe domains.

## 6. References

- `data/2026-12/v3-p0-17nodes.json` (raw Path A / Path D probes)
- `data/2026-12/v6-live-final-fallback.json` (end-to-end `cn_baidu_ttfb_ms` measurement)
- [`configs/desktop-v6-template.yaml`](../../configs/desktop-v6-template.yaml) · [`configs/mobile-v6-template.yaml`](../../configs/mobile-v6-template.yaml)
- [Cisco QoS Policing vs Shaping Overview](https://www.cisco.com/c/en/us/td/docs/routers/ios-xe/quality-of-service/quality-of-service/m_qos-plcshp-oview-0.html)

## References & Standards

- [1] Zhuang S., Wang J. H., Wang J., Zhang P. (Tsinghua University / BUPT). *Understanding the latency to visit websites in China: an infrastructure perspective*. Computer Networks, 2020. [PDF](https://jessiehuiwang.github.io/files/2020CN_MeasureChina.pdf) (DNS resolution is the single largest contributor to total domestic access latency.)
- [2] Li F., Choffnes D., Mislove A., Niaki A. A., Gill P. (Northeastern / UMass). *A large-scale analysis of deployed traffic differentiation practices*. ACM SIGCOMM, 2019. [PDF](https://www.khoury.northeastern.edu/home/amislove/publications/Differentiation-SIGCOMM.pdf) (Measurement basis for constant-rate and post-burst ISP traffic differentiation.)
- [3] For the full paper catalog, see [RFC 0015](rfc-0015-academic-research-dpi-qos.md).
- [4] Tahir A., Mittal R., Goyal P., Marinos I., Evans M. (UIUC / MSR). *Efficient Policy-Rich Rate Enforcement with Phantom Queues (BC-PQP)*. ACM SIGCOMM, 2024. [DOI](https://doi.org/10.1145/3651890.3672267) (Explains how burst parameters in campus or ISP policers affect throughput variance.)
- [5] Shmeis Z. et al. (EPFL / Northeastern / Google). *Localizing Traffic Differentiation (WeHeY)*. ACM IMC, 2023. [DOI](https://doi.org/10.1145/3618257.3624809)
