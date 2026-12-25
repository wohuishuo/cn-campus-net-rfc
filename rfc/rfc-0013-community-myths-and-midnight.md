```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0013                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0013: 社区排障参考、夜间断流分类与常见误区

## Abstract

本文件汇总 2025–2026 年公开技术社区关于中国校园网与教育网（CERNET/CERNET2）代理故障的记录，对夜间断流根因、运营商路由特征与常见错误配置进行分类。同时说明各社交平台的公开检索可见度边界。

## 1. 平台检索可见度披露

| 平台 | 公开检索可见度 | 实际获取情况 |
| --- | --- | --- |
| GitHub / V2EX / NodeSeek / 知乎 / CSDN / 博客园 | 高 | 获取大量可核验 Issue、PR、校园对照实验与技术复盘。 |
| Bilibili（B站） | 中 | 命中多个视频、动态与专栏（`opus`、`BV`、`cv`），主题覆盖 Clash Verge 排障、DNS 泄漏、关闭 Chrome QUIC、XHTTP 与 Hy2 游戏降丢包。 |
| Douyin（抖音） | 极低（封闭索引） | 仅命中少数泛关键词条目（系统代理 vs TUN、23:00 断网、抖动概念），无参数调优全文。 |
| Xiaohongshu（小红书） | 极低（封闭索引） | 未命中直接排障长文；主要通过 V2EX / GitHub Issue 间接记录小红书加载异常修复。 |
| Kuaishou（快手） | 零 | 公开搜索未命中任何可核验快手创作者视频 ID。 |

## 2. 夜间断流与降速的 5 类根因

| 类别 | 机制与特征 | 处置方式 |
| --- | --- | --- |
| 1. 校园网定时断网 | 如 23:00–06:00 或 00:00–06:00 强制断网。 | 软件参数无效，切换 4G/5G 热点。 |
| 2. 认证会话到期踢线（如深澜 Srun） | 凌晨 01:00–02:00 强踢重新登录；劫持响应返回 HTTP `200` 门户正文而非 `302` 重定向。 | 自动重连脚本不可仅检测 `302`，需校验正文特征。 |
| 3. 多终端超额互踢 | 单个账号限制 1–2 设备，宿舍路由与手机/电脑周期性互踢。 | 核查在线终端数并统一出口设备。 |
| 4. 交换机 DHCP snooping / 绑定异常 | 夜间 `udhcpc` 无响应。 | 重连链路或重新插拔网线。 |
| 5. 旧连接缓存与晚高峰拥塞 | 重认证后代理核心仍维持旧连接超时，或电信 `163`/联通 `4837` 晚高峰丢包上升（参见 [RFC 0007](rfc-0007-vps-routing-and-ipv6.md)）。 | 刷新连接或切换至拥塞较轻线路。 |

## 3. 运营商与 CERNET2 路由特征

| 网络 | 常见 ASN / 跳点 | 路由特征与建议 |
| --- | --- | --- |
| 电信普通 163 | `AS4134`（`202.97`） | 晚高峰拥塞最重；双栈电信用户使用 CN2 GIA 时应锁 IPv4，避免误走绕路 IPv6。 |
| 电信 CN2 GIA | `AS4809`（`59.43`） | 晚高峰稳定性高、成本高；需防范机房接入层 ECMP 落入拥堵队列（单次 ping 难以发现）。 |
| 联通 AS4837 / AS9929 | `219.158` / `218.105` | 4837 带宽容量大（建议开启 `BBR+fq`）；9929 晚高峰接近 GIA。 |
| 移动 CMI / CMIN2 | `AS58453` / `AS58807` | 亚太直连较好；部分省份移动 IPv4 UDP 晚高峰易黑洞，但 IPv6 UDP 可通（NodeSeek 2026-12 记录）。 |
| CERNET / CERNET2 | `AS4538` / `AS23910` | IPv6 常见经清华园至 `HKIX-CNGI-BJIX` 直连香港；Android 不支持 DHCPv6，学校下发带前缀 RA 时需防 `DROP` 引发 7–8 秒卡顿；2026 年多校已启用出口 `/16` 黑名单。 |

## 4. 常见误区与风险配置

| 常见误区 | 风险与问题 | 建议做法 |
| --- | --- | --- |
| 全局开启 `skip-cert-verify: true` | 在共享校园 Wi-Fi 下暴露于 MITM 与凭证窃取，并掩盖过期证书或错误 SNI。 | 校验系统时间、域名与 SNI，保持 `skip-cert-verify: false`。 |
| Hysteria2 盲填 `up: 500 mbps / down: 1000 mbps` | Brutal 按目标速率发送并乘以丢包补偿，实测可将 100 Mbps 链路推至 `85.1 Mbps` 且发包量达 `10.06×`，易触发 UDP 限速或阻断。 | 不确定上限时留空使用 BBR；填写值须基于实测且偏保守。 |
| 永久关闭 Windows 防火墙 / 杀毒软件 | 使主机在不可信宿舍局域网中失去防护。 | 校验官方 SHA-256 后，仅放行 `Clash-verge.exe` 与 `verge-mihomo.exe`。 |
| 同时开启 System Proxy、TUN 与浏览器代理插件 | 导致双重代理、回环报错与额外延迟。 | 仅选一种接管模式（浏览用系统代理，CLI/游戏用 TUN）。 |
| 在 PPPoE / Wi-Fi / 隧道上将 MTU 改为 `9000` | 公网链路通常仅 1492–1500 B，超长帧会被 L2 静默丢弃。 | 用 `ping -M do -s` 实测；小包通大包卡时可尝试降至 `1400`。 |
| 安装来源不明的魔改 BBR 脚本或旧版 `sysctl` 参数 | `tcp_tw_recycle` 已从内核移除；关闭 `timestamps`/`sack` 会导致 BBR 估算失准与重传增加。 | 使用发行版主线 `BBR + fq` 并在网卡上确认 qdisc 生效。 |
| 认为开启 `fake-ip` 即完全无 DNS 泄漏 | 存在未加 `no-resolve` 的 `GEOIP`/`IP-CIDR` 规则时，仍会触发本地解析。 | 配置 `nameserver-policy`、`respect-rules: true` 与 `no-resolve`，结合内核日志核验。 |
| 直接执行 `curl -kfsSl ... | sh` 或未知远程 JS 脚本 | `-k` 关闭 TLS 校验且直接执行外部代码；历史漏洞含恶意 `rule-providers` RCE（CFW / Clash Party v2.0.3）。 | 仅从可信官方仓库获取，不使用 `-k`。 |
| 将 YouTube 缓冲均归因于 DNS，或认为 TUIC `quic` 模式是 TCP | YouTube 缓冲常与 Chrome QUIC 限速有关（社区建议关闭 `#enable-quic`）；TUIC `quic` 模式底层仍为 UDP。 | 先通过 4G/5G 热点对照测试，区分 UDP 限速与 DNS 问题。 |

## 5. Key Sources

- 校园网对照测试：[`ysunetlogin_openwrt` CAMPUS_PROXY_DIAGNOSIS.md](https://github.com/2667741708/ysunetlogin_openwrt/blob/main/docs/experiments/CAMPUS_PROXY_DIAGNOSIS.md) · [`OpenNetCN/freego` troubleshooting.md](https://github.com/OpenNetCN/freego/blob/main/troubleshooting.md)
- Bilibili 检索条目：`opus/1041268267818156052`, `opus/1106037027465330692`, `read/cv33374150`（Chrome QUIC）, `read/cv52502751`（FlClash fake-ip）, `video/BV1DyjezMECM`（CVE 提示）, `video/BV1FPvrBvE5E`（Hy2 丢包）
- 社区实测帖：[NodeSeek post-1087985-1](https://www.nodeseek.com/post-1087985-1) · [NodeSeek post-1132913-1](https://www.nodeseek.com/post-1132913-1) · [bufanche.com DNS leak test](https://bufanche.com/guides/dns-leak-clash-test) · [bufanche.com Brutal overshoot](https://bufanche.com/protocols/port-hopping-brutal)

## 相关论文与标准

- [1] 戴显龙, 程光, 陆广垠, 金斌磊（东南大学 / 紫金山实验室）. *基于 TCP 流 RTT 测量的 Tethering 行为检测架构*. 北京航空航天大学学报, 2023. [DOI](https://doi.org/10.13700/j.bh.1001-5965.2021.0463)（说明校园网防共享检测已转向 TCP RTT 时序特征而非仅看 TTL/User-Agent。）
- [2] Wu M., Sippe J., Sivakumar D., Burg J., Bock K., Levin D., Anderson P., Wang X., Houmansadr A., Wustrow E.（GFW Report / CU Boulder / UMD / UMass）. *How the Great Firewall of China Detects and Blocks Fully Encrypted Traffic*. USENIX Security, 2023. [PDF](https://www.usenix.org/system/files/usenixsecurity23-wu-mingshi.pdf)（被动启发式豁免规则及 17 亿校园连接回放误伤率 `~0.6%`。）
- [3] 吕梦达, 胡晓艳, 卢俊羲, 李清昀, 吴桦, 袁亚丽, 张帆（东南大学 / 紫金山实验室 / 浙江大学）. *加密隧道审查规避技术及流量分析研究综述*. 电子学报, 2026. [DOI](https://doi.org/10.12263/DZXB.20251052)
- [4] Elmenhorst K., Schütz B., Aschenbruck N., Basso S.（Osnabrück / OONI）. *Web censorship measurements of HTTP/3 over QUIC*. ACM IMC, 2021. [DOI](https://doi.org/10.1145/3487552.3487836)
- [5] Alice, Bob, Carol, Beznazwy J., Houmansadr A.（GFW Report / UMass）. *How China Detects and Blocks Shadowsocks*. ACM IMC, 2020. [Link](https://gfw.report/publications/imc20/en/)
