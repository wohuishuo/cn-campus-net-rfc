# 实用自检命令清单（Windows / Linux / Android）

> 下面全部命令仅做只读诊断，不修改你现有的 Clash、防火墙或代理配置。

## 1. Windows：不关 Clash，直连测试真实接口延迟与丢包

先查网卡直连 IPv4（例如 `WLAN` 的 IPv4），再用 `-S <本机WLAN_IP>` 强制绕开 Clash TUN：

```powershell
# 查看直连 IPv4 与是否拥有 IPv6 默认网关 (::/0)
Get-NetIPAddress -InterfaceAlias WLAN | Select-Object AddressFamily, IPAddress
Get-NetRoute -AddressFamily IPv6 -DestinationPrefix "::/0" -ErrorAction SilentlyContinue

# 直连国内公共 IP 与目标 VPS（把 <WLAN_IP> 和 <VPS_IP> 换成你自己的）
# 注意：n=4/8 在 10% 丢包下仍有 >40% 概率呈现“0% 丢包”假阴性；诊断丢包建议至少 n=100
ping -n 50 -S <WLAN_IP> 223.5.5.5
ping -n 100 -S <WLAN_IP> <VPS_IP>
```

## 2. Linux VPS：一键排查是不是“出口慢”还是“回程绕路丢包”

```bash
# 测 VPS 自身出口天花板（区分服务器问题 vs 回国路由问题）
curl -sS -o /dev/null -w 'VPS_CF_10M_DL=%{speed_download} B/s (%{time_total}s)\n' \
  --max-time 15 'https://speed.cloudflare.com/__down?bytes=10000000'

# 查内核 UDP 缓冲错误（若有持续增长的 RcvbufErrors 需增大 net.core.rmem_max）
grep -A1 '^Udp:' /proc/net/snmp
sysctl net.ipv4.tcp_congestion_control net.core.default_qdisc net.core.rmem_max net.core.wmem_max

# 反向 MTR 看回国三网路由参考（注意：中间跳 ICMP 丢包常属控制面限速，仅以末跳与应用层实测为准）
mtr -n -r -w -c 20 221.179.155.161   # 中国移动参考
mtr -n -r -w -c 20 202.96.209.5      # 上海电信参考
mtr -n -r -w -c 20 202.106.0.20      # 北京联通参考
mtr -6 -n -r -w -c 20 2400:3200::1   # 阿里 IPv6 参考
```

## 3. Mihomo / Clash 关键避坑自检

1. **Hysteria2 Brutal 单位必须大写 `Mbps`**（如 `down: "50 Mbps"`, `up: "25 Mbps"`；小写 `mbps` 在 Mihomo `utils.StringToBps` 中会静默返回 `0`；且若服务端设 `ignore-client-bandwidth: true` 强制 BBR，客户端必须**删掉** `up`/`down` 以免握手 `404`）。
2. **快慢悬殊的节点不要放同一个 `url-test`**：改用 `fallback [HY2, TUIC]`。
3. **手机订阅绝不要只留 UDP/QUIC 节点**：至少加 1–2 个独立直连 TCP 节点（推荐 `AnyTLS`、`Trojan`、`gRPC` 配 `max-connections: 2, ping-interval: 15`；若使用自编译 `patches/gun-resilient-recovery.patch` 内核再配合 `gun-resilient-recovery: true`）。
4. **国内直连域名不要依赖远端下载失败即卡死的 `rule-providers`**：保留一份内嵌精简高频国内表 + 跨 ASN IP-DoH（如 `223.5.5.5` + `1.12.12.12`），并对 `proxy-server-nameserver` **移除明文 `system`** 以防校园网抢答污染。
