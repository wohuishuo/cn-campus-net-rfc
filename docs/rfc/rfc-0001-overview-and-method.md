```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0001                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE
```

# RFC 0001: 中国校园网与跨境代理排障总纲及四路径测量规范

## Abstract

本规范定义中国高校校园网与高丢包跨境代理场景下的通用排障流程、四路径分离测量模型、统计口径及脱敏规则。本文适用于使用 Clash / Mihomo / FlClash / Clash Mi 的通用部署，可结合 [personal-proxy-setup](https://github.com/wohuishuo/personal-proxy-setup) 构建基准环境。

## 1. 快速定位与直接动作

在调整任何代理参数前，先按以下流程分离问题层：

1. 直接用宿主机物理网卡（绕开 TUN/代理）测试国内 IP-DoH 与直连站点（Path A）。
2. 在 VPS 上直接测试公网出口速度（Path C）。
3. 从客户端直连 VPS 端口测试 RTT 与丢包率（Path D）。
4. 使用独立回环端口与 `interface-name: WLAN`（或对应物理网卡）测试代理节点（Path B）。

校验公开配置或日志不含真实密钥/IP 的命令：

```bash
python3 scripts/verify_no_secrets.py
```

### 症状速查表

> 下表为单步启发式定位入口。切换到 QUIC 或启用 Brutal 前，SHOULD 先执行双协议对照探测，排除高 DNS 延迟与专项 UDP 限速。

| 症状 | 常见成因 | 参考文档 | 直接解决动作 |
| --- | --- | --- | --- |
| 国内网站（微信/B站/淘宝/百度）慢 | 分流规则不足，国内流量绕行海外 VPS | [RFC 0002](rfc-0002-campus-wifi-and-dns.md) | 扩充零依赖国内直连域名表与 `fake-ip-filter` |
| 校园网一直转圈、解析超时、DNS 失败 | 校园网阻断外部 UDP/53 或直连 `1.1.1.1:443` | [RFC 0002](rfc-0002-campus-wifi-and-dns.md) | 使用跨 ASN 国内 IP-DoH，`+.edu.cn` 走 `system` |
| 网页首开慢、建立连接后正常 | 直连 TCP 冷连 SYN/TLS 丢包触发约 1s RTO | [RFC 0003](rfc-0003-protocols-and-chains.md) | 优先走 QUIC（`HY2` / `TUIC`），保留独立 TCP 兜底 |
| gRPC 小包通、大包连续超时 | `gun.go` 故障连接被继续复用 + 5s 握手截断 | [RFC 0004](rfc-0004-grpc-poisoning-fix.md) | `grpc-opts: {max-connections: 2, ping-interval: 15}` |
| 下载仅 3–9 Mbps、视频缓冲 | Hysteria2 服务端禁用 Brutal，BBR 在丢包下窗口下降 | [RFC 0005](rfc-0005-hysteria2-brutal.md) | 服务端放开带宽上限，客户端按实测配置大写 `Mbps` |
| 含快节点但实际速度下降约一半 | `url-test` 仅看 0 字节延迟，误切慢节点 | [RFC 0006](rfc-0006-routing-groups-trap.md) | 速率差异大的 QUIC 组改用 `fallback [HY2, TUIC]` |
| 切换公共 Wi-Fi 后完全断网 | 订阅仅含 UDP/QUIC 节点，无 TCP 兜底 | [RFC 0006](rfc-0006-routing-groups-trap.md) | 增加独立直连 TCP 兜底节点（如 `AnyTLS-direct`） |
| 延迟长期高于 250 ms | VPS IPv4 回程经 NTT/163/4837 绕路丢包 | [RFC 0007](rfc-0007-vps-routing-and-ipv6.md) | 排查 IPv6 直连或更换优化线路入口 |
| 凌晨 00:00 后变慢或断流 | 校园网夜间策略变化或跨境公网拥塞 | [RFC 0007](rfc-0007-vps-routing-and-ipv6.md) | 先对比接入端与回程采样，再决定是否调整 VPS |
| 远程改配置重启后 SSH 断开 | SSH 会话经由正在重建的代理容器 | [RFC 0008](rfc-0008-safe-ops-and-deadman.md) | 用 `systemd-run` 脱离 SSH 切换，并配 180s 超时自动回滚 |

## 2. 四路径分离测量模型

所有性能排查 MUST 拆分以下四条路径，避免混用结果：

```text
  [客户端物理网卡] ── Path A (直连国内站点 / 1.1.1.1) ───────────────> 目标
          │
          ├── Path D (直连 TCP/TLS 到 VPS 端口，不含代理协议) ──> [VPS]
          │                                                       │
          └── Path B (端到端 VPN: 代理核心 -> VPS -> 目标) ───────> 目标
                                                                  │
                                   Path C (VPS 直连目标出口) ─────┘
```

1. **Path A（客户端直连）**：判断本地 UDP/53 是否被阻断及国内直连是否畅通（参考基线：`223.5.5.5:443` 成功 `5/5`、`82.89 ms`；直连 `1.1.1.1:443` 为 `0/5`）。
2. **Path C（VPS 出口上限）**：排除服务器自身带宽瓶颈（参考基线：`speed.cloudflare.com` IPv4 `703.0 Mbps`、IPv6 `948.5 Mbps`）。
3. **Path D（客户端至 VPS 裸传输）**：测量纯 TCP/TLS 建连、ICMP/MTR 路由与丢包（参考基线：直连 `254 ms / 25%` 丢包）。
4. **Path B（端到端代理）**：使用隔离回环端口并绑定物理网卡（如 `interface-name: WLAN`），避免测试流量误走宿主机现有 TUN。

## 3. 术语与统计口径

- **ICMP Ping 与 HTTP 延迟分离**：不可测 ICMP 时记为 `NA`。HTTP 探测分别记录 `proxy_connect_ms`、`tls_ms`、`ttfb_ms`、`complete_ms`，使用固定总截止时间并单列空闲超时。
- **有效吞吐（Effective Goodput）**：定义为 `所有成功尝试的已确认字节总数 × 8 ÷ 所有尝试的总耗时之和`。超时尝试计入分母且贡献 `0` 字节；不得仅用最佳值或成功样本均值代表整体性能。
- **冷连与热复用**：每次新建 TCP+TLS 隧道计为冷连（对应网页首开）；同一 TLS 隧道连续 keep-alive 请求计为热复用（对应已建立连接后的连续传输）。
- **验证分级标签**：
  - `NETWORK VERIFIED`：真实网络端到端实测通过
  - `SOURCE VERIFIED`：源码行级核对通过
  - `EMULATOR PARSED`：离线配置解析器通过
  - `SIMULATED`：隔离环境合成故障测试通过
  - `NOT TESTED`：尚未测试

未经同一时间窗对照的测速数据 MUST NOT 用作“提速”或“修复”结论的唯一依据。

## 4. 脱敏与安全准则

公开 JSON 与配置模板 MUST 使用保留地址段：

- IPv4（RFC 5737）：`192.0.2.0/24`、`198.51.100.0/24`、`203.0.113.0/24`
- IPv6（RFC 3849）：`2001:db8::/32`
- 域名（RFC 2606）：`example.test`

提交前 MUST 运行 `python3 scripts/verify_no_secrets.py` 并通过检查。

## 5. 方法局限与勘误

- **右删失与快失败偏差**：将超时字节归零并在分母保留总超时耗时，会使比值估计量 `∑B_i / ∑T_i` 在截止阈值 `T_max` 处产生跳变；同时“快速重置报错”会因分母更小而获得高于“静默超时”的评分。后续实验 SHOULD 分层报告单轮均值 `(1/n)∑(B_i/T_i)`、已确认前缀字节数 `B_partial(T_max)` 及独立故障模式计数。
- **链路与队列隔离局限**：
  - 运营商可能按 TCP/UDP 或五元组独立监管队列，异步串行采样的 Path D 与 Path B 不可直接线性相减；短握手探针无法触发大突发容量双速令牌桶，对比 Path D 时 SHOULD 使用与 Path B 同字节规模的饱和流。
  - 绑定 `WLAN` 与独立回环端口不能完全消除宿主机后台 `HealthCheck` 对半双工无线空口的争用；测试期间 SHOULD 冻结非受测后台流量或剔除高噪声窗口。
  - 代理核心复用外层长隧道时，客户端“冷连”可能混杂“外层热隧道 + 内层新建连”；与直连 TCP 冷连对比时 MUST 显式销毁外层会话票据。
  - 上游 `tcpTracker.WriteBuffer`/`ReadBuffer` 存在预写记账与复用缓冲前缀重复计费现象；上行有效吞吐 SHOULD 以远端服务实际接收并校验的字节数为准。

## 6. References

- [RFC Editor](https://www.rfc-editor.org/)
- 2026-09 基线数据：`data/2026-09/baseline.json`、`data/2026-09/directional.json`
- 2026-12 多节点四路径基线：`data/2026-12/v3-p0-17nodes.json`

## 相关论文与标准

- [1] Zhuang S., Wang J. H., Wang J., Zhang P.（清华大学 / 北邮）. *Understanding the latency to visit websites in China: an infrastructure perspective*. Computer Networks, 2020. [PDF](https://jessiehuiwang.github.io/files/2020CN_MeasureChina.pdf)（将访问延迟拆解为 DNS、链路与出口段的测量依据。）
- [2] Shmeis Z., Abdullah M., Nikolopoulos P., Argyraki K., Choffnes D., Gill P.（EPFL / Northeastern / Google）. *Localizing Traffic Differentiation (WeHeY)*. ACM IMC, 2023. [DOI](https://doi.org/10.1145/3618257.3624809)（区分接入网本地限速与上游跨网限速的方法与 `>20%` 丢包失效边界。）
- [3] Li F., Choffnes D., Mislove A., Niaki A. A., Gill P.（Northeastern / UMass）. *A large-scale analysis of deployed traffic differentiation practices*. ACM SIGCOMM, 2019. [PDF](https://www.khoury.northeastern.edu/home/amislove/publications/Differentiation-SIGCOMM.pdf)
- [4] Arp D., Quiring E., Pendlebury F., Warnecke A., Pierazzi F., Wressnegger C., Cavallaro L., Rieck K. *Dos and Don'ts of Machine Learning in Computer Security*. USENIX Security, 2022. [PDF](https://www.usenix.org/system/files/sec22-arp.pdf)（避免采样偏差与基准率谬误的评测准则。）
