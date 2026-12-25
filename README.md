# cn-campus-net-rfc

在线目录：[https://wohuishuo.github.io/cn-campus-net-rfc/](https://wohuishuo.github.io/cn-campus-net-rfc/)（[English](README.en.md) · [English Site](https://wohuishuo.github.io/cn-campus-net-rfc/en/)）  
配套部署脚本：[https://github.com/wohuishuo/personal-proxy-setup](https://github.com/wohuishuo/personal-proxy-setup)

面向中国校园网和丢包跨境链路的 Clash / Mihomo 故障排查与配置参考文档，按 RFC 编号整理。每篇先给症状、原因和可直接复制的配置或命令，再附测试数据和原始 JSON 链接。

## 按症状直接查

| 症状 | 文档 | 处理方式 |
| --- | --- | --- |
| 国内网站打开慢 | [RFC 0002](rfc/rfc-0002-campus-wifi-and-dns.md) | 补齐国内域名直连规则和 `fake-ip-filter` |
| DNS 超时或转圈 | [RFC 0002](rfc/rfc-0002-campus-wifi-and-dns.md) | 用国内 IP-DoH，不用海外明文 UDP/53 |
| 网页首开慢、连上后正常 | [RFC 0003](rfc/rfc-0003-protocols-and-chains.md) | 优先用 QUIC，避开冷连重传多的直连 TCP |
| gRPC 小包通、大包连续超时 | [RFC 0004](rfc/rfc-0004-grpc-poisoning-fix.md) | `grpc-opts` 加 `max-connections: 2` 和 `ping-interval: 15` |
| Hysteria2 下载只有几 Mbps | [RFC 0005](rfc/rfc-0005-hysteria2-brutal.md) | 服务端允许协商并显式写大写 `Mbps` 速率 |
| `url-test` 选到慢节点或死节点 | [RFC 0006](rfc/rfc-0006-routing-groups-trap.md) | 不同速度的协议改用分层 `fallback` |
| 手机换 Wi-Fi 完全断网 | [RFC 0006](rfc/rfc-0006-routing-groups-trap.md) | 在 QUIC 节点外补独立直连 TCP 节点 |
| 延迟固定 230–260ms 或凌晨变慢 | [RFC 0007](rfc/rfc-0007-vps-routing-and-ipv6.md) | 用 `mtr` 查回程路由，必要时换入口或用 IPv6 |
| SSH 改代理容器时把自己断开 | [RFC 0008](rfc/rfc-0008-safe-ops-and-deadman.md) | 脱离 SSH 后台重启，并设超时自动回滚 |
| 参数调了反而更慢 | [RFC 0009](rfc/rfc-0009-negative-results.md) | 核对 11 项实测退化或无效的配置 |
| 查客户端已知 Bug 或 CVE | [RFC 0011](rfc/rfc-0011-github-known-bugs.md) | 按 Mihomo / FlClash / Clash Mi / Xray 查 Issue 和规避 |
| 选新协议或拥塞控制算法 | [RFC 0012](rfc/rfc-0012-protocols-and-cc-matrix.md) | 对比 Mieru / ShadowQUIC / XHTTP / AnyTLS / BBR / Brutal |
| TUIC 上传慢、丢包严重 | [RFC 0014](rfc/rfc-0014-v7-mtu-tuic-bbrv1.md) | 客户端 `congestion-controller` 设为 `bbr_meta_v1` |

## 全部文档

| 编号 | 内容 | 类别 | 状态 |
| --- | --- | --- | --- |
| [RFC 0001](rfc/rfc-0001-overview-and-method.md) | 排障顺序与四条测试路径 | Best Current Practice | ACTIVE |
| [RFC 0002](rfc/rfc-0002-campus-wifi-and-dns.md) | 校园网 DNS 与国内直连分流 | Best Current Practice | ACTIVE |
| [RFC 0003](rfc/rfc-0003-protocols-and-chains.md) | 17 节点延迟、吞吐与依赖关系 | Informational | ACTIVE |
| [RFC 0004](rfc/rfc-0004-grpc-poisoning-fix.md) | Mihomo gRPC 故障连接复用与 5 秒握手超时 | BCP / Experimental | CONFIG + PATCH |
| [RFC 0005](rfc/rfc-0005-hysteria2-brutal.md) | Hysteria2 Brutal 配置与速率测试 | Best Current Practice | ACTIVE |
| [RFC 0006](rfc/rfc-0006-routing-groups-trap.md) | `url-test` 与 `fallback` 分组及手机 TCP 备用 | Best Current Practice | ACTIVE |
| [RFC 0007](rfc/rfc-0007-vps-routing-and-ipv6.md) | 跨境路由、IPv6 与晚高峰/凌晨变化 | Informational | ACTIVE |
| [RFC 0008](rfc/rfc-0008-safe-ops-and-deadman.md) | 经代理 SSH 重启容器与超时自动回滚 | Best Current Practice | ACTIVE |
| [RFC 0009](rfc/rfc-0009-negative-results.md) | 无效或退化的配置清单 | Informational | ACTIVE |
| [RFC 0010](rfc/rfc-0010-changelog-2026-09-12.md) | 2026-09 至 2026-12 变更与测试记录 | Informational | ACTIVE |
| [RFC 0011](rfc/rfc-0011-github-known-bugs.md) | 开源客户端已知缺陷与安全公告 | Informational | ACTIVE |
| [RFC 0012](rfc/rfc-0012-protocols-and-cc-matrix.md) | 新协议与拥塞控制算法对比 | Informational | ACTIVE |
| [RFC 0013](rfc/rfc-0013-community-myths-and-midnight.md) | 社区常见原因、凌晨断网与错误建议 | Informational | ACTIVE |
| [RFC 0014](rfc/rfc-0014-v7-mtu-tuic-bbrv1.md) | TUIC `bbr_meta_v1` 与 Hysteria2 `udp-mtu` 测试 | Best Current Practice | ACTIVE |
| [RFC 0015](rfc/rfc-0015-academic-research-dpi-qos.md) | 相关学术论文目录（检测、限速与拥塞控制） | Informational | ACTIVE |

## 仓库目录

- `rfc/`：15 篇文档源文件（`docs/rfc/` 由 `scripts/build_rfc_index.py` 自动同步）
- `configs/`：占位凭证模板（[`desktop-v6-template.yaml`](configs/desktop-v6-template.yaml)、[`mobile-v6-template.yaml`](configs/mobile-v6-template.yaml)）和常用检查命令
- `data/`：2026-09 至 2026-12 的 28 份脱敏 JSON（地址与域名按 RFC 5737 / 3849 / 2606 替换）
- `patches/`：[`gun-resilient-recovery.patch`](patches/gun-resilient-recovery.patch) 与 [`mihomo-phi-fallback.patch`](patches/mihomo-phi-fallback.patch)（默认关闭，均通过 `git apply --check` 与 Linux `go test -race`）
- `AUDIT_248_STATUS.md`：外部代码审查条目的逐项核销表
- `scripts/verify_no_secrets.py`：提交前脱敏检查

MIT License.
