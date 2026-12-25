```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0011                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0011: Known Defects in Proxy Cores and Clients (Mihomo / Hysteria2 / Xray / sing-box / FlClash / Clash Mi)

## Abstract

This document summarizes defects confirmed in source code, Issues, or PRs between 2025 and 2026 across the upstream repositories `MetaCubeX/mihomo`, `apernet/hysteria` (now `HyNetworks/hysteria`), `XTLS/Xray-core`, `SagerNet/sing-box`, `clash-verge-rev`, `FlClash`, and `Clash Mi`. It records trigger conditions, underlying mechanisms, and mitigations on campus and high-loss links, along with published client security advisories.

## 1. Hysteria2 / TUIC / QUIC

| Defect & ID | Trigger / Scope | Confirmed Mechanism | Mitigation |
| --- | --- | --- | --- |
| Silent drop of 1280 B QUIC Initial (`mihomo#3441`, `mihomo#3662`) | Campus networks or missing PMTUD | `metacubex/quic-go` defaults to `InitialPacketSize=1280` (IPv4 1308 B + DF bit); when packets >1252 B are dropped without ICMP Frag Needed, the handshake times out after 5 s (1200 B succeeded 3/3 in testing). | Keep a non-QUIC TCP fallback (REALITY / AnyTLS); set `InitialPacketSize` to the RFC 9000 floor of `1200`. |
| Silent hang after `hopLoop` port hopping (`mihomo#3595`) | Mobile or lossy networks with port hopping | After hopping to a new port, no response arrives after 2–3 packets; the absence of a health check stalls traffic until the 30 s QUIC idle timeout. | Avoid overly short hop intervals and retain an independent TCP fallback. |
| Opposite `ignore-client-bandwidth` semantics across cores (`mihomo#2792`) | Hysteria2 server config | In upstream `apernet/hysteria`, `true` forces BBR; in `sing-box`, `true` forces Brutal; in `mihomo`, setting `up`/`down` simultaneously returns `404` (`BBR disabled by server`). | Verify against the target core documentation; do not reuse server configs across cores. |
| `up`/`down` unit mismatch by 8× or 10^6× (`bpsconv.go`, `mbps.go`) | Hysteria2 client and server | In `apernet/hysteria`, bare integers are bytes/second; in `mihomo`, bare integers are Mbps, and `MBps` is 8× `Mbps`. | Explicitly specify uppercase `Mbps` (e.g., `down: "150 Mbps"`). |
| Hysteria2 built-in BBR degradation under jitter (`hysteria#1180`) | 50 ms jitter plus 10% packet loss | Maintainer `@tobyxdd` confirmed in 2025-10 that the current BBR implementation is overly aggressive, reaching only 700 kbps at 10% loss (vs. 8 Mbps for Linux TCP BBR). | Switch to Brutal (with measured values) or fall back to a TCP node. |
| Short UDP timeout for STUN/443 (`sing-box#4193`) | `sing-box` inbound voice and video | After `sniff` detects STUN, only a `10s` timeout is assigned (`30s` for port 443), causing one-way audio or dropped calls. | Explicitly set `udp_timeout: "120s"` after `sniff`. |
| TUIC 0-RTT ignores ECH and carries replay risk (`mihomo#3552`, `PR #3564`) | TUIC v5 `reduce-rtt` | Earlier versions silently ignore `ech-opts` on the `DialEarly` path and expose replay risk. | Keep `reduce-rtt: false` by default unless single-factor testing shows a net benefit. |
| Stalls on long TUIC `udp-relay-mode: native` flows (`sing-box#3558`) | Games and long-lived HTTP/3 connections | Lost QUIC DATAGRAM frames are not retransmitted; `udp-over-stream` is a protocol extension not supported by the official TUIC server. | Select relay mode based on server implementation and link loss characteristics. |

## 2. TCP / TLS / Multiplexing

| Defect & ID | Trigger / Scope | Confirmed Mechanism | Mitigation |
| --- | --- | --- | --- |
| Dead gRPC connections trigger DoH pile-up OOM (`mihomo#3273`) | `gun.go` with proxied DoH | Without `ping-interval`, `SendPingTimeout=0`, so dead streams wait >15 minutes for OS TCP timeout; after `dns/doh.go` removed its concurrency cap, 2,531 sockets accumulated to 480 MiB. | Set `grpc-opts.ping-interval: 15`. See also [RFC 0004](rfc-0004-grpc-poisoning-fix.md) for the custom-build patch option `gun-resilient-recovery: true` (ignored by unmodified upstream cores). |
| XHTTP adds +1 RTT vs. Xray and lacks default XMUX (`mihomo#2695`, `#3562`, `#2669`) | Mihomo XHTTP client | Synchronously waits for `200 OK`; disables multiplexing entirely when `reuse-settings` is omitted; cold-start bursts lack single-flight coalescing. | Explicitly configure `reuse-settings`; do not layer global `smux` on top of XHTTP (`#2669`). |
| Wire-level fingerprint mismatch between XHTTP and Chrome (`Xray-core#7659`) | Strict DPI environments | H2 `inflowMinRefresh` emits a 43 B `WINDOW_UPDATE` every 8 KiB; uTLS emits an extra 19 B `close_notify` when closing connections. | Track future Xray and mihomo releases for alignment fixes. |
| AnyTLS `min-idle-session` risks (`sing-box#3113`, `mihomo#1891`) | Latency probing and Android clients | Setting `0` opens a new TLS session per URLTest, inflating measured latency; setting `2` triggers failures or drops on Android (`mihomo#1891`) and in some high-loss tests (see [RFC 0014](rfc-0014-v7-mtu-tuic-bbrv1.md)). | Decide based on platform and link testing; do not set `2` blindly. |
| REALITY empty SNI and concurrent truncation (`Xray-core#7280`, `#7306`, `REALITY#42`) | VLESS REALITY | `<= v26.10.21` skips post-handshake record mimicry on empty SNI; under high dial concurrency, ClientHello payloads >1452 B (chrome is 1748 B) may truncate. | Use a non-empty SNI and upgrade to a build containing `REALITY#42`. |
| ShadowTLS v3 + SS2022 `bad record MAC` (`mihomo#2796`, `#2797`) | SS + ShadowTLS v3 | `sing-shadowtls` offset handling returns dirty bytes on HMAC failure; `v1.19.29` fixes related read-timeout issues. | Upgrade the core or compare v2/v3 compatibility. |
| `h2mux` + TCP Brutal infinite loop (`sing-box#4373`) | VLESS REALITY Vision | Pins `sessions[0]` without liveness checks, repeatedly returning `closed pipe`. | Disable client-side TCP Brutal. |

## 3. Routing Groups, TUN, DNS, and Desktop/Mobile Clients

| Defect & ID | Trigger / Scope | Confirmed Mechanism | Mitigation |
| --- | --- | --- | --- |
| `url-test` dead-node lock-in (`mihomo#1758`, `#3337`) | All `url-test` groups | When `proxies[0]` is unreachable, its delay is recorded as `0`; `delay < minDelay(0)` is always false, preventing failover to live nodes. | Use tiered `fallback` groups; wrap any `url-test` inside a `fallback`. |
| `unified-delay: true` timeout inflation (`mihomo#3612`) | `HEAD` probe checks | When a server ignores the second `HEAD`, the start timestamp is not reset, inflating a `4 ms` RTT to the `2000 ms` timeout ceiling. | Use `https://` `generate_204` probes; toggle `unified-delay` off when diagnosing anomalies. |
| macOS `gVisor` blocks direct traffic from recent Chrome (`clash-verge-rev#8738`) | macOS + CVR/Mihomo | Direct HTTPS requests in Edge/Chrome time out with `download 0 B`. | Change `tun.stack` from `gvisor` to `mixed`. |
| Linux `mixed`/`system` NAT port exhaustion high CPU (`mihomo#3516`, `sing-tun#49`) | High-concurrency short connections | Linearly scans 55,536 ports while holding a write lock. | Upgrade to a version containing the `sing-tun#49` fix. |
| Windows dual-stack IPv6 `WeakHostSend` self-loop (`clash-verge-rev#6615`, `mihomo#3618`) | Dual-stack campus networks / CERNET2 | Delivery Optimization (`DoSvc`) starts Teredo and flips the physical NIC `WeakHostSend` back to `Enabled` after 6.3 s, routing `DIRECT` IPv6 back into TUN. | Set Delivery Optimization to `Lan`, disable Teredo, and disable `WeakHostSend` on the physical NIC. |
| Android `FlClash` UDP drop on handover and `MTU 9000` defect (`FlClash#3095`, `#2834`, `#2076`, `#2245`) | Android / HyperOS / Flyme | Older builds do not rebind UDP sockets on Wi-Fi/cellular handover; `v0.9.1/0.9.2` hard-code `tun0 MTU 9000`, causing large downloads to time out at `0 B`. | Upgrade to `>= v0.9.6` and review OS background-kill policies (HyperOS `#2076` / Flyme `#2245`). |
| Clash Mi `redir-host` / iOS MTU 4064 / DNS leak (`clashmi#107`, `#535`, `#609`) | Android / iOS Clash Mi | `redir-host` is unreliable on Android; iOS `gVisor` MTU 4064 + IPv6 stalls at `0 B` on China Unicom Wi-Fi; default `fake-ip` does not guarantee zero leaks. | Use `fake-ip`, explicitly override DNS and top-level `ipv6`; disable IPv6 first when testing China Unicom Wi-Fi stalls. |
| `fake-ip-range: 28.0.0.1/8` permission block and asset failures (`clash-verge-rev#7564`) | CVR 2.5.2+ | `28.0.0.0/8` is not a reserved range; Chrome classifies `fdfe:...` as LAN and triggers local-network permission prompts/blocks. | Change to `198.18.0.1/16` and `2001:2::/48` (or disable IPv6). |
| Campus captive portal intercepted by TUN/`fake-ip` (`clash-verge-rev#7780`) | Enabling TUN before portal login | Portal domains resolve to Fake-IP or fail when routed through a proxy. | Add portal domains plus `msftconnecttest.com` / `captive.apple.com` to `fake-ip-filter` and `DIRECT`. |

## 4. Client Security Advisories

| ID / Version | Impact & Risk | Remediation |
| --- | --- | --- |
| **CVE-2025-50505 / QVD-2025-20937** ([a0yami/CVE-2025-50505](https://github.com/a0yami/CVE-2025-50505), [clash-verge-rev#3583](https://github.com/clash-verge-rev/clash-verge-rev/issues/3583)) | Unauthenticated local control ports in older versions can be exploited via malicious web pages or DNS rebinding for RCE or privilege escalation. | Upgrade the client, configure a strong API `secret`, and disable `allow-lan` on public or campus networks. |
| **Clash Party v2.0.3** (2026-09, [Security Advisory](https://clashapp.org/zh-CN/clash-blog/clash-party-v2-0-3-rule-providers-command-injection-security-update.html)) | Patches a command-injection vulnerability triggered by malicious `rule-providers`. | Upgrade to the patched release; do not import unverified remote rule sets or global extension JS scripts. |

## References & Standards

- [1] Binkle J. et al. (Saarland / MPI / TU Wien). *The Internet's Path MTUs: How Big Can You Go?* ACM IMC, 2026. [PDF](https://zirngibl.github.io/files/binkle2026pmtu.pdf) (Context for `mihomo#3441/#3662` silent drops of 1280 B QUIC Initial packets on campus networks.)
- [2] Völker T., Tüxen M., Rathgeb E. P. (FH Münster / UDE). *The Search of the Path MTU with QUIC*. ACM CoNEXT EPIQ, 2021. [DOI](https://doi.org/10.1145/3488660.3493805) (Relationship between DPLPMTUD probe loss and RFC 9002 persistent congestion detection.)
- [3] Kunze I., Sander C., Wehrle K. (RWTH Aachen). *Does It Spin? On the Adoption and Use of QUIC's Spin Bit*. ACM IMC, 2023. [DOI](https://doi.org/10.1145/3618257.3624844) (Error bounds of passive QUIC RTT estimation.)
- [4] Mishra A., Leong B. (NUS). *Containing the Cambrian Explosion in QUIC Congestion Control*. ACM IMC, 2023. [PDF](https://www.comp.nus.edu.sg/~bleong/publications/imc2023-quic.pdf) (Implementation divergence across open-source QUIC stacks.)
