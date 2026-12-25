```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0002                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE
```

# RFC 0002: 中国校园网 Wi-Fi 特征、DNS 防卡顿与零依赖分流策略

## Abstract

本规范针对中国高校校园网阻断外部 UDP/53 及代理规则过少导致国内流量绕行的问题，给出基于国内 IP-DoH 与零远程依赖内嵌规则的 Clash / Mihomo 配置方案。在参考测试环境中，该方案消除了远程规则拉取失败导致的启动卡死，并将国内 `www.baidu.com` TTFB 从 `260 ms+` 降至 `13.08 ms`。

## 1. 问题、成因与直接配置

- **问题**：连接校园网后解析超时或持续转圈；国内站点延迟增加 `260–500 ms`；订阅更新或冷启动时因远程 `rule-providers` 拉取失败而卡死。
- **成因**：网关阻断外部明文 UDP/53 与直连 `1.1.1.1:443`；规则覆盖不足使国内域名绕行海外代理。
- **直接配置**（适用于 Mihomo / Clash Verge / FlClash，将下方 `PROXY` 替换为你的代理策略组名称）：

```yaml
unified-delay: true
tcp-concurrent: true
ipv6: false

dns:
  enable: true
  enhanced-mode: fake-ip
  fake-ip-range: 198.18.0.1/16
  cache-algorithm: lru
  prefer-h3: false
  respect-rules: true
  default-nameserver:
    - system
    - https://223.5.5.5/dns-query#DIRECT
    - https://223.6.6.6/dns-query#DIRECT
  proxy-server-nameserver:
    - system
    - https://223.5.5.5/dns-query#DIRECT
    - https://223.6.6.6/dns-query#DIRECT
  direct-nameserver:
    - https://223.5.5.5/dns-query#DIRECT
    - https://223.6.6.6/dns-query#DIRECT
  nameserver:
    - https://1.1.1.1/dns-query#PROXY
    - https://8.8.8.8/dns-query#PROXY
```

> 安全加固说明：发布模板 [`configs/desktop-v6-template.yaml`](../configs/desktop-v6-template.yaml) 与 [`configs/mobile-v6-template.yaml`](../configs/mobile-v6-template.yaml) 已在上方基线基础上进一步加固（见第 5 节）。新建配置 SHOULD 优先采用模板中的跨 ASN IP-DoH（`223.5.5.5` + `1.12.12.12`）与 `store-fake-ip: true`，并将 `system` 限定于 `+.edu.cn`。

## 2. 校园网 DNS 与直连边界实测

在 Windows `WLAN` 网卡直接绑定（绕开宿主机 TUN）测得：

| 探测目标 | 协议 / 端口 | 成功率 | p50 延迟 | 结论 |
| --- | --- | --- | --- | --- |
| 国内公共 DNS `223.5.5.5:53` | UDP/53 | `0%` | 超时 | 校园网阻断外部明文 UDP/53 |
| 国内 IP-DoH `https://223.5.5.5/dns-query` | TCP/443 HTTPS | `5/5` (100%) | `82.89 ms` | 可绕过 UDP/53 封锁的国内解析通道 |
| 校园 DHCP DNS（`192.0.2.53` 等占位） | 本地 UDP/53 | 可用 | — | 内网域名与校内认证解析所需 |
| 直连 `1.1.1.1:443` (`/generate_204`) | TCP/443 HTTPS | `0/5` (`0%`) | 超时 | 不可直接放入 `direct-nameserver` |
| 直连 `node.example.test:2087` | TCP/2087 HTTPS | `5/5` (100%) | `1400.46 ms` | 跨境直连握手受高 RTT 与丢包影响 |
| 分流直连 `www.baidu.com:443` | TCP/443 HTTPS | `1/1` | `13.08 ms` | 正确分流后国内访问恢复正常 |

## 3. 限速机制分类

无线控制器与网关可仅依据认证用户、SSID、VLAN、方向（上行/下行）与四层协议（TCP/UDP）实施差异化限速（参见 `relay-lab/docs/campus-network.md`），无需解密 TLS 即可导致“同一 Wi-Fi 下 QUIC 快于直连 TCP”。排查时 SHOULD 区分三类机制：

- **Shaping（整形）**：队列缓存并平滑出队，超额后排队延迟上升。
- **Policing（监管）**：超额直接丢包，触发 TCP 重传与 `cwnd` 骤降（`ss -ti` 中直连 TCP 曾降至 `cwnd=1`、367 次重传）。
- **射频竞争与共享出口**：AP 信道干扰与晚高峰用户争抢，可导致不同时段吞吐相差数倍。

## 4. 零远程依赖分流与实测效果

远程 `rule-providers` 拉取失败常导致配置更新超时、DNS 环路或冷启动异常。对于个人与移动端部署，内嵌规则更为稳定：

- 早期精简订阅（21 条规则）：多数国内域名绕行日本代理（增加 `260–500 ms`）。
- 104 条零依赖内嵌规则基线（覆盖 `.cn`、`.edu.cn`、`.gov.cn`、腾讯/阿里/字节/B站/网易/京东/美团/知乎/小红书/携程/12306/Apple CN/微软等高频域与私网 CIDR）：解析总耗时 `25–32 ms`，`www.baidu.com` TTFB 为 `13.08 ms`（详见 `data/2026-12/v6-live-final-fallback.json` 中的 `cn_baidu_ttfb_ms`）。

## 5. 配置安全加固勘误

发布版模板 `configs/desktop-v6-template.yaml` 与 `configs/mobile-v6-template.yaml` 已更新为 `111` 条内嵌规则，修正了以下基线隐患：

- 移除 `proxy-server-nameserver` 与 `default-nameserver` 中的明文 `system`，改用跨 ASN IP-DoH（`223.5.5.5` + `1.12.12.12`）；仅 `+.edu.cn` 独占 `system`。
- `fake-ip-filter` 改用 `+.lan`、`+.local`、`+.home.arpa`、`+.internal`，并与国内直连策略域全量对齐。
- 启用 `store-fake-ip: true`，添加 `198.18.0.0/15` 防泄漏拦截。
- 补齐 `100.64.0.0/10` CGNAT 与 IPv6 私网直连规则。
- 规则按域名层级降序排列，避免宽前缀遮蔽子域策略。
- 移除过宽或易导致会话分裂的直连域名：`microsoft.com`、`cm.steampowered.com`、`mzstatic.com`、`trip.com`。
- 补齐移动端 OS 门户探测域直连规则。

## 6. References

- `data/2026-12/v3-p0-17nodes.json`（Path A / Path D 原始探测）
- `data/2026-12/v6-live-final-fallback.json`（`cn_baidu_ttfb_ms` 端到端实测）
- [`configs/desktop-v6-template.yaml`](../configs/desktop-v6-template.yaml) · [`configs/mobile-v6-template.yaml`](../configs/mobile-v6-template.yaml)
- [Cisco QoS Policing vs Shaping Overview](https://www.cisco.com/c/en/us/td/docs/routers/ios-xe/quality-of-service/quality-of-service/m_qos-plcshp-oview-0.html)

## 相关论文与标准

- [1] Zhuang S., Wang J. H., Wang J., Zhang P.（清华大学 / 北邮）. *Understanding the latency to visit websites in China: an infrastructure perspective*. Computer Networks, 2020. [PDF](https://jessiehuiwang.github.io/files/2020CN_MeasureChina.pdf)（DNS 解析是国内访问总延迟中占比最大的单项因素。）
- [2] Li F., Choffnes D., Mislove A., Niaki A. A., Gill P.（Northeastern / UMass）. *A large-scale analysis of deployed traffic differentiation practices*. ACM SIGCOMM, 2019. [PDF](https://www.khoury.northeastern.edu/home/amislove/publications/Differentiation-SIGCOMM.pdf)（运营商固定速率与突发后延迟限速的测量依据。）
- [3] 完整论文目录见 [RFC 0015](rfc-0015-academic-research-dpi-qos.md)。
- [4] Tahir A., Mittal R., Goyal P., Marinos I., Evans M.（UIUC / MSR）. *Efficient Policy-Rich Rate Enforcement with Phantom Queues (BC-PQP)*. ACM SIGCOMM, 2024. [DOI](https://doi.org/10.1145/3651890.3672267)（解释校园网/运营商监管器突发参数对速度波动的影响。）
- [5] Shmeis Z. et al.（EPFL / Northeastern / Google）. *Localizing Traffic Differentiation (WeHeY)*. ACM IMC, 2023. [DOI](https://doi.org/10.1145/3618257.3624809)
