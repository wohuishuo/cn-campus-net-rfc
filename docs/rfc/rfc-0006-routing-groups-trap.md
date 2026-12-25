```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0006                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE (Deployed in Production V6)
```

# RFC 0006: `url-test` 静默降速陷阱、TCP 兜底排名与手机六节点架构

## Abstract

本文揭示 Clash/Mihomo 中常见的两个配置误区：① 将 Brutal `JP-HY2` 与普通 `JP-TUIC` 混放在 `url-test` 组里，仅凭 0 字节 `generate_204` ping 就把大流量误切去慢速节点；② 手机订阅只放 UDP/QUIC 节点导致封 UDP 网络 100% 失联。本文给出已上线验证的分层 `fallback` 架构与直连 TCP 实测排名。

## 1. 为什么 `url-test` 会把快线切回慢线

在 `v6-live-e2e-urltest-bug.json` vs `v6-live-final-fallback.json` 的真实对照中，两个配置唯一差异是 `JP-QUIC-FAST` 组类型：

| `JP-QUIC-FAST` 类型 | 实际选中 | `8 MiB` DL | `8×2 MiB` 并发 DL | `8 MiB` UL | `OVH 10 MiB` DL |
| --- | --- | --- | --- | --- | --- |
| `url-test`（`tolerance: 120`） | **`JP-TUIC`（误切）** | 31.43 Mbps | 25.47 Mbps | 76.49 Mbps | 9.65 Mbps |
| `fallback [JP-HY2, JP-TUIC]` | **`JP-HY2`（预期）** | 27.52 Mbps | **38.49 Mbps (+51%)** | **80.09 Mbps** | **17.90 Mbps (+85.5%)** |

原因很朴素：`url-test` 测的是 0 字节 HTTP 204 响应时间，完全看不到拥塞控制差异与持续下载带宽。**只有吞吐同量级的节点才适合 `url-test`；快慢差异悬殊的协议（Brutal HY2 vs BBR TUIC vs 直连 TCP）必须用分层 `fallback`。**

## 2. 直连 TCP 兜底实测排名（`n=3` 随机交错）

来自 `data/2026-12/v5-tcp-rank.json`（`2 MiB` DL / `1 MiB` UL，`JP-GRPC-DIRECT` 已启用 `max-connections: 2, ping-interval: 15`）：

| 排名 | 节点 | `2 MiB` DL 成功率 | DL p50 / 有效 (Mbps) | `1 MiB` UL 成功率 | UL p50 (Mbps) |
| --- | --- | --- | --- | --- | --- |
| 1 | **`JP-ANYTLS-DIRECT`** | **`3/3`** | **1.52 / 1.48** | **`3/3`** | **5.35** *(峰 16.23)* |
| 2 | `JP-TROJAN-DIRECT` | `2/3` | 1.44 / 0.74 | `2/3` | 4.12 |
| 3 | `JP-SS-DIRECT` *(shadow-tls)* | `1/3` | 1.47 / 0.30 | `2/3` | 4.47 |
| 4 | `JP-GRPC-DIRECT` *(pool2/ping15)* | `1/3` | 1.12 / 0.28 | `2/3` | 2.66 |

因此线上旧 `JP-AUTO` 把 `JP-SS`/`JP-TROJAN` 排在 `JP-ANYTLS-DIRECT` 之前是不合理的，V6 已按实测重排。

## 3. 手机端六节点分层架构（消除 0% 存活死穴）

旧版 `mobile.yaml` 仅含 `JP-TUIC` 与 `JP-HY2`，遇到封 UDP 网络即完全断网。V6 架构（见 [`configs/mobile-v6-template.yaml`](../configs/mobile-v6-template.yaml)）：

```text
JP-MOBILE (select)
  └── JP-MOBILE-AUTO (fallback, interval: 30, lazy: false, max-failed-times: 2)
        ├── JP-MOBILE-QUIC (fallback, interval: 45, lazy: true)
        │     ├── JP-HY2   (Brutal 50/25 Mbps, 省电低抖动)
        │     └── JP-TUIC  (BBR, secondary QUIC)
        └── JP-MOBILE-TCP  (fallback, interval: 45, lazy: true)
              ├── JP-ANYTLS-DIRECT
              ├── JP-TROJAN-DIRECT
              ├── JP-SS-DIRECT
              └── JP-GRPC-DIRECT (max-connections: 2, ping-interval: 15)
```

- 模拟 100% 封 UDP Wi-Fi（`data/2026-12/v5-live-verify.json`）：旧版可用率 **`0%`**，新版在 **`5.04 s`** 内切换至 TCP 并完成 `HTTPS 204` 与 `256 KiB` 下载。
- 安卓模拟器 `medium_phone` 安装 `FlClash-0.8.93-android-arm64-v8a.apk` 实测导入解析 **零 `logcat` 错误**（离线环境，真机数据面仍标 `NOT TESTED`）。

## 4. 勘误与模板更新说明（2026-12-25 ACL 审稿复核）

- **模板已修正项**：`configs/mobile-v6-template.yaml` 已改为父组 `lazy: true, interval: 45`、子组 `QUIC: interval: 15` / `TCP: interval: 30`（满足分层单调性并保护蜂窝射频休眠，#131/#132）；`dns.nameserver` 改绑顶层 `#JP-MOBILE` 防止手动切节点时 DNS/数据脑裂（#138）；`GLOBAL` 组补充 `DIRECT` 逃生项（#140）；`JP-TUIC` 补充 `max-udp-relay-packet-size: 1250`（#129）；`JP-ANYTLS-DIRECT`/`JP-TROJAN-DIRECT` 统一 `client-fingerprint: chrome`（#134）；`JP-SS-DIRECT` 关闭裸 `udp`（#130）。
- **上游 `fallback` 已知局限（#085–#089, #136, #137）**：上游 Mihomo `fallback.go` 仅判断布尔存活而不比较 `LastDelay`（主路劣化至 `4900 ms` 仍压制 `25 ms` 备路）、缺失恢复迟滞窗口、且 `ListenPacketContext` 报错漏调 `onDialFailed`；高丢包场景须注意 `timeout: 5000` 在冷 TLS 抖动与劣质长延迟之间的权衡。
- **端口共命运与持久化提醒（#133, #139）**：`JP-TUIC` 与 `JP-ANYTLS-DIRECT` 共用 `8443` 端口（分别 UDP/TCP），若防火墙按 `(IP, 8443)` 双协议联动封锁将连坐切换；`store-selected: true` 会持久化手动选中的裸节点，切换至封 UDP 网络后须手动切回 `JP-MOBILE-AUTO`。
