```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0003                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0003: 多协议代理冷热连接实测与共同依赖拓扑分析

## Abstract

本规范分析同一台跨境 VPS 上 17 个多协议代理节点（9 个直连 + 8 个链式）的同窗口基线测量结果，量化直连 TCP 冷连接慢于热复用 4.9×–6.1× 的成因。同时指出多节点链式叠加共享 UDP 第一跳及单宿主共同依赖问题，给出防止封禁 UDP 时全量断联的分组兜底配置。

## 1. 问题、成因与推荐分组配置

- **问题**：网页首次打开明显偏慢（`1.08–1.73 s`），连接建立后恢复正常（`220–293 ms`）；订阅看似有多个节点，但切换到封禁 UDP 的网络后全部无法使用。
- **成因**：高丢包直连 TCP 在冷启动期丢掉 SYN 或 ClientHello 包，触发 OS 约 `1,000 ms` 的 RTO 重传；链式叠加节点与直连 QUIC 共同依赖 UDP 第一跳，且旧移动端订阅仅包含 UDP/QUIC 节点、无 TCP 兜底。
- **推荐分组配置**（将节点名替换为你的实际节点；至少保留 1 个独立直连 TCP 节点作为兜底）：

```yaml
proxy-groups:
  - name: PROXY
    type: fallback
    url: http://www.gstatic.com/generate_204
    interval: 60
    proxies:
      - HY2             # 直连 UDP/QUIC
      - TUIC            # 直连 UDP/QUIC
      - AnyTLS-direct   # 独立直连 TCP 兜底，勿经 dialer-proxy 走 UDP
```

## 2. 拓扑与共同依赖分析

参考拓扑中包含 17 个节点，全部指向同一台宿主 VPS（全站共同单点故障）：

```text
[客户端]
   ├── 直连 UDP/QUIC (2 个): HY2 (443/udp), TUIC (8443/udp)  <── 旧移动端订阅仅包含这 2 个
   ├── 直连 TCP (7 个):      REALITY-direct, AnyTLS-direct, Trojan-direct,
   │                         SS-direct (shadow-tls), XHTTP-direct, WS-direct,
   │                         gRPC-direct
   └── 链式叠加 TCP→QUIC (8 个):
         ├── 经 fallback[TUIC, HY2]: 7 个协议节点
         └── 经 HY2: gRPC-over-HY2
                                │
                                ▼
                        [单一宿主 VPS]  <── 全部 17 节点的共同依赖
```

结构结论：**17 个节点中仅 9 个在传输层真正独立**；8 个链式节点均依赖 UDP/QUIC 第一跳。一旦网络封禁 UDP，8 个链式节点与 2 个直连 QUIC 节点（合计 **10/17**）将同时中断。

## 3. 同窗口实测基线（Path B）

- **测试时间与环境**：2026-12-24 至 2026-12-25（`02:01 CST`），同一台日本东京 VPS；当时 `HY2` 处于 BBR 模式。
- **测量方法**：隔离 `verge-mihomo.exe`，绑定 `interface-name: WLAN`；每节点执行 10 次冷 HTTPS 探测 + 热 keep-alive 复用 + `1 MiB` 单流下载 + `512 KiB` 单流上传。
- **原始数据与节点溯源**：[`data/2026-12/v3-p0-17nodes.json`](../data/2026-12/v3-p0-17nodes.json)。下表保留原始数据集中的节点名以便核对 JSON 字段。

| 数据集节点名 | 传输 / 链路 | 成功率 (10 次) | 冷连 p50 (ms) | 热复用 p50 (ms) | 抖动 (ms) | DL `1M` (Mbps) | UL `512K` (Mbps) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `JP-TUIC` | UDP/QUIC (直连) | 100% | 537.84 | 258.60 | 103.41 | 12.66 | 10.92 |
| `JP-GRPC` | grpc → `JP-HY2` | 100% | 519.13 | 230.11 | 100.90 | 12.56 | 12.63 |
| `JP-ANYTLS` | anytls → `REPAIR` | 100% | 547.49 | 251.96 | 151.64 | 7.78 | 7.41 |
| `JP-XHTTP` | xhttp → `REPAIR` | 100% | 824.53 | 297.45 | 288.39 | 7.53 | 10.07 |
| `JP-WS` | ws → `REPAIR` | 100% | 1070.49 | 249.03 | 370.89 | 7.50 | 11.51 |
| `JP-SS` | shadow-tls → `REPAIR` | 100% | 1061.64 | 250.65 | 260.24 | 7.12 | 11.22 |
| `JP-GRPC-RECOVERED` | grpc → `REPAIR` | 100% | 542.98 | 257.62 | 92.60 | 6.87 | 10.63 |
| `JP-TROJAN` | trojan → `REPAIR` | 100% | 808.65 | 243.84 | 290.58 | 5.56 | 6.25 |
| `JP-HY2` *(BBR 旧态)* | UDP/QUIC (直连) | 100% | 510.77 | 253.84 | 91.27 | 5.11 | 3.39 |
| `JP-ANYTLS-DIRECT` | TCP/anytls (直连) | 100% | 622.62 | 804.39 | 59.99 | 5.05 | 2.97 |
| `JP-REALITY` | vless → `REPAIR` | 100% | 783.81 | 246.82 | 98.90 | 3.50 | 2.92 |
| `JP-SS-DIRECT` | TCP/shadow-tls | 100% | 1436.09 | 280.45 | 1280.47 | 1.72 | 2.45 |
| `JP-XHTTP-DIRECT` | TCP/xhttp | 100% | 1725.60 | 292.57 | 691.76 | 1.52 | 2.14 |
| `JP-REALITY-DIRECT` | TCP/vless | 100% | 1081.25 | 220.24 | 1383.92 | 1.43 | TIMEOUT |
| `JP-TROJAN-DIRECT` | TCP/trojan | 100% | 1274.84 | 247.58 | 1146.70 | 1.16 | 2.24 |
| `JP-WS-DIRECT` | TCP/ws | 90% | 1446.85 | 270.80 | 1371.74 | 0.90 | 1.94 |
| `JP-GRPC-DIRECT` | TCP/grpc | 100% | 1625.25 | 266.60 | 830.96 | TIMEOUT | TIMEOUT |

## 4. 冷热延迟差异与路径等价性说明

- **冷连与热复用落差**：直连 TCP 节点冷连为 `1081–1726 ms`，同一隧道热复用为 `220–293 ms`（差距 `4.9×–6.1×`）。在底层 RTT 约 `250 ms` 的条件下，冷启动期丢失单个 SYN 或 ClientHello 即会撞上 OS 约 `1,000 ms` 的 RTO 重传。
- **同名协议不等价**：上表中 `JP-GRPC`（经 `JP-HY2` 链路）为 `12.56 / 12.63 Mbps`，而 `JP-GRPC-DIRECT`（直连 TCP）双向超时。这表明问题出在底层 TCP 传输路径，但链式 `gRPC-over-HY2` 不能视为直连 gRPC 的修复；直连 TCP 路径内的根因定位与修复见 [RFC 0004](rfc-0004-grpc-poisoning-fix.md)。

## 5. References

- [`data/2026-12/v3-p0-17nodes.json`](../data/2026-12/v3-p0-17nodes.json)

## 相关论文与标准

- [1] Xue D., Kallitsis M., Houmansadr A., Ensafi R.（UMich / UMass / Merit）. *Fingerprinting Obfuscated Proxy Traffic with Encapsulated TLS Handshakes*. USENIX Security, 2024. [PDF](https://www.usenix.org/system/files/usenixsecurity24-xue-fingerprinting.pdf)（分析 SS/VMess/VLESS/Trojan 嵌套 TLS 握手与复用对流特征的影响。）
- [2] Xue D., Stanley R., Kumar P., Ensafi R.（UMich）. *The Discriminative Power of Cross-layer RTTs in Fingerprinting Proxy Traffic*. NDSS, 2025. [PDF](https://www.ndss-symposium.org/wp-content/uploads/2025-966-paper.pdf)（对比传输层 RTT 与端到端应用层 RTT 差异。）
- [3] Zhang X., Jin S., He Y., Mao Z. M., Hassan A., Qian F., Zhang Z.-L.（UMich / USC / UMN）. *QUIC is not Quick Enough over Fast Internet*. ACM WWW, 2024. [arXiv](https://arxiv.org/abs/2310.09423)（高速链路上用户态 QUIC 与内核 TCP 的开销边界。）
- [4] Muthuraj N., Eghbal N., Lu P.（University of Alberta）. *Replication: "Taking a long look at QUIC"*. ACM IMC, 2024. [DOI](https://doi.org/10.1145/3646547.3688453)（抖动乱序下 QUICv1 NACK、CUBIC 与 BBR 的对比。）
- [5] IETF. *RFC 9000: QUIC*, 2021. [RFC 9000](https://www.rfc-editor.org/info/rfc9000) · *RFC 9002: QUIC Loss Detection and Congestion Control*, 2021. [RFC 9002](https://www.rfc-editor.org/info/rfc9002)
