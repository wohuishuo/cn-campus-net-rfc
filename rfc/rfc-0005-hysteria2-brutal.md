```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0005                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE
```

# RFC 0005: Hysteria2 Brutal 拥塞控制协商与高丢包链路提速实践

## Abstract

本规范说明如何将 Hysteria2 服务端从强制 BBR 模式切换为向后兼容的 Brutal 协商模式，并明确 `up`/`down` 方向映射与大写 `Mbps` 校验规则。在 `254 ms / 25%` 丢包的跨境 IPv4 链路上，3 轮 p50 单流 `8 MiB` 下载有效吞吐由 `3.77 Mbps` 升至 `34.06 Mbps`（`9.0×`），8 并发峰值达 `59.06 Mbps`，单流上传达 `88.02 Mbps`（峰值 `101.32 Mbps`）。

## 1. 问题、成因与直接配置

- **问题**：高丢包跨境链路上，Hysteria2 单流下载有效吞吐仅 `3.77 Mbps`、并发 `3.17 Mbps`，视频频繁缓冲。
- **成因**：服务端开启 `ignore-client-bandwidth: true` 会强制回退 BBR（以及 `bbr_meta_v2` 含 `2% LossThresh` 的退化行为），在 `25%–40%` 随机丢包叠加高 RTT 下压低发送窗口；此外客户端与服务端速率单位若写成小写 `mbps` 会静默解析为 `0`。
- **直接配置**：

服务端（允许兼容 Brutal 协商，未填速率的旧客户端仍自动走 BBR）：

```yaml
ignore-client-bandwidth: false
up: "250 Mbps"    # 限制客户端【下载】
down: "180 Mbps"  # 限制客户端【上传】
```

客户端（Mihomo / Clash Verge / FlClash，按实测带宽选取）：

```yaml
# 桌面参考档
down: "150 Mbps"
up: "180 Mbps"

# 移动端保守档
# down: "50 Mbps"
# up: "25 Mbps"
```

> 配置注意事项（MUST 核对）：
> 1. **方向相反**：服务端 `up` 限制用户下载，服务端 `down` 限制用户上传。
> 2. **单位必须大写 `Mbps`**：`common/utils/mbps.go:9` 正则 `^(\d+)\s*([KMGT]?)([Bb])ps$` 要求大写 `M`，`StringToBps` 对小写 `mbps` 等非法格式会静默返回 `0` 而不报错。
> 3. **双端模式互斥**：官方服务端开启 `ignore-client-bandwidth: true` 强制 BBR 时，客户端若仍填写 `up`/`down` 会直接返回握手 `404`。
> 4. **禁止照搬高档位**：弱网或共享移动链路 MUST NOT 直接照搬 `150/180`，应先按自身链路实测扫参。

## 2. 拥塞控制差异与向后兼容源码

- **Hysteria2 回退 BBR**：在随机高丢包（`25%–40%`）叠加 `254 ms` RTT 的跨境链路上易误判拥塞并压低窗口。
- **Hysteria2 Brutal**：按客户端声明的带宽上限恒速 pacing 发送，并按近 `5` 秒窗口内 ACK/丢包比例做补偿（源码 `sing-quic/hysteria2/congestion/brutal.go:17` 限定 `minAckRate = 0.8`，最大补偿 `1.25×`）。

核对 `sing-quic/hysteria2/service.go:282-297`：

```go
} else if !(s.receiveBPS == 0 && s.ignoreClientBandwidth) && request.Rx > 0 {
    rx := request.Rx
    if s.sendBPS > 0 && rx > s.sendBPS {
        rx = s.sendBPS
    }
    s.quicConn.SetCongestionControl(hyCC.NewBrutalSender(rx, s.brutalDebug, s.logger))
} else {
    if s.setBBRCongestion != nil {
        s.setBBRCongestion(s.quicConn)
    }
    rxAuto = true
}
```

- 未配置 `up/down` 的旧客户端发送 `Rx==0`，走 `else` 分支继续使用原 BBR，不会中断现有连接。
- 显式配置 `down/up` 的新客户端，服务端取 `min(client_rx, server_up)` 并切换 `BrutalSender`。

## 3. 扫参数据与档位拐点

测量链路为 `254 ms / 25%` 丢包的跨境 IPv4 路径：

| 客户端档位 (`down / up`) | `8 MiB` DL p50 (Mbps) | `8×2 MiB` 并发 p50 | `8 MiB` UL p50 | `OVH 10 MiB` p50 | bloat p50 (ms) |
| --- | --- | --- | --- | --- | --- |
| 旧默认 BBR *(n=3)* | 18.17 *(eff 3.77, `2/3`)* | 3.17 *(4×1M)* | 14.06 *(4M)* | 14.16 (`2/2`) | +30.6 |
| `50 / 25` *(移动端保守档)* | 22.77 *(eff 22.25, `3/3`)* | 15.23 *(4×1M)* | 17.43 *(4M)* | 15.06 (`2/2`) | +2.2 |
| `75 / 30` *(桌面低档)* | 21.22 (`3/3`) | 29.79 (`8/8`) | 26.08 (`3/3`) | 13.70 (`3/3`) | +167.9 |
| `100 / 60` | 34.41 (`2/2`) | 42.31 (`8/8`) | 47.46 (`2/2`) | — | -3.0 |
| `120 / 100` | 27.74 (`2/2`) | 50.07 (`8/8`) | 57.12 (`2/2`) | — | +684.8 |
| `150 / 140` | 35.16 (`2/2`) | 44.16 (`8/8`) | 82.01 (`2/2`) | — | -888.2 |
| `150 / 180` *(桌面参考档)* | 34.06 *(峰 38.66)* | 43.34 *(峰 59.06)* | 88.02 *(峰 96.79)* | 18.01 (`3/3`) | -1.0 |
| `200 / 180` | 29.99 *(峰 42.04)* | 46.86 (`8/8`) | 62.23 (`2/2`) | — | -4.5 |
| `250 / 180` | 29.84 (`2/2`) | 46.00 (`8/8`) | 98.68 *(峰 101.32)* | — | +12.8 |

VPS 侧核对：`InErrors=0`、`RcvbufErrors=0`、`SndbufErrors=0`，`MemAvailable=465.45 MiB`，`load_1m=0.095`。

## 4. 桌面与移动端档位选择

- **桌面端**：测试链路上下载拐点在 `120–150 Mbps`，继续提高目标值单流吞吐不再显著增加且增大冗余发包；上行在 `180 Mbps` 仍接近 `100 Mbps`。
- **移动端**：蜂窝信号波动大且电量敏感，过高的固定 Brutal 目标会浪费流量与续航，因此保留 `50/25`（已通过离线 `FlClash 0.8.93` 解析验证）。

## 5. 局限与勘误

- **BBR 退化范围限定**：前文 BBR 吞吐下降特指 Hysteria2 回退路径及 `bbr_meta_v2` 含 `2% LossThresh` 的行为，**并非所有 BBR 实现均失效**。同一链路上经典 BBRv1（`bbr_meta_v1`）上行可达 `38.71 Mbps`（见 `RFC 0014`）。
- **Brutal 超配冗余发包与接收窗口混杂**：在 `8` 并发实测峰值约 `59.06 Mbps` 的链路上配置 `down: 150 Mbps`、`up: 180 Mbps`（依据本场景实测上行 `88–101 Mbps` 高于下行），当丢包 `≥20%` 时 `minAckRate=0.8` 会放大 `1.25×` 恒速注入冗余包。同时该测试未调大 `max-stream-receive-window`（默认 `6 MiB`），因此单流 `34 Mbps` 拐点混杂了 QUIC 流控窗口与 RTT 重传队头阻塞。
- **模式互斥与静默回零**：官方服务端开启 `ignore-client-bandwidth: true` 时客户端配置 `up`/`down` 会返回握手 `404`；上游 `StringToBps` 对小写 `mbps` 等非法格式静默返回 `0` 而不报错。

## 6. References

- `data/2026-12/v5-brutal-sweep-4m.json` · `data/2026-12/v5-brutal-knee-8m.json` · `data/2026-12/v5-ovh-10m.json`
- `data/2026-12/v6-high-brutal-sweep.json` · `data/2026-12/v6-confirm-3round.json`

## 相关论文与标准

- [1] Wang W., Xue D., Kumar P., Ensafi R., Mishra A.（UMich / ETH Zürich）. *Is Custom Congestion Control a Bad Idea for Circumvention Tools?* FOCI, 2025. [PDF](https://petsymposium.org/foci/2025/foci-2025-0001.pdf)（说明 Brutal 遇到限速时可能把速率下降误判为丢包并加大发送，因此不应填写高于实际容量的目标值。）
- [2] Shan D., Jiang L., Zhang P., Li H., Tang Y., Jiang W., Ren F.（西安交通大学 / 中南大学 / 清华大学）. *Enforcing Fairness in the Traffic Policer Among Heterogeneous Congestion Control Algorithms*. IEEE/ACM ToN, 2024. [DOI](https://doi.org/10.1109/TNET.2023.3276410)（无缓冲令牌桶监管下 BBR/Brutal 与普通 CUBIC 流的公平性。）
- [3] IETF. *RFC 9002: QUIC Loss Detection and Congestion Control*, 2021. [RFC 9002](https://www.rfc-editor.org/info/rfc9002)
- [4] Abrol A., Mohan P. M., Truong-Huu T., Gurusamy M.（SIT / A*STAR）. *BBR Congestion Control Algorithms: Evolution, Challenges and Future Directions*. ACM Computing Surveys, 2026. [DOI](https://doi.org/10.1145/3793537)
- [5] Mishra A., Joshi R., Leong B., Rastogi L.（NUS / IIT Kanpur）. *Keeping an Eye on Congestion Control in the Wild with Nebby*. ACM SIGCOMM, 2024. [DOI](https://doi.org/10.1145/3651890.3672223)
