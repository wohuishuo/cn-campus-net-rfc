```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0003                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0003: 17 节点多协议跨境实测与共享故障域（SRLG）拓扑分析

## Abstract

本文完整记录 2026 年 12 月 24–25 日（`02:01 CST`）对同一台日本东京 VPS 上 17 个生产节点（9 个直连独立节点 + 8 个经 `dialer-proxy` 链式叠加节点）的实网基线测试，揭示“冷连慢、热连快”的量化成因与 `mobile.yaml` 单协议失联隐患。

## 1. 拓扑与共享风险链路组（SRLG）

```text
[客户端]
   ├── 直连 UDP/QUIC (2 个): JP-HY2 (443/udp), JP-TUIC (8443/udp)  <── 旧手机订阅只有这 2 个!
   ├── 直连 TCP (7 个):      JP-REALITY-DIRECT, JP-ANYTLS-DIRECT, JP-TROJAN-DIRECT,
   │                         JP-SS-DIRECT (shadow-tls), JP-XHTTP-DIRECT, JP-WS-DIRECT,
   │                         JP-GRPC-DIRECT
   └── 链式叠加 TCP→QUIC (8 个):
         ├── 经 JP-REPAIR-ENTRY (fallback[TUIC, HY2]): 7 个协议节点
         └── 经 JP-HY2: JP-GRPC
                                │
                                ▼
                   [单一物理宿主 vps-tyo-test]  <── 全站 17 节点共同 SRLG
```

关键结构结论：**17 个节点中仅 9 个真正独立**；8 个链式节点均共享 UDP/QUIC 第一跳。一旦网络封禁 UDP，这 8 个链式节点与 2 个直连 QUIC 节点（合计 **10/17**）将同时中断。

## 2. 17 节点同窗口实测基线（Path B，`02:01 CST`，当时 HY2 为 BBR）

测量条件：隔离 `verge-mihomo.exe`，`interface-name: WLAN`，每节点 10 次冷 HTTPS 探测 + 热 keep-alive 复用 + `1 MiB` 单流下载 + `512 KiB` 单流上传。完整原始样本见 [`data/2026-12/v3-p0-17nodes.json`](../data/2026-12/v3-p0-17nodes.json)。

| 节点 | 传输 / 链路 | 成功率 (10 次) | 冷连 p50 (ms) | 热复用 p50 (ms) | 抖动 (ms) | DL `1M` (Mbps) | UL `512K` (Mbps) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `JP-TUIC` | UDP/QUIC (直连) | 100% | 537.84 | 258.60 | 103.41 | 12.66 | 10.92 |
| `JP-GRPC` | grpc → `JP-HY2` | 100% | 519.13 | 230.11 | 100.90 | 12.56 | 12.63 |
| `JP-ANYTLS` | anytls → `REPAIR` | 100% | 547.49 | 251.96 | 151.64 | 7.78 | 7.41 |
| `JP-XHTTP` | xhttp → `REPAIR` | 100% | 824.53 | 297.45 | 288.39 | 7.53 | 10.07 |
| `JP-WS` | ws → `REPAIR` | 100% | 1070.49 | 249.03 | 370.89 | 7.50 | 11.51 |
| `JP-SS` | shadow-tls → `REPAIR` | 100% | 1061.64 | 250.65 | 260.24 | 7.12 | 11.22 |
| `JP-GRPC-RECOVERED` | grpc → `REPAIR` | 100% | 542.98 | 257.62 | 92.60 | 6.87 | 10.63 |
| `JP-TROJAN` | trojan → `REPAIR` | 100% | 808.65 | 243.84 | 290.58 | 5.56 | 6.25 |
| `JP-HY2` *(BBR 旧态)* | UDP/QUIC (直连) | 100% | **510.77** | 253.84 | 91.27 | 5.11 | 3.39 |
| `JP-ANYTLS-DIRECT` | TCP/anytls (直连) | 100% | 622.62 | 804.39 | **59.99** | **5.05** | **2.97** |
| `JP-REALITY` | vless → `REPAIR` | 100% | 783.81 | 246.82 | 98.90 | 3.50 | 2.92 |
| `JP-SS-DIRECT` | TCP/shadow-tls | 100% | 1436.09 | 280.45 | 1280.47 | 1.72 | 2.45 |
| `JP-XHTTP-DIRECT` | TCP/xhttp | 100% | 1725.60 | 292.57 | 691.76 | 1.52 | 2.14 |
| `JP-REALITY-DIRECT` | TCP/vless | 100% | 1081.25 | 220.24 | 1383.92 | 1.43 | TIMEOUT |
| `JP-TROJAN-DIRECT` | TCP/trojan | 100% | 1274.84 | 247.58 | 1146.70 | 1.16 | 2.24 |
| `JP-WS-DIRECT` | TCP/ws | **90%** | 1446.85 | 270.80 | 1371.74 | 0.90 | 1.94 |
| `JP-GRPC-DIRECT` | TCP/grpc | 100% | 1625.25 | 266.60 | 830.96 | **TIMEOUT** | **TIMEOUT** |

## 3. “刚打开很慢、连上后还可以”的定量解释

直连 TCP 节点冷连接达 `1081–1726 ms`，而同一隧道热复用仅 `220–293 ms`（**4.9×–6.1× 落差**）。底层 RTT 仅 ~250 ms，说明冷启动期丢掉一个 SYN 或 ClientHello 包就会撞上 OS 约 `1,000 ms` 的 RTO 超时重传。

## 4. 重要纠正：同名协议 ≠ 等价路径

`V3` 报告中“同一 gRPC 服务端走 QUIC 得 `12.56/12.63 Mbps`，直连 TCP 超时”证明问题在底层 TCP 路径，但不能把 `JP-GRPC`（走 `JP-HY2`）当作 `JP-GRPC-DIRECT` 的修复替代。后续 `RFC 0004` 严格在直连 TCP 路径内部完成因果判别与修复。
