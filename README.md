# cn-campus-net-rfc

> **校园网用 Clash / Mihomo 慢、卡、老掉线？直接按你的问题点进去就行。**  
> [中文网页版](https://wohuishuo.github.io/cn-campus-net-rfc/) · [English Website](https://wohuishuo.github.io/cn-campus-net-rfc/en/) · [English README](README.en.md) · [配置模板](configs/) · [提交 Issue](https://github.com/wohuishuo/cn-campus-net-rfc/issues/new/choose)

整理给同学和自建用户的排障参考。每篇开头直接写**原因、怎么改、实测前后对比**，后面附配置模板、避坑清单、相关论文和脱敏原始数据。

---

## 你遇到的是哪种情况？

点右侧文档即可直接看到原因和可复制的配置代码：

| 你的问题 | 直接看 | 改什么 / 实测变化 |
| --- | --- | --- |
| 下载、看视频很慢（只有几 Mbps） | [RFC 0005](rfc/rfc-0005-hysteria2-brutal.md) | Hysteria2 服务端允许协商并开启 Brutal，单位写大写 `Mbps`（`3.8 → 34 Mbps`） |
| 上传慢、传大文件卡住 | [RFC 0014](rfc/rfc-0014-v7-mtu-tuic-bbrv1.md) | TUIC 客户端 `congestion-controller` 改为 `bbr_meta_v1`（`11.5 → 38.7 Mbps`） |
| 时不时超时、小包通大包断 | [RFC 0004](rfc/rfc-0004-grpc-poisoning-fix.md) | gRPC 加 `max-connections: 2` 和 `ping-interval: 15`（`失败 5/5 → 全通`） |
| 微信、B站、百度也跟着变慢 | [RFC 0002](rfc/rfc-0002-campus-wifi-and-dns.md) | 补齐国内域名直连规则，DNS 改用国内 IP-DoH（`260 → 13 ms`） |
| 手机换 Wi-Fi 没网 / 自动切到慢节点 | [RFC 0006](rfc/rfc-0006-routing-groups-trap.md) | 手机端加独立直连 TCP 备用；速度差大的协议改用 `fallback` |
| 延迟固定 250ms / 半夜开始卡顿 | [RFC 0007](rfc/rfc-0007-vps-routing-and-ipv6.md) | 用 `mtr` 区分本地 Wi-Fi、VPS 出口与运营商回程丢包 |
| 参数调了反而更慢 | [RFC 0009](rfc/rfc-0009-negative-results.md) | 对照 11 个实测无效或退化的常见改动 |
| SSH 改容器把自己断开 | [RFC 0008](rfc/rfc-0008-safe-ops-and-deadman.md) | `systemd-run` 脱离 SSH 重启，切换前设 180 秒自动回滚 |

## 常用入口

- **网页版阅读（支持搜索）**：[中文站点](https://wohuishuo.github.io/cn-campus-net-rfc/) / [English Site](https://wohuishuo.github.io/cn-campus-net-rfc/en/)
- **直接抄配置模板**：[`configs/desktop-v6-template.yaml`](configs/desktop-v6-template.yaml)（桌面）、[`configs/mobile-v6-template.yaml`](configs/mobile-v6-template.yaml)（手机）、[`configs/minimal-check-commands.md`](configs/minimal-check-commands.md)（检查命令）
- **配套自建 VPS 部署脚本**：[wohuishuo/personal-proxy-setup](https://github.com/wohuishuo/personal-proxy-setup)
- **脱敏原始数据**：[`data/`](data/)（2026-09 至 2026-12 共 28 份 JSON，地址与域名按 RFC 5737 / 3849 / 2606 脱敏）

## 怎么提交 Issue（遇到新问题 / 发现文档错误）

1. 打开 **[新建 Issue 页面](https://github.com/wohuishuo/cn-campus-net-rfc/issues/new/choose)**，选择：
   - **排障反馈 / Symptom Report**：按表单填写现象、时间段、客户端版本、协议和排查结果
   - **文档纠错 / Doc Errata or Update**：指出某篇 RFC 的错误、过期参数或补充实测数据
2. 也可以先看仓库里置顶的模板 Issue（[Issues 列表](https://github.com/wohuishuo/cn-campus-net-rfc/issues)），照着复制填写。
3. **提交前一定脱敏**：不要粘贴真实服务器/校园网 IP、域名、密码、UUID、私钥或订阅链接；统一用 `198.51.100.x`、`2001:db8::x`、`example.com` 代替。

## 全部 15 篇文档

| 编号 | 标题 | 类别 | 状态 |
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

- `rfc/` 与 `rfc/en/`：中英文 15 篇源文件（`scripts/build_rfc_index.py` 自动镜像到 `docs/rfc/` 与 `docs/rfc/en/` 并校验 SHA-256）
- `docs/`：GitHub Pages 静态站点（中文 `/`、英文 `/en/`、双语阅读器 `reader.html`）
- `configs/`：占位凭证模板与常用排查命令
- `data/`：28 份脱敏 JSON 测量样本（2026-09 至 2026-12）
- `patches/`：[`gun-resilient-recovery.patch`](patches/gun-resilient-recovery.patch) 与 [`mihomo-phi-fallback.patch`](patches/mihomo-phi-fallback.patch)（默认关闭，均通过 `git apply --check` 与 Linux `go test -race`）
- `.github/ISSUE_TEMPLATE/`：排障反馈与文档纠错 Issue 表单模板
- `AUDIT_248_STATUS.md`：外部代码审查逐项处理记录
- `scripts/verify_no_secrets.py`：提交前脱敏检查

MIT License.
