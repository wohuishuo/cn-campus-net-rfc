```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0006                           cn-campus-net-rfc
Category: Best Current Practice                          December 2026
Status: ACTIVE
```

# RFC 0006: `url-test` 误切慢速节点、TCP 兜底排序与移动端分层 `fallback` 配置

## Abstract

在 Clash / Mihomo 中将持续吞吐差异较大的协议放入同一 `url-test` 组时，0 字节 HTTP 204 探测延迟容易将流量误切至慢速节点。移动端若仅配置 UDP/QUIC 节点，在封禁 UDP 的网络中会完全失联；本文给出分层 `fallback` 配置、TCP 兜底排序实测数据及已知上游局限。

## 1. 症状、根因与直接修复

- **症状 1**：已配置高吞吐 Hysteria2 节点，实际并发下载速率却偏低。
- **症状 2**：移动设备接入封禁 UDP 的公共 Wi-Fi 或校园网后无法访问外网。
- **根因 1**：`url-test` 仅测量 0 字节 `generate_204` 响应耗时，不衡量拥塞控制差异与持续带宽。
- **根因 2**：订阅中缺少独立直连 TCP 兜底节点。

将策略组改为分层 `fallback`，并确保 `dns.nameserver` 绑定顶层选择组、`GLOBAL` 保留 `DIRECT`（完整脱敏模板见 [`configs/mobile-v6-template.yaml`](../configs/mobile-v6-template.yaml)）：

```yaml
proxy-groups:
  - name: MOBILE-SELECT
    type: select
    proxies:
      - MOBILE-AUTO
      - GROUP-QUIC
      - GROUP-TCP
      - HY2-NODE
      - TUIC-NODE
      - ANYTLS-TCP
      - TROJAN-TCP
      - SS-TCP
      - GRPC-TCP

  - name: MOBILE-AUTO
    type: fallback
    proxies:
      - GROUP-QUIC
      - GROUP-TCP
    url: https://www.gstatic.com/generate_204
    expected-status: "204"
    interval: 45
    timeout: 5000
    lazy: true
    max-failed-times: 2

  - name: GROUP-QUIC
    type: fallback
    proxies:
      - HY2-NODE
      - TUIC-NODE
    url: https://www.gstatic.com/generate_204
    expected-status: "204"
    interval: 15
    timeout: 5000
    lazy: true
    max-failed-times: 2

  - name: GROUP-TCP
    type: fallback
    proxies:
      - ANYTLS-TCP
      - TROJAN-TCP
      - SS-TCP
      - GRPC-TCP
    url: https://www.gstatic.com/generate_204
    expected-status: "204"
    interval: 30
    timeout: 5000
    lazy: true
    max-failed-times: 2

  - name: GLOBAL
    type: select
    proxies:
      - MOBILE-SELECT
      - MOBILE-AUTO
      - GROUP-TCP
      - DIRECT

dns:
  nameserver:
    - https://1.1.1.1/dns-query#MOBILE-SELECT
```

上例节点名为通用占位符；下文实测表格保留原始 JSON 中的数据集节点名以便溯源。

## 2. `url-test` 与 `fallback` 对照实测

对照数据来自 `data/2026-12/v6-live-e2e-urltest-bug.json` 与 `data/2026-12/v6-live-final-fallback.json`，唯一差异为策略组类型（原始数据集组名 `JP-QUIC-FAST`，成员 `JP-HY2` 与 `JP-TUIC`）：

| 策略组类型 | 实际选中节点 | `8 MiB` DL | `8×2 MiB` 并发 DL | `8 MiB` UL | `OVH 10 MiB` DL |
| --- | --- | --- | --- | --- | --- |
| `url-test`（`tolerance: 120`） | `JP-TUIC`（误切） | 31.43 Mbps | 25.47 Mbps | 76.49 Mbps | 9.65 Mbps |
| `fallback [JP-HY2, JP-TUIC]` | `JP-HY2`（预期） | 27.52 Mbps | **38.49 Mbps (+51%)** | **80.09 Mbps** | **17.90 Mbps (+85.5%)** |

仅当候选节点吞吐处于同一量级时才适合使用 `url-test`。Brutal HY2、BBR TUIC 与直连 TCP 之间吞吐差异显著，应采用分层 `fallback`。

## 3. 直连 TCP 兜底排序（`n=3` 随机交错）

数据来源：`data/2026-12/v5-tcp-rank.json`（测试负载 `2 MiB` DL / `1 MiB` UL；数据集节点 `JP-GRPC-DIRECT` 已启用 `max-connections: 2, ping-interval: 15`）：

| 排名 | 数据集节点名 | `2 MiB` DL 成功率 | DL p50 / 有效 (Mbps) | `1 MiB` UL 成功率 | UL p50 (Mbps) |
| --- | --- | --- | --- | --- | --- |
| 1 | `JP-ANYTLS-DIRECT` | `3/3` | 1.52 / 1.48 | `3/3` | 5.35（峰 16.23） |
| 2 | `JP-TROJAN-DIRECT` | `2/3` | 1.44 / 0.74 | `2/3` | 4.12 |
| 3 | `JP-SS-DIRECT`（`shadow-tls`） | `1/3` | 1.47 / 0.30 | `2/3` | 4.47 |
| 4 | `JP-GRPC-DIRECT`（`pool2/ping15`） | `1/3` | 1.12 / 0.28 | `2/3` | 2.66 |

若旧策略将 Shadowsocks 或 Trojan 排在 AnyTLS 之前，应按实测稳定性与有效吞吐重新排序。

## 4. 移动端六节点分层结构与封 UDP 验证

旧版订阅仅含两个 UDP 节点（数据集节点名 `JP-TUIC` 与 `JP-HY2`），遇到封 UDP 网络时完全不可用。调整为六节点分层结构（2 个 QUIC + 4 个独立 TCP 兜底）：

```text
JP-MOBILE (select)
  └── JP-MOBILE-AUTO (fallback, interval: 45, lazy: true, max-failed-times: 2)
        ├── JP-MOBILE-QUIC (fallback, interval: 15, lazy: true)
        │     ├── JP-HY2   (Brutal 50/25 Mbps)
        │     └── JP-TUIC  (bbr_meta_v1, secondary QUIC)
        └── JP-MOBILE-TCP  (fallback, interval: 30, lazy: true)
              ├── JP-ANYTLS-DIRECT
              ├── JP-TROJAN-DIRECT
              ├── JP-SS-DIRECT
              └── JP-GRPC-DIRECT (max-connections: 2, ping-interval: 15)
```

注：初版上线时曾使用父组 `interval: 30, lazy: false`、子组 `interval: 45, lazy: true`；现行模板 [`configs/mobile-v6-template.yaml`](../configs/mobile-v6-template.yaml) 已按第 5 节审稿要求调整为上述周期与 `lazy` 参数。

- **封 UDP 模拟验证**（`data/2026-12/v5-live-verify.json`）：在模拟 100% 封 UDP Wi-Fi 下，旧版可用率 `0%`；六节点分层配置在 **`5.04 s`** 内切换至 TCP 并完成 `HTTPS 204` 与 `256 KiB` 下载（可用率 `100%`）。
- **离线客户端解析**：在安卓模拟器 `medium_phone` 安装 `FlClash-0.8.93-android-arm64-v8a.apk`，导入模板解析零 `logcat` 错误（离线环境，真机数据面标记为 `NOT TESTED`）。

## 5. 勘误与已知局限（2026-12-25 复核）

- **模板修正项**：[`configs/mobile-v6-template.yaml`](../configs/mobile-v6-template.yaml) 已将父组改为 `lazy: true, interval: 45`、子组改为 `QUIC: interval: 15` 与 `TCP: interval: 30`，以满足分层单调性并降低移动蜂窝射频唤醒（#131/#132）；`dns.nameserver` 绑定顶层 `#JP-MOBILE` 避免手动切换节点时 DNS 与数据出口分离（#138）；`GLOBAL` 增加 `DIRECT` 逃生项（#140）；`JP-TUIC` 增加 `max-udp-relay-packet-size: 1250`（#129）；`JP-ANYTLS-DIRECT` 与 `JP-TROJAN-DIRECT` 统一 `client-fingerprint: chrome`（#134）；`JP-SS-DIRECT` 关闭裸 `udp`（#130）。
- **上游 `fallback` 局限**（#085–#089, #136, #137）：Mihomo 上游 `fallback.go` 仅判断布尔存活状态，不比较 `LastDelay`（主路劣化至 `4900 ms` 仍压制 `25 ms` 备路），缺乏恢复迟滞窗口，且 `ListenPacketContext` 报错时漏调 `onDialFailed`。高丢包环境下需在冷 TLS 抖动与长延迟误驻留之间权衡 `timeout: 5000`。
- **端口共用与状态持久化**（#133, #139）：模板中 `JP-TUIC`（UDP）与 `JP-ANYTLS-DIRECT`（TCP）共用 `8443` 端口，若防火墙按 `(IP, 8443)` 双协议同时封锁会导致两个节点一并失效。`store-selected: true` 会持久化手动选中的单节点，进入封 UDP 网络后需手动切回自动 `fallback` 组。

## 相关论文与标准

- [1] Hayashibara N., Défago X., Yared R., Katayama T.（JAIST）. *The φ Accrual Failure Detector*. IEEE SRDS, 2004. [DOI](https://doi.org/10.1109/RELDIS.2004.1353004)（连续怀疑度故障检测模型，用于对照固定超时探测。）
- [2] Zohaib A., Zao Q., Sippe J., Alaraj A., Houmansadr A., Durumeric Z., Wustrow E.（UMass / GFW Report / Stanford / CU Boulder）. *Exposing and Circumventing SNI-based QUIC Censorship of the Great Firewall of China*. USENIX Security, 2025. [PDF](https://www.usenix.org/system/files/usenixsecurity25-zohaib.pdf)（说明为何移动端需在 UDP/QUIC 之外保留独立直连 TCP 备用节点。）
- [3] 上游相关缺陷：[MetaCubeX/mihomo#1758](https://github.com/MetaCubeX/mihomo/issues/1758)、[#3337](https://github.com/MetaCubeX/mihomo/issues/3337)（`url-test` 失效锁定）。
- [4] Mishra A., Leong B.（NUS）. *Containing the Cambrian Explosion in QUIC Congestion Control*. ACM IMC, 2023. [PDF](https://www.comp.nus.edu.sg/~bleong/publications/imc2023-quic.pdf)（不同 QUIC 协议实现吞吐差距大，不能只靠 0 字节延迟选路。）
