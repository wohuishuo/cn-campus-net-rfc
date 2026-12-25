```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0014                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE
```

# RFC 0014: TUIC 拥塞控制（`bbr_meta_v1`）与 Hysteria2 `udp-mtu` 对照测量

## Abstract

本文件记录校园网至日本东京 VPS 链路上对 TUIC 拥塞控制算法、Hysteria2 `udp-mtu`、`AnyTLS min-idle-session` 与 `XHTTP` TLS 指纹的对照测量结果。客户端将 `congestion-controller` 由 `bbr`（源码实为 `bbr_meta_v2`）改为 `bbr_meta_v1` 后上行速率提升 `3.35×`（`11.54 → 38.71 Mbps`），而下行 `+77%` 变化不归因于客户端配置（见第 1 节勘误）；`Hysteria2 udp-mtu` 大于默认 `1197` 后吞吐单调下降。

## 1. Erratum 与因果边界（2026-12-25 审稿复核）

| 编号 | 勘误项 | 边界说明 |
| --- | --- | --- |
| `#078` | 客户端仅控制上行方向 | QUIC/TUIC 无对端拥塞控制算法协商帧。客户端 `congestion-controller: bbr_meta_v1` 仅替换本端发送器（上行方向），服务端仍保持原 `bbr`（`bbr_meta_v2`）。因此 `3.35×` 上行提升（`11.54 → 38.71 Mbps`）具备因果归属；`n=3` 样本下的 `+77%` 下行差异（`3.93 → 6.96 Mbps`）不应归因为客户端 `bbr_meta_v1`，仍需单独变更服务端 `tuic` 监听器进行 2×2 配对验证。 |
| `#079`, `#080`, `#120` | 初窗混杂与枚举兼容性 | 上游 `tuic/common/congestion.go` 仅向 `bbr_meta_v1` 与 `bbr` 传入 `cwnd=32`（`cubic`/`new_reno` 未传入），4 MiB 短载荷在 254 ms RTT 下混杂慢启动初窗差异；`bbr_meta_v1` 为 Mihomo 私有标识符（不可直接用于标准 `sing-box`/TUIC 核心），且 `switch cc` 缺失 `default` 分支拦截拼写错误。 |
| `#081` | `udp-mtu` 作用范围 | 上游 `hysteria2.go` 中 `option.UdpMTU`（默认 `1197`）仅作用于 `ListenPacketContext` 内层 UDP 数据报分片阈值，不直接传入 `quic.Config` 控制 `DialContext` HTTPS `STREAM` 外层 UDP 包长。`8/10 MiB` HTTPS 吞吐随 `udp-mtu` 下降需补做内层 UDP `>1200 B` 分片抓包与外层 PMTU 二分探测验证。 |

## 2. TUIC 拥塞控制对照（`bbr_meta_v1` / `bbr` / `cubic` / `new_reno`）

在 `transport/tuic/common/congestion.go:43-52` 中，Mihomo 的 `congestion-controller: bbr` 实际路由到 `congestionv2.NewBbrSender`（BBRv2，含 `2%` `LossThresh`），而 `bbr_meta_v1` 调用经典 `congestion.NewBBRSender`（BBRv1，丢包率阈值约 `20%`）。

### 2.1 初筛（`data/2026-12/v7-proto-alg.json`，`n=2`）

| 算法 | `4 MiB` DL 成功 / p50 | `4 MiB` UL 成功 / p50 |
| --- | --- | --- |
| `bbr`（v2） | `1/2`（`7.38 Mbps`） | `2/2`（`9.56 Mbps`） |
| `bbr_meta_v1` | `2/2`（`6.53 Mbps`） | `2/2`（`38.59 Mbps`，`4.0×`） |
| `cubic` | `1/2`（`4.16 Mbps`） | `2/2`（`13.52 Mbps`） |
| `new_reno` | `1/2`（`7.12 Mbps`） | `2/2`（`8.25 Mbps`） |

### 2.2 三轮随机交错确认（`data/2026-12/v7-confirm-mtu-tuic.json`，`n=3`）

| 算法 | `4 MiB` DL 成功 / p50 | `4 MiB` UL 成功 / p50 | 结论 |
| --- | --- | --- | --- |
| `bbr`（v2） | `2/3`（`3.93 Mbps`） | `3/3`（`11.54 Mbps`） | 丢包 `>2%` 时触发主动退避。 |
| `bbr_meta_v1` | `3/3`（`6.96 Mbps`，`+77%`） | `3/3`（`38.71 Mbps`，`3.35×`，峰 `42.05`） | 桌面与手机订阅已启用；下行差异不归因于客户端配置（见 `#078`）。 |

## 3. Hysteria2（Brutal `150/180`）`udp-mtu` 三轮确认

首轮 `n=2` 探针中 `udp-mtu: 1280` 曾高于默认（`37.31` vs `24.59 Mbps`）；经三轮随机交错确认后，大于 `1200 B` 的设置随参数增大呈单调下降（`mihomo#3441`/`#3662` 背景及作用范围限制见 `#081`）。

| `udp-mtu` | `8 MiB` DL（`n=3`） | `8 MiB` UL（`n=3`） | `OVH 10 MiB`（`n=3`） | 结论 |
| --- | --- | --- | --- | --- |
| 默认 `1197`（`1200-3`） | `3/3` · `32.45 Mbps` | `3/3` · `98.77 Mbps`（峰 `102.08`） | `3/3` · `18.85 Mbps` | 保留默认。 |
| `1250` | `2/3` · `23.93 Mbps` | `3/3` · `66.98 Mbps` | `3/3` · `14.54 Mbps` | 不采用。 |
| `1280` | `3/3` · `23.41 Mbps` | `3/3` · `87.38 Mbps` | `3/3` · `16.37 Mbps` | 不采用。 |
| `1350` | `3/3` · `16.89 Mbps` | `3/3` · `44.67 Mbps` | `3/3` · `10.11 Mbps` | 明显退化，不采用。 |

## 4. 其他参数对照（`AnyTLS` 与 `XHTTP`）

| 测试项 | 配置 | 实测结果 | 结论 |
| --- | --- | --- | --- |
| `JP-ANYTLS-DIRECT` `min-idle-session` | `2` vs 默认 `0` | R1：`DL1=0.85 / UL1=1.07`（默认 `0.82 / 3.93`）；R2：DL/UL 双失败（默认全通，`p2_tls=301.68 ms`）。 | 保留默认 `0`（与 `mihomo#1891` 风险提示一致）。 |
| `JP-XHTTP-DIRECT` TLS 指纹（`n=1`） | `chrome` / `randomized` / `firefox` / `safari` | `chrome`（`1.01 / 3.35 Mbps`）与 `randomized`（`0.69 / 2.92 Mbps`，最低冷连 `818 ms`）全通；`firefox`、`safari` 在 `DL1` 失败。 | 单样本结果，仅供参考。 |

## 5. 原始数据

- `data/2026-12/v7-proto-alg.json`
- `data/2026-12/v7-confirm-mtu-tuic.json`

## 相关论文与标准

- [1] Zeynali D., Weyulu E. N., Fathalli S., Feldmann A., Chandrasekaran B.（MPI / VU）. *Promises and Potential of BBRv3*. PAM, 2024 (Best Paper). [PDF](https://pam2024.cs.northwestern.edu/pdfs/paper-59.pdf)（BBRv2/v3 的 `2%` 丢包率阈值在较高丢包下更保守，与 `bbr_meta_v1` 上行实测差异方向一致；内核 TCP 与用户态 `quic-go` 外推边界见 [RFC 0015](rfc-0015-academic-research-dpi-qos.md) 第 5 节。）
- [2] Binkle J., Raghavajosyula V., Heinrich T., Feldmann A., Zirngibl J., Fiebig T.（Saarland / MPI / TU Wien）. *The Internet's Path MTUs: How Big Can You Go?* ACM IMC, 2026. [PDF](https://zirngibl.github.io/files/binkle2026pmtu.pdf)（接入边缘 `20.6%` 路径低于 1500 B。）
- [3] IETF. *draft-ietf-ccwg-bbr-07: BBR Congestion Control*, 2026. [Draft](https://datatracker.ietf.org/doc/html/draft-ietf-ccwg-bbr) · *RFC 8899: DPLPMTUD*, 2020. [RFC 8899](https://www.rfc-editor.org/info/rfc8899)
- [4] Muthuraj N., Eghbal N., Lu P.（University of Alberta）. *Replication: "Taking a long look at QUIC"*. ACM IMC, 2024. [DOI](https://doi.org/10.1145/3646547.3688453)（乱序与抖动下 QUICv1 BBR 优于 CUBIC。）
- [5] Völker T., Tüxen M., Rathgeb E. P.（FH Münster / UDE）. *The Search of the Path MTU with QUIC*. ACM CoNEXT EPIQ, 2021. [DOI](https://doi.org/10.1145/3488660.3493805)
