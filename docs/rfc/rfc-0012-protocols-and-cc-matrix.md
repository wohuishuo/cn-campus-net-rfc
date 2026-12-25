```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0012                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0012: 2025–2026 新一代代理协议与拥塞控制算法全景对比

## Abstract

本文梳理截至 `MetaCubeX/mihomo v1.19.36`（2026-12-24 发布）的主流新一代代理协议与 QUIC/TCP 拥塞控制算法，重点标注文档与源码不一致处、抗丢包拐点、抗 DPI 边界及校园网实操选型规则。

## 1. 新一代代理与传输协议对比矩阵

| 协议 / 传输 | 核心机制 | 抗丢包能力 | 底层传输 | 抗 DPI / QoS 边界 | Mihomo `v1.19.x` 支持 | 已知大坑 |
| --- | --- | --- | --- | --- | --- | --- |
| **VLESS + Vision + Reality** | 借用真实 TLS 指纹，免自购证书 | 中（受 TCP/OS CC 支配） | TCP | 高；免疫所有 UDP QoS | 完整 | 空 SNI 模仿缺失（`<=v26.10.21`）；大 ClientHello 并发截断（`Xray#7306`） |
| **Hysteria2** *(+ Salamander / Gecko / Port Hopping)* | QUIC + RFC 9221 + Brutal/BBR；Salamander BLAKE2b 混淆；Gecko 拆分握手包 | **极高**（Brutal 20% 内恒速） | UDP/QUIC | 抗 QUIC SNI DPI 与单端口 QoS；**不抗整段 UDP 封锁/黑洞** | 完整（Gecko `v1.19.26`） | 单位写错差 8 倍；`ignore-client-bandwidth` 跨核心相反；Gecko 生态兼容性有限 |
| **TUIC v5** | QUIC v1 + BBR/CUBIC + 原生 datagram | 高（视 CC 而定） | UDP/QUIC | 中（无内建混淆） | 完整 | `1280 B` Initial 校园丢包（`#3662`）；`reduce-rtt` 可能退化吞吐 |
| **VLESS XHTTP (SplitHTTP)** | 上下行分离 HTTP；`packet-up`/`stream-up`/`stream-one`/`auto` + XMUX | 中（H2 有 HoL；H3 无） | TCP 或 H3 | **极高**（可过严格 CDN 与非对称分流） | 完整（XMUX `v1.19.23`） | Mihomo **无默认 XMUX**（不写则禁复用）；较 Xray 多 +1 RTT；不可叠 `smux` |
| **AnyTLS** | 会话池 + 首 `stop` 包分片填充对抗 TLS-in-TLS | 低–中（TCP） | TCP（UDP 走 UoT v2） | 中–高；免疫 UDP QoS | 完整（v2 `v1.19.4`） | 监听端无内置 HTTP 回落；`padding-scheme` 仅服务端有效；`min-idle-session` 安卓有风险 |
| **Mieru (v3)** | XChaCha20-Poly1305 自定义帧 + 连续端口复用 + `lowEntropy` 整形 | TCP 依 OS BBR；**UDP 实际为 CUBIC** | TCP 或 UDP | 高（无 TLS/QUIC 特征） | 完整（至 `v1.19.36`） | **±4 分钟时钟偏差硬限制**；文档写 UDP 用 BBR，**源码 `cubic.go` 实为 CUBIC**（`#31`） |
| **ShadowQUIC** | QUIC + JLS 免证书 SNI 伪装 + Full Cone + 0-RTT | 高（BBR / 私有 Brutal） | UDP/QUIC | 高抗主动探测；无 uTLS 指纹 | 完整（`v1.19.29`） | Brutal 为 Mihomo 私有扩展；上游 0-RTT 鉴权 Bug；Go 标准库 TLS 指纹 |
| **TrustTunnel** | AdGuard 开源 HTTPS VPN；`CONNECT` + 单条 `_udp2` 流 | H2 弱；H3 中（UDP 仍单流 HoL） | TCP(H2) / UDP(H3) | 被动 DPI 高；**入站主动探测极弱** | 完整（`v1.19.21+`） | 入站无回落，返回 `407`/`405`（`#3290`）；`_udp2` 无 RFC 9221 不可靠数据报 |

## 2. 拥塞控制算法实测与理论拐点对比

| 算法 | 关键机制 | 随机丢包表现 / 拐点 | 共享链路公平性 | Mihomo 状态 |
| --- | --- | --- | --- | --- |
| **NewReno** (RFC 9002) | 丢包窗口减半（50%） | `<0.5%` 可用；高 BDP 直接崩溃 | 极高 | TUIC / ShadowQUIC / TrustTunnel |
| **CUBIC** (RFC 9438) | 三次函数，`β=0.7` | 100 ms RTT + **1% 丢包仅 ≤ ~3 Mbps** | 高（基准） | 多协议默认（含 Mieru UDP） |
| **BBRv1** (2016) | 估 `BtlBw` / `RTprop`，`1.25×` 探测 | **`~20%` 丢包悬崖**（`1.25×(1-p)≥1`） | 较差（挤占 CUBIC） | `bbr_meta_v1` *(Mihomo 私有标识)* / HY2 默认 BBR |
| **BBRv2 / BBRv3** (draft-07) | 显式 **`LossThresh=2%`** + ECN | **>2% 丢包反比 BBRv1 慢 8×–17×** *(COMSNETS'24)* | 显著改善 | `bbr3` 仅限 `mipstack` TUN 栈 |
| **Brutal** (Hysteria2) | 恒速 `R_target / ackRate`，5s 窗 | **`minAckRate=0.8` 钳位至 `1.25×`**，20% 内稳恒速 | 极差（主动抢带宽） | HY2 原生 / ShadowQUIC 私有 |

## 3. 校园网 / 跨境场景选型决策树

- **丢包 `≤ 1%`，干净线路**：CUBIC 或 BBRv1/v3 即可，无需盲上 Brutal。
- **丢包 `1%–2%`**：BBRv1 / BBRv3。
- **丢包 `2%–20%`，且允许 UDP**：**Hysteria2 Brutal**（目标速率 ≤ 实测物理上限）优先，其次 `BBRv1`（**切勿指望 BBRv2/v3 在 >2% 丢包上跑赢 BBRv1**）。
- **整段 UDP 被限速 / 阻断 / 黑洞**：任何混淆（Salamander/Gecko）与端口跳跃均无效，**立刻切 TCP**：**VLESS+Vision+Reality（TCP/443）** 或 **AnyTLS**，辅以 **XHTTP（`packet-up` / 显式 XMUX）** 或 **Mieru TCP**。

## 4. Primary References

- [RFC 9000](https://www.rfc-editor.org/rfc/rfc9000.html) · [RFC 9002](https://www.rfc-editor.org/rfc/rfc9002.html) · [RFC 9218](https://www.rfc-editor.org/rfc/rfc9218) · [RFC 9221](https://datatracker.ietf.org/doc/rfc9221/)
- [draft-ietf-ccwg-bbr-07](https://datatracker.ietf.org/doc/draft-ietf-ccwg-bbr-07/) · [COMSNETS'24 BBR Eval](https://www3.cs.stonybrook.edu/~arunab/econ/paper/comsnets24_bbr.pdf)
- [USENIX'25 GFW QUIC Censorship](https://gfw.report/publications/usenixsecurity25/en) · [PETS'26 QUICstep](https://gfw.report/publications/pets26a/en/)
- [MetaCubeX/mihomo Releases](https://github.com/MetaCubeX/mihomo/releases) · [enfein/mieru cubic.go](https://github.com/enfein/mieru/blob/main/pkg/congestion/cubic.go) · [apernet/hysteria brutal.go](https://github.com/apernet/hysteria/blob/master/core/internal/congestion/brutal/brutal.go)
