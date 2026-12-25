```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0009                           cn-campus-net-rfc
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0009: 无效或退化的配置清单（2026-12 对照实验）

## Abstract

跨境高丢包环境下，多项常见代理调优参数在单因素交错对照中出现吞吐下降、延迟升高或连接失败。本文汇总 11 项被否决、证伪或替换的方案及其原始 JSON 证据路径，并注明极小样本的统计功效限制。

## 1. 症状、根因与直接建议

- **症状**：应用社区常见调优参数后，吞吐下降、并发速率降低、重传增多或出现额外超时。
- **根因**：将小包响应延迟（0 字节 HTTP 204、0-RTT 握手耗时）误判为持续吞吐，或在服务端控速路径上放大客户端突发窗口、调大 `udp-mtu` 触发分片丢失。

直接建议：

```yaml
# Hysteria2：保留默认接收窗口与默认 udp-mtu (1197)，不设 aggressive / cwnd: 128
# down/up 在样本路径下止步 150/180 Mbps，避免更高设定引入无效重传
type: hysteria2
down: "150 Mbps"
up: "180 Mbps"

# TUIC：关闭 reduce-rtt，使用 bbr_meta_v1 替代默认 bbr (bbr_meta_v2)
type: tuic
congestion-controller: bbr_meta_v1
reduce-rtt: false

# AnyTLS：不设 min-idle-session: 2
# 策略组：吞吐量级不同的节点使用 fallback，不使用 url-test
```

## 2. 无效或退化的配置清单（NR-1 至 NR-11）

表中 `JP-HY2`、`JP-TUIC`、`JP-QUIC-FAST`、`JP-ANYTLS-DIRECT` 为 `data/2026-12/` 原始 JSON 中的测试节点名，仅供溯源。

| 编号 | 尝试方案 | 原预期 | 实测结果（原始 JSON） | 裁决 |
| --- | --- | --- | --- | --- |
| NR-1 | 客户端 `JP-HY2` 设 `bbr-profile: aggressive` + `cwnd: 128` | 加速下载启动 | `4 MiB` 下载 `8.88 → 1.85 Mbps`；`cwnd=128` 时 `4×1M` `0/4`（`v5-ceiling-sweep.json`） | 否决（下行由服务端控制，客户端激进突发打满队列） |
| NR-2 | `JP-TUIC` 设 `reduce-rtt: true`（0-RTT） | 降低冷连耗时、提速 | 冷 TLS 降 `-37%`，但下载 `8.77 → 2.67 Mbps`、`bloat` 升至 `+458 ms`（`v5-brutal-sweep-4m.json`） | 否决 |
| NR-3 | `JP-HY2` 客户端自定义 `8 MiB` QUIC 接收窗口（`win8M`） | 消除默认窗口限制 | 3 轮 p50 `8 MiB` 下载 `34.06 → 26.57 Mbps`，`OVH 10 MiB` `18.01 → 15.79 Mbps`（`v6-confirm-3round.json`） | 否决（保持默认窗口） |
| NR-4 | `JP-HY2` 客户端 `down` 提至 `200–250 Mbps` | 突破 `34 Mbps` 单流 | 单流中位数回落至 `29.8–30.0 Mbps`，增加无效重传包（`v6-high-brutal-sweep.json`） | 否决（止步 `150/180`） |
| NR-5 | 将 `phi-fallback` 内核补丁设为生产默认 | 加快故障切换 | 5 次独立随机注入下首请求均 `5/5`，但 `p95` 恢复延迟 `1093 → 2082.5 ms`（近 `2×` 退化）（`v4-fault-injection-5ev.json`） | 否决转正（仅保留研究） |
| NR-6 | `JP-QUIC-FAST` 使用 `url-test` 混选 `HY2` 与 `TUIC` | 自动选最快节点 | 0 字节 ping 误切至慢速 `TUIC`，`PAR8` `38.49 → 25.47`、`OVH10` `17.90 → 9.65`（`v6-live-e2e-urltest-bug.json`） | 否决（改用 `fallback`） |
| NR-7 | 假说“gRPC/H2 帧是直连超时唯一主因” | 更换非 H2 即可解决 | 同路径非 H2 的 `JP-ANYTLS-DIRECT` 同样 `0/2` 下载超时并连报 `3002 ms SSLEOFError`（`v4-g006-discriminate.json`） | 证伪 |
| NR-8 | 选用“国际型轻量 200M”作为优化入口 | 低价获得低延迟直连 | 官方文档标示 `BGP 非中国优化`，回程仍绕路丢包 | 否决 |
| NR-9 | `JP-HY2` 调大 `udp-mtu` 至 `1250/1280/1350` | 降低分片头开销 | 3 轮确认随 MTU 增大单调退化：`1197` **`32.45/98.77/18.85`** → `1350` **`16.89/44.67/10.11`**（`v7-confirm-mtu-tuic.json`） | 否决（保留默认 `1197`） |
| NR-10 | `JP-ANYTLS-DIRECT` 设 `min-idle-session: 2` | 减少冷连握手 | R2 `DL1` 与 `UL1` 双失败，默认配置全通（`v7-proto-alg.json`），与 `mihomo#1891` 一致 | 否决 |
| NR-11 | `JP-TUIC` 使用默认 `bbr`（实为 `bbr_meta_v2`） | 新算法表现更优 | 5 轮对照落后于 `bbr_meta_v1`（3 轮确认 UL `11.54` vs **`38.71 Mbps`**、DL `2/3` vs **`3/3`**）（`v7-confirm-mtu-tuic.json`） | 已替换上线 |

## 3. 归因注意事项

1. 小包响应延迟下降不等同于持续下载带宽提升（见 NR-2 与 NR-6）。
2. 单次故障注入后的 10 个连续请求不等于 10 次独立故障事件；按独立事件计后，NR-5 暴露出 `p95` 退化。
3. 经外层 QUIC 转发的 `JP-GRPC` 与直连的 `JP-GRPC-DIRECT` 属于不同路径，不可混用结论。

## 4. 勘误与统计功效说明（2026-12-25 复核，#196–#202, #216）

- **极小样本功效**（#196–#198）：`n=3` 双样本 Mann-Whitney 精确双侧 p 值下界为 `0.10 > 0.05`（检验功效为 `0%`）；`2/3 vs 3/3` 与 `4/5 vs 5/5` 的 Fisher 精确检验 `p = 1.000`；`n=5` 计算经验 `p95` 会将 `80%` 权重压在单一最大极值上。上述 `n=2/3/5` 裁决仅作为工程初筛启发式，正式结论需在独立时间窗下扩充样本至功效 `>=0.8`（`n>=15–30`，尾部 `p95` 建议 `n>=60`）。
- **多重比较与早停偏差**（#199, #200）：跨 11 项配置与 17 个节点的多重比较未施加 Holm-Bonferroni 或 BH 校正；“5 轮初筛 + 3 轮确认即发布”的自适应停时存在赢家诅咒风险。
- **令牌桶排空与交互作用**（#201, #202）：相邻交错压测轮次间应插入 `>=90 s` 静默排空窗，避免前轮欠债污染。NR-7 中非 H2 协议同样超时仅否定了“唯一主因”，未否定 H2 多路复用状态机对故障持续时长的放大效应。
- **`phi-fallback` 模型失配**（#216）：高斯 `φ-accrual` 假设心跳分布平稳，而跨境重尾双峰 RTT 的单次毛刺会使标准差 `σ` 骤升并钝化后续故障检测斜率（可改用 MAD 稳健尺度估计）。此外，[`patches/mihomo-phi-fallback.patch`](../patches/mihomo-phi-fallback.patch) 已补齐完整 `phi_fallback.go`，并修复 `ListenPacketContext` 缺失 `onDialFailed`、空切片及 NaN 防护（#063）。

## 相关论文与标准

- [1] Wang W., Xue D., Kumar P., Ensafi R., Mishra A.（UMich / ETH Zürich）. *Is Custom Congestion Control a Bad Idea for Circumvention Tools?* FOCI, 2025. [PDF](https://petsymposium.org/foci/2025/foci-2025-0001.pdf)（解释 NR-4：Brutal 在限速下降时误判丢包并反加速。）
- [2] Zeynali D., Weyulu E. N., Fathalli S., Feldmann A., Chandrasekaran B.（MPI / VU）. *Promises and Potential of BBRv3*. PAM, 2024 (Best Paper). [PDF](https://pam2024.cs.northwestern.edu/pdfs/paper-59.pdf)（解释 NR-11：BBRv2/v3 的 `2%` 丢包率阈值在较高丢包下偏保守。）
- [3] Binkle J., Raghavajosyula V., Heinrich T., Feldmann A., Zirngibl J., Fiebig T.（Saarland / MPI / TU Wien）. *The Internet's Path MTUs: How Big Can You Go?* ACM IMC, 2026. [PDF](https://zirngibl.github.io/files/binkle2026pmtu.pdf)（解释 NR-9：接入边缘 `20.6%` 路径低于 1500 B。）
- [4] Hayashibara N. et al.（JAIST）. *The φ Accrual Failure Detector*. IEEE SRDS, 2004. [DOI](https://doi.org/10.1109/RELDIS.2004.1353004)（NR-5 原型与重尾 RTT 下的检测钝化边界。）
