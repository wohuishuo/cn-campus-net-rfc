```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0011                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0011: 代理核心与客户端已知缺陷参考（Mihomo / Hysteria2 / Xray / sing-box / FlClash / Clash Mi）

## Abstract

本文件汇总 2025–2026 年间在 `MetaCubeX/mihomo`、`apernet/hysteria`（现 `HyNetworks/hysteria`）、`XTLS/Xray-core`、`SagerNet/sing-box`、`clash-verge-rev`、`FlClash` 与 `Clash Mi` 上游仓库中经源码、Issue 或 PR 确认的缺陷条目。内容涵盖校园网与高丢包链路上的触发条件、底层机制、规避措施与已公开客户端安全公告。

## 1. Hysteria2 / TUIC / QUIC

| 缺陷与编号 | 触发条件 / 影响范围 | 已确认机制 | 规避措施 |
| --- | --- | --- | --- |
| 1280 B QUIC Initial 静默丢包（`mihomo#3441`, `mihomo#3662`） | 校园网或 PMTUD 缺失 | `metacubex/quic-go` 默认 `InitialPacketSize=1280`（IPv4 1308 B + DF 位）；丢弃 >1252 B 且不回 ICMP Frag Needed 时握手 5 s 超时（1200 B 实测 3/3 成功）。 | 保留非 QUIC TCP 兜底（REALITY / AnyTLS）；将 `InitialPacketSize` 设为 RFC 9000 下限 `1200`。 |
| `hopLoop` 跳端口后静默挂死（`mihomo#3595`） | 移动或丢包网络叠加端口跳跃 | 跳转新端口收到 2–3 包后无响应，缺少健康检查导致等待 30 s QUIC 空闲超时。 | 避免过短跳频，保留独立 TCP 兜底。 |
| `ignore-client-bandwidth` 跨核心语义相反（`mihomo#2792`） | Hysteria2 服务端配置 | 官方 `apernet/hysteria` 中 `true` 强制 BBR；`sing-box` 中 `true` 强制 Brutal；`mihomo` 同配 `up`/`down` 返回 `404`（`BBR disabled by server`）。 | 按目标核心文档核对，不跨核心复用配置。 |
| `up`/`down` 单位差 8 倍或 10^6 倍（`bpsconv.go`, `mbps.go`） | Hysteria2 客户端与服务端 | `apernet/hysteria` 裸整数为字节/秒；`mihomo` 裸整数为 Mbps，且 `MBps` 为 `Mbps` 的 8 倍。 | 显式填写大写 `Mbps`（如 `down: "150 Mbps"`）。 |
| Hysteria2 内建 BBR 抖动退化（`hysteria#1180`） | 50 ms 抖动叠加 10% 丢包 | 维护者 `@tobyxdd` 于 2025-10 确认当前 BBR 偏激进，10% 丢包下仅 700 kbps（Linux TCP BBR 为 8 Mbps）。 | 改用 Brutal（填实测值）或切换 TCP 节点。 |
| STUN/443 短 UDP 超时（`sing-box#4193`） | `sing-box` 入站语音与视频 | `sniff` 识别 STUN 后仅给 `10s` 超时（443 为 `30s`），造成通话单通或断开。 | 在 `sniff` 后显式设置 `udp_timeout: "120s"`。 |
| TUIC 0-RTT 忽略 ECH 与重放风险（`mihomo#3552`, `PR #3564`） | TUIC v5 `reduce-rtt` | 早期版本在 `DialEarly` 路径静默忽略 `ech-opts`，并存在重放风险。 | 除非单因素测试确认有利，默认保持 `reduce-rtt: false`。 |
| TUIC `udp-relay-mode: native` 长流卡顿（`sing-box#3558`） | 游戏与 HTTP/3 长连接 | QUIC DATAGRAM 丢包不重传；`udp-over-stream` 属扩展协议，官方 TUIC 服务端不支持。 | 按服务端实现与链路丢包特征选择模式。 |

## 2. TCP / TLS / 多路复用

| 缺陷与编号 | 触发条件 / 影响范围 | 已确认机制 | 规避措施 |
| --- | --- | --- | --- |
| gRPC 死连接引发 DoH 堆积 OOM（`mihomo#3273`） | `gun.go` 与代理 DoH | 无 `ping-interval` 时 `SendPingTimeout=0`，死流等待 OS TCP 超时 15 分钟以上；`dns/doh.go` 去除并发上限后 2,531 套接字堆积至 480 MiB。 | 配置 `grpc-opts.ping-interval: 15`。另见 [RFC 0004](rfc-0004-grpc-poisoning-fix.md) 的自编译补丁字段 `gun-resilient-recovery: true`（原版内核忽略该字段）。 |
| XHTTP 较 Xray 多 +1 RTT 且无默认 XMUX（`mihomo#2695`, `#3562`, `#2669`） | Mihomo XHTTP 客户端 | 同步等待 `200 OK`；未配置 `reuse-settings` 时完全禁用复用；冷启动突发无 single-flight 合并。 | 显式配置 `reuse-settings`，不要在 XHTTP 上叠加全局 `smux`（`#2669`）。 |
| XHTTP 与 Chrome 线级指纹差异（`Xray-core#7659`） | 严格 DPI 环境 | H2 `inflowMinRefresh` 导致每 8 KiB 发送 43 B `WINDOW_UPDATE`；uTLS 关连接时多发 19 B `close_notify`。 | 关注 Xray 与 mihomo 后续版本更新。 |
| AnyTLS `min-idle-session` 风险（`sing-box#3113`, `mihomo#1891`） | 测速选路与 Android 端 | 设为 `0` 时每次 URLTest 新开 TLS 会话导致延迟偏高；在 Android（`mihomo#1891`）及部分高丢包实测中设为 `2` 会引发失败或断流（参见 [RFC 0014](rfc-0014-v7-mtu-tuic-bbrv1.md)）。 | 按平台与链路实测决定，不盲目设为 `2`。 |
| REALITY 空 SNI 与并发截断（`Xray-core#7280`, `#7306`, `REALITY#42`） | VLESS REALITY | `<= v26.10.21` 空 SNI 跳过握手后记录模仿；高并发拨号下 >1452 B ClientHello（chrome 1748 B）可能截断。 | 使用非空 SNI 并升级至包含 `REALITY#42` 的修复版本。 |
| ShadowTLS v3 + SS2022 `bad record MAC`（`mihomo#2796`, `#2797`） | SS + ShadowTLS v3 | `sing-shadowtls` 偏移量及 HMAC 失败时仍返回脏字节；`v1.19.29` 修复相关读取超时问题。 | 升级核心或对比 v2/v3 兼容性。 |
| `h2mux` + TCP Brutal 死循环（`sing-box#4373`） | VLESS REALITY Vision | 锁定 `sessions[0]` 且不检查可用性，持续报 `closed pipe`。 | 关闭客户端 TCP Brutal。 |

## 3. 路由组、TUN、DNS 与桌面/移动端

| 缺陷与编号 | 触发条件 / 影响范围 | 已确认机制 | 规避措施 |
| --- | --- | --- | --- |
| `url-test` 死节点锁死（`mihomo#1758`, `#3337`） | 所有 `url-test` 组 | `proxies[0]` 不可达时延迟记为 `0`，`delay < minDelay(0)` 恒为假，无法切往存活节点。 | 采用分层 `fallback`；使用 `url-test` 时须外包 `fallback`。 |
| `unified-delay: true` 超时膨胀（`mihomo#3612`） | `HEAD` 探针测速 | 服务端忽略二次 `HEAD` 时未重置起始时间，将 `4 ms` 记为超时上限 `2000 ms`。 | 使用 `https://` `generate_204` 探针，异常时对照关闭 `unified-delay`。 |
| macOS `gVisor` 阻塞新版 Chrome 直连（`clash-verge-rev#8738`） | macOS + CVR/Mihomo | Edge/Chrome 直连 HTTPS 出现 `download 0 B` 超时。 | 将 `tun.stack` 从 `gvisor` 改为 `mixed`。 |
| Linux `mixed`/`system` NAT 端口耗尽高 CPU（`mihomo#3516`, `sing-tun#49`） | 高并发短连接 | 写锁下线性扫描 55,536 个端口。 | 升级至包含 `sing-tun#49` 修复的版本。 |
| Windows 双栈 IPv6 `WeakHostSend` 自环回（`clash-verge-rev#6615`, `mihomo#3618`） | 校园网双栈 / CERNET2 | 传递优化（`DoSvc`）启动 Teredo，6.3 s 后将物理网卡 `WeakHostSend` 改回 `Enabled`，将 `DIRECT` IPv6 送入 TUN。 | 传递优化改 `Lan`、禁用 Teredo、物理网卡禁用 `WeakHostSend`。 |
| Android `FlClash` 切网断 UDP 与 `MTU 9000` 异常（`FlClash#3095`, `#2834`, `#2076`, `#2245`） | Android / HyperOS / Flyme | 旧版 Wi-Fi 与移动网络切换不重绑 UDP 套接字；`v0.9.1/0.9.2` 硬编码 `tun0 MTU 9000` 造成大文件 `0 B` 超时。 | 升级至 `>= v0.9.6`，并排查系统后台杀进程策略（HyperOS `#2076` / Flyme `#2245`）。 |
| Clash Mi `redir-host` / iOS MTU 4064 / DNS 泄漏（`clashmi#107`, `#535`, `#609`） | Android / iOS Clash Mi | `redir-host` 在 Android 易失效；iOS `gVisor` MTU 4064 + IPv6 在联通 Wi-Fi 卡 `0 B`；默认 `fake-ip` 不保证零泄漏。 | 使用 `fake-ip`，显式覆写 DNS 与顶层 `ipv6`；遇联通 Wi-Fi 异常时先关闭 IPv6。 |
| `fake-ip-range: 28.0.0.1/8` 权限拦截与资源失败（`clash-verge-rev#7564`） | CVR 2.5.2+ | `28.0.0.0/8` 非保留地址段；`fdfe:...` 被 Chrome 识别为局域网并触发本地网络权限拦截。 | 改为 `198.18.0.1/16` 与 `2001:2::/48`（或关闭 IPv6）。 |
| 校园网门户认证被 TUN/`fake-ip` 拦截（`clash-verge-rev#7780`） | 未登录认证前开启 TUN | 门户域名返回 Fake-IP 或走代理失败。 | 将门户域名与 `msftconnecttest.com` / `captive.apple.com` 加入 `fake-ip-filter` 与 `DIRECT`。 |

## 4. 客户端安全公告

| 编号 / 版本 | 影响与风险 | 处置措施 |
| --- | --- | --- |
| **CVE-2025-50505 / QVD-2025-20937**（[a0yami/CVE-2025-50505](https://github.com/a0yami/CVE-2025-50505), [clash-verge-rev#3583](https://github.com/clash-verge-rev/clash-verge-rev/issues/3583)） | 旧版未鉴权本地控制端口可被恶意网页或 DNS 重绑定利用，导致 RCE 或提权。 | 升级客户端，配置强 API `secret`，在公共或校园网中关闭 `allow-lan`。 |
| **Clash Party v2.0.3**（2026-09，[安全公告](https://clashapp.org/zh-CN/clash-blog/clash-party-v2-0-3-rule-providers-command-injection-security-update.html)） | 修复恶意 `rule-providers` 触发的命令注入漏洞。 | 升级至修复版本，不导入未核验的远程规则集或全局扩展 JS 脚本。 |

## 相关论文与标准

- [1] Binkle J. et al.（Saarland / MPI / TU Wien）. *The Internet's Path MTUs: How Big Can You Go?* ACM IMC, 2026. [PDF](https://zirngibl.github.io/files/binkle2026pmtu.pdf)（对应 `mihomo#3441/#3662` 校园网 1280 B QUIC Initial 静默丢包。）
- [2] Völker T., Tüxen M., Rathgeb E. P.（FH Münster / UDE）. *The Search of the Path MTU with QUIC*. ACM CoNEXT EPIQ, 2021. [DOI](https://doi.org/10.1145/3488660.3493805)（DPLPMTUD 探测丢包与 RFC 9002 持续拥塞判断的关系。）
- [3] Kunze I., Sander C., Wehrle K.（RWTH Aachen）. *Does It Spin? On the Adoption and Use of QUIC's Spin Bit*. ACM IMC, 2023. [DOI](https://doi.org/10.1145/3618257.3624844)（QUIC 被动 RTT 估计偏差边界。）
- [4] Mishra A., Leong B.（NUS）. *Containing the Cambrian Explosion in QUIC Congestion Control*. ACM IMC, 2023. [PDF](https://www.comp.nus.edu.sg/~bleong/publications/imc2023-quic.pdf)（不同开源 QUIC 栈实现差异。）
