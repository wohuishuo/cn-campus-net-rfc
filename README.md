# 中国校园网与跨境代理排障 RFC 手册（cn-campus-net-rfc）

[![RFC Index Site](https://img.shields.io/badge/online%20RFC%20index-wohuishuo.github.io-0f3057)](https://wohuishuo.github.io/cn-campus-net-rfc/)
[![Style](https://img.shields.io/badge/format-RFC--Editor--Style-1d4e89)](https://wohuishuo.github.io/cn-campus-net-rfc/)
[![Data](https://img.shields.io/badge/raw%20data-2026--09%20to%202026--12-2d7a47)](data/)
[![Zero Secrets](https://img.shields.io/badge/privacy-sanitized%20RFC%205737%2F3849-457b9d)](scripts/verify_no_secrets.py)

> **在线阅读（类 RFC Editor 索引站，支持搜索与深浅色）：** [**https://wohuishuo.github.io/cn-campus-net-rfc/**](https://wohuishuo.github.io/cn-campus-net-rfc/)  
> **一键部署配套个人 VPN 仓库：** [**https://github.com/wohuishuo/personal-proxy-setup**](https://github.com/wohuishuo/personal-proxy-setup)

面向**中国校园网 / 机场 / 自建 VPS / Clash / Mihomo / FlClash / Clash Mi** 用户的实用工程手册：用类 [RFC Editor](https://www.rfc-editor.org/) 的体例，按编号与时间线长期记录**限速、丢包、卡顿、断流、握手超时、gRPC 连接中毒、DNS 劫持、手机封 UDP 失联与凌晨掉速**的排查方法、源码级原因、真实对照数据与被证伪的踩坑方案。

---

## 一眼找答案（按你遇到的症状）

| 你的问题 | 直接看哪篇 | 核心解决办法 | 实测变化 |
| --- | --- | --- | --- |
| 打开微信/B站/淘宝/百度很慢 | [RFC 0002](rfc/rfc-0002-campus-wifi-and-dns.md) | 零依赖 104 条国内直连 + `fake-ip-filter` | 百度 `260+ ms → 13.08 ms` |
| 校园网 DNS 一直转圈超时 | [RFC 0002](rfc/rfc-0002-campus-wifi-and-dns.md) | `system` + 国内 IP-DoH `https://223.5.5.5/dns-query#DIRECT` | 绕过被封 UDP/53 (`82.89 ms`) |
| 网页刚打开卡死、连上后还行 | [RFC 0003](rfc/rfc-0003-protocols-and-chains.md) | 优先走 QUIC，规避冷连 RTO ~1s 的直连 TCP | 冷连 `1081–1726 ms → 511 ms` |
| gRPC 小包全通、大包卡死连环超时 | [RFC 0004](rfc/rfc-0004-grpc-poisoning-fix.md) | `grpc-opts: {max-connections: 2, ping-interval: 15}` | `OVH 1M` `0/5 → 4/5`（补丁 `5/5`，`-race` 通过） |
| 下载只有 3–9 Mbps、视频转圈 | [RFC 0005](rfc/rfc-0005-hysteria2-brutal.md) | 服务端放开 Brutal + 客户端配 `down/up`（注意大写 `Mbps`） | 单流 `3.77 → 34.06 Mbps` / 并发峰 `59.06` / 上传 `88–101` |
| 换了快节点速度反而掉一半 | [RFC 0006](rfc/rfc-0006-routing-groups-trap.md) | 把 `url-test` 改成 `fallback [HY2, TUIC]` | 并发 `25.47 → 38.49 Mbps` / OVH `9.65 → 17.90` |
| 手机换公共 Wi-Fi 直接完全断网 | [RFC 0006](rfc/rfc-0006-routing-groups-trap.md) | 升级为 6 独立直连节点（QUIC → TCP 分层） | 模拟封 UDP 可用率 `0% → 100%` (`5.04 s` 恢复) |
| 延迟死活降不到 80 ms、凌晨更卡 | [RFC 0007](rfc/rfc-0007-vps-routing-and-ipv6.md) | 查清 NTT→163/4837 绕路，试 IPv6 或优化入口 | 定位电信 `258.6ms` vs 移动 `54.8ms` vs IPv6 `133ms` |
| SSH 远程改 VPN 一重启把自己踢掉 | [RFC 0008](rfc/rfc-0008-safe-ops-and-deadman.md) | `systemd-run` 脱离 SSH 切换 + 180s 死人开关 | 实测断联第 180s 自动回滚零失联 |
| 哪些网红参数调了反而更慢？ | [RFC 0009](rfc/rfc-0009-negative-results.md) | 不要盲开客户端 `aggressive` / `reduce-rtt` / `win8M` / `mtu>1197` | 记录 11 条实测证伪/退化负结果 |
| 想查 Mihomo / FlClash / Xray 最新已知 Bug？ | [RFC 0011](rfc/rfc-0011-github-known-bugs.md) | 汇总 `1280B` QUIC 丢包、`url-test` 锁死、CVE-2025-50505 等 | 含上游 Issue/PR 编号与规避方案 |
| 想选 Mieru / ShadowQUIC / XHTTP / AnyTLS？ | [RFC 0012](rfc/rfc-0012-protocols-and-cc-matrix.md) | 全景对比抗丢包、DPI 边界与 BBRv1/v2/v3/Brutal 悬崖 | 标出 Mieru UDP 实为 CUBIC 等源码真相 |
| TUIC 备用线上传慢、丢包易断？ | [RFC 0014](rfc/rfc-0014-v7-mtu-tuic-bbrv1.md) | 改 `congestion-controller: bbr_meta_v1`（仅 Mihomo 私有标识，控制客户端上行） | 上行 `11.54 → 38.71 Mbps (3.35×)`（下行待服务端独立验证） |

---

## RFC 索引（按类别与编号）

| 编号 | 标题 | 类别 | 状态 |
| --- | --- | --- | --- |
| [RFC 0001](rfc/rfc-0001-overview-and-method.md) | 中国校园网与跨境代理排障总纲及四路径测量规范 | Best Current Practice | ACTIVE |
| [RFC 0002](rfc/rfc-0002-campus-wifi-and-dns.md) | 中国校园网 Wi-Fi 特征、DNS 防卡顿与零依赖分流策略 | Best Current Practice | DEPLOYED V6 |
| [RFC 0003](rfc/rfc-0003-protocols-and-chains.md) | 17 节点多协议跨境实测与共享故障域（SRLG）拓扑分析 | Informational | ACTIVE |
| [RFC 0004](rfc/rfc-0004-grpc-poisoning-fix.md) | Mihomo `gun.go` gRPC 连接中毒与 5 秒握手截断修复 | BCP / Experimental | CONFIG LIVE · PATCH `-race` PASS |
| [RFC 0005](rfc/rfc-0005-hysteria2-brutal.md) | Hysteria2 Brutal 拥塞控制协商与高丢包链路提速实践 | Best Current Practice | DEPLOYED V6 |
| [RFC 0006](rfc/rfc-0006-routing-groups-trap.md) | `url-test` 静默降速陷阱、TCP 兜底排名与手机六节点架构 | Best Current Practice | DEPLOYED V6 |
| [RFC 0007](rfc/rfc-0007-vps-routing-and-ipv6.md) | 物理路由真相、IPv6 机会与凌晨 00:00 掉速排查 | Informational | LIVING |
| [RFC 0008](rfc/rfc-0008-safe-ops-and-deadman.md) | 防断联运维切换协议与 `systemd-run` 死人开关实战复盘 | Best Current Practice | BATTLE-TESTED |
| [RFC 0009](rfc/rfc-0009-negative-results.md) | 负结果与被否决方案登记簿（请勿再踩这些坑） | Informational | ACTIVE |
| [RFC 0010](rfc/rfc-0010-changelog-2026-09-12.md) | 长期演进日志（2026 年 9 月 – 2026 年 12 月） | Informational | LIVING |
| [RFC 0011](rfc/rfc-0011-github-known-bugs.md) | 开源客户端与核心已知缺陷速查（Mihomo/Hy2/Xray/sing-box/FlClash/Clash Mi） | Informational | VERIFIED REFS |
| [RFC 0012](rfc/rfc-0012-protocols-and-cc-matrix.md) | 2025–2026 新一代代理协议与拥塞控制算法全景对比 | Informational | ACTIVE |
| [RFC 0013](rfc/rfc-0013-community-myths-and-midnight.md) | 国内平台经验汇总、凌晨断流五类根因与流行迷思辟谣 | Informational | ACTIVE |
| [RFC 0014](rfc/rfc-0014-v7-mtu-tuic-bbrv1.md) | V7 实测专题：`TUIC bbr_meta_v1` 3.35× 突破与 `HY2 udp-mtu` 验证 | Best Current Practice | DEPLOYED V7 |
| [RFC 0015](rfc/rfc-0015-academic-research-dpi-qos.md) | 国内外高校与研究所学术研究综述（加密流量检测、QoS 限速与拥塞控制） | Informational | PEER-REVIEWED |

---

## 直接可用的资源

- **零密钥配置模板**：[`configs/desktop-v6-template.yaml`](configs/desktop-v6-template.yaml) · [`configs/mobile-v6-template.yaml`](configs/mobile-v6-template.yaml) · [`configs/minimal-check-commands.md`](configs/minimal-check-commands.md)
- **脱敏原始 JSON 样本（2026-09 ~ 2026-12，共 28 份）**：[`data/2026-09/`](data/2026-09/) · [`data/2026-10/`](data/2026-10/) · [`data/2026-11/`](data/2026-11/) · [`data/2026-12/`](data/2026-12/)
- **可逆 Go 源码补丁**：[`patches/gun-resilient-recovery.patch`](patches/gun-resilient-recovery.patch)（WSL Alpine `go test -race` 通过，2026-12-25 已补修单流取消与退役排空） · [`patches/mihomo-phi-fallback.patch`](patches/mihomo-phi-fallback.patch)（已补齐 `phi_fallback.go`，仅作研究记录）
- **ACL 248 项审稿逐条处置台账**：[`AUDIT_248_STATUS.md`](AUDIT_248_STATUS.md)
- **一键部署配套仓库**：[**wohuishuo/personal-proxy-setup**](https://github.com/wohuishuo/personal-proxy-setup)
- **类 RFC Editor 静态索引页**：[`docs/index.html`](docs/index.html)

---

## 隐私与诚信声明

所有公开数据与配置均经 `python3 scripts/verify_no_secrets.py` 自动化门禁校验：无真实 IPv4/IPv6（统一替换为 RFC 5737 / RFC 3849）、无真实域名（RFC 2606）、无密码/UUID/订阅令牌/容器 ID。凡未在实体手机或蜂窝网络实测的指标均明确标注 `NOT TESTED`。
