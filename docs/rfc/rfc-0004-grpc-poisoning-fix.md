```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0004                                    RelayLab
Category: Best Current Practice / Experimental           December 2026
Status: CONFIG DEPLOYED / GO PATCH SHADOW (-race PASS)
```

# RFC 0004: Mihomo `gun.go` gRPC 故障连接复用与 5 秒握手截断修复

## Abstract

本规范定位 `MetaCubeX/mihomo v1.19.35` 中 `transport/gun/gun.go` 在丢包直连 TCP 上“小包全通、大包超时且后续请求连续挂死”的成因：默认单连接不驱逐故障连接与硬编码 5 秒 TLS 握手截断。本文提供适用于原版内核的纯配置缓解方案，并记录经 `-race` 验证的可选 Go 补丁及实验边界。

## 1. 问题、成因与直接配置

- **问题**：`gRPC-direct` 节点小包请求全部成功，但 `1 MiB` 大包经常触发超时，且失败后紧随的请求在 `target_tls` 阶段以 `0 B` 挂死。
- **成因**：`transport/gun/gun.go` 默认强设 `maxConnections=1`、关闭 ping 健康检查、`C.DefaultTLSTimeout = 5s` 硬编码截断，且 `RoundTrip` 报错后不关闭空闲连接，导致故障连接被继续复用。
- **直接配置（原版 Mihomo 可用，零内核改动）**：

```yaml
grpc-opts:
  grpc-service-name: proxygrpc
  max-connections: 2
  ping-interval: 15
```

> 说明：`gun-resilient-recovery: true` 是自定义 Go 补丁选项（见 [`patches/gun-resilient-recovery.patch`](../patches/gun-resilient-recovery.patch)），**不是原版 Mihomo 内置字段**。原版未打补丁的内核会忽略该未知键；仅使用原版内核时只需配置上方 `max-connections` 与 `ping-interval`。

## 2. 源码定位（`MetaCubeX/mihomo v1.19.35`）

```text
transport/gun/gun.go:399-401  maxConnections==0 && minStreams==0 && maxStreams==0  =>  强设 maxConnections=1
transport/gun/gun.go:309-312  SendPingTimeout = PingInterval (0 = 不做健康检查), PingTimeout = 0
transport/gun/gun.go:265      context.WithTimeout(ctx, C.DefaultTLSTimeout)          // 硬编码 5s
transport/gun/gun.go:368-373  RoundTrip(request) 报错后不调用 CloseIdleConnections()
transport/gun/gun.go:440-442  numStreams == 0 时无条件复用同一 *Transport（即使上一流刚超时）
```

## 3. 故障复现与对照判别

以下数据均在固定 6s 空闲超时 / 15s 总截止时间下测得（原始数据：`v4-grpc-repro-r1.json`、`v4-grpc-ovh-diag2.json`，节点名 `JP-GRPC-DIRECT`）：

1. `0 B`、`64 KiB`、`256 KiB` 小包全部成功。
2. `1 MiB` 下载在 `mihomo-baseline.exe`（推进至 `286,998 B` / `13.12 s`）和官方 `verge-mihomo.exe`（`839,324 B` / `13.73 s`）均于 `body_download` 阶段触顶 `IdleTimeout`。
3. 非 Cloudflare 目标 `proof.ovh.net` 命中 `5023.27 ms` `target_tls SSLEOFError`（吻合 `C.DefaultTLSTimeout = 5s`）。
4. 失败后紧随的 `1 MiB` 上传在 `target_tls` 阶段以 `0 B` 挂死 `6029–6042 ms IdleTimeout`。

为排除“gRPC 帧独有吞吐瓶颈”假说，`v4-g006-discriminate.json` 在同一直连 TCP 路径上对照测试：

- `ArmC_ANYTLS_Direct`（非 H2）：`1 MiB` 下载 `0/2` 失败（分别于 `597 KB` / `662 KB` 卡死），随后两次 `64 KiB` 恢复探测均在 `3002 ms` 报 `SSLEOFError`。
- `ArmA_GRPC_Base`（gRPC）：`2/2` 下载通过（`2.01 / 1.17 Mbps`），2 并发 `512 KiB` 合计 `2.14 Mbps`。

结论：**gRPC 帧本身并非直连低速根因**；共因是直连 TCP 丢包上限叠加故障后的坏连接复用。

## 4. 两阶段修复与三时间窗 A/B 实测

- **阶段 1（纯配置）**：设置 `max-connections: 2`、`ping-interval: 15`（见第 1 节）。
- **阶段 2（可选 Go 补丁，默认关闭 `gun-resilient-recovery: false`）**：[`patches/gun-resilient-recovery.patch`](../patches/gun-resilient-recovery.patch) 开启后将外层握手超时由 `5s` 放宽至 `10s`，设置 `PingTimeout=5s`，并在 `RoundTrip` 报错时原子标记故障状态、调用 `CloseIdleConnections()` 并驱逐坏 `*Transport`。

`v4-ab-3win.json`（Cloudflare 两窗 `n=6` 对 + `proof.ovh.net` `n=5` 对）对照结果：

| 方案 | `CF DL 1M` | `CF UL 1M` | `OVH DL 1M` (未见目标) | 全量完成率 | 有效吞吐 (Mbps) | 配对 SR 差 95% CI (vs A) |
| --- | --- | --- | --- | --- | --- | --- |
| `A_Base`（原版默认） | `3/6` | `5/6` | `0/5` | `8/17` (47.1%) | 0.428 | — |
| `B1_CfgPool2Ping`（纯配置） | `2/6` | `5/6` | `4/5` | `11/17` (64.7%) | 0.752 | `[-23.5, +52.9] pp` *(OVH `[+40, +100]`)* |
| `B2_GunPatch`（补丁） | `4/6` | `6/6` | `5/5` | `15/17` (88.2%) | 1.150 | `[+5.9, +70.6] pp` *(OVH `[+100, +100]`)* |

## 5. 补丁验证命令与状态

在 Alpine `kikuchi-gcc` 环境（`go1.25.10 linux/amd64` + `gcc 15.2.0`）运行：

```bash
CGO_ENABLED=1 go test -race -v -count=1 ./transport/gun/...
```

结果：`PASS (1.019s)`，未检出数据竞态。

未将补丁合入生产默认的原因：

- `v4-ab-3win.json` 测试期间未捕获驱逐触发日志（`matched_lines=0`）。
- 单独看 Cloudflare 切片（`n=6`），置信区间仍跨 `0`，证据尚不充分。
- 成功样本中位速率未高于基线，改善来自减少连续超时而非提高峰值速率。

当前模板策略：`configs/*-v6-template.yaml` 中显式写入 `gun-resilient-recovery: true` 仅供补丁构建使用；原版未打补丁内核会忽略该未知键，仅生效 `B1` 纯配置。

## 6. 局限与勘误

- **因果混杂与样本合并边界**：`B1` 同时修改了 `max-connections` 与 `ping-interval`；`B2` 同时修改了握手超时 `5s→10s`、`PingTimeout=5s` 与 `RoundTrip` 故障标记驱逐，且驱逐日志命中为 `0`。`OVH 0/5 → 5/5` 仅凭放宽 `5s` 握手上限即可解释。此外，合并异质切片（CF DL/UL + OVH）及序列相关的同轮 DL/UL 样本会低估标准误，后续需以 `2×2×2` 全析因、同质切片 `n>=30` 及区组自举重估。
- **跨载荷回退**：在 `RFC 0006` 的 `2 MiB` 下载测试中，采用相同 `B1` 配置（`max-connections: 2, ping-interval: 15`）的 `JP-GRPC-DIRECT` 成功率降至 `1/3`（`0.28 Mbps`），说明纯配置未彻底解决大载荷下双连接均超时的问题。
- **补丁已修复项**（`patches/gun-resilient-recovery.patch`）：
  - 排除单流 `context.Canceled` 误标记为连接故障。
  - `getTransport()` 等待活跃流归零后再关闭退役连接。
  - `NewTransport` 入口统一归一化 `gunCfg == nil`。
  - 启用弹性恢复且未配正数 `ping-interval` 时默认注入 `15s`。
- **仍待上游或后续补丁处理**：
  - `vmess.go` / `trojan.go` 透传 `ResilientRecovery`。
  - 响应体下载阶段的卡死检测。
  - 独立拆分拨号超时与 TLS 握手超时预算。
  - `StreamGunWithConn` 关闭联动与 `Client.Close()` 等待回收。
  - 上游 `gun.go` 中 `SetDeadline` 的读写互斥锁（`1s` 单元测试未覆盖该并发交错）。

## 7. References

- [`patches/gun-resilient-recovery.patch`](../patches/gun-resilient-recovery.patch)
- `v4-grpc-repro-r1.json` · `v4-grpc-ovh-diag2.json` · `v4-g006-discriminate.json` · `v4-ab-3win.json`

## 相关论文与标准

- [1] IETF. *RFC 9218: Extensible Prioritization Scheme for HTTP*, 2022. [RFC 9218](https://www.rfc-editor.org/info/rfc9218)
- [2] Xiao J., Li Q., Zhao D., Zuo X., Tang W., Jiang Y.（鹏城实验室 / 清华大学深研院）. *Themis: A passive-active hybrid framework with in-network intelligence for lightweight failure localization*. Computer Networks, 2024. [DOI](https://doi.org/10.1016/j.comnet.2024.110836)（被动筛查结合主动确认的故障检测思路。）
- [3] 上游相关讨论：[MetaCubeX/mihomo#3273](https://github.com/MetaCubeX/mihomo/issues/3273)（缺少 `ping-interval` 导致死连接堆积）。
- [4] Sander C., Kunze I., Wehrle K.（RWTH Aachen）. *Analyzing the Influence of Resource Prioritization on HTTP/3 HOL Blocking and Performance*. IFIP TMA, 2022. [PDF](https://tma.ifip.org/2022/wp-content/uploads/sites/11/2022/06/tma2022-paper28.pdf)（随机丢包与突发丢包下 H2/H3 队头阻塞差异。）
- [5] Harsh V., Meng T., Godfrey P. B., Agrawal K.（UIUC / LBNL）. *Flock: Accurate Network Fault Localization at Scale*. ACM CoNEXT, 2023. [DOI](https://doi.org/10.1145/3595289)
