```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0002                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE (Deployed in Production V6)
```

# RFC 0002: 中国校园网 Wi-Fi 特征、DNS 防卡顿与零依赖分流策略

## Abstract

本文记录中国高校校园网 Wi-Fi 在不破解 TLS 前提下的常见限速与策略特征，提供针对外部 UDP/53 封锁的 IP-DoH 方案，以及在不引入任何远程规则集下载源（避免远端拉取失败导致启动卡死）的前提下，将国内访问延迟从 `~260+ ms` 压至 `13.08 ms` 的实操配置。

## 1. 实测校园网边界现象

在 Windows `WLAN` 网卡直接绑定（绕开宿主机 TUN）测得：

| 探测目标 | 协议 / 端口 | 成功率 | p50 延迟 | 结论 |
| --- | --- | --- | --- | --- |
| 国内公共 DNS `223.5.5.5:53` | UDP/53 | `0%` | 超时 | 校园网阻断外部明文 UDP/53 |
| 国内 IP-DoH `https://223.5.5.5/dns-query` | TCP/443 HTTPS | **`5/5` (100%)** | **`82.89 ms`** | 绕过 UDP/53 封锁的可靠国内解析通道 |
| 校园 DHCP DNS（`192.0.2.53` 等占位） | 本地 UDP/53 | 可用 | — | 本地内网域名与启动兜底必需 |
| 直连 `1.1.1.1:443` (`/generate_204`) | TCP/443 HTTPS | `0/5` (`0%`) | 超时 | 不可直接放在 `direct-nameserver` |
| 直连 `node.example.test:2087` | TCP/2087 HTTPS | `5/5` (100%) | `1400.46 ms` | 跨境直连握手受高 RTT/丢包影响 |
| 经 V6 分流直连 `www.baidu.com:443` | TCP/443 HTTPS | `1/1` | **`13.08 ms`** | 正确分流后国内访问极快 |

## 2. 不必解密也能对协议限速（令牌桶模型）

校园网无线控制器与网关可仅依据认证用户、SSID、VLAN、方向（上行/下行）与四层协议（TCP/UDP）实施差异化限速（详见 `relay-lab/docs/campus-network.md`）。因此**“同一 Wi-Fi 下 QUIC 明显快于所有直连 TCP”**在工程上完全可能，而无需破解 TLS 内容。

同时注意区分三种完全不同的限制：
- **Shaping（整形）**：队列缓存、平滑出队，超额后排队延迟飙升。
- **Policing（监管）**：直接丢包，诱发 TCP 重传与 `cwnd` 塌陷（在 `ss -ti` 中实测直连 TCP 曾塌至 `cwnd=1`、367 次重传）。
- **射频竞争与共享出口**：AP 信道干扰与晚高峰用户争抢，可导致不同时段吞吐相差数倍。

## 3. 推荐 DNS 与分流配置（零远程依赖）

在 Mihomo / Clash Verge / FlClash 中直接采用内嵌规则（详见 [`configs/desktop-v6-template.yaml`](../configs/desktop-v6-template.yaml)）：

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
    - https://1.1.1.1/dns-query#JP-AUTO
    - https://8.8.8.8/dns-query#JP-AUTO
```

### 3.1 为什么不默认依赖远程 `rule-providers`

对于个人与移动端，远程规则集拉取失败常导致配置更新超时、DNS 环路或冷启动异常。V6 采用 **104 条零依赖内嵌规则**（覆盖 `.cn`、`.edu.cn`、`.gov.cn`、腾讯/阿里/字节/B站/网易/京东/美团/知乎/小红书/携程/12306/Apple CN/微软等高频域与私网 CIDR），解析总耗时仅 **`25–32 ms`**。

## 4. 实测效果

- 旧版桌面订阅（21 条规则）：大多数国内域名绕行日本（`+260–500 ms`）。
- V6 订阅（当时 104 条规则 + `system` + IP-DoH）：`www.baidu.com` TTFB **`13.08 ms`**（`data/2026-12/v6-live-final-fallback.json`），零远程规则故障。
- **2026-12-25 模板安全加固勘误（#109–#112, #141–#168）**：发布版 `configs/desktop-v6-template.yaml` 与 `mobile-v6-template.yaml` 已更新为 `111` 条规则：移除 `proxy-server-nameserver`/`default-nameserver` 中的明文 `system` 并换用跨 ASN IP-DoH（`223.5.5.5` + `1.12.12.12`）；`+.edu.cn` 独占 `system`；`fake-ip-filter` 改用 `+.lan`/`+.local`/`+.home.arpa`/`+.internal` 并全量对齐国内策略域；启用 `store-fake-ip: true` 并置入 `198.18.0.0/15` 防泄漏拦截；补齐 `100.64.0.0/10` CGNAT 与 IPv6 私网规则；按域名层级降序排列杜绝前缀遮蔽；移除 `microsoft.com`、`cm.steampowered.com`、`mzstatic.com`、`trip.com` 等过宽/裂会话直连域；补齐移动端 OS 门户探测域直连。

## 5. References

- `data/2026-12/v3-p0-17nodes.json`（Path A / Path D 原始探测）
- `data/2026-12/v6-live-final-fallback.json`（实网端到端 `cn_baidu_ttfb_ms`）
- [Cisco QoS Policing vs Shaping Overview](https://www.cisco.com/c/en/us/td/docs/routers/ios-xe/quality-of-service/quality-of-service/m_qos-plcshp-oview-0.html)
