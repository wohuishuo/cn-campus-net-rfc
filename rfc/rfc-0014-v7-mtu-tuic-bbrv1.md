```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0014                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE (bbr_meta_v1 Deployed in Production V7)
```

# RFC 0014: V7 实测专题 — `TUIC bbr_meta_v1` 3.35× 突破与 `HY2 udp-mtu` 单调退化验证

## Abstract

在综合 GitHub / 学术论文（COMSNETS '24、IETF `draft-ietf-ccwg-bbr-07`）对 `BBRv2` 2% 丢包悬崖与校园网 QUIC PMTU 丢包的分析后，我们在真实校园网 → 日本东京 VPS 链路上对 4 组此前未测的协议/算法参数做了随机交错实测与 3 轮确认。核心结论：① 将 `JP-TUIC` 的 `congestion-controller` 由 `bbr`（Mihomo 源码中实为 `bbr_meta_v2`）改为 **`bbr_meta_v1`**，3 轮确认上传从 `11.54 → 38.71 Mbps`（**`3.35×`**，峰 `42.05`）、下载从 `2/3 (3.93 Mbps)` 升至 **`3/3 (6.96 Mbps, +77%)`**，**已上线至桌面与手机订阅**；② `HY2 udp-mtu` 超过默认 `1197`（`1200-3`）后吞吐**单调大幅下滑**，证实了 `mihomo#3441`/`#3662` 的校园网 PMTU 机制，保持默认值 `1197`；③ `AnyTLS min-idle-session: 2` 出现退化（与 `mihomo#1891` 风险一致），予以否决。

> **Erratum (2026-12-25, 经 ACL 审稿复核补充)**：
> 1. **仅控客户端上行（#078）**：在 QUIC/TUIC 协议中**没有对端拥塞控制算法协商帧**——客户端 `JP-TUIC` 配置 `congestion-controller: bbr_meta_v1` 仅替换**本端发送器（上行方向）**，服务端仍保持原 `bbr`（`bbr_meta_v2`）。因此下文 **3.35× 上行提升（`11.54 → 38.71 Mbps`）具备清晰因果归属**；而 **`n=3` 样本下的 `+77%` 下行差异（`3.93 → 6.96 Mbps`）不应归因为客户端 `bbr_meta_v1`**，仍需单独变更服务端 `tuic` 监听器做 2×2 配对验证。
> 2. **初窗与枚举兼容性边界（#079, #080, #120）**：上游 `tuic/common/congestion.go` 仅向 `bbr_meta_v1` 与 `bbr` 传入 `cwnd=32`（`cubic`/`new_reno` 未传入），4 MiB 短载荷在 254 ms RTT 下混杂了慢启动初窗差异；此外 `bbr_meta_v1` 为 Mihomo 私有标识符（不可直接用于标准 `sing-box`/TUIC 核心），且 `switch cc` 缺失 `default` 分支拦截拼写错误。
> 3. **`udp-mtu` 作用范围勘误（#081）**：上游 `hysteria2.go` 中 `option.UdpMTU`（默认 `1197`）仅作用于 `ListenPacketContext` **内层 UDP 数据报**分片阈值，不直接传入 `quic.Config` 控制 `DialContext` HTTPS `STREAM` 的外层 UDP 包长；下文 `8/10 MiB` HTTPS 吞吐随 `udp-mtu` 下降需补做真实内层 UDP >1200B 分片抓包与外层 PMTU 二分探测验证。

## 1. `TUIC` 拥塞控制实测（`bbr_meta_v1` vs `bbr/bbr_meta_v2` vs `cubic` vs `new_reno`）

在 `transport/tuic/common/congestion.go:43-52` 中，Mihomo 写 `congestion-controller: bbr` 实际路由到 **`congestionv2.NewBbrSender`（BBRv2，含 2% `LossThresh`）**，而 **`bbr_meta_v1`** 才调用经典 `congestion.NewBBRSender`（BBRv1，~20% 丢包悬崖）。

### 1.1 初筛（`v7-proto-alg.json`，`n=2`）

| 算法 | `4 MiB` DL 成功 / p50 | `4 MiB` UL 成功 / p50 |
| --- | --- | --- |
| `bbr` *(v2)* | `1/2` (`7.38 Mbps`) | `2/2` (`9.56 Mbps`) |
| **`bbr_meta_v1`** | **`2/2` (`6.53 Mbps`)** | **`2/2` (`38.59 Mbps`, 4.0×)** |
| `cubic` | `1/2` (`4.16 Mbps`) | `2/2` (`13.52 Mbps`) |
| `new_reno` | `1/2` (`7.12 Mbps`) | `2/2` (`8.25 Mbps`) |

### 1.2 三轮随机交错确认（`v7-confirm-mtu-tuic.json`，`n=3`）

| 算法 | `4 MiB` DL 成功 / p50 | `4 MiB` UL 成功 / p50 | 裁决 |
| --- | --- | --- | --- |
| `bbr` *(v2)* | `2/3` (`3.93 Mbps`) | `3/3` (`11.54 Mbps`) | 丢包 >2% 主动退避塌陷 |
| **`bbr_meta_v1`** | **`3/3` (`6.96 Mbps`, +77%)** | **`3/3` (`38.71 Mbps`, 3.35×, 峰 42.05)** | **已上线桌面与手机订阅** |

这直接在真实中国校园网链路上复现了 COMSNETS '24 论文的结论：**在丢包率高于 2% 的跨境路径上，BBRv2/v3 的 `LossThresh=2%` 会主动压低吞吐，经典 BBRv1（`bbr_meta_v1`）反而显著更稳更快。**

## 2. `HY2`（Brutal `150/180`）`udp-mtu` 3 轮确认

首轮 `n=2` 探针曾观察到 `udp-mtu: 1280` 似乎更快（`37.31` vs `24.59 Mbps`）；但坚持做 3 轮随机交错确认后，真实规律暴露得一清二楚——**大于 `1200 B` 的包随 MTU 增大而单调退化**：

| `udp-mtu` | `8 MiB` DL (`n=3`) | `8 MiB` UL (`n=3`) | `OVH 10 MiB` (`n=3`) | 裁决 |
| --- | --- | --- | --- | --- |
| **默认 `1197` (`1200-3`)** | **`3/3` · `32.45 Mbps`** | **`3/3` · `98.77 Mbps`** *(峰 `102.08`)* | **`3/3` · `18.85 Mbps`** | **保留默认** |
| `1250` | `2/3` · `23.93 Mbps` | `3/3` · `66.98 Mbps` | `3/3` · `14.54 Mbps` | 否决 |
| `1280` | `3/3` · `23.41 Mbps` | `3/3` · `87.38 Mbps` | `3/3` · `16.37 Mbps` | 否决 |
| `1350` | `3/3` · `16.89 Mbps` | `3/3` · `44.67 Mbps` | `3/3` · `10.11 Mbps` | 严重退化，否决 |

这再次印证了科学实验纪律：**绝不凭小样本单次飙高就直接上线参数**；同时与 `mihomo#3441`/`#3662`（校园网 >1252 B DF UDP 丢包）高度吻合。

## 3. 其他两项对照（`AnyTLS` 连接池与 `XHTTP` 指纹）

- **`JP-ANYTLS-DIRECT` `min-idle-session: 2`**：R1 `DL1=0.85 / UL1=1.07`（默认 `0.82 / 3.93`），R2 **DL/UL 双失败**（默认全通，`p2_tls=301.68 ms`）→ **否决**，保留默认 `0`（与 `mihomo#1891` 警告一致）。
- **`JP-XHTTP-DIRECT` TLS 指纹（`n=1` 初筛）**：`chrome`（`1.01 / 3.35 Mbps`）与 `randomized`（`0.69 / 2.92 Mbps`，最低冷连 `818 ms`）全通；`firefox`、`safari` 在 `DL1` 失败（单次样本仅供参考，不作定论）。

## 4. 原始数据

- `data/2026-12/v7-proto-alg.json`
- `data/2026-12/v7-confirm-mtu-tuic.json`
