```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0013                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE
```

# RFC 0013: 国内平台经验汇总、凌晨断流五类根因与流行迷思辟谣

## Abstract

本文整理 2025–2026 年跨 B站、抖音、小红书、知乎、CSDN、博客园、V2EX、NodeSeek 与 GitHub 社区关于中国校园网/教育网（CERNET/CERNET2）代理故障的一线经验，区分**实测可验证方案**与**高危误传迷思**，并坦诚说明各社交平台的搜索引擎可索引边界。

## 1. 平台检索边界诚实披露

| 平台 | 公共检索可见度 | 实际获取情况 |
| --- | --- | --- |
| **GitHub / V2EX / NodeSeek / 知乎 / CSDN / 博客园** | 高 | 检索到大量可核验 Issue、PR、校园对照实验与长文复盘 |
| **Bilibili（B站）** | 中 | 命中多个真实视频/动态/专栏（`opus`、`BV`、`cv`），主要覆盖 Clash Verge 排障、DNS 泄漏、关闭 Chrome QUIC、XHTTP 与 Hy2 游戏降丢包 |
| **Douyin（抖音）** | 极低（围墙花园） | 仅命中少数泛关键词索引条目（系统代理 vs TUN、23:00 断网、抖动概念），无深度参数调优全文 |
| **Xiaohongshu（小红书）** | 极低（围墙花园） | 几乎无直接排障长文；主要通过 V2EX / GitHub Issue 间接记录小红书本身加载卡顿的修复 |
| **Kuaishou（快手）** | 零 | 公开搜索未命中任何可核验快手创作者视频 ID（绝不伪造） |

## 2. 社区中所谓“凌晨 00:00 断流/限速”的 5 类不同根因

排查前务必先区分自己属于哪一类，否则改代理参数完全南辕北辙：

1. **校园网定时断网政策**：如 23:00–06:00 或 00:00–06:00 强制断网；任何软件参数均无法绕过，只能切换 4G/5G 热点。
2. **认证会话到期踢线（如深澜 Srun）**：部分高校凌晨 01:00–02:00 强踢重新登录，且劫持响应返回 **HTTP `200` 门户正文而非 `302` 重定向**（只检测 `302` 的自动重连脚本会失效）。
3. **多终端超额互踢**：1 账号限 1–2 设备时，宿舍路由与手机/电脑周期性互踢，呈现规律掉线。
4. **交换机 DHCP snooping / 绑定卡死**：夜间 `udhcpc` 无响应，需链路重连/重插。
5. **代理长连接缓存放大 + 跨境晚高峰拥塞**：重认证后 Clash 仍死抓旧连接超时，或电信 `163`/联通 `4837` 叠加欧美流量高峰丢包攀升（见 [RFC 0007](rfc-0007-vps-routing-and-ipv6.md)）。

## 3. 中国三大运营商与 CERNET2 选线对照表

| 网络 | 常见 ASN / 跳点 | 特征与建议 |
| --- | --- | --- |
| **电信普通 163** | `AS4134` (`202.97`) | 晚高峰拥塞最重；双栈电信用户选 CN2 GIA 时**应锁 IPv4，勿误走绕路 IPv6** |
| **电信 CN2 GIA** | `AS4809` (`59.43`) | 晚高峰最稳但价格高；需防范机房接入层 ECMP 落入拥堵队列（单次 ping 看不出来） |
| **联通 AS4837 / AS9929** | `219.158` / `218.105` | 4837 管道大性价比高（必开 `BBR+fq`）；9929 晚高峰接近 GIA |
| **移动 CMI / CMIN2** | `AS58453` / `AS58807` | 亚太直连好，**部分省份移动 IPv4 UDP 晚高峰易黑洞，但 IPv6 UDP 全通**（NodeSeek 2026-12 实测） |
| **CERNET / CERNET2** | `AS4538` / `AS23910` | IPv6 常见经清华园 → `HKIX-CNGI-BJIX` 直连港机；Android 不支持 DHCPv6，学校发带前缀 RA 时需防 `DROP` 引发 **7–8 秒卡顿**；注意 2026 多校已启用出口 `/16` 黑名单 |

## 4. 流行错误建议与高危迷思辟谣表

| 流行错误建议（多见于短视频/搬运贴） | 为何错误或危险 | 正确做法 |
| --- | --- | --- |
| **全局开 `skip-cert-verify: true`** | 在共享校园 Wi-Fi 下直接暴露于 MITM 与密码窃取，还掩盖了过期证书/错 SNI | 核对系统时间、域名 SNI，保持 `skip-cert-verify: false` |
| **Hysteria2 盲填 `up: 500 mbps / down: 1000 mbps`** | Brutal 会按目标速率强发并乘以丢包补偿，曾实测把 100 Mbps 线打到 `85.1 Mbps` 且发包量达 **10.06×**，触发校园/ISP UDP 杀开关 | 不确定就留空用 BBR；填写必须基于实测并宁低勿高 |
| **永久关闭 Windows 防火墙 / 杀毒软件** | 在不可信宿舍局域网中裸奔 | 校验官方 SHA-256 后，仅对 `Clash-verge.exe` 与 `verge-mihomo.exe` 加精确放行规则 |
| **同时打开 System Proxy + TUN + 浏览器代理插件** | 双重代理、回环报错与额外延迟 | 只选一种接管模式（日常浏览用系统代理，CLI/游戏用 TUN） |
| **在 PPPoE / Wi-Fi / 隧道上把 MTU 改成 `9000`** | 公网链路仅 1492–1500，超长帧被 L2 静默丢弃 | 用 `ping -M do -s` 实测；小包通大包卡才试降到 `1400` |
| **盲装“魔改 BBR / 暴力脚本”或抄老古董 `sysctl`** | `tcp_tw_recycle` 已移除；关 `timestamps`/`sack` 反让 BBR 失准、丢包雪崩 | 用发行版主线 `BBR + fq` 并在网卡上实际替换 qdisc |
| **“开了 `fake-ip` 就绝对不泄漏 DNS”** | 只要存在无 `no-resolve` 的 `GEOIP`/`IP-CIDR`，仍会触发本地解析 | 配 `nameserver-policy` + `respect-rules: true` + `no-resolve`，看内核日志而非只看检测网页 |
| **盲跑 `curl -kfsSl ... | sh` 与未知远程 JS 脚本** | 关闭 TLS 校验 + 执行未知代码；历史上已有恶意 `rule-providers` RCE（CFW / Clash Party v2.0.3） | 仅用可信官方仓库，不加 `-k` |
| **“YouTube 转圈一定是 DNS 锅” / “TUIC 开 `quic` 就变 TCP”** | YouTube 转圈常因 Chrome QUIC 被限速（B站建议关 `#enable-quic`）；TUIC `quic` 模式底层仍是 UDP | 先做 4G/5G 热点二分对比，区分 UDP 限速与 DNS 问题 |

## 5. Key Sources

- Campus controlled tests: [`ysunetlogin_openwrt` CAMPUS_PROXY_DIAGNOSIS.md](https://github.com/2667741708/ysunetlogin_openwrt/blob/main/docs/experiments/CAMPUS_PROXY_DIAGNOSIS.md) · [`OpenNetCN/freego` troubleshooting.md](https://github.com/OpenNetCN/freego/blob/main/troubleshooting.md)
- Bilibili indexed references: `opus/1041268267818156052`, `opus/1106037027465330692`, `read/cv33374150` (Chrome QUIC), `read/cv52502751` (FlClash fake-ip), `video/BV1DyjezMECM` (CVE warning), `video/BV1FPvrBvE5E` (Hy2 loss)
- Community measured posts: [NodeSeek post-1087985-1](https://www.nodeseek.com/post-1087985-1) · [NodeSeek post-1132913-1](https://www.nodeseek.com/post-1132913-1) · [bufanche.com DNS leak test](https://bufanche.com/guides/dns-leak-clash-test) · [bufanche.com Brutal overshoot](https://bufanche.com/protocols/port-hopping-brutal)
