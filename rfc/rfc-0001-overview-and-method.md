```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0001                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE (Living Document)
```

# RFC 0001: 中国校园网与跨境代理排障总纲及四路径测量规范

## Abstract

本系列文档（`cn-campus-net-rfc`）以类 [RFC Editor](https://www.rfc-editor.org/) 的体例，持续记录 2026 年 9 月至 12 月间在真实中国高校校园网与日本东京 VPS 环境下遇到的限速、丢包、卡顿、断流、握手超时、连接中毒与移动失联问题，并给出可复现的测试方法、对照原始数据、已上线配置模板与一键部署方案链接。

若你要直接搭建可复用的自建代理与订阅服务，请前往一键部署仓库：[**wohuishuo/personal-proxy-setup**](https://github.com/wohuishuo/personal-proxy-setup)。

## Status of This Memo

本文档为 **Best Current Practice (BCP 1)**，规定本系列所有后续 RFC 共用的路径分层口径、指标定义、脱敏准则与结论等级。任何未经同时间窗对照的测速数字均不得作为“提速”或“修复”依据。

## 1. 症状速查路由表（先对号入座）

| 你遇到的症状 | 最常见根因 | 对应 RFC | 直接解决动作 |
| --- | --- | --- | --- |
| 打开国内网站（微信/B站/淘宝/百度）很慢 | 规则太少，国内流量绕行海外 VPS | [RFC 0002](rfc-0002-campus-wifi-and-dns.md) | 扩充零依赖国内直连域名表 + `fake-ip-filter` |
| 校园网一直转圈、解析超时、DNS 失败 | 校园网封外部 UDP/53 或直连 `1.1.1.1:443` | [RFC 0002](rfc-0002-campus-wifi-and-dns.md) | `default-nameserver` 改用 `system` + 国内 IP-DoH |
| 网页“刚打开很慢、连上后还可以” | 直连 TCP 冷连 SYN/TLS 丢包触发 ~1s RTO | [RFC 0003](rfc-0003-protocols-and-chains.md) | 优先走 QUIC（HY2/TUIC），少走劣质直连 TCP |
| gRPC / 大文件小包通、大包卡死、连环超时 | `gun.go` 单连接中毒不驱逐 + 5s 握手截断 | [RFC 0004](rfc-0004-grpc-poisoning-fix.md) | `grpc-opts: {max-connections: 2, ping-interval: 15}` |
| 下载只有 3–9 Mbps，视频缓冲严重 | Hysteria2 服务端关 Brutal，BBR 丢包塌陷 | [RFC 0005](rfc-0005-hysteria2-brutal.md) | 服务端放开上限 + 客户端合理配置 Brutal `down/up` |
| 配置了快节点，但实际速度却掉了一半 | `url-test` 只看 0 字节 ping，误切慢速节点 | [RFC 0006](rfc-0006-routing-groups-trap.md) | 将快慢差异大的 QUIC 组改为 `fallback [HY2, TUIC]` |
| 手机换个公共 Wi-Fi 就完全上不了网 | 订阅只有 UDP/QUIC 节点，零 TCP 兜底 | [RFC 0006](rfc-0006-routing-groups-trap.md) | 增加 `JP-ANYTLS-DIRECT` 等独立直连 TCP 兜底 |
| 无论怎么调参数，延迟总卡在 250ms | VPS IPv4 回程经 NTT/163/4837 绕路丢包 | [RFC 0007](rfc-0007-vps-routing-and-ipv6.md) | 排查 IPv6 直连或更换/前置优化线路入口机 |
| 凌晨 00:00 后明显变卡、断流 | 校园网夜间策略变化或跨境公网拥塞 | [RFC 0007](rfc-0007-vps-routing-and-ipv6.md) | 先用抓拍脚本区分接入端与回程，切勿盲改 VPS |
| 远程改 VPS 配置一重启把自己踢下线 | SSH 经由正在重建的代理容器 | [RFC 0008](rfc-0008-safe-ops-and-deadman.md) | `systemd-run` 脱离 SSH 切换 + 180s 死人开关 |

## 2. 四路径分离测量模型

所有性能排查 MUST 严格拆开以下四条路径，严禁混为一谈：

```text
  [客户端网卡 WLAN] ── Path A (直连 domestic / 1.1.1.1) ───────────────> 目标
         │
         ├── Path D (直连 TCP/TLS 到 VPS 端口，不含代理协议) ──> [VPS]
         │                                                        │
         └── Path B (端到端 VPN: 代理核心 -> VPS -> 目标) ────────> 目标
                                                                  │
                                   Path C (VPS 直连目标出口) ─────┘
```

1. **Path A（客户端直连）**：识别本地 DNS/UDP/53 是否被封、国内是否本就畅通（2026-12 实测国内 `223.5.5.5:443` `5/5`、`82.89 ms`，直连 `1.1.1.1:443` `0/5`）。
2. **Path C（VPS 出口天花板）**：排除服务器自身瓶颈（2026-12 实测 `speed.cloudflare.com` IPv4 **`703.0 Mbps`**、IPv6 **`948.5 Mbps`**）。
3. **Path D（客户端↔VPS 裸传输）**：测纯 TCP/TLS 建连、ICMP/MTR 路由与丢包（2026-12 实测直连 `254 ms / 25%` 丢包）。
4. **Path B（端到端代理实测）**：必须使用隔离回环端口、`interface-name: WLAN` 绕开宿主机正在运行的 Clash Verge TUN，防止实验流量误走旧隧道。

## 3. 术语与统计口径规范

- **ICMP Ping ≠ HTTP 延迟**：不可测 ICMP 时记 `NA`；分别报告 `proxy_connect_ms`、`tls_ms`、`ttfb_ms`、`complete_ms`（固定总截止时间，并单列空闲超时）。
- **有效吞吐（Effective Goodput）** = `所有成功尝试的已确认字节总数 × 8 ÷ 所有尝试的总耗时之和`。**超时计入分母且贡献 0 字节**；绝不只拿最好一次或成功样本均值代表体验。
- **冷连 vs 热复用**：每次新开 TCP+TLS 隧道测冷启动（对应网页首开）；同一 TLS 隧道连续 keep-alive 测热复用（对应已连接流媒体）。
- **验证分级标签**：`NETWORK VERIFIED`（实网端到端）、`SOURCE VERIFIED`（源码行级核对）、`EMULATOR PARSED`（离线模拟器解析通过）、`SIMULATED`（隔离合成故障）、`NOT TESTED`（尚未实测）。

## 4. 脱敏与安全准则

本仓库所有公开 JSON 与配置模板均遵循：IPv4 文档地址采用 RFC 5737（`192.0.2.0/24`、`198.51.100.0/24`、`203.0.113.0/24`），IPv6 采用 RFC 3849（`2001:db8::/32`），域名采用 RFC 2606（`example.test`）。提交前 MUST 通过 `python3 scripts/verify_no_secrets.py`。

## 5. 原始数据引用

- 2026-09 基线：`data/2026-09/baseline.json`、`data/2026-09/directional.json`
- 2026-12 17 节点四路径基线：`data/2026-12/v3-p0-17nodes.json`

## 6. 方法论勘误与边界补充（2026-12-25 ACL 审稿复核）

- **有效吞吐右删失与快失败悖论（#187, #188）**：将超时样本贡献字节强制归零并在分母保留总超时时长，会导致指标在截止阈值 `T_max` 处非单调跳变，且比值估计量 `∑B_i / ∑T_i` 会使“快速重置报错”获得高于“静默超时”的虚高评分。后续实验应分层报告单轮速率 `(1/n)∑(B_i/T_i)`、已确认前缀字节数 `B_partial(T_max)` 及独立故障模式计数。
- **症状路由表前置门禁（#189）**：第 1 节速查表为单跳启发式映射；在执行切换 QUIC 或开启 Brutal 前，应先以双协议对照探针排除高 DNS 延迟与专项 UDP 限速，避免误入恶化闭环。
- **四路径隔离与计量边界（#190–#195）**：
  - 运营商可能按 TCP/UDP 与五元组分配独立监管队列，异步串行采样的 Path D/B 不可直接做线性减法归因；短握手探针亦无法触发大突发容量双速令牌桶（需用与 Path B 同字节规模的饱和流测 Path D）。
  - 绑定 `WLAN` 与回环端口不能完全消除宿主机后台代理 `HealthCheck` 对半双工无线空口的并发争用；实验期间应冻结非受测后台流量或剔除高背景噪声窗口。
  - 代理核心持久复用外层长隧道时，客户端侧“冷连”可能混杂“外层热隧道 + 内层新建连”，对比单流直连 TCP 时须显式销毁外层会话票据。
  - 上游 `tcpTracker.WriteBuffer`/`ReadBuffer` 存在预写记账与复用缓冲前缀重复计费问题（属上游实现局限），上行有效吞吐应以远端服务实际落盘并校验的字节数为准。
