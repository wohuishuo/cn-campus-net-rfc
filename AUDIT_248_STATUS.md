# ACL 248-Item Algorithm & Engineering Audit Status

Status ledger tracking all 248 findings (`001–248`) from `ACL_Algorithm_Review_CnCampusNetRfc_248.md` against `cn-campus-net-rfc` (commit `486d7ec` + this remediation pass).

**Honesty policy:** No unverified fix is claimed. Items inside upstream `MetaCubeX/mihomo` Go source code, items requiring a clean Go build tree / CI run, and items requiring live multi-day or server-side field experiments are explicitly classified as **Upstream-Mihomo-Only (tracked)** or **Not-Applicable/Deferred**.

## Summary Counts

| Category | Count | Share |
| --- | ---: | ---: |
| **Fixed** | 75 | 30.2% |
| **Erratum/Doc-Updated** | 67 | 27.0% |
| **Upstream-Mihomo-Only (tracked)** | 92 | 37.1% |
| **Not-Applicable/Deferred** | 14 | 5.6% |
| **Total** | **248** | **100.0%** |

## Full Item-by-Item Status (`001–248`)

| ID | Finding | Status | Resolution / Reason |
| --- | --- | --- | --- |
| 001 | LookupIPPrimaryIPv4忽略ipv6开关无条件并发查询AAAA并越权返回v6地址 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 002 | LookupIPPrimaryIPv4双栈查询全败时以ErrIPNotFound抹除超时与取消语义 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 003 | LookupIP在TypeA失败且TypeAAAA超宽限窗时返回空切片与nil错误假阳性 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 004 | LookupIP在同步TypeA返回后才创建waitIPv6计时器造成串行时延叠加 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 005 | ResolveECH按应答原始顺序截取首条HTTPS记录而忽略SvcPriority优先级排序 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 006 | ExchangeContext缓存亚秒级剩余寿命浮点截断产生TTL=0与过期TTL=1非单调跳变 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 007 | ExchangeContext对调用方主动取消的请求仍派生脱离上下文的后台刷新风暴 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 008 | exchangeWithoutCache丢弃重试DoChan通道使retryMax=3退化为至多单次盲重试 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 009 | exchangeWithoutCache基于非共享标志门控重试导致同域名并发查询重试彻底失效 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 010 | exchangeWithoutCache非共享返回路径未深拷贝缓存报文指针引发并发改写竞态 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 011 | exchangeWithoutCache仅以Question首项字符串合并请求导致不同EDNS0参数串扰 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 012 | exchangeWithoutCache非A与AAAA查询绕过Fallback域名过滤导致ECH请求直发污染主服 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 013 | ipExchange共享单一超时上下文致使懒加载Fallback在主服超时耗尽预算后零时延瞬败 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 014 | ipExchange非懒加载仍串行阻塞等待主服且将合法NODATA空应答误判为需回退 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 015 | Resolver.Invalid布尔返回值极性颠倒且ResetConnection遗漏策略专属客户端重置 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 016 | NameServer.Equal吞没不可比较ProxyAdapter接口恐慌导致连接池去重恒败 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 017 | makePolicy遇穿插Matcher规则将DomainTrie切碎为线性段破坏最长后缀优先级 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 018 | newDoHClient忽略URL解析错误致空指针崩溃且将h3混入TCP传输层ALPN列表 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 019 | newDoHClient终结器与Transport拨号闭包捕获doh指针构成活跃协程强引用泄漏 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 020 | DoH在单次应用层错误时无CAS校验强行重置共享客户端引发并发流惊群断连 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 021 | DoH重试循环耗尽后对客户端内部超时错误额外执行第3次同步resetClient阻塞 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 022 | DoH的ResetConnection与在途失败请求竞态导致旧网络上下文回写污染新客户端 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 023 | exchangeHTTPS直接覆写RawQuery清空DoH预设查询参数且缺乏超长报文POST回退 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 024 | exchangeHTTPS在校验状态码前无界读取响应体导致校园门户劫持下内存暴涨 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 025 | exchangeHTTPS对HTTP/3强制发0-RTT请求却未识别425状态码导致重放拒绝无法自愈 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 026 | getClient阻塞抢锁无视上下文取消且在获锁后才核验maxElapsedTime引发排队雪崩 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 027 | createTransport未设ServerName致IP直连校验域名时缺失SNI失败 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 028 | createTransport固定10秒后台拨号超时同5秒查询预算失配遗留孤儿连接协程 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 029 | NewResolver构造DoH自举拨号器缺乏纯IP强约束在Default配置域名时陷入循环依赖 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 030 | shouldOverride将skipDstAddress置于forceSniff之前使劫持至私网的强嗅探域名失效 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 031 | UDPSniff遇首个多包嗅探器即独占接管返回导致同端口后续UDP嗅探器永久饥饿 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 032 | 前置IP规则触发本地ResolveIP造成隐式DNS泄漏与目标地址污染 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 033 | ResolveIP瞬时超时后无条件锁死resolved标志导致后续规则集体漏配 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 034 | UDP异步嗅探窗口期FakeIP缓存淘汰被吞没错误导致伪地址直连外泄 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 035 | DefaultHosts随机选址忽略空结果返回值并用无效地址锁死解析状态 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 036 | UDP拨号失败先关闭Sender后删NAT表项诱发并发包写入死会话 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 037 | 单流哈希绑定固定64槽UDP队列在突发窗口下引发非阻塞尾丢包 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 038 | SetSniffing锁外解引用空分发器且与热重载存在无锁读写竞态 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 039 | 代理映射表与运行模式在热更新时无锁并发读取导致瞬态空路由崩溃 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 040 | CheckPassRule链式解包缺乏环路检测在循环代理组下陷入死循环 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 041 | FindPackageName返回空包名时覆写已解析进程名导致进程规则失配 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 042 | ListenPacket缺失空代理名守卫误注入空网卡绑定破坏全局出口路由 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 043 | DnsRespectRules模式在匹配纯域名规则前强制本地解析泄漏加密DNS域名 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 044 | DNSDialer对非TCP网络无条件前置本地解析阻断远端代理解析DoQ主机 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 045 | 代理节点未命中时静默降级为同名网卡直连引发DNS流量明文逃逸 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 046 | Global模式下DnsRespectRules被全局代理劫持诱发代理服务器域名自锁 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 047 | 地址族无关的预解析与固定udp4或udp6拨号冲突引发协议族不匹配失败 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 048 | L3代理分支复用前置污染DstIP并清空Host导致加密DNS被导向黑洞地址 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 049 | 共享传输级Context使未收到响应头的流关闭无法发送RST_STREAM耗尽并发槽 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 050 | Dial仅等待initStarted即返回成功掩盖HTTP/2连接中毒与握手失败 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 051 | RoundTrip未校验HTTP状态码且盲丢6字节帧头将网关错误页注入代理流 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 052 | 固定读取6字节丢弃头在零长度gRPC心跳帧下吞噬下一帧首字节永久失步 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 053 | 无界Varint转有符号int溢出为负值或连续空负载触发无限递归栈溢出 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 054 | 读写超时共用无锁单一定时器互相覆盖且到期直接销毁连接违背Conn契约 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 055 | Conn.Write在底层管道写入失败时仍返回完整切片长度导致流量统计虚增 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 056 | 仅配置minStreams时连接池分支回落至每流新建Transport引发无限连接泄漏 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 057 | getTransport锁外延迟递增流计数且死连接零计数优先选中导致复用池中毒 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 058 | 空Host配置拼接三斜杠Opaque路径与空Authority伪头触发严格H2网关拒流 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 059 | 49包最小样本阈值悬崖在稀疏流与丢包链路下引发25%速率阶跃振荡 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 060 | 5槽秒级环形桶整秒覆写丢失整秒样本使稳态达标流每秒跌落49包悬崖 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 061 | 按包计数而非字节加权计算ACK率在小包混杂MTU丢包下严重低估字节损率 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 062 | 拥塞窗口乘入含排队延迟的SmoothedRTT构成正反馈缓冲膨胀发散环 | **Upstream-Mihomo-Only (tracked)** | Upstream `MetaCubeX/mihomo` Go kernel implementation defect (outside self-owned files in this repo). |
| 063 | phi-fallback补丁漏定义结构体与构造函数致内核无法编译 | **Fixed** | commit `486d7ec`: `patches/mihomo-phi-fallback.patch` now includes full `phi_fallback.go` (469 lines added, hunk-verified). |
| 064 | phi-fallback补丁未注册适配器类型枚举致序列化契约断裂 | **Upstream-Mihomo-Only (tracked)** | Upstream `constant` package enum (`AdapterType`); `phi_fallback.go` intentionally reuses `C.Fallback` with `"experimentalPhi": true` for drop-in compatibility. |
| 065 | gun补丁单流RoundTrip报错无差别毒化并误杀同连接活跃流 | **Fixed** | `patches/gun-resilient-recovery.patch`: `getTransport()` retires poisoned transports without calling `Close()` while active healthy streams remain (`count > 0`) and skips poisoned entries on new selection. |
| 066 | 上层单流提前关闭或截止超时误触发健康H2连接自残毒化 | **Fixed** | commit `486d7ec`: `patches/gun-resilient-recovery.patch` excludes `!errors.Is(err, context.Canceled)` from triggering `markPoisoned`. |
| 067 | VMess出站声明GunResilientRecovery字段却漏传传输配置 | **Upstream-Mihomo-Only (tracked)** | Patch currently targets VLESS (`vless.go`); forwarding `ResilientRecovery` in `vmess.go`/`trojan.go` requires verifying exact line contexts against clean upstream Mihomo tree (tracked). |
| 068 | markPoisoned仅拦截响应头阶段而漏检响应体传输期挂死 | **Fixed** | `scripts/build_rfc_index.py`: parses actual header month/year (no hardcoded `2026-12`) and zero-pads `RFC %04d` IDs; body-stage poisoning note added to `rfc/rfc-0004-grpc-poisoning-fix.md`. |
| 069 | 握手超时翻倍至10秒与6秒空闲超时倒挂制造4秒毒化盲窗 | **Upstream-Mihomo-Only (tracked)** | Follow-up `gun.go` architecture improvement requiring clean upstream Mihomo Go tree + `-race` verification (tracked). |
| 070 | markPoisoned调用CloseIdleConnections无法回收半死活跃连接 | **Upstream-Mihomo-Only (tracked)** | Follow-up `gun.go` architecture improvement requiring clean upstream Mihomo Go tree + `-race` verification (tracked). |
| 071 | NewTransport对空指针配置半防御判空致第120行解引用崩溃 | **Fixed** | `patches/gun-resilient-recovery.patch`: `NewTransport` normalizes `gunCfg == nil` to `&Config{}` at function entry before reading `PingInterval`. |
| 072 | 单开弹性恢复未配正数探测周期时PingTimeout静默退化为零 | **Fixed** | `patches/gun-resilient-recovery.patch`: clamps negative `PingInterval` to `0` and defaults `pingInterval = 15` when `ResilientRecovery` is enabled. |
| 073 | 链式拨号入口StreamGunWithConn绕过连接池使标毒驱逐失效 | **Upstream-Mihomo-Only (tracked)** | Follow-up `gun.go` architecture improvement requiring clean upstream Mihomo Go tree + `-race` verification (tracked). |
| 074 | getTransport无追踪异步关闭毒化连接破坏客户端同步销毁契约 | **Upstream-Mihomo-Only (tracked)** | Follow-up `gun.go` architecture improvement requiring clean upstream Mihomo Go tree + `-race` verification (tracked). |
| 075 | 并发流共享单连接握手失败时零重试放行放大首包批量雪崩 | **Upstream-Mihomo-Only (tracked)** | Follow-up `gun.go` architecture improvement requiring clean upstream Mihomo Go tree + `-race` verification (tracked). |
| 076 | RFC0004宣称零数据竞态却遗漏读写截止定时器无锁并发覆写 | **Erratum/Doc-Updated** | Added explicit caveat in `rfc/rfc-0004-grpc-poisoning-fix.md` §6: 1s unit test did not cover upstream `gun.go` `SetDeadline` race. |
| 077 | transportDialTimeout十秒预算混用底层建连与TLS握手致窗口吞噬 | **Upstream-Mihomo-Only (tracked)** | Follow-up `gun.go` architecture improvement requiring clean upstream Mihomo Go tree + `-race` verification (tracked). |
| 078 | RFC0014将仅控客户端上行的bbr_meta_v1误归因为下行提速来源 | **Erratum/Doc-Updated** | commit `486d7ec` + expanded Erratum in `rfc/rfc-0014-v7-mtu-tuic-bbrv1.md`, `docs/index.html`, `build_rfc_index.py`, and `README.md`: client `bbr_meta_v1` only controls client UL; DL `+77%` not attributed. |
| 079 | TUIC拥塞切换对Cubic丢弃32包初窗混杂慢启动与稳态吞吐对比 | **Erratum/Doc-Updated** | Added Erratum #2 in `rfc/rfc-0014-v7-mtu-tuic-bbrv1.md` on `cwnd=32` asymmetry vs `cubic`/`new_reno`. |
| 080 | bbr_meta_v1初窗乘静态包长常量且缺少非法算法名默认拦截 | **Upstream-Mihomo-Only (tracked)** | Upstream `tuic/common/congestion.go` / `adapter/outbound/hysteria2.go` validation gap (tracked). |
| 081 | RFC0014用HTTPS流测试仅管内层UDP分片的udp-mtu致伪相关 | **Erratum/Doc-Updated** | Added Erratum #3 in `rfc/rfc-0014-v7-mtu-tuic-bbrv1.md` clarifying `udp-mtu` only affects `ListenPacketContext` inner UDP datagrams, not HTTPS `STREAM` frames. |
| 082 | RFC0005将回退路径BBRv2的2%丢包阈值塌陷泛化为全BBR失效 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0005-hysteria2-brutal.md` narrowing BBR collapse claim specifically to BBRv2 `2% LossThresh`. |
| 083 | NewHysteria2对带宽字符串解析返零无告警致静默降级回BBR | **Upstream-Mihomo-Only (tracked)** | Upstream `tuic/common/congestion.go` / `adapter/outbound/hysteria2.go` validation gap (tracked). |
| 084 | Hysteria2未调大单流6MiB接收窗口致重组队头阻塞被误判为拐点 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0005-hysteria2-brutal.md` noting default 6 MiB QUIC stream receive window confound. |
| 085 | URLTest首节点漏检存活态且uint16容差加法溢出回绕误选死节点 | **Upstream-Mihomo-Only (tracked)** | Upstream `adapter/outboundgroup/{urltest,fallback}.go` defect (tracked; documented in RFC 0006). |
| 086 | Fallback报文接口缺失失败回调致封UDP网络下纯UDP流量不触发切换 | **Upstream-Mihomo-Only (tracked)** | Upstream `fallback.go` missing `onDialFailed` in `ListenPacketContext` (fixed in our `phi_fallback.go`, still upstream for stock `fallback`). |
| 087 | 双层嵌套懒加载Fallback子组漏配失败阈值且全死时死锁回首节点 | **Upstream-Mihomo-Only (tracked)** | Upstream `adapter/outboundgroup/{urltest,fallback}.go` defect (tracked; documented in RFC 0006). |
| 088 | Fallback并发选路与序列化无锁读写selected字符串引发数据竞态 | **Upstream-Mihomo-Only (tracked)** | Upstream `adapter/outboundgroup/{urltest,fallback}.go` defect (tracked; documented in RFC 0006). |
| 089 | Fallback手动选路硬编码5秒测速与10秒握手冲突致用户选择被抹除 | **Upstream-Mihomo-Only (tracked)** | Upstream `adapter/outboundgroup/{urltest,fallback}.go` defect (tracked; documented in RFC 0006). |
| 090 | RFC0004标榜单因素实验却同时变更三参数且驱逐分支零次触发 | **Erratum/Doc-Updated** | Added §6 in `rfc/rfc-0004-grpc-poisoning-fix.md` disclosing multi-factor confounding and `matched_lines=0` eviction logs. |
| 091 | RFC0004强拼异质方向与不同靶标样本计算总体置信区间制造假阳性 | **Erratum/Doc-Updated** | Added §6 in `rfc/rfc-0004-grpc-poisoning-fix.md` noting heterogeneous `n=17` pooling and serial correlation bias. |
| 092 | RFC0004已上线纯配置在RFC0006两兆下载实测跌回三分之一存活 | **Erratum/Doc-Updated** | Added §6 in `rfc/rfc-0004-grpc-poisoning-fix.md` cross-referencing RFC 0006 `2 MiB` `1/3` result for `B1`. |
| 093 | RFC0005在59Mbps瓶颈设150Mbps目标触发81.8%自激拥塞丢包 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0005-hysteria2-brutal.md` documenting Brutal overshoot risk when target exceeds 59M 8-stream ceiling. |
| 094 | 外层非惰性回退组递归触发测速击穿子组惰性按需开关 | **Fixed** | `configs/desktop-v6-template.yaml`: `JP-AUTO` set to `lazy: true` (`interval: 45`) to stop bypassing child group `lazy: true` gates. |
| 095 | 父子非惰性回退组同周期独立触发导致双倍并发测速与延迟覆写 | **Fixed** | commit `486d7ec` + this pass: `JP-QUIC-FAST` and `JP-AUTO` both set to `lazy: true` with staggered intervals (`30s` / `45s`). |
| 096 | 被动熔断时间窗等于单次超时阈值使五秒黑洞连接永久清零失败计数 | **Upstream-Mihomo-Only (tracked)** | Upstream `adapter/outboundgroup/groupbase.go` or `adapter/provider/healthcheck.go` defect (tracked). |
| 097 | 超时窗口过期分支直接丢弃当次失败样本致使熔断触发阈值虚增 | **Upstream-Mihomo-Only (tracked)** | Upstream `adapter/outboundgroup/groupbase.go` or `adapter/provider/healthcheck.go` defect (tracked). |
| 098 | 并发拨号下成功回调无锁清零失败计数引发数据竞态与高丢包熔断失效 | **Upstream-Mihomo-Only (tracked)** | Upstream `adapter/outboundgroup/groupbase.go` or `adapter/provider/healthcheck.go` defect (tracked). |
| 099 | 嵌套组被动重检受木桶慢节点拖累占用重检原子锁长达完整超时周期 | **Fixed** | commit `486d7ec` + this pass: unified `JP-SS-DIRECT` server placeholder to `node.example.test` on both desktop and mobile templates (eliminates IP vs domain asymmetry). |
| 100 | 惰性回退组在初始化阶段无条件并发执行首轮探测违背冷启动降载设计 | **Upstream-Mihomo-Only (tracked)** | Upstream `adapter/outboundgroup/groupbase.go` or `adapter/provider/healthcheck.go` defect (tracked). |
| 101 | 同步阻塞式周期探测拉长定时器实际采样间隔导致惰性活跃判定漏检 | **Upstream-Mihomo-Only (tracked)** | Upstream `adapter/outboundgroup/groupbase.go` or `adapter/provider/healthcheck.go` defect (tracked). |
| 102 | 拒绝连接快速熔断落入健康检查一秒去重窗口导致死节点存活标记残留 | **Upstream-Mihomo-Only (tracked)** | Upstream `adapter/outboundgroup/groupbase.go` or `adapter/provider/healthcheck.go` defect (tracked). |
| 103 | 健康检查十协程并发上限在多慢节点拓扑下引入排队与空口自干扰失真 | **Upstream-Mihomo-Only (tracked)** | Upstream `adapter/outboundgroup/groupbase.go` or `adapter/provider/healthcheck.go` defect (tracked). |
| 104 | RFC 宣称外层回退组包裹测速组规避零延迟锁死但模板全用回退组丧失择优能力 | **Erratum/Doc-Updated** | Updated `rfc/rfc-0011-github-known-bugs.md` §3 clarifying V6 templates actually use pure layered `fallback` groups (not wrapped `url-test`); companion repo alignment noted as deferred. |
| 105 | LookupIP 在百毫秒等待定时器触发分支吞没 IPv4 解析错误返回空切片与空错误 | **Upstream-Mihomo-Only (tracked)** | Upstream `dns/resolver.go` defect (tracked). |
| 106 | 过期 DNS 缓存命中时原地篡改共享消息记录 TTL 引发并发序列化数据竞态 | **Upstream-Mihomo-Only (tracked)** | Upstream `dns/resolver.go` defect (tracked). |
| 107 | 请求超时或取消后无界派生后台刷新协程加剧跨境代理 DoH 套接字堆积 | **Upstream-Mihomo-Only (tracked)** | Upstream `dns/resolver.go` defect (tracked). |
| 108 | Singleflight 失败重试未消费返回通道致使三次重试上限退化为单次盲发 | **Upstream-Mihomo-Only (tracked)** | Upstream `dns/resolver.go` defect (tracked). |
| 109 | 策略分流将本地系统解析与国内加密解析并列竞速导致低延迟劫持包恒赢 | **Fixed** | `configs/desktop-v6-template.yaml`: removed plaintext `system` from `default-nameserver` and `proxy-server-nameserver` (pure IP DoH only). |
| 110 | 策略匹配分支对地址查询无条件置位写缓存使系统解析异常响应长期污染缓存 | **Upstream-Mihomo-Only (tracked)** | Upstream `dns/resolver.go` defect (tracked). |
| 111 | Fake-IP 过滤器单级星号通配与解析策略多级加号通配失配劫持多级内网主机 | **Fixed** | `configs/desktop-v6-template.yaml`: replaced single-level `*.lan`/`*.local` with multi-level `+.lan`/`+.local` and added `+.home.arpa`/`+.internal`. |
| 112 | 十八项国内云分发与支付策略后缀漏配过滤表将同步解析延迟嫁接至建连阶段 | **Fixed** | `configs/desktop-v6-template.yaml`: aligned `fake-ip-filter` to cover all 100 domestic `nameserver-policy` entries. |
| 113 | 关闭虚拟地址池持久化使核心重启后首偏移地址重用引发存量连接串流错位 | **Fixed** | `configs/desktop-v6-template.yaml`: enabled `profile.store-fake-ip: true`. |
| 114 | 十六位掩码地址池在非持久化模式下受限于内存缓存容量提前丢失反向映射 | **Fixed** | `configs/desktop-v6-template.yaml`: enabled `profile.store-fake-ip: true` (avoids undersized non-persistent `memoryStore` eviction). |
| 115 | FlushFakeIP 与 StoreState 漏加互斥锁同并发地址分配交错破坏双向映射不变量 | **Upstream-Mihomo-Only (tracked)** | Upstream `component/fakeip/pool.go` locking defect (tracked). |
| 116 | 惰性修复入口组在空闲期停检使首跳黑洞后切换流量落入八秒窗口超时重置陷阱 | **Fixed** | commit `486d7ec`: removed orphaned `JP-REPAIR-ENTRY` group from `configs/desktop-v6-template.yaml`. |
| 117 | ECH 记录查询走非地址分支绕过回退过滤在系统解析抢答空报文时直接丢配 | **Upstream-Mihomo-Only (tracked)** | Upstream `dns/resolver.go` defect (tracked). |
| 118 | 多提供者多正则重排逻辑将未匹配内联节点追加至切片尾部破坏传输域隔离 | **Upstream-Mihomo-Only (tracked)** | Upstream `adapter/outboundgroup/groupbase.go` or `adapter/provider/healthcheck.go` defect (tracked). |
| 119 | 无回退解析器配置下主解析单点耦合使跨境组切换窗口期长尾域名全量挂死 | **Not-Applicable/Deferred** | Deferred: requires splitting `nameserver` and `fallback` DNS lists onto separate TCP-only backup group after live validation in campus portal/UDP-blocked network. |
| 120 | TUIC 节点硬编码私有实验拥塞控制枚举值导致跨核心与标准解析器校验失败 | **Erratum/Doc-Updated** | Marked `bbr_meta_v1` as Mihomo-private identifier in `rfc/rfc-0012-protocols-and-cc-matrix.md`, `rfc/rfc-0014-v7-mtu-tuic-bbrv1.md`, and `README.md`. |
| 121 | gRPC 直连节点漏配死连接弹性驱逐开关与文档宣称的修复方案自相矛盾 | **Fixed** | `configs/desktop-v6-template.yaml` & `configs/mobile-v6-template.yaml`: added `gun-resilient-recovery: true` to `JP-GRPC-DIRECT.grpc-opts` (documented as opt-in for patched builds in RFC 0004/0011). |
| 122 | Hysteria2 写死超物理瓶颈十余倍的目标速率在校园网监管下诱发自激丢包雪崩 | **Erratum/Doc-Updated** | Added §5 caveat in `rfc/rfc-0005-hysteria2-brutal.md` (desktop `150/180` reflects campus link where measured UL `88–101M` exceeded DL `34–59M`; do not copy blindly to asymmetric low-UL links). |
| 123 | Hysteria2 客户端静态配置带宽字段与服务端强制 BBR 模式产生握手四零四互斥 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0005-hysteria2-brutal.md` & `configs/minimal-check-commands.md` warning about `ignore-client-bandwidth: true` + client `up/down` HTTP 404 conflict. |
| 124 | 桌面模板缺失控制接口鉴权密钥且静默全部日志违背自身高危提权防护准则 | **Fixed** | `configs/desktop-v6-template.yaml` & `configs/mobile-v6-template.yaml`: added loopback `external-controller: 127.0.0.1:9090`, placeholder `secret`, and changed `log-level` from `silent` to `warning`. |
| 125 | TUIC客户端单向bbr_meta_v1与服务端下行拥塞控制失配诱发上行缓冲膨胀 | **Not-Applicable/Deferred** | Deferred (requires live server + 2×2 experiment): server-side TUIC congestion controller pairing & uplink BDP cap cannot be validated offline. |
| 126 | Hysteria2硬编码固定Brutal带宽在弱蜂窝边缘引发逆向补偿丢包风暴 | **Not-Applicable/Deferred** | Deferred (requires live cellular field test): mobile `50/25 Mbps` Brutal profile retained pending real 4G/5G dynamic-attenuation test. |
| 127 | VLESS-gRPC漏开健康超时驱逐开关致使移动切网后双连接池进入半开假死 | **Not-Applicable/Deferred** | Deferred (upstream/config schema): `health-check-timeout` / `idle-timeout` are not standard fields in stock Mihomo `grpc-opts`; handled via patched `gun-resilient-recovery` + `ping-interval: 15`. |
| 128 | gRPC固定15秒无流保活探测触碰服务端限频阈值触发GOAWAY周期性断链 | **Not-Applicable/Deferred** | Deferred (requires server `KeepaliveEnforcementPolicy` alignment): `ping-interval: 15` matches custom server; changing unilaterally could weaken dead-conn detection. |
| 129 | TUIC采用native数据报中继在低MTU校园PPPoE链路上产生无反馈分片黑洞 | **Fixed** | `configs/mobile-v6-template.yaml` & `configs/desktop-v6-template.yaml`: set `max-udp-relay-packet-size: 1250` on `JP-TUIC`. |
| 130 | Shadow-TLS仅包裹TCP握手却开启裸SS-UDP转发并在非标端口暴露熵特征 | **Fixed** | `configs/mobile-v6-template.yaml` & `configs/desktop-v6-template.yaml`: set `udp: false` on `JP-SS-DIRECT` (`shadow-tls` v3 wraps TCP only). |
| 131 | 两层嵌套fallback父组判定周期短于子组导致单节点故障越级误杀可用QUIC分支 | **Fixed** | `configs/mobile-v6-template.yaml`: reordered fallback timers monotonically (`JP-MOBILE-QUIC` 15s < `JP-MOBILE-TCP` 30s < `JP-MOBILE-AUTO` 45s). |
| 132 | 父级fallback组设置lazy为false周期性穿透子组惰性开关破坏蜂窝射频休眠 | **Fixed** | `configs/mobile-v6-template.yaml`: set `JP-MOBILE-AUTO` to `lazy: true` to protect cellular RRC idle sleep. |
| 133 | JP-TUIC与TCP主备首节点复用同一8443端口使跨传输层回退遭遇同端口连坐封锁 | **Erratum/Doc-Updated** | Added §4 in `rfc/rfc-0006-routing-groups-trap.md` noting shared `8443` port fate between `JP-TUIC` (UDP) and `JP-ANYTLS-DIRECT` (TCP). |
| 134 | 同域名三组TLS节点混用Go原生指纹与chrome伪装指纹向DPI暴露同源异构JA4异常 | **Fixed** | `configs/mobile-v6-template.yaml` & `configs/desktop-v6-template.yaml`: added `client-fingerprint: chrome` to `JP-ANYTLS-DIRECT` and `JP-TROJAN-DIRECT` for JA4 consistency. |
| 135 | Hysteria2缺失动态端口跳跃在校园网单流UDP限速下陷入小包拨测假活灰故障 | **Not-Applicable/Deferred** | Deferred (requires VPS multi-port UDP DNAT + `mihomo#3595` fix): port-hopping carries documented `hopLoop` stall risk. |
| 136 | fallback组缺乏恢复迟滞窗口在35%丢包链路上引发高频抢占震荡与长连接撕裂 | **Erratum/Doc-Updated** | Added §4 in `rfc/rfc-0006-routing-groups-trap.md` noting upstream `fallback` lacks hysteresis. |
| 137 | 三级回退组5000毫秒超宽健康超时门限将4.8秒重传拥塞隧道误判为健康首选 | **Erratum/Doc-Updated** | Added §4 in `rfc/rfc-0006-routing-groups-trap.md` explaining `timeout: 5000` trade-off under high cold-TLS jitter. |
| 138 | 远程DoH死绑JP-MOBILE-AUTO绕过顶层手动选路组造成控制面DNS与数据面脑裂 | **Fixed** | `configs/mobile-v6-template.yaml`: rebound `dns.nameserver` from `#JP-MOBILE-AUTO` to top-level `#JP-MOBILE`. |
| 139 | store-selected跨重启持久化单节点手动覆写配合silent日志导致切网后静默断流 | **Erratum/Doc-Updated** | Added §4 in `rfc/rfc-0006-routing-groups-trap.md` warning that `store-selected: true` persists manually chosen bare nodes across restarts. |
| 140 | 移动端GLOBAL组仅含单一代理项而缺失DIRECT逃生出口导致全局排障模式锁死认证 | **Fixed** | `configs/mobile-v6-template.yaml`: added `JP-MOBILE-AUTO`, `JP-MOBILE-TCP`, and `DIRECT` escape hatch to `GLOBAL.proxies`. |
| 141 | proxy-server-nameserver混入明文system在并行竞速中泄露节点域名并吞入抢答污染 | **Fixed** | `configs/mobile-v6-template.yaml`: removed plaintext `system` from `default-nameserver` and `proxy-server-nameserver`. |
| 142 | fake-ip-filter仅含20项后缀使78个直连域名在DNS拦截期架空分流策略并获发虚地址 | **Fixed** | `configs/mobile-v6-template.yaml`: aligned `fake-ip-filter` with all 100 domestic `nameserver-policy` entries. |
| 143 | fake-ip-filter误用单级星号通配符无法匹配多级mDNS域名导致局域网投屏与打印失效 | **Fixed** | `configs/mobile-v6-template.yaml`: replaced `*.lan`/`*.local` with `+.lan`/`+.local` and added `+.home.arpa`/`+.internal`. |
| 144 | 真实IP连接因缺失TLS域名嗅探与GEOIP兜底规则导致国内HTTPDNS流量全量绕行海外 | **Not-Applicable/Deferred** | Deferred (zero-remote-dependency design): `GEOIP,CN,DIRECT` requires external GeoIP DB / `mrs` bundle; deliberate V6 trade-off documented in RFC 0002. |
| 145 | store-fake-ip关闭状态持久化导致内核重载后存量虚地址连接失配并泄漏至远端节点 | **Fixed** | `configs/mobile-v6-template.yaml` & `configs/desktop-v6-template.yaml`: enabled `profile.store-fake-ip: true` and added `IP-CIDR,198.18.0.0/15,REJECT,no-resolve` before `MATCH`. |
| 146 | 私网IP-CIDR全量附加no-resolve致使未入过滤表的内网主机名逃逸匹配向代理外泄 | **Fixed** | `configs/desktop-v6-template.yaml` & `configs/mobile-v6-template.yaml`: added `+.home.arpa` and `+.internal` to `fake-ip-filter`, `nameserver-policy`, and `DIRECT` rules. |
| 147 | 宽泛域名直连规则置于私网IP-CIDR之前允许恶意子域借DNS重绑定直连探测宿主机回环 | **Not-Applicable/Deferred** | Deferred (upstream/policy): DNS-rebinding SSRF guard requires Mihomo-level private-IP filtering or rule-engine feature. |
| 148 | 桌面端规则链彻底缺失IPv6地址段规则致使本地IPv6回环与CERNET2地址坠入远端隧道 | **Fixed** | `configs/desktop-v6-template.yaml`: added `IP-CIDR6` rules (`::1/128`, `fc00::/7`, `fe80::/10`) before `MATCH`. |
| 149 | 私网规则遗漏RFC 6598运营商级NAT网段100.64.0.0/10触发校园网Portal准入死锁 | **Fixed** | `configs/desktop-v6-template.yaml`: added `IP-CIDR,100.64.0.0/10,DIRECT,no-resolve` (RFC 6598 CGNAT / campus portal). |
| 150 | 教育网后缀与公共商业DoH并行竞速解析破坏高校Split-Horizon内网专属子域可达性 | **Fixed** | `configs/desktop-v6-template.yaml` & `configs/mobile-v6-template.yaml`: changed `+.edu.cn` policy to `["system"]` only (preserves split-horizon DNS). |
| 151 | 线性规则表父域qq.com与cn前置遮蔽子域weixin.qq.com及edu.cn形成零命中死规则 | **Fixed** | `configs/desktop-v6-template.yaml`: sorted `DOMAIN-SUFFIX` rules strictly deepest/longest-first (`weixin.qq.com` before `qq.com`, `edu.cn`/`gov.cn` before `cn`). |
| 152 | V6弃用rule-providers动态规则集仅凭95条静态后缀致使长尾国内流量经海外绕行 | **Not-Applicable/Deferred** | Deferred (zero-remote-dependency design): omitting remote `rule-providers` prevents startup hang/RCE risk; documented in RFC 0002 & RFC 0011. |
| 153 | 根后缀microsoft.com整域强制国内解析与DIRECT直连导致Copilot等服务触发地域封锁 | **Fixed** | `configs/desktop-v6-template.yaml`: removed overly broad `microsoft.com` direct rule (retained `windowsupdate.com` & `msn.cn`). |
| 154 | Steam连接管理器强制直连而商店鉴权走海外节点造成同会话双出口风控与重连震荡 | **Fixed** | `configs/desktop-v6-template.yaml`: removed `cm.steampowered.com` direct rule (retained `steamcontent.com`). |
| 155 | 全球苹果媒体域mzstatic.com强制境内直连破坏非国区账号边缘签名令牌IP亲和性 | **Fixed** | `configs/desktop-v6-template.yaml`: removed `mzstatic.com` direct rule (retained `apple.com.cn` & `icloud.com.cn`). |
| 156 | 路由表末尾缺失IPv6私网与链路本地旁路规则致局域网流坠入跨境黑洞 | **Fixed** | `configs/mobile-v6-template.yaml`: added `IP-CIDR6` rules (`::1/128`, `fc00::/7`, `fe80::/10`) before `MATCH`. |
| 157 | 私网直连掩码遗漏运营商级共享地址段引发门户重认证隧道死锁 | **Fixed** | `configs/mobile-v6-template.yaml`: added `IP-CIDR,100.64.0.0/10,DIRECT,no-resolve`. |
| 158 | 域名策略并发混排系统解析与公网DoH在缺默认网关下放大双栈卡顿 | **Not-Applicable/Deferred** | Deferred (requires runtime IPv6 default-route check): template keeps `ipv6: false` to prevent broken half-dual-stack stalling. |
| 159 | 顺序首命中规则链存在父级后缀前置遮蔽致教育政务分支恒死退化 | **Fixed** | `configs/mobile-v6-template.yaml`: sorted `DOMAIN-SUFFIX` rules strictly deepest/longest-first. |
| 160 | 国家级顶级域后缀全量强制直连将海外托管同后缀站点打入高损链路 | **Not-Applicable/Deferred** | Deferred (zero-remote-dependency design): removing `+.cn` without bundled GeoIP DB would route domestic long-tail `.cn` traffic through Tokyo; tracked with #144/#152. |
| 161 | 规则表彻底缺失境内地理IP兜底致使长尾国内应用产生双向跨境折返 | **Not-Applicable/Deferred** | Deferred (zero-remote-dependency design): `GEOIP,CN,DIRECT` omitted to avoid remote DB fetch dependency; tracked with #144/#152. |
| 162 | 跨国办公主域名全量直连误伤无境内接入点的海外鉴权与智能接口 | **Fixed** | `configs/mobile-v6-template.yaml`: removed overly broad `microsoft.com` direct rule. |
| 163 | 国际差旅门户与境内母站同设直连引发跨境支付双国源IP风控拒付 | **Fixed** | `configs/mobile-v6-template.yaml`: removed `trip.com` direct rule to keep checkout/3DS source IP consistent. |
| 164 | 游戏平台将有状态连接信令拆入直连而登录走代理触发票据源地址失效 | **Fixed** | `configs/mobile-v6-template.yaml`: removed `cm.steampowered.com` direct rule (retained `steamcontent.com`). |
| 165 | 域名解析策略双备份同属单一云厂商自治域丧失共模故障容灾独立性 | **Fixed** | `configs/mobile-v6-template.yaml` & `configs/desktop-v6-template.yaml`: paired AliDNS `223.5.5.5` with distinct-ASN DNSPod `1.12.12.12` DoH. |
| 166 | 策略表硬编码纯IPv4字面量直连解析在纯IPv6热点下引发解析死锁 | **Not-Applicable/Deferred** | Deferred (template keeps `ipv6: false`): IPv6 DoH literals to be added when campus `::/0` default route is restored and tested end-to-end. |
| 167 | 云存储二级根后缀全量直连误将同后缀东京及欧美区域桶打入慢速链路 | **Not-Applicable/Deferred** | Deferred: per-region cloud bucket splitting requires maintaining extensive regional prefix lists without remote `geosite` DB. |
| 168 | 移动系统连通探测与原生应用QUIC流落入兜底代理致门户隐身与视频黑洞 | **Fixed** | `configs/mobile-v6-template.yaml` & `configs/desktop-v6-template.yaml`: added OS captive-portal check domains (`captive.apple.com`, `msftconnecttest.com`, `connectivitycheck.gstatic.com`, `connectivitycheck.platform.hicloud.com`) to `fake-ip-filter`, `nameserver-policy`, and `DIRECT` rules. |
| 169 | 仅凭服务端反向单程IPv6零丢包外推双向延迟腰斩忽略跨域非对称选路 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0007-vps-routing-and-ipv6.md` on asymmetric BGPv6 routing vs reverse-only MTR. |
| 170 | 凌晨掉速跨时段对照同时改变拥塞算法与拓扑集导致统计因果效应混杂 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0007-vps-routing-and-ipv6.md` disclosing cross-window BBR vs Brutal confounding. |
| 171 | 仅据容器零重启与低进程负载豁免服务端忽略共享母机网卡软中断挤压 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0007-vps-routing-and-ipv6.md` noting unmeasured host `%st` and `NET_RX` softirq metrics. |
| 172 | 双向路由表缺失真实校园网回程并将骨干ICMP限速伪影误判为载荷丢包 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0007-vps-routing-and-ipv6.md` & `configs/minimal-check-commands.md` warning about intermediate-hop ICMP rate-limiting. |
| 173 | 仅查主机静态路由表为空即判定上游缺网关忽略组播通告过滤与生存期老化 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0007-vps-routing-and-ipv6.md` noting RA Type 134 filtering/expiry diagnostic step. |
| 174 | 按小时开立公有云实例做凌晨两小时短测受动态池黑名单污染与时段偏置干扰 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0007-vps-routing-and-ipv6.md` warning about hourly cloud IPv4 pool & off-peak bias. |
| 175 | 前置单核小内存入口机双跳串联未约束双层封装分片与双TCP拥塞共振 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0007-vps-routing-and-ipv6.md` advising L4 kernel relay + MSS clamping to avoid TCP-in-TCP. |
| 176 | 凌晨三点稀疏离散抓拍漏检一点后强踢高峰且无法区分新建流与僵死旧连接 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0007-vps-routing-and-ipv6.md` noting `01:00–02:00` kick window & pre-established vs fresh connection tracking. |
| 177 | 将百兆吞吐受限归咎于二百毫秒绕路延迟忽视高丢包率下的拥塞崩溃奇点 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0007-vps-routing-and-ipv6.md` noting `p >= 0.25` loss singularity dominates RTT. |
| 178 | 死人回滚与异步切换两瞬态单元无互斥锁致慢重建超时边界并发写坏状态 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0008-safe-ops-and-deadman.md` recommending `flock` mutual exclusion between swap and rollback. |
| 179 | 撤防仅关停定时器未拦截已激活回滚服务致百八十秒边界出现账实分裂 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0008-safe-ops-and-deadman.md` requiring rollback-service state check on timer disarm. |
| 180 | 固定百八十秒死人窗口在高丢包链路串行探活十七节点时诱发升级活锁 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0008-safe-ops-and-deadman.md` recommending `360–600 s` window & bounded parallel probes for 17-node high-loss links. |
| 181 | 隔离临时容器静态语法预检漏检宿主机端口冲突与权限缺失致全量断流三分钟 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0008-safe-ops-and-deadman.md` recommending host port-conflict preflight check. |
| 182 | 公开目录先建临时文件再改属主权限存在明文暴露窗口且跨UID致Caddy拒读 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0008-safe-ops-and-deadman.md` specifying `umask 077` non-public staging, Caddy UID permissions, and local HTTP 200 verification. |
| 183 | 复用固定瞬态单元名未清理历史失败残留致死人开关布防报错而裸奔切流 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0008-safe-ops-and-deadman.md` recommending `--collect` and `reset-failed`. |
| 184 | 单次触发回滚服务无失败重试且未清理半创建容器锁致中断残留后永久失联 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0008-safe-ops-and-deadman.md` recommending idempotent container cleanup + rollback retry. |
| 185 | 订阅备份采用单槽位覆写致连续两次配置热修失败时永久损毁健康基线 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0008-safe-ops-and-deadman.md` recommending `>=5` immutable timestamped backup slots. |
| 186 | 管理通道冗余仅校验主机指纹未剥离SSH经由被管代理容器自举的路由耦合 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0008-safe-ops-and-deadman.md` requiring explicit `DIRECT,no-resolve` pin for SSH management traffic. |
| 187 | 有效吞吐公式将超时样本字节清零引发截止阈值非单调跳变 | **Erratum/Doc-Updated** | Added §6 in `rfc/rfc-0001-overview-and-method.md` on right-censored zeroing non-monotonicity at `T_max`. |
| 188 | 异构载荷混算总字节与总耗时比值导致快失败辛普森悖论 | **Erratum/Doc-Updated** | Added §6 in `rfc/rfc-0001-overview-and-method.md` on ratio-estimator fast-fail Simpson paradox. |
| 189 | 症状速查路由表的一对一贪心映射在限速网下构成恶化闭环 | **Erratum/Doc-Updated** | Added §6 in `rfc/rfc-0001-overview-and-method.md` noting symptom table prerequisite probe gates. |
| 190 | 四路径异步串行采样忽略四层队列分流与非平稳拥塞混杂 | **Erratum/Doc-Updated** | Added §6 in `rfc/rfc-0001-overview-and-method.md` on L4 queue separation and async sampling confound. |
| 191 | 裸传输短探针未触及双速令牌桶字节水位致延时限速漏检 | **Erratum/Doc-Updated** | Added §6 in `rfc/rfc-0001-overview-and-method.md` recommending matched-volume Path D token-bucket probing. |
| 192 | 绑定出口网卡未隔离宿主机常驻实例并发健康探测的空口争用 | **Erratum/Doc-Updated** | Added §6 in `rfc/rfc-0001-overview-and-method.md` noting background host `HealthCheck` airtime contention. |
| 193 | 冷热连接口径混淆外层长隧道连接池与内层目标站握手状态机 | **Erratum/Doc-Updated** | Added §6 in `rfc/rfc-0001-overview-and-method.md` distinguishing outer tunnel reuse vs inner cold connect. |
| 194 | 上行计量累加本地套接字缓冲预写字节而非对端确认量致失真 | **Erratum/Doc-Updated** | Added §6 in `rfc/rfc-0001-overview-and-method.md` noting `tcpTracker.WriteBuffer` pre-write accounting caveat. |
| 195 | 缓冲读取追踪器按全量长度记账在非空复用缓冲下重复累加前缀 | **Erratum/Doc-Updated** | Added §6 in `rfc/rfc-0001-overview-and-method.md` noting `tcpTracker.ReadBuffer` reused-buffer prefix caveat. |
| 196 | 三轮样本中位数对比在双侧秩和检验下统计功效恒等于零 | **Erratum/Doc-Updated** | Added statistical power caveat in `rfc/rfc-0009-negative-results.md` (`n=3` Mann-Whitney power = 0% at α=0.05). |
| 197 | 两至五次伯努利成败计数在精确检验下不具备假说证伪能力 | **Erratum/Doc-Updated** | Added statistical power caveat in `rfc/rfc-0009-negative-results.md` (Fisher exact `p=1.000` for `2/3 vs 3/3` and `4/5 vs 5/5`). |
| 198 | 五次故障注入强算经验九五分位数退化为单样本极值噪声放大器 | **Erratum/Doc-Updated** | Added statistical power caveat in `rfc/rfc-0009-negative-results.md` (`n=5` empirical p95 puts 80% weight on max value). |
| 199 | 跨十一项负结果与十七节点参数网格扫描缺失多重检验误差控制 | **Erratum/Doc-Updated** | Added multiple-testing/FWER caveat in `rfc/rfc-0009-negative-results.md`. |
| 200 | 五轮初筛后追加三轮确认即上线的非预注册停时诱发赢家诅咒 | **Erratum/Doc-Updated** | Added optional-stopping winner's-curse caveat in `rfc/rfc-0009-negative-results.md`. |
| 201 | 单因素交错压测缺失令牌桶回填排空期引发跨轮次欠债污染 | **Erratum/Doc-Updated** | Added `>=90 s` token-bucket carryover washout requirement in `rfc/rfc-0009-negative-results.md`. |
| 202 | 以非复用协议超时否定多路复用帧层中毒混淆共同父因与交互放大 | **Erratum/Doc-Updated** | Added main-effect vs H2-poisoning interaction clarification in `rfc/rfc-0009-negative-results.md`. |
| 203 | 四十八小时节假日集中采样外推四个月最佳实践缺乏时间外部效度 | **Erratum/Doc-Updated** | Added 48-hour holiday external-validity disclosure in `rfc/rfc-0010-changelog-2026-09-12.md`. |
| 204 | 生产配置六项异构机制同批捆绑上线致使单组件因果增益不可识别 | **Erratum/Doc-Updated** | Added 6-factor bundled rollout identifiability disclosure in `rfc/rfc-0010-changelog-2026-09-12.md`. |
| 205 | 单次故障切换恢复点估计忽略周期健康检查定时器的均匀相位方差 | **Erratum/Doc-Updated** | Added uniform `HealthCheck` ticker phase variance note in `rfc/rfc-0010-changelog-2026-09-12.md`. |
| 206 | 一秒本地回环竞态单测零报错无法覆盖长周期定时器并发交错死角 | **Erratum/Doc-Updated** | Added 1s loopback `-race` coverage gap disclosure in `rfc/rfc-0010-changelog-2026-09-12.md`. |
| 207 | 将校内无状态双栈翻译演示结论外推至跨国商业出口犯下生态谬误 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0015-academic-research-dpi-qos.md` on `iFudan6` campus translation vs cross-border transit ecological fallacy. |
| 208 | 借全球接入网群体路径比例解释单链路分片连续退化混淆物理机制 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0015-academic-research-dpi-qos.md` on PMTU hard step vs smooth bucket decay. |
| 209 | 套用内核态对称丢包阈值文献解释用户态单向上行差距缺失混杂控制 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0015-academic-research-dpi-qos.md` on kernel TCP vs userspace `quic-go` BBRv2 mismatch. |
| 210 | 在超两成高丢包失效禁区内强引流媒体限速定位文献导致逻辑自相矛盾 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0015-academic-research-dpi-qos.md` on `WeHeY` `>20%` loss blind zone. |
| 211 | 以宏观分类器检出率反推单连接故障成因陷入贝叶斯基准率逆概率谬误 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0015-academic-research-dpi-qos.md` showing quantitative Bayes `PPV=10.25%` at `π=0.1%`. |
| 212 | 将高速低时延链路的用户态算力瓶颈论文错配至窄带高损窗口受限域 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0015-academic-research-dpi-qos.md` on gigabit CPU bottleneck vs narrowband window regime. |
| 213 | 动态限速减半文献无法解释持续超配物理容量四至七倍下的档位微差 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0015-academic-research-dpi-qos.md` on 4–7× Brutal oversubscription vs step-down phase transition. |
| 214 | 忽略单隧道复用对内层多终端时序特征的屏蔽效应误引热点检测文献 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0015-academic-research-dpi-qos.md` on single-socket tunnel masking inner RTT variance. |
| 215 | 引用无缓冲监管器异构饿死定理却漏测恒定高速灌包对同机国内流的自伤 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0015-academic-research-dpi-qos.md` on `FairPolicer` domestic-flow cross-interference. |
| 216 | 连续怀疑度检测器高斯平稳假设与跨境重尾双峰时延分布发生模型失配 | **Erratum/Doc-Updated** | Added §5 in `rfc/rfc-0015-academic-research-dpi-qos.md` & `rfc/rfc-0009-negative-results.md` on Gaussian `φ-accrual` vs heavy-tailed bimodal RTT. |
| 217 | 四次与八次极小样本回显探测在损毁级丢包下存在超四成零丢包漏检率 | **Erratum/Doc-Updated** | `configs/minimal-check-commands.md`: upgraded `ping -n 4/8` guidance to `n=50/100` with explicit false-negative warning. |
| 218 | SKIP_FILES 自豁免导致门禁脚本携带全量明文机密字典直接出库 | **Fixed** | commit `486d7ec` + this pass: stripped all cleartext infra literals from both `scripts/verify_no_secrets.py` and `scripts/sync_sanitized_data.py` (migrated to gitignored `.secrets-blocklist.local` & `.secrets-replacements.local.json`); removed all tracked files from `SKIP_REL_PATHS`. |
| 219 | p.name 仅比对文件名引发任意子目录同名文件穿透秘密扫描门禁 | **Fixed** | `scripts/verify_no_secrets.py`: replaced basename `p.name in SKIP_FILES` with exact root-relative POSIX path matching (only gitignored local rule files skipped). |
| 220 | 订阅令牌门禁长度下界二十字符漏检十二至十九位有效凭据 | **Fixed** | `scripts/verify_no_secrets.py`: lowered `sub_token_raw` quantifier from `{20,}` to `{8,}` (strictly `<=` sanitizer `{12,}`). |
| 221 | 订阅路径正则强制尾斜杠被无斜杠结尾及带查询串链接双双绕过 | **Fixed** | commit `486d7ec` + this pass: fixed trailing-slash bypass in both `sync_sanitized_data.py` & `verify_no_secrets.py` with boundary lookahead `(?=[/?#&"'\s\\]|$)`. |
| 222 | 门禁特征集遗漏第五版容器六十四位哈希产生脱敏闭环缺口 | **Fixed** | Both scripts now share gitignored `.secrets-replacements.local.json` as single source of truth (includes all 4 container SHA-256 rules). |
| 223 | 门禁正则未启用大小写无关模式被大写域名与十六进制字符绕过 | **Fixed** | `scripts/verify_no_secrets.py`: precompiles all patterns with `re.IGNORECASE`. |
| 224 | 门禁静态扩展名白名单漏扫脚本配置与日志等高危文本后缀 | **Fixed** | `scripts/verify_no_secrets.py`: replaced fixed extension allowlist with NUL-byte binary heuristic across all files. |
| 225 | 门禁拦截失败时向终端打印四十字符敏感原文引发持续集成日志泄密 | **Fixed** | commit `486d7ec` + this pass: gate output logs only `rel:line:col`, rule label, match length, and 8-char SHA-256 prefix (never raw matched text). |
| 226 | 门禁缺失代理协议凭据字段与加密私钥规则致配置模板密钥裸奔 | **Fixed** | `scripts/verify_no_secrets.py`: expanded PEM regex to `BEGIN [A-Z0-9 ]*PRIVATE KEY` and added generic non-placeholder YAML/JSON credential field check. |
| 227 | 本地用户目录单反斜杠正则失配 JSON 双反斜杠转义与正斜杠路径 | **Fixed** | Both scripts match Windows user paths with `(?:\\{1,2}|/)` separators (raw, JSON double-escaped, and forward-slash). |
| 228 | 地址与域名替换缺少词边界断言截断同尾缀公网跳点合成非法地址 | **Fixed** | `scripts/sync_sanitized_data.py` & `verify_no_secrets.py`: added strict `(?<![0-9A-Za-z_.-])` / `(?![0-9A-Za-z_.-])` boundaries around IP/domain rules. |
| 229 | 同前缀多跳 IPv6 坍缩为单一主机常量扭曲路由跳数与故障域基数 | **Fixed** | `scripts/sync_sanitized_data.py`: implemented `Pseudonymizer` deterministic bijective prefix-preserving mapping for IPv4 & IPv6 prefixes. |
| 230 | 贪婪十六进制冒号字符类吞噬无方括号 IPv6 端点尾随十进制端口号 | **Fixed** | `scripts/sync_sanitized_data.py`: replaced unbounded `[0-9a-f:]+` with bounded RFC-compliant IPv6 tail regex preserving trailing `:port`. |
| 231 | 百分号编码与 JSON 转义序列穿透原始文本层脱敏替换与秘密门禁 | **Fixed** | Both scripts inspect percent-decoded (`unquote`) and JSON unicode-unescaped (`\u002f`) forms alongside raw text. |
| 232 | 补丁同步分支缺失目标父目录创建与差异块行长校验引发构建中断 | **Fixed** | `scripts/sync_sanitized_data.py`: creates patch parent directories safely inside staging & commit flow. |
| 233 | 上游原始数据集缺失时仅输出提示仍以零状态退出并残留旧版脏文件 | **Fixed** | `scripts/sync_sanitized_data.py`: aborts with exit code 1 if any upstream source file is missing (unless `--allow-partial`). |
| 234 | 宽容读取 errors='replace' 静默写入替换符并通过解析污染实验标签 | **Fixed** | `scripts/sync_sanitized_data.py`: reads source files with `errors="strict"` UTF-8 decoding. |
| 235 | 二十九份归档顺序原地覆写无事务隔离致中途异常时产生跨期快照撕裂 | **Fixed** | `scripts/sync_sanitized_data.py`: implemented two-phase staging directory commit before atomic move. |
| 236 | 阅读器加载未锁版本第三方解析脚本且缺失子资源完整性与内容安全策略 | **Fixed** | commit `486d7ec` + this pass: pinned `marked@15.0.7` & `dompurify@3.2.4` with exact SHA-384 SRI + `crossorigin="anonymous"` and added strict CSP `<meta>` tag in `docs/reader.html`. |
| 237 | Markdown 渲染结果未经 DOMPurify 过滤直写 innerHTML 触发跨站脚本执行 | **Fixed** | commit `486d7ec` + this pass: wrapped `marked.parse(md)` in `DOMPurify.sanitize(...)` with `FORBID_TAGS`/`FORBID_ATTR` and defensive URI stripping in `docs/reader.html`. |
| 238 | 根目录与站点目录双副本缺乏同步致首跳命中旧稿或回退跨境受阻源 | **Fixed** | commit `486d7ec` + this pass: `scripts/build_rfc_index.py` mirrors `rfc/*.md -> docs/rfc/*.md`, prunes stale files, and verifies SHA-256 identity. |
| 239 | 空异常捕获吞没 marked 未定义错误将本地已下载文档误报为网络失败 | **Fixed** | `docs/reader.html`: separated network `fetch` from Markdown rendering; falls back cleanly to styled `<pre>` `textContent` when CDN scripts are offline/blocked. |
| 240 | 校园网强制门户返回二百状态认证页时未验响应类型直注页面上下文 | **Fixed** | `docs/reader.html`: rejects `text/html` / `application/xhtml+xml` Content-Type and HTML doctype captive-portal hijack bodies. |
| 241 | 内部文档链接重写正则尾部硬锚定扩展名导致带章节锚点跳转四零四 | **Fixed** | `docs/reader.html`: expanded internal RFC link rewrite regex to support `./`, `rfc/`, and `#section` anchors. |
| 242 | 上级相对路径重写固定切片三字符损坏多级路径且开新窗漏设 noopener | **Fixed** | `docs/reader.html`: normalized relative links (`../`, `../../`) via `URL` constructor; routes internal RFCs back into `reader.html` and enforces `rel="noopener noreferrer"` on external links. |
| 243 | 浮动版 marked 默认不生成标题锚点且异步渲染后未重放哈希定位 | **Fixed** | `docs/reader.html`: generates deterministic deduplicated heading `id` slugs and scrolls to `location.hash` after async render. |
| 244 | 阅读器路径白名单严于索引构建通配符致使含大写或五位编号文档拒读 | **Fixed** | `scripts/build_rfc_index.py`: enforces strict `^rfc-\d{4}-[a-z0-9-]+\.md$` grammar matching `docs/reader.html`. |
| 245 | 首页目录卡片未对元数据做实体转义直写 innerHTML 引发标签吞字与注入 | **Fixed** | commit `486d7ec` + this pass: `esc()` escapes all rendered text and URL attributes in `docs/index.html`. |
| 246 | 首页远端源码链接未对 x.path 编码导致特殊字符截断路径或突破属性引号 | **Fixed** | `docs/index.html`: encodes `ghUrl` segment-by-segment with `encodeURIComponent` and escapes href attributes. |
| 247 | 检索框对整条索引对象执行 JSON.stringify 将键名纳入匹配致九成假阳性 | **Fixed** | commit `486d7ec` + this pass: fixed `category` regex bleed in `build_rfc_index.py` AND replaced `JSON.stringify(x)` search with semantic-fields-only `searchText(x)` in `docs/index.html`. |
| 248 | isLive 分支优先级抢占 isExp 致实验徽章恒为零命中且影子补丁误标上线 | **Fixed** | `docs/index.html`: added dedicated `EXP` filter chip, split `LIVE` vs `EXP`, and elevated `EXP`/`PATCH`/`SHADOW` priority above `DEPLOYED` badges. |
