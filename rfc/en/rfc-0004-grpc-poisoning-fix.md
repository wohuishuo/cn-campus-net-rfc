```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0004                                    RelayLab
Category: Best Current Practice / Experimental           December 2026
Status: CONFIG DEPLOYED / GO PATCH SHADOW (-race PASS)
```

# RFC 0004: Mihomo `gun.go` gRPC Faulty Connection Reuse and 5-Second Handshake Truncation Fix

## Abstract

This specification identifies why `transport/gun/gun.go` in `MetaCubeX/mihomo v1.19.35` passes small payloads over lossy direct TCP while timing out on large payloads and stalling subsequent requests: a default single-connection pool that does not evict faulty connections, combined with a hardcoded 5-second TLS handshake timeout. It provides a config-only mitigation for stock Mihomo cores and documents an optional `-race`-verified Go patch along with its experimental limitations.

## 1. Problem, Cause, and Direct Configuration

- **Problem**: `gRPC-direct` succeeds on small requests, but `1 MiB` payloads frequently time out, and subsequent requests stall at `0 B` during `target_tls`.
- **Cause**: `transport/gun/gun.go` defaults to `maxConnections=1`, disables ping health checks, hardcodes `C.DefaultTLSTimeout = 5s`, and does not close idle connections after a `RoundTrip` error, causing faulty connections to be reused.
- **Direct Configuration (works on stock Mihomo, zero core changes)**:

```yaml
grpc-opts:
  grpc-service-name: proxygrpc
  max-connections: 2
  ping-interval: 15
```

> Note: `gun-resilient-recovery: true` is a custom Go patch option (see [`patches/gun-resilient-recovery.patch`](../../patches/gun-resilient-recovery.patch)) and is **not a built-in field in stock Mihomo**. Unpatched upstream cores ignore unknown keys; on stock Mihomo, only `max-connections` and `ping-interval` above are needed.

## 2. Source Localization (`MetaCubeX/mihomo v1.19.35`)

```text
transport/gun/gun.go:399-401  maxConnections==0 && minStreams==0 && maxStreams==0  =>  forces maxConnections=1
transport/gun/gun.go:309-312  SendPingTimeout = PingInterval (0 = no health check), PingTimeout = 0
transport/gun/gun.go:265      context.WithTimeout(ctx, C.DefaultTLSTimeout)          // hardcoded 5s
transport/gun/gun.go:368-373  RoundTrip(request) does not call CloseIdleConnections() on error
transport/gun/gun.go:440-442  unconditionally reuses the same *Transport when numStreams == 0 (even after timeout)
```

## 3. Fault Reproduction and Discrimination

The measurements below used a fixed 6s idle timeout and 15s total deadline (raw data: `v4-grpc-repro-r1.json`, `v4-grpc-ovh-diag2.json`, node `JP-GRPC-DIRECT`):

1. Small payloads (`0 B`, `64 KiB`, `256 KiB`) all succeeded.
2. `1 MiB` downloads hit `IdleTimeout` during `body_download` on both `mihomo-baseline.exe` (stalled at `286,998 B` / `13.12 s`) and official `verge-mihomo.exe` (`839,324 B` / `13.73 s`).
3. Requests to the non-Cloudflare target `proof.ovh.net` hit `5023.27 ms` `target_tls SSLEOFError`, matching `C.DefaultTLSTimeout = 5s`.
4. The `1 MiB` upload immediately following a failure stalled at `0 B` during `target_tls` with `6029–6042 ms IdleTimeout`.

To rule out a gRPC-framing-specific throughput bottleneck, `v4-g006-discriminate.json` ran a controlled comparison on the same direct TCP path:

- `ArmC_ANYTLS_Direct` (non-H2): `1 MiB` downloads failed `0/2` (stalling at `597 KB` and `662 KB`), and both subsequent `64 KiB` recovery probes returned `SSLEOFError` at `3002 ms`.
- `ArmA_GRPC_Base` (gRPC): `2/2` downloads succeeded (`2.01 / 1.17 Mbps`), and 2 concurrent `512 KiB` downloads totaled `2.14 Mbps`.

Conclusion: **gRPC framing itself is not the root cause of low direct speed.** The shared cause is the direct TCP loss ceiling combined with faulty connection reuse after errors.

## 4. Two-Stage Fix and Three-Window A/B Measurements

- **Stage 1 (Config Only)**: Set `max-connections: 2` and `ping-interval: 15` (see Section 1).
- **Stage 2 (Optional Go Patch, default off: `gun-resilient-recovery: false`)**: When enabled, [`patches/gun-resilient-recovery.patch`](../../patches/gun-resilient-recovery.patch) extends the outer handshake timeout from `5s` to `10s`, sets `PingTimeout=5s`, atomically marks the connection faulty on `RoundTrip` error, calls `CloseIdleConnections()`, and evicts the bad `*Transport`.

Comparison results from `v4-ab-3win.json` (two Cloudflare windows, `n=6` pairs, plus `proof.ovh.net`, `n=5` pairs):

| Arm | `CF DL 1M` | `CF UL 1M` | `OVH DL 1M` (unseen target) | Overall Completion | Effective Goodput (Mbps) | Paired SR Diff 95% CI (vs A) |
| --- | --- | --- | --- | --- | --- | --- |
| `A_Base` (stock default) | `3/6` | `5/6` | `0/5` | `8/17` (47.1%) | 0.428 | — |
| `B1_CfgPool2Ping` (config only) | `2/6` | `5/6` | `4/5` | `11/17` (64.7%) | 0.752 | `[-23.5, +52.9] pp` *(OVH `[+40, +100]`)* |
| `B2_GunPatch` (patched) | `4/6` | `6/6` | `5/5` | `15/17` (88.2%) | 1.150 | `[+5.9, +70.6] pp` *(OVH `[+100, +100]`)* |

## 5. Patch Verification Command and Status

Run in the Alpine `kikuchi-gcc` environment (`go1.25.10 linux/amd64` + `gcc 15.2.0`):

```bash
CGO_ENABLED=1 go test -race -v -count=1 ./transport/gun/...
```

Result: `PASS (1.019s)`, with no data races detected.

Reasons the patch has not been promoted to the production default:

- No eviction trigger logs were captured during `v4-ab-3win.json` (`matched_lines=0`).
- On the Cloudflare slice alone (`n=6`), the confidence interval still spans `0`, so evidence remains insufficient.
- Median throughput of successful samples did not exceed the baseline; gains came from fewer consecutive timeouts rather than higher peak speed.

Current template policy: `configs/*-v6-template.yaml` explicitly sets `gun-resilient-recovery: true` solely for patched builds. Stock unpatched cores ignore the unknown key and apply only the `B1` config-only settings.

## 6. Limitations and Errata

- **Confounded Factors and Pooled Sample Boundaries**: `B1` changed `max-connections` and `ping-interval` simultaneously. `B2` changed handshake timeout (`5s→10s`), `PingTimeout=5s`, and `RoundTrip` fault-marking eviction simultaneously, while capturing `0` eviction log lines. The `OVH 0/5 → 5/5` result can be explained by relaxing the `5s` handshake cap alone. Furthermore, pooling heterogeneous slices (CF DL/UL + OVH) and serially correlated DL/UL samples from the same round underestimates standard error. Future evaluation needs a `2×2×2` full-factorial design, homogeneous slices with `n>=30`, and block bootstrapping.
- **Cross-Payload Regression**: In the `2 MiB` download tests of `RFC 0006`, `JP-GRPC-DIRECT` with the same `B1` config (`max-connections: 2, ping-interval: 15`) dropped to `1/3` success (`0.28 Mbps`), showing that config-only tuning does not fully resolve dual-connection timeouts on larger payloads.
- **Issues Already Fixed in the Patch** (`patches/gun-resilient-recovery.patch`):
  - Excluded per-stream `context.Canceled` from being misclassified as a connection fault.
  - Updated `getTransport()` to wait until active streams reach zero before closing a retired connection.
  - Normalized `gunCfg == nil` uniformly at the `NewTransport` entry point.
  - Injected a default `15s` `ping-interval` when resilient recovery is enabled without a positive configured interval.
- **Items Still Pending Upstream or Follow-Up Patching**:
  - Propagating `ResilientRecovery` through `vmess.go` and `trojan.go`.
  - Stall detection during response body downloads.
  - Splitting dial timeout and TLS handshake timeout budgets independently.
  - Coordinated shutdown in `StreamGunWithConn` and waiting for reclamation in `Client.Close()`.
  - Read/write mutex protection around `SetDeadline` in upstream `gun.go` (not exercised by the `1s` unit test).

## 7. References

- [`patches/gun-resilient-recovery.patch`](../../patches/gun-resilient-recovery.patch)
- `v4-grpc-repro-r1.json` · `v4-grpc-ovh-diag2.json` · `v4-g006-discriminate.json` · `v4-ab-3win.json`

## References & Standards

- [1] IETF. *RFC 9218: Extensible Prioritization Scheme for HTTP*, 2022. [RFC 9218](https://www.rfc-editor.org/info/rfc9218)
- [2] Xiao J., Li Q., Zhao D., Zuo X., Tang W., Jiang Y. (Peng Cheng Laboratory / Tsinghua Shenzhen International Graduate School). *Themis: A passive-active hybrid framework with in-network intelligence for lightweight failure localization*. Computer Networks, 2024. [DOI](https://doi.org/10.1016/j.comnet.2024.110836) (Fault-detection design combining passive screening with active confirmation.)
- [3] Upstream discussion: [MetaCubeX/mihomo#3273](https://github.com/MetaCubeX/mihomo/issues/3273) (Dead-connection accumulation when `ping-interval` is absent.)
- [4] Sander C., Kunze I., Wehrle K. (RWTH Aachen). *Analyzing the Influence of Resource Prioritization on HTTP/3 HOL Blocking and Performance*. IFIP TMA, 2022. [PDF](https://tma.ifip.org/2022/wp-content/uploads/sites/11/2022/06/tma2022-paper28.pdf) (Differences in H2/H3 head-of-line blocking under random versus bursty packet loss.)
- [5] Harsh V., Meng T., Godfrey P. B., Agrawal K. (UIUC / LBNL). *Flock: Accurate Network Fault Localization at Scale*. ACM CoNEXT, 2023. [DOI](https://doi.org/10.1145/3595289)
