```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0004                                    RelayLab
Category: Best Current Practice / Experimental           December 2026
Status: CONFIG DEPLOYED / GO PATCH SHADOW (-race PASS)
```

# RFC 0004: Mihomo `gun.go` gRPC 连接中毒与 5 秒握手截断修复

## Abstract

针对 `JP-GRPC-DIRECT` 在实网中“小包 10/10 全通、大包超时且引发连续挂死”的典型异常，本文通过判别实验否定“gRPC 独有吞吐瓶颈”假说，定位 `transport/gun/gun.go` 的单连接中毒复用与硬编码 5 秒 TLS 截断缺陷，并给出纯配置缓解（已上线）与经 WSL Linux `-race` 验证的可逆 Go 补丁。

## 1. 矛盾复现与阶段定位

在 `v4-grpc-repro-r1.json` 与 `v4-grpc-ovh-diag2.json` 中（固定 6s 空闲超时 / 15s 总截止时间）：
1. `JP-GRPC-DIRECT` 的 0 字节小包、`64 KiB`、`256 KiB` 均成功。
2. `1 MiB` 下载在 `mihomo-baseline.exe`（推进至 `286,998 B` / `13.12 s`）和官方 `verge-mihomo.exe`（`839,324 B` / `13.73 s`）均于 `body_download` 阶段触顶 `IdleTimeout`。
3. 独立非 Cloudflare 目标 `proof.ovh.net` 命中 **`5023.27 ms` `target_tls SSLEOFError`**（精确吻合 `C.DefaultTLSTimeout = 5s`）。
4. 失败后**紧随其后的 `1 MiB` 上传**立即在 `target_tls` 阶段 **`0 B` 挂死 `6029–6042 ms IdleTimeout`**。

## 2. 判别实验：否定 H3（gRPC 帧独有瓶颈）

在 `v4-g006-discriminate.json` 中，同一直连 TCP 路径对比：
- `ArmC_ANYTLS_Direct`（非 H2）：`1 MiB` 下载 `0/2` 全败（`597 KB`/`662 KB` 卡死），且随后两次 `64 KiB` 恢复探测均在 `3002 ms` 报 `SSLEOFError`。
- `ArmA_GRPC_Base`（gRPC）：`2/2` 下载通过（`2.01 / 1.17 Mbps`），2 并发 `512 KiB` 合计 `2.14 Mbps`。

结论：**gRPC 帧本身不是直连低速的根因**；共因是直连 TCP 丢包天花板叠加故障后的坏连接复用（连接中毒）。

## 3. 源码定位（`MetaCubeX/mihomo v1.19.35`）

```text
transport/gun/gun.go:399-401  maxConnections==0 && minStreams==0 && maxStreams==0  =>  强设 maxConnections=1
transport/gun/gun.go:309-312  SendPingTimeout = PingInterval (0 = 不做健康检查), PingTimeout = 0
transport/gun/gun.go:265      context.WithTimeout(ctx, C.DefaultTLSTimeout)          // 硬编码 5s
transport/gun/gun.go:368-373  RoundTrip(request) 报错后不调用 CloseIdleConnections()
transport/gun/gun.go:440-442  numStreams == 0 时无条件复用同一 *Transport（哪怕上一流刚超时）
```

## 4. 两阶段单因素修复与三时间窗 A/B 实测

- **阶段 1（纯配置，原版内核零风险，已上线）**：
  ```yaml
  grpc-opts:
    grpc-service-name: proxygrpc
    max-connections: 2
    ping-interval: 15
  ```
- **阶段 2（最小 Go 补丁，默认关闭 `gun-resilient-recovery: false`，[`patches/gun-resilient-recovery.patch`](../patches/gun-resilient-recovery.patch)）**：开启后外层握手 `5s→10s`、`PingTimeout=5s`、`RoundTrip` 报错原子标记 `poisoned` 并 `CloseIdleConnections()` + 驱逐坏 `*Transport`。

在 `v4-ab-3win.json`（CF 两窗 `n=6` 对 + 未见目标 `proof.ovh.net` `n=5` 对）中：

| 方案 | `CF DL 1M` | `CF UL 1M` | `OVH DL 1M` (未见目标) | 全量完成率 | 有效吞吐 (Mbps) | 配对 SR 差 95% CI (vs A) |
| --- | --- | --- | --- | --- | --- | --- |
| `A_Base`（原版默认） | `3/6` | `5/6` | **`0/5`** | `8/17` (47.1%) | 0.428 | — |
| `B1_CfgPool2Ping`（纯配置） | `2/6` | `5/6` | **`4/5`** | `11/17` (64.7%) | 0.752 | `[-23.5, +52.9] pp` *(OVH `[+40, +100]`)* |
| `B2_GunPatch`（补丁） | `4/6` | **`6/6`** | **`5/5`** | **`15/17` (88.2%)** | **1.150** | **`[+5.9, +70.6] pp`** *(OVH `[+100, +100]`)* |

## 5. 验证状态与诚实边界

- **WSL Linux `-race` 门槛已通过**：在 Alpine `kikuchi-gcc`（`go1.25.10 linux/amd64` + `gcc 15.2.0`）运行 `CGO_ENABLED=1 go test -race -v -count=1 ./transport/gun/...`，`PASS (1.019s)`，零数据竞态。
- **未合入生产默认的原因**：`v4-ab-3win.json` 期间未捕获驱逐触发日志（`matched_lines=0`），CF 切片单看 `n=6` 仍跨 0（`EVIDENCE_INSUFFICIENT`），且成功样本中位速率未超基线——改善来自**消除连续超时**而非峰值提速。
- **线上 V6 策略**：已上线零风险的 `B1` 纯配置；`B2` 保持为默认关闭影子构建，待补跑带计数器日志的大样本验证（注：`configs/*-v6-template.yaml` 已显式写入 `gun-resilient-recovery: true` 供补丁构建使用；原版未打补丁 Mihomo 内核会忽略该未知键）。

## 6. 勘误与审稿复核说明（2026-12-25 ACL 审稿）

- **因果混杂与样本合并边界（#090, #091）**：`B1` 同时变更了 `max-connections` 与 `ping-interval`，`B2` 同时变更了握手超时 `5s→10s`、`PingTimeout=5s` 与 `RoundTrip` 标毒驱逐，且驱逐日志命中为 `0`；独立靶标 `OVH 0/5 → 5/5` 仅凭放宽 5s 握手上限即可解释。此外合并异质切片（CF DL/UL + OVH）及存在序列相关的同轮 DL/UL 样本会低估标准误，后续需以 `2×2×2` 全析因、同质切片 `n>=30` 及区组自举重估。
- **跨载荷回退记录（#092）**：在 `RFC 0006` 的 `2 MiB` 下载实测中，采用相同 `B1`（`max-connections: 2, ping-interval: 15`）的 `JP-GRPC-DIRECT` 成功率跌至 `1/3`（`0.28 Mbps`），说明 `B1` 并未根治大载荷下的双连接双双超时问题。
- **补丁已修复项与待上游处理项（#065–#077）**：
  - `patches/gun-resilient-recovery.patch` 已修复：排除单流 `context.Canceled` 误毒化（#066）、`getTransport()` 等待活跃流归零后再关闭退役连接（#065）、`NewTransport` 入口统一归一化 `gunCfg == nil`（#071）、启用弹性恢复且未配正数 `ping-interval` 时默认注入 `15s`（#072）。
  - 仍待上游/后续补丁演进：`vmess.go`/`trojan.go` 透传 `ResilientRecovery`（#067）、响应体阶段卡死检测（#068）、独立拆分拨号与 TLS 超时预算（#069, #077）、`StreamGunWithConn` 关闭联动与 `Client.Close()` 等待回收（#073, #074）、上游 `gun.go` `SetDeadline` 读写互斥锁（#076；1s 单测未覆盖该并发交错）。
