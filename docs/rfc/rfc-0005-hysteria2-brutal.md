```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0005                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE (Deployed in Production V6)
```

# RFC 0005: Hysteria2 Brutal 拥塞控制协商与高丢包链路提速实践

## Abstract

本文记录将线上 Hysteria2 服务端从 `ignore-client-bandwidth: true`（强制回退 BBR）安全升级为向后兼容的 Brutal 协商模式（`up: "250 Mbps", down: "180 Mbps"`），在 `254 ms / 25%` 丢包的跨境 IPv4 路径上将 3 轮 p50 单流 `8 MiB` 下载从原 BBR 有效吞吐 `3.77 Mbps` 提升至 `34.06 Mbps`（`9.0×`），8 并发峰值达 `59.06 Mbps`，单流上传冲至 `88.02 Mbps`（峰值 `101.32 Mbps`）。

## 1. 为什么 BBR 会崩而 Brutal 不会

- **BBR**：在随机高丢包（`25%–40%`）叠加 `254 ms` RTT 的跨国普通路由上，极易误判拥塞并剧烈压低发送窗口。
- **Hysteria2 Brutal**：按客户端声明的带宽上限恒速 pacing 发送，并按近 5 秒窗口内 ACK/丢包比例做补偿（源码 `sing-quic/hysteria2/congestion/brutal.go:17` 限定 `minAckRate = 0.8`，最大补偿 `1.25×`）。

## 2. 向后兼容性源码证明（零旧客户端中断）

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

- **旧客户端**（未配 `up/down`）发 `Rx==0` → 走 `else` → 继续用原 BBR，**完全不断线**。
- **新客户端**（显式配 `down/up`）→ 服务端取 `min(client_rx, server_up)` 并切换 `BrutalSender`。
- **易错坑点**：服务端 `up` 限制**用户下载**，`down` 限制**用户上传**；且 `common/utils/mbps.go:9` 正则 `^(\d+)\s*([KMGT]?)([Bb])ps$` **要求大写 `Mbps`**，小写 `mbps` 会静默解析成 `0`！

## 3. 完整扫参与拐点数据

| 档位 (`down / up`) | `8 MiB` DL p50 (Mbps) | `8×2 MiB` 并发 p50 | `8 MiB` UL p50 | `OVH 10 MiB` p50 | bloat p50 (ms) |
| --- | --- | --- | --- | --- | --- |
| 旧默认 BBR *(n=3)* | 18.17 *(eff **3.77**, `2/3`)* | 3.17 *(4×1M)* | 14.06 *(4M)* | 14.16 (`2/2`) | +30.6 |
| `50 / 25` *(手机线上)* | 22.77 *(eff 22.25, `3/3`)* | 15.23 *(4×1M)* | 17.43 *(4M)* | 15.06 (`2/2`) | +2.2 |
| `75 / 30` *(V5 桌面)* | 21.22 (`3/3`) | 29.79 (`8/8`) | 26.08 (`3/3`) | 13.70 (`3/3`) | +167.9 |
| `100 / 60` | 34.41 (`2/2`) | 42.31 (`8/8`) | 47.46 (`2/2`) | — | -3.0 |
| `120 / 100` | 27.74 (`2/2`) | 50.07 (`8/8`) | 57.12 (`2/2`) | — | +684.8 |
| `150 / 140` | 35.16 (`2/2`) | 44.16 (`8/8`) | 82.01 (`2/2`) | — | -888.2 |
| **`150 / 180` *(V6 桌面线上)*** | **34.06** *(峰 38.66)* | **43.34** *(峰 **59.06**)* | **88.02** *(峰 **96.79**)* | **18.01** (`3/3`) | **-1.0** |
| `200 / 180` | 29.99 *(峰 42.04)* | 46.86 (`8/8`) | 62.23 (`2/2`) | — | -4.5 |
| `250 / 180` | 29.84 (`2/2`) | 46.00 (`8/8`) | **98.68** *(峰 **101.32**)* | — | +12.8 |

VPS 侧核对：`InErrors=0`、`RcvbufErrors=0`、`SndbufErrors=0`，`MemAvailable=465.45 MiB`，`load_1m=0.095`。

## 4. 为什么桌面选 `150/180` 而手机保留 `50/25`

- 桌面：下载拐点在 `120–150 Mbps`（再往上单流不再增长且增加多余发包）；上行在 `180 Mbps` 仍可接近 `100 Mbps`。
- 手机：蜂窝信号抖动大、电量敏感；固定过高的 Brutal 目标会浪费流量与续航，故保守保留 `50/25`（且已在离线 `FlClash 0.8.93` 解析验证通过）。

## 5. 勘误与边界补充（2026-12-25 ACL 审稿复核）

- **BBR 退化表述收窄（#082）**：上文“BBR 会崩”特指 Hysteria2 回退路径及 `bbr_meta_v2` 含 `2% LossThresh` 的行为，**并非所有 BBR 范式失效**（见 `RFC 0014`：同一链路上经典 BBRv1 `bbr_meta_v1` 上行达 `38.71 Mbps`）。
- **Brutal 超配废包与接收窗口混杂（#084, #093, #122）**：在 `8` 并发实测峰值约 `59.06 Mbps` 的链路上设 `down: 150 Mbps`、`up: 180 Mbps`（依据本场景实测上行 `88–101 Mbps` 高于下行），在丢包 `≥20%` 时 `minAckRate=0.8` 会放大 `1.25×` 恒速注入废包；且未调大 `max-stream-receive-window`（默认 `6 MiB`），单流 `34 Mbps` 拐点混杂了 QUIC 流控窗口与 RTT 重传队头阻塞。弱网或共享移动链路严禁照搬 `150/180`。
- **双端模式互斥与静默回零（#083, #123）**：官方服务端开启 `ignore-client-bandwidth: true` 强制 BBR 时，客户端若仍填 `up`/`down` 会直接返回握手 `404`；且上游 `StringToBps` 对小写 `mbps` 等非法格式静默返回 `0` 而不报错。

## 6. References

- `data/2026-12/v5-brutal-sweep-4m.json` · `data/2026-12/v5-brutal-knee-8m.json` · `data/2026-12/v5-ovh-10m.json`
- `data/2026-12/v6-high-brutal-sweep.json` · `data/2026-12/v6-confirm-3round.json`
