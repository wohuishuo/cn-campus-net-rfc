```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0011                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE (Verified Upstream References)
```

# RFC 0011: 开源客户端与核心已知缺陷速查（Mihomo / Hysteria2 / Xray / sing-box / FlClash / Clash Mi）

## Abstract

本文汇总 2025–2026 年在 `MetaCubeX/mihomo`、`apernet/hysteria`（现 `HyNetworks/hysteria`）、`XTLS/Xray-core`、`SagerNet/sing-box`、`clash-verge-rev`、`FlClash` 与 `Clash Mi` 上游仓库中经源码、Issue 或 PR 确认的校园网与跨境高丢包高频缺陷及可落地规避措施。

## 1. Hysteria2 / TUIC / QUIC 已知缺陷

| 缺陷与编号 | 影响范围 | 已确认机制 | 可执行规避 |
| --- | --- | --- | --- |
| **1280 B QUIC Initial 静默丢包** (`mihomo#3441`, `mihomo#3662`) | 校园网 / PMTUD 缺失 | `metacubex/quic-go` 默认 `InitialPacketSize=1280`（IPv4 1308 B + DF 位），校园网丢弃 >1252 B 且不回 ICMP Frag Needed，导致握手 5s 超时（1200 B 3/3 成功）。 | 保持非 QUIC TCP 兜底（REALITY / AnyTLS）；等待或补丁将 `InitialPacketSize` 设为 RFC 9000 下限 `1200`。 |
| **`hopLoop` 跳端口后静默挂死** (`mihomo#3595`) | 移动/丢包网 + 端口跳跃 | 跳转新端口收到 2–3 包后静默无响应，无健康检查导致干等 30s QUIC 空闲超时。 | 慎配过短跳频，保留独立 TCP 兜底。 |
| **`ignore-client-bandwidth` 跨核心语义相反** (`mihomo#2792`) | Hysteria2 服务端配置 | 官方 `apernet/hysteria` 中 `true` 强制 BBR；`sing-box` 中 `true` 强制 Brutal；`mihomo` 同配 `up`/`down` 会返回 `404`（`BBR disabled by server`）。 | **绝不跨核心照抄配置**，按具体核心文档核对。 |
| **`up`/`down` 单位差 8 倍或 10^6 倍** (`bpsconv.go`, `mbps.go`) | Hysteria2 客户端/服务端 | `apernet/hysteria` 裸整数 = **字节/秒**；`mihomo` 裸整数 = **Mbps**，且 `MBps`（大 B）比 `Mbps`（小 b）高 **8 倍**。 | 一律显式写大写 **`Mbps`**（如 `down: "150 Mbps"`）。 |
| **Hysteria2 内建 BBR 抖动退化** (`hysteria#1180`) | 50 ms 抖动 + 10% 丢包 | 维护者 `@tobyxdd` 2025-10 确认当前 BBR 过激，10% 丢包下仅 700 kbps（Linux TCP BBR 达 8 Mbps）。 | 改用 Brutal（填实测值）或切 TCP 节点。 |
| **STUN/443 短 UDP 超时断语音** (`sing-box#4193`) | sing-box 入站语音/视频 | `sniff` 识别 STUN 后仅给 `10s` 超时（443 仅 `30s`），静默断开通话导致单通。 | `sniff` 后显式设 `udp_timeout: "120s"`。 |
| **TUIC 0-RTT 忽略 ECH / 重放风险** (`mihomo#3552`, `PR #3564`) | TUIC v5 `reduce-rtt` | 早期版本在 `DialEarly` 路径静默忽略 `ech-opts`，且存在重放风险。 | 除非单因素实测有利，默认保持 `reduce-rtt: false`。 |
| **TUIC `udp-relay-mode: native` 长流卡顿** (`sing-box#3558`) | 游戏 / HTTP/3 长连接 | QUIC DATAGRAM 丢包不重传；`udp-over-stream` 可避开但为扩展协议，官方 TUIC 服务端不支持。 | 按服务端实现与丢包场景选择。 |

## 2. TCP / TLS / 多路复用已知缺陷

| 缺陷与编号 | 影响范围 | 已确认机制 | 可执行规避 |
| --- | --- | --- | --- |
| **gRPC 死连接引发 DoH 堆积 OOM** (`mihomo#3273`) | `gun.go` + 代理 DoH | 无 `ping-interval` 时 `SendPingTimeout=0`，死流苦等 OS TCP 超时 15 分钟+；`dns/doh.go` 去除并发上限后 2,531 套接字堆积至 480 MiB。 | **必配 `grpc-opts.ping-interval: 15`**（本系列 `RFC 0004` 补丁另含 `gun-resilient-recovery: true` 供自编译核使用；原版未打补丁内核会忽略该字段）。 |
| **XHTTP 相比 Xray 多 +1 RTT 且无默认 XMUX** (`mihomo#2695`, `#3562`) | Mihomo XHTTP 客户端 | 同步等待 `200 OK`；不写 `reuse-settings` 完全禁用复用；冷启动突发无 single-flight 合并。 | 显式配置 `reuse-settings`，不要在 XHTTP 上再叠全局 `smux`（`#2669`）。 |
| **XHTTP 与 Chrome 线级指纹差异** (`Xray-core#7659`) | 严格 DPI | H2 `inflowMinRefresh` 导致每 8 KiB 发大量 43 B `WINDOW_UPDATE`；uTLS 关连接多发 19 B `close_notify`。 | 高敏感场景关注后续 Xray/mihomo 更新。 |
| **AnyTLS `min-idle-session: 0` 虚高延迟** (`sing-box#3113`) | 测速选路 | 设为 `0` 时每次 URLTest 都新开 TLS 会话。 | *注意*：在 `Android`（`mihomo#1891`）及我们 V7 实测中，盲设 `min-idle-session: 2` 会引发断流/失败，需按平台实测。 |
| **REALITY 空 SNI 与并发截断** (`Xray-core#7280`, `#7306`) | VLESS REALITY | `<= v26.10.21` 空 SNI 跳过握手后记录模仿；高并发拨号下 >1452 B ClientHello（chrome 1748 B）可能截断。 | 使用非空 SNI 并升级至修复版本（`REALITY#42`）。 |
| **ShadowTLS v3 + SS2022 `bad record MAC`** (`mihomo#2796`, `#2797`) | SS + ShadowTLS v3 | `sing-shadowtls` 偏移量及 HMAC 失败仍返回脏字节 Bug；`v1.19.29` 已修复相关读取超时问题。 | 升级核心或对比 v2/v3 兼容性。 |
| **`h2mux` + TCP Brutal 死循环** (`sing-box#4373`) | VLESS REALITY Vision | 锁定 `sessions[0]` 不检查可用性，反复报 `closed pipe`。 | 关闭客户端 TCP Brutal。 |

## 3. 核心路由组、TUN、DNS 与桌面/移动端缺陷

| 缺陷与编号 | 影响范围 | 已确认机制 | 可执行规避 |
| --- | --- | --- | --- |
| **`url-test` 死节点锁死 Bug** (`mihomo#1758`, `#3337`) | 所有 `url-test` 组 | `proxies[0]` 死掉时延迟记 `0`，`delay < minDelay(0)` 恒为假，导致无法切到存活节点！ | **改用分层 `fallback`**（本仓库 V6 模板实际采用纯分层 `fallback`，无裸 `url-test`；若在其他客户端使用 `url-test` 须外包 `fallback`）。 |
| **`unified-delay: true` 超时膨胀** (`mihomo#3612`) | `HEAD` 探针测速 | 服务端忽略二次 `HEAD` 时未重置起始时间，把 `4 ms` 记成满超时 `2000 ms`。 | 用 `https://` `generate_204` 探针，异常时对照关闭 `unified-delay`。 |
| **macOS `gVisor` 卡死新版 Chrome 直连** (`clash-verge-rev#8738`) | macOS + CVR/Mihomo | Edge/Chrome 直连 HTTPS `download 0 B` 超时。 | `tun.stack` 由 `gvisor` 改 **`mixed`**。 |
| **Linux `mixed`/`system` NAT 端口耗尽吃满 CPU** (`mihomo#3516`) | 高并发短连接 | 写锁下线性扫描 55,536 端口。 | 升级至含 `sing-tun#49` 修复版本。 |
| **Windows 双栈 IPv6 `WeakHostSend` 自环回** (`clash-verge-rev#6615`, `mihomo#3618`) | 校园网双栈/CERNET2 | 传递优化（`DoSvc`）启动 Teredo，6.3s 后自动把物理网卡 `WeakHostSend` 改回 `Enabled`，将 `DIRECT` IPv6 送进 TUN。 | 传递优化改 `Lan`、禁 Teredo、物理网卡禁用 `WeakHostSend`。 |
| **Android `FlClash` 切网断 UDP 与 `MTU 9000` 翻车** (`FlClash#3095`, `#2834`) | Android / HyperOS | 旧版 Wi-Fi↔移动切网不重绑 UDP 套接字；`v0.9.1/0.9.2` 硬编码 `tun0 MTU 9000` 导致大文件 0 B 超时。 | **FlClash 升级至 `>= v0.9.6`**，关注系统后台杀进程（HyperOS `#2076` / Flyme `#2245`）。 |
| **Clash Mi `redir-host` / iOS MTU 4064 / DNS 泄漏** (`clashmi#107`, `#535`, `#609`) | Android / iOS Clash Mi | `redir-host` 在安卓易失效；iOS `gVisor` MTU 4064 + IPv6 在联通 Wi-Fi 卡 `0 B`；默认 `fake-ip` 不保证零泄漏。 | 用 `fake-ip`，显式覆写 DNS 与顶层 `ipv6`；遇联通 Wi-Fi 异常先关 IPv6。 |
| **Chrome/B站 `fake-ip-range: 28.0.0.1/8` 弹窗与破图** (`clash-verge-rev#7564`) | CVR 2.5.2+ | `28.0.0.0/8` 非保留段；`fdfe:...` 被 Chrome 当局域网触发本地网络权限拦截。 | 用 `198.18.0.1/16` 与 `2001:2::/48`（或关闭 IPv6）。 |
| **校园网门户认证被 TUN/`fake-ip` 截胡** (`clash-verge-rev#7780`) | 未登录先开 TUN | 门户域名返回 Fake-IP 或走代理失败。 | 将门户域名与 `msftconnecttest.com` / `captive.apple.com` 加入 `fake-ip-filter` 与 `DIRECT`。 |

## 4. 高危客户端安全公告（务必升级）

- **CVE-2025-50505 / QVD-2025-20937**（[a0yami/CVE-2025-50505](https://github.com/a0yami/CVE-2025-50505), [clash-verge-rev#3583](https://github.com/clash-verge-rev/clash-verge-rev/issues/3583)）：旧版未鉴权本地控制端口可被恶意网页/DNS 重绑定利用造成 RCE/提权。**务必升级客户端、设置强 API `secret`，并在校园网关闭 `allow-lan`**。
- **Clash Party v2.0.3**（2026-09）：修复了恶意 `rule-providers` 命令注入漏洞（[安全公告](https://clashapp.org/zh-CN/clash-blog/clash-party-v2-0-3-rule-providers-command-injection-security-update.html)）。**不要导入不明来源的远程规则集或全局扩展 JS 脚本**。
