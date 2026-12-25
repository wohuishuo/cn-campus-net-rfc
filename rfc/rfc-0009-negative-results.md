```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0009                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE (Negative Results Registry)
```

# RFC 0009: 负结果与被否决方案登记簿（请勿再踩这些坑）

## Abstract

互联网教程里流传着大量“调大这个参数就飞起”的经验贴，但在真实跨境高丢包环境下往往产生反作用。本文专门登记 2026-12 在严格单因素交错对照下**失败或退化**的方案，避免后来者重复踩坑。

## 负结果汇总表

| 编号 | 尝试方案 | 原预期 | 实测结果（原始 JSON） | 裁决 |
| --- | --- | --- | --- | --- |
| NR-1 | 客户端 `JP-HY2` 设 `bbr-profile: aggressive` + `cwnd: 128` | 加速下载启动 | `4 MiB` 下载 `8.88 → 1.85 Mbps`；`cwnd=128` 时 `4×1M` `0/4` (`v5-ceiling-sweep.json`) | **否决**（下行由服务端控制，客户端激进突发打爆队列） |
| NR-2 | `JP-TUIC` 设 `reduce-rtt: true`（0-RTT） | 降冷连、提速 | 冷 TLS 虽降 `-37%`，但下载 `8.77 → 2.67 Mbps`、`bloat` 飙至 `+458 ms` (`v5-brutal-sweep-4m.json`) | **否决** |
| NR-3 | `JP-HY2` 客户端自定义 `8 MiB` QUIC 接收窗口 (`win8M`) | 消除默认窗口限制 | 3 轮 p50 `8 MiB` 下载 `34.06 → 26.57 Mbps`，`OVH 10 MiB` `18.01 → 15.79 Mbps` (`v6-confirm-3round.json`) | **否决**（保持默认窗口） |
| NR-4 | `JP-HY2` 把客户端 `down` 拉升至 `200–250 Mbps` | 突破 `34 Mbps` 单流 | 单流中位数回落至 `29.8–30.0 Mbps`，仅多发无效重传包 (`v6-high-brutal-sweep.json`) | **否决**（止步 `150/180`） |
| NR-5 | 把 `phi-fallback` 内核补丁设成生产默认 | 更快故障转移 | 5 次独立随机注入下首请求均 `5/5`，但 **p95 恢复延迟 `1093 → 2082.5 ms`（近 2× 退化）** (`v4-fault-injection-5ev.json`) | **否决转正**（仅保留研究） |
| NR-6 | `JP-QUIC-FAST` 使用 `url-test` 混选 `HY2` 与 `TUIC` | 自动选最快节点 | 0 字节 ping 误切至慢速 `TUIC`，`PAR8` `38.49 → 25.47`、`OVH10` `17.90 → 9.65` (`v6-live-e2e-urltest-bug.json`) | **否决**（改用 `fallback`） |
| NR-7 | 假说“gRPC/H2 帧是直连超时唯一主因” | 换非 H2 即可解决 | 同路径非 H2 的 `JP-ANYTLS-DIRECT` 同样 `0/2` 下载超时并连报 `3002 ms SSLEOFError` (`v4-g006-discriminate.json`) | **证伪** |
| NR-8 | 盲买“国际型轻量 200M”替代优化线路 | 低价 80ms 直连 | 官方文档明确标注 `BGP 非中国优化`，回程仍绕路丢包 | **避坑** |
| NR-9 | `JP-HY2` 调大 `udp-mtu` 至 `1250/1280/1350` | 减少分片头开销 | 3 轮确认随 MTU 增大单调退化：`1197` **`32.45/98.77/18.85`** → `1350` **`16.89/44.67/10.11`** (`v7-confirm-mtu-tuic.json`) | **否决**（保留默认 `1197`） |
| NR-10 | `JP-ANYTLS-DIRECT` 设 `min-idle-session: 2` | 消除冷连握手 | R2 `DL1` 与 `UL1` 双失败（默认全通）(`v7-proto-alg.json`)，吻合 `mihomo#1891` | **否决** |
| NR-11 | `JP-TUIC` 使用默认 `bbr`（实为 `bbr_meta_v2`） | 更新算法更快 | 5 轮对照被 `bbr_meta_v1` 完胜（3 轮确认 UL `11.54` vs **`38.71 Mbps`**、DL `2/3` vs **`3/3`**）(`v7-confirm-mtu-tuic.json`) | **已替换上线** |

## 方法论教训

1. **绝不把“小包延迟变低”等价于“下载变快”**（见 NR-2 与 NR-6）。
2. **绝不把“单次故障后的 10 个请求”算成 10 次故障事件**（修正后 NR-5 暴露了 p95 退化）。
3. **绝不把“换走 QUIC 的 `JP-GRPC`”当成“修好了直连 `JP-GRPC-DIRECT`”**。

## 统计功效与因果识别勘误（2026-12-25 ACL 审稿复核，#196–#202, #216）

- **极小样本功效为零（#196–#198）**：`n=3` 双样本 Mann-Whitney 精确双侧 p 值下界为 `0.10 > 0.05`（检验功效为 `0%`）；`2/3 vs 3/3` 与 `4/5 vs 5/5` 的 Fisher 精确检验 `p = 1.000`；`n=5` 强算经验 `p95` 将 `80%` 权重压在单一最大极值上。本文所有 `n=2/3/5` 裁决应视为**工程初筛启发式**，正式结论须扩充至满足功效 `>=0.8` 的独立时间窗样本（`n>=15–30`，尾部 `p95` 建议 `n>=60`）。
- **多重比较与早停偏差（#199, #200）**：跨 11 项负结果与 17 节点的多重比较未施加 Holm-Bonferroni / BH 校正；“5 轮初筛 + 3 轮短确认即上线”的自适应停时存在赢家诅咒风险。
- **令牌桶排空与交互修饰（#201, #202）**：相邻交错压测轮次间应插入 `>=90 s` 静默排空窗避免 carryover 欠债污染；NR-7 中非 H2 协议同样超时只否定了“唯一主因”，未否定 H2 多路复用状态机对故障**持续时长**的传染放大效应。
- **`phi-fallback` 模型失配（#216）**：经典高斯 `φ-accrual` 假设心跳分布平稳，而跨境重尾双峰 RTT 的单次毛刺会使标准差 `σ` 暴涨并钝化后续故障检测斜率（可改用 MAD 稳健尺度估计）。另注：`patches/mihomo-phi-fallback.patch` 已补齐完整 `phi_fallback.go` 并修复 `ListenPacketContext` 缺失 `onDialFailed`、空切片与 NaN 防护（#063）。
