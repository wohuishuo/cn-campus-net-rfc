```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0007                           cn-campus-net-rfc
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0007: VPS 回程路由、IPv6 默认路由缺失与夜间掉速排查

## Abstract

即使 VPS 自身出口带宽充足，若跨境回程经过拥堵互联节点，客户端软件调优也无法消除高基础 RTT 与高丢包。本文提供分路径诊断命令、双向 `MTR` 实测数据、晚高峰丢包抓拍结果及入口机选型参考，并列明测量方法局限。

## 1. 症状、根因与排查命令

- **症状**：VPS 出口测速达数百 Mbps，但客户端 RTT 长期停留在 `254 ms` 附近、丢包较高，或在 `00:00` 后及晚高峰速率骤降、直连 TCP 超时。
- **根因**：IPv4 回程经拥堵普通互联（如 NTT → 163/4837）；或客户端缺失 IPv6 默认路由 `::/0`，无法尝试更低延迟的 IPv6 路径。高丢包时段（`p >= 0.25`）主要受丢包率限制，而非单纯的 `254 ms` 传播延迟。

在客户端与 VPS 分别执行以下命令以定位故障段：

```powershell
# 客户端（Windows PowerShell）：检查是否存在 IPv6 默认路由，及本地至国内公共 DNS 丢包
Get-NetRoute -AddressFamily IPv6 -DestinationPrefix "::/0"
ping -n 8 223.5.5.5
```

```bash
# VPS 侧：确认容器重启计数，并对客户端方向做 IPv4 / IPv6 双向路由观测
docker inspect <proxy-container> --format '{{.RestartCount}}'
mtr -rwzc 10 <CLIENT_IPV4_OR_REF_IP>
mtr -6 -rwzc 10 <CLIENT_IPV6_OR_REF_IP>
```

## 2. 双向 `MTR` 与物理路由基线

2026-12-25 对同一台东京 VPS（`Path C`：IPv4 出口 **`703.0 Mbps`**，IPv6 出口 **`948.5 Mbps`**）采集的双向 `MTR` 结果：

| 方向 / 目标网络 | 经过互联 | 实测 RTT | 丢包率 |
| --- | --- | --- | --- |
| 本机校园网 IPv4 → VPS | 普通跨境线路 | `254 ms` | `25%` |
| VPS → 上海电信 | NTT → `202.97`（163 普通网） | `258.6 ms` | `40–80%` |
| VPS → 北京联通 | NTT → `219.158`（4837 普通网） | `333.6 ms` | `40%` |
| VPS → 中国移动 | CMI 直连东京 | `54.8 ms` | `0.0%` |
| VPS → 清华 CERNET | CMI 直连东京 | `51.9 ms` | `0.0%` |
| VPS → 本机校园网 `CERNET2 IPv6` | IPv6 直连 | `133.0 ms` | `0.0%` |
| VPS → 阿里 IPv6 | IPv6 直连 | `49.8 ms` | `0.0%` |

上述数据表明，不同运营商回程的 RTT 基线与丢包率差异显著；仅调整代理客户端拥塞参数无法消除跨洋路由绕行带来的物理延迟下界。

## 3. IPv6 默认网关缺失

样本客户端 `WLAN` 接口已分配校园网 `CERNET2 IPv6` 地址（脱敏为 `2001:db8:cernet::1`），且 VPS 反向 `MTR -6` 为 **`133.0 ms / 0%`** 丢包。但 `Get-NetRoute -AddressFamily IPv6 -DestinationPrefix "::/0"` 返回为空，导致客户端无法主动经 IPv6 建连。若后续恢复 `::/0` 默认路由并开启 VPS IPv6 监听，可开展端到端对照测试。

## 4. 晚高峰（`21:29 CST`）与跨时段观测

- **VPS 侧运行状态**：检查 `metrics.1.jsonl` 与 `metrics.2.jsonl`，容器 `jp-proxy-mihomo-1` 全天 24 小时 `restarts=0`，`load` 为 `0.01–0.70`。证书检查定时器 `jp-proxy-renew.timer`（`23:27 CST`）在证书未到期时不触发容器重启。
- **跨时段速率差异**：同一原 BBR 基线下，`02:01 CST`（`v3-p0-17nodes.json`）仅 `5.11 Mbps DL / 3.39 Mbps UL`，多条直连 TCP 超时；`19:47 CST`（`v5-brutal-knee-8m.json`）为 `14–18 Mbps`。
- **2026-12-25 `21:29 CST` 实时抓拍**（[`v7-peak-41pct-loss-capture.json`](../data/2026-12/v7-peak-41pct-loss-capture.json)）：
  - 国内段 `WLAN → 223.5.5.5`：`8/8`（`0%` 丢包），`avg = 8 ms`（排除本地 Wi-Fi）。
  - VPS 出口直连 Cloudflare：`679.4 Mbps`，`load 0.01`，`UDP` 错误全 `0`（排除服务器瓶颈）。
  - 跨境 IPv4 丢包从下午 `25%` 升至 **`41%`**（`7/12`，`avg = 255 ms`）；反向 `MTR` 中 `CERNET` 第 6 跳出口达 `858.5 ms`，电信 `20–60%`、联通 `40–80%`、移动升至 `40%` 丢包。

同秒各协议对照结果（保留原始 JSON 节点命名）：

| 数据集节点 / 模式 | 下载 (Mbps) | 上传 (Mbps) | 备注 |
| --- | --- | --- | --- |
| `ANYTLS-DIRECT` / `GRPC-DIRECT` | 超时 | 超时 | 直连 TCP 无响应 |
| `HY2 BBR` | `9.60` | `10.23` | 标准 BBR |
| `TUIC bbr_v2` | `6.72` | `7.96` | 默认 `bbr` |
| `TUIC bbr_meta_v1` | `8.09` | `18.94` | 上行较 `bbr_v2` 为 `2.38×` |
| `HY2 Brutal 150/180` | `23.57` | `24.56` | `ttfb 237 ms` |

待执行 `23:50 / 00:15 / 01:00 CST` 连续自动抓拍，以区分校园网 0 点策略变化与跨境回程深夜拥塞。

## 5. 入口机选型参考（2026-12 公开价，无返佣）

当现有落地 VPS 出口充足（如 `703/948 Mbps`）时，可在其前置一台 `1C/1G` 优化线路入口机：

| 方案 | 参考价格 | 说明 |
| --- | --- | --- |
| AWS Lightsail 东京 | `$5/月` / `$0.00672/h` | 按小时计费，可在 `00:00–02:00` 实测后决定保留或删除 |
| GreenCloudVPS 东京 | `$25/月` | 标称三网优化线路（CN2 GIA / 9929 / CMIN2） |
| GoMami 东京 | `$29/月` | 同上 |
| DMIT 东京 | `$29.90/月` | 同上 |
| 搬瓦工大阪/东京 | `$49.99–$89.99/月` | 同上 |
| 阿里云 / 腾讯云国际型轻量 `200M` | `¥25–¥39` | 官方标注“BGP 非中国优化”，不应作为优化入口 |

下单前应在晚高峰与凌晨使用商家 Looking Glass 自测。

## 6. 勘误与测量限制（2026-12-25 复核）

- **反向 `MTR` 与 ICMP 限速**（#169, #172）：第 2 节电信/联通目标为异地公共参考 IP，并非样本校园网真实回程；中间跳 `40%–80%` 丢包可能包含路由器控制面 ICMP 限速成分。`CERNET2 IPv6` 的 `133 ms / 0%` 仅为反向单程，受非对称 BGPv6 选路影响，不足以证明端到端双向延迟减半。
- **IPv6 默认路由缺失原因**（#173）：缺失 `::/0` 路由除上游未下发外，也可能由本地防火墙或 TUN 规则过滤 ICMPv6 RA（Type 134）导致路由老化过期，需在启停代理网卡双态抓包核验。
- **跨时段混淆变量与宿主机指标**（#170, #171, #176, #177）：第 4 节 `02:01 CST`（BBR）与 `19:47 CST`（Brutal `8m`）对比同时混杂了时段与拥塞算法，且未采集宿主机 `%st` CPU 窃取率、`NET_RX` 软中断丢包及 `01:00–02:00` 窗口内的连续 `1 Hz` 双轨流（预建长连接 vs 新建短连接）。在高丢包 `p >= 0.25` 条件下，瓶颈主要为丢包率而非单纯 `254 ms` 传播延迟。
- **按小时测试与双跳转发边界**（#174, #175）：按小时公有云实例可能分配到脏 IP 池或轻载 ECMP 队列，建议跨时段与多网段验证；前置 `1C/1G` 入口机应采用内核四层转发并钳制 MSS，避免双层加密封装引发 MTU 分片与 TCP-in-TCP 重传共振。

## 相关论文与标准

- [1] Fang R., Wang X., Chen Y., Han G., Bao C., Li X.（复旦大学 / 清华大学 CERNET）. *Speeding Up IPv4 Connections via IPv6 Infrastructure (iFudan6)*. ACM SIGCOMM Demo, 2021. [PDF](http://user.informatik.uni-goettingen.de/~ychen/papers/IVI-SIGCOMM21_demo.pdf)（对比 CERNET IPv4 与 CERNET2 IPv6 的校内实测；跨境路由外推边界见 [RFC 0015](rfc-0015-academic-research-dpi-qos.md) 第 5 节。）
- [2] Zhou M., Sun Z., Wang X., Chen Y.（复旦大学）. *Demo: Enhancing the Networking Performance of IPv6 IoT Devices Using Machine Learning and IVI*. ACM SenSys Demo, 2024. [DOI](https://doi.org/10.1145/3666025.3699408)
- [3] Zhuang S., Wang J. H., Wang J., Zhang P.（清华大学 / 北邮）. *Understanding the latency to visit websites in China: an infrastructure perspective*. Computer Networks, 2020. [PDF](https://jessiehuiwang.github.io/files/2020CN_MeasureChina.pdf)
- [4] Almutairi S., Harfoush K., Viniotis Y.（NC State）. *Server, Client, or Relay? Dual-Role Detection of Circumvention Relays*. FOCI, 2026. [PDF](https://www.petsymposium.org/foci/2026/foci-2026-0008.pdf)
- [5] Heitmann N., Niere N., Lange F. G., Somorovsky J.（Paderborn）. *On Russia's Early Introduction of QUIC SNI Censorship*. FOCI, 2026. [PDF](https://www.petsymposium.org/foci/2026/foci-2026-0010.pdf)（跨运营商限速与晚高峰丢包异质性参考。）
