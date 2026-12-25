```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0012                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0012: 代理协议与拥塞控制算法技术矩阵

## Abstract

本文件对比截至 `MetaCubeX/mihomo v1.19.36`（2026-12-24 发布）的主流代理协议与 QUIC/TCP 拥塞控制算法。重点标注文档与源码不一致处、随机丢包率阈值、DPI/QoS 适用边界及选型规则。

## 1. 代理与传输协议矩阵

| 协议 / 传输 | 核心机制 | 底层传输 | 抗丢包 | 抗 DPI / QoS 边界 | Mihomo `v1.19.x` 支持 | 已知限制 |
| --- | --- | --- | --- | --- | --- | --- |
| **VLESS + Vision + Reality** | 借用真实 TLS 指纹，免自购证书 | TCP | 中（受 TCP/OS 拥塞控制支配） | 高；不受 UDP QoS 影响 | 完整 | `<=v26.10.21` 空 SNI 模仿缺失；高并发下大 ClientHello 截断（`Xray-core#7306`） |
| **Hysteria2**（+ Salamander / Gecko / Port Hopping） | QUIC + RFC 9221 + Brutal/BBR；Salamander BLAKE2b 混淆；Gecko 拆分握手包 | UDP/QUIC | 高（Brutal 在 20% 丢包内维持恒速） | 抗 QUIC SNI DPI 与单端口 QoS；不抗整段 UDP 封锁或黑洞 | 完整（Gecko `v1.19.26`） | 单位误填差 8 倍；`ignore-client-bandwidth` 跨核心语义相反；Gecko 生态兼容性有限 |
| **TUIC v5** | QUIC v1 + BBR/CUBIC + 原生 datagram | UDP/QUIC | 高（取决于拥塞控制算法） | 中（无内建混淆） | 完整 | `1280 B` Initial 校园网丢包（`mihomo#3662`）；`reduce-rtt` 可能退化吞吐 |
| **VLESS XHTTP (SplitHTTP)** | 上下行分离 HTTP；`packet-up`/`stream-up`/`stream-one`/`auto` + XMUX | TCP 或 H3 | 中（H2 有 HoL；H3 无 HoL） | 高（可过严格 CDN 与非对称分流） | 完整（XMUX `v1.19.23`） | 无默认 XMUX（未写则禁复用）；较 Xray 多 +1 RTT；不可叠加 `smux` |
| **AnyTLS** | 会话池 + 首 `stop` 包分片填充对抗 TLS-in-TLS | TCP（UDP 走 UoT v2） | 低–中（TCP） | 中–高；不受 UDP QoS 影响 | 完整（v2 `v1.19.4`） | 监听端无内置 HTTP 回落；`padding-scheme` 仅服务端有效；`min-idle-session` 在 Android 存在风险 |
| **Mieru (v3)** | XChaCha20-Poly1305 自定义帧 + 连续端口复用 + `lowEntropy` 整形 | TCP 或 UDP | TCP 依 OS BBR；UDP 源码实为 CUBIC | 高（无 TLS/QUIC 特征） | 完整（至 `v1.19.36`） | ±4 分钟时钟偏差硬限制；文档标注 UDP 用 BBR，源码 `cubic.go` 实为 CUBIC（`#31`） |
| **ShadowQUIC** | QUIC + JLS 免证书 SNI 伪装 + Full Cone + 0-RTT | UDP/QUIC | 高（BBR / 私有 Brutal） | 抗主动探测；无 uTLS 指纹 | 完整（`v1.19.29`） | Brutal 为 Mihomo 私有扩展；上游 0-RTT 鉴权缺陷；Go 标准库 TLS 指纹 |
| **TrustTunnel** | AdGuard 开源 HTTPS VPN；`CONNECT` + 单条 `_udp2` 流 | TCP(H2) / UDP(H3) | H2 弱；H3 中（UDP 仍单流 HoL） | 被动 DPI 抗性高；入站主动探测抗性弱 | 完整（`v1.19.21+`） | 入站无回落，返回 `407`/`405`（`#3290`）；`_udp2` 无 RFC 9221 不可靠数据报 |

## 2. 拥塞控制算法对比

| 算法 | 核心机制 | 随机丢包特性与阈值 | 共享链路公平性 | Mihomo 状态 |
| --- | --- | --- | --- | --- |
| **NewReno**（RFC 9002） | 丢包时窗口减半（50%） | `<0.5%` 可用；高 BDP 路径吞吐显著下降 | 极高 | TUIC / ShadowQUIC / TrustTunnel |
| **CUBIC**（RFC 9438） | 三次函数，`β=0.7` | 100 ms RTT + `1%` 丢包下约 `≤ 3 Mbps` | 高（基准） | 多协议默认（含 Mieru UDP） |
| **BBRv1**（2016） | 估算 `BtlBw` / `RTprop`，`1.25×` 探测 | 约 `20%` 丢包率阈值（`1.25×(1-p)≥1`） | 较差（挤占 CUBIC） | `bbr_meta_v1`（Mihomo 私有标识）/ HY2 默认 BBR |
| **BBRv2 / BBRv3**（`draft-07`） | 显式 `LossThresh=2%` 与 ECN | `>2%` 丢包下比 BBRv1 慢 `8×–17×`（`COMSNETS'24`） | 显著改善 | `bbr3` 仅限 `mipstack` TUN 栈 |
| **Brutal**（Hysteria2） | 恒速 `R_target / ackRate`，5 s 窗口 | `minAckRate=0.8` 钳位至 `1.25×`，20% 丢包内维持恒速 | 极差（主动抢占带宽） | HY2 原生 / ShadowQUIC 私有 |

## 3. 场景选型表

| 链路条件 | 推荐方案 | 说明 |
| --- | --- | --- |
| 丢包 `≤ 1%`，路径稳定 | CUBIC 或 BBRv1 / BBRv3 | 无需启用 Brutal。 |
| 丢包 `1%–2%` | BBRv1 / BBRv3 | 处于 `LossThresh=2%` 阈值以下。 |
| 丢包 `2%–20%` 且 UDP 可用 | Hysteria2 Brutal（目标速率 `≤` 实测物理上限），其次 BBRv1 | `>2%` 丢包场景下 BBRv2/v3 会主动退避，吞吐低于 BBRv1。 |
| 整段 UDP 限速 / 阻断 / 黑洞 | VLESS+Vision+Reality（TCP/443）、AnyTLS、XHTTP（`packet-up` + 显式 XMUX）或 Mieru TCP | 混淆（Salamander/Gecko）与端口跳跃无法绕过整段 UDP 封锁。 |

## 4. Primary References

- [RFC 9000](https://www.rfc-editor.org/rfc/rfc9000.html) · [RFC 9002](https://www.rfc-editor.org/rfc/rfc9002.html) · [RFC 9218](https://www.rfc-editor.org/rfc/rfc9218) · [RFC 9221](https://datatracker.ietf.org/doc/rfc9221/)
- [draft-ietf-ccwg-bbr-07](https://datatracker.ietf.org/doc/draft-ietf-ccwg-bbr-07/) · [COMSNETS'24 BBR Eval](https://www3.cs.stonybrook.edu/~arunab/econ/paper/comsnets24_bbr.pdf)
- [USENIX'25 GFW QUIC Censorship](https://gfw.report/publications/usenixsecurity25/en) · [PETS'26 QUICstep](https://gfw.report/publications/pets26a/en/)
- [MetaCubeX/mihomo Releases](https://github.com/MetaCubeX/mihomo/releases) · [enfein/mieru cubic.go](https://github.com/enfein/mieru/blob/main/pkg/congestion/cubic.go) · [apernet/hysteria brutal.go](https://github.com/apernet/hysteria/blob/master/core/internal/congestion/brutal/brutal.go)

## 相关论文与标准

- [1] Abrol A., Mohan P. M., Truong-Huu T., Gurusamy M.（SIT / A*STAR）. *BBR Congestion Control Algorithms: Evolution, Challenges and Future Directions*. ACM Computing Surveys, 2026. [DOI](https://doi.org/10.1145/3793537)（BBRv1/v2/v3 参数与公平性综述。）
- [2] Ware R., Seshan S., Sherry J., Mukerjee M. K.（CMU / Nefeli）. *Modeling BBR's Interactions with Loss-Based Congestion Control*. ACM IMC, 2019. [DOI](https://doi.org/10.1145/3355369.3355604)（单条 BBRv1 流在竞争下占据约 40% 容量的模型。）
- [3] Zeynali D. et al.（MPI / VU）. *Promises and Potential of BBRv3*. PAM, 2024. [PDF](https://pam2024.cs.northwestern.edu/pdfs/paper-59.pdf)
- [4] Wang W. et al.（UMich / ETH Zürich）. *Is Custom Congestion Control a Bad Idea for Circumvention Tools?* FOCI, 2025. [PDF](https://petsymposium.org/foci/2025/foci-2025-0001.pdf)
- [5] 李学兵, 陈阳, 周孟莹, 王新（复旦大学 / 鹏城实验室）. *互联网数据传输协议 QUIC 研究综述*. 计算机研究与发展, 2020. [PDF](https://mengyingzhou.github.io/research/Li_2020.pdf)
- [6] 张麟康, 程逸飞, 朱宇佳, 刘庆云（中科院信工所 / 国科大）. *QUIC 安全研究综述：协议、实现和生态*. 通信学报, 2025. [DOI](https://doi.org/10.11959/j.issn.1000-436x.2025210)
- [7] Lv L., Zhou P.（上海大学）. *TrojanProbe: Fingerprinting Trojan tunnel implementations by actively probing crafted HTTP requests*. Computers & Security, 2025. [DOI](https://doi.org/10.1016/j.cose.2024.104147)
- [8] Lee S., Wang M., Jia W., Birge-Lee H., Wang L., Mittal P., Wu Q.（Princeton / GFW Report）. *QUICstep: Evaluating connection migration based QUIC censorship circumvention*. PoPETs, 2026. [PDF](https://petsymposium.org/popets/2026/popets-2026-0014.pdf)
