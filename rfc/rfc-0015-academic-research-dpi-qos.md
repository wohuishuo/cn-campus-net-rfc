```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0015                                    RelayLab
Category: Informational                                  December 2026
Status: ACTIVE (Peer-Reviewed Bibliography)
```

# RFC 0015: 加密流量分类、QoS 限速与拥塞控制学术文献综述

## Abstract

本文件综述 2019–2026 年国内外高校与研究机构发表在安全/网络会议及中文核心期刊上的同行评审研究。内容按加密流量分类与误报边界、QUIC 与主动探测、校园网/ISP 限速及拥塞控制与 PMTU 分组，并单列外推边界勘误。

本文仅用于测量分析与故障定位，所有 DOI、URL 与数值均来自论文元数据或公开 PDF。

## 1. 加密流量分类、DPI 与误报边界

| 论文 / 机构 / 会议 | 核心机制 | 主要量化发现 | 局限与误报边界 |
| --- | --- | --- | --- |
| **Xue et al.**（UMich / UMass / Merit）, **USENIX Security '24**（[PDF](https://www.usenix.org/system/files/usenixsecurity24-xue-fingerprinting.pdf)） | 匹配嵌套 TLS（TLS-in-TLS）握手包长、方向与 RTT 特征 | 1.1 亿流部署下对标准 SS/VMess/VLESS/Trojan 达 `>70%` TPR | 上界 FPR `0.054%–0.613%`，基准率谬误（base-rate fallacy）使低占比下误报仍可能多于真实命中；2 路复用可令 TPR 下降 `>70%` |
| **Xue et al.**（UMich）, **NDSS '25**（[PDF](https://www.ndss-symposium.org/wp-content/uploads/2025-966-paper.pdf)） | 跨层 RTT 差（传输层止于代理，应用层端到端）与 SHT 检验 | 聚合多流后达 `>70%` 识别率 | 单流辨识度有限；在 NDSS '26 时序扰动下性能显著下降 |
| **Ali et al.**（QCRI / NUS）, **NDSS '26**（[PDF](https://www.ndss-symposium.org/wp-content/uploads/2026-f2086-paper.pdf)） | Transformer 流关联模型 `CorrTransform` | 住宅代理识别 `>92%` F1，`<0.2%` FPR | 纯 RTT 方法在时序扰动下召回率从 `99%` 降至 `8%` |
| **Almutairi et al.**（NC State）, **FOCI '26**（[PDF](https://www.petsymposium.org/foci/2026/foci-2026-0008.pdf)） | 单 IP 双角色中继行为（入站服务端 + 出站客户端） | WIDE 17 TB 骨干网 FPR `0.18%` | 召回率仅 `23.2%`（`96/414`）；分离式入口/出口或 CDN 前置下失效 |
| **Burgetová et al.**（Brno）, **Ann. Telecomm. '25**（[DOI](https://doi.org/10.1007/s12243-025-01114-z)） | 对比 JA3/JA3S 与 JA4/JA4S | JA3 因扩展顺序随机化精度较低 | JA4 更稳定，但碰撞簇平均多出 3 个应用，归因歧义增加 |
| **Wickramasinghe et al.**（UNSW / UCI）, **IEEE S&P '25 SoK**（[arXiv](https://arxiv.org/abs/2503.20093)） | 对前沿 ML 流量分类器执行 348 次特征遮蔽实验 | 多数模型依赖过时或混入明文的旧数据集 | 过拟合明显，迁移至真实 TLS 1.3/ECH 环境性能明显下降 |
| **Xie et al.**（清华大学 / 泉城实验室）, **USENIX Security '23**（[PDF](https://www.usenix.org/system/files/usenixsecurity23-xie.pdf)） | `Rosetta` TCP 感知流量增强 | TCP 分段、重传与拥塞会破坏依赖包长序列的深度学习分类器 | 异构真实网络需要分布不变表征 |
| **Qing et al.**（清华大学 / 中关村实验室）, **NDSS '24 / ACM CCS '25**（[NDSS](https://www.ndss-symposium.org/ndss-paper/low-quality-training-data-only-a-robust-framework-for-detecting-encrypted-malicious-network-traffic), [CCS](https://dl.acm.org/doi/10.1145/3719027.3765073)） | `RAPIER` 低质量标签鲁棒检测与动态网络分布偏移训练 | 真实企业网 F1 为 `0.773`，低于实验室 `>98%` | 概念漂移与标签噪声限制实际部署效果 |
| **Lin et al.**（中科院信工所 / 国科大）, **WWW '22**（[arXiv](https://arxiv.org/abs/2202.06335)） | `ET-BERT` 原始字节预训练 Transformer | ISCX-VPN `98.9%` / CSTNET-TLS 1.3 `97.4%` F1 | 原始字节特征易学到数据集捷径，缺少跨场景漂移验证 |
| **Zhao et al.**（上海交通大学）, **AAAI '23**（[PDF](https://ojs.aaai.org/index.php/AAAI/article/download/25674/25446)） | `YaTC` 掩码自编码流量矩阵 Transformer | 降低二次复杂度 | 后续 2026 评测指出对测试时 IP 置零等预处理敏感（下降 11–13 pp） |
| **Zhang et al.**（清华深研院 / 鹏城实验室 / 中科院信工所）, **WWW '23**（[DOI](https://doi.org/10.1145/3543507.3583227)） | `TFE-GNN` 字节图神经网络 | WWT/ISCX 数据集精度提升 | 未建立开放世界骨干网 FPR |
| **吕梦达等**（东南大学 / 紫金山实验室 / 浙江大学）, **《电子学报》2026**（[DOI](https://doi.org/10.12263/DZXB.20251052)） | 加密隧道分析与审查研究综述 | 归纳五大开放难题 | 概念漂移、复用/QUIC 迁移破坏流定义、实验室差距、可解释性与基准率谬误 |

## 2. QUIC 测量、全加密流量与主动探测

| 论文 / 机构 / 会议 | 核心发现与测量机理 | 量化边界 |
| --- | --- | --- |
| **Zohaib et al.**（UMass / GFW Report / Stanford / CU Boulder）, **USENIX Security '25** *Best Paper HM*（[PDF](https://www.usenix.org/system/files/usenixsecurity25-zohaib.pdf)） | 记录 2024 年 4 月起基于 SNI 的 QUIC 拦截：解密 QUIC Initial 包并匹配独立于 TCP 的域名列表 | 解密具备状态与 CPU 成本上限，存在误伤与放大风险 |
| **Lee et al.**（Princeton / GFW Report）, **PoPETs '26**（[PDF](https://petsymposium.org/popets/2026/popets-2026-0014.pdf)） | `QUICstep` 评估连接迁移机制 | 全球测得约 `22%` 域名支持 QUIC，其中仅 `~13%` 支持连接迁移 |
| **Heitmann et al.**（Paderborn）, **FOCI '26**（[PDF](https://www.petsymposium.org/foci/2026/foci-2026-0010.pdf)） | 还原俄罗斯 TSPU 的 QUIC SNI 解密、丢包与限速时间线（早于 2024-04） | 跨运营商限速阈值高度异质 |
| **Wu et al.**（GFW Report / CU Boulder / UMD）, **USENIX Security '23**（[PDF](https://www.usenix.org/system/files/usenixsecurity23-wu-mingshi.pdf)） | 被动全加密 TCP 识别依赖至少 5 条豁免启发式规则（比特 popcount `[3.4, 4.6]`、前 6 字节可打印 ASCII 等） | 17 亿校园网连接回放误伤率 `~0.6%`；仅对 `~26%` 特定机房连接启用检查 |
| **Alice et al.**（GFW Report / UMass）, **ACM IMC '20**（[Link](https://gfw.report/publications/imc20/en/)） | 首包长度与熵值预筛叠加 7 类主动探测（重放/随机） | 主动探测用于控制被动误报与成本；封锁非确定性（33 台中 3 台被封） |
| **Frolov et al.**（CU Boulder）, **NDSS '20**（[PDF](https://www.ndss-symposium.org/wp-content/uploads/2020/02/23087-paper.pdf)） | 在 10 Gbps 校园网分流口评测抗探测代理 | 完全静默本身具异常性（94% 正常服务端会响应）；`MTProto` 模拟永不超时致 `0.56%` 误报 |
| **Lv & Zhou**（上海大学）, **Computers & Security '25**（[DOI](https://doi.org/10.1016/j.cose.2024.104147)） | `TrojanProbe` 针对 5 种 Trojan 实现的 HTTP 解析/超时细节差异 | 依赖具体版本默认配置 |
| **张麟康等**（中科院信工所 / 国科大）, **《通信学报》2025**（[DOI](https://doi.org/10.11959/j.issn.1000-436x.2025210)） | 构建 18 类 QUIC 安全分类体系（协议、实现、生态） | CID、版本、端口等元数据在端到端加密下仍可观测 |

## 3. 校园网 / ISP 限速、防共享与 CERNET / CERNET2

| 论文 / 机构 / 会议 | 核心机制 | 排障参考意义 |
| --- | --- | --- |
| **Li et al.**（Northeastern / UMass）, **ACM SIGCOMM '19**（[PDF](https://www.khoury.northeastern.edu/home/amislove/publications/Differentiation-SIGCOMM.pdf)） | 104 万次 Wehe 回放识别 30 家运营商固定速率限速（常见 `1.5 Mbps`，YouTube 25 例）与突发后延迟限速 | 解释测速初期较快、随后降至固定速率的令牌桶监管行为 |
| **Shmeis et al.**（EPFL / Northeastern / Google）, **ACM IMC '23**（[DOI](https://doi.org/10.1145/3618257.3624809)） | `WeHeY` 定位限速归属 ISP（4 家运营商定位率 `89.8%–98.2%`） | 区分按用户共享限速与按单流限速；`>20%` 丢包下难以归因 |
| **Shan et al.**（西安交通大学 / 中南大学 / 清华大学）, **IEEE/ACM ToN '24**（[DOI](https://doi.org/10.1109/TNET.2023.3276410)） | `FairPolicer` 分析无缓冲令牌桶监管下的异构拥塞控制公平性 | 解释无缓冲监管器下 BBR/QUIC 挤占普通 CUBIC TCP 流 |
| **Tahir et al.**（UIUC / MSR）, **ACM SIGCOMM '24**（[DOI](https://doi.org/10.1145/3651890.3672267)） | `BC-PQP` 幻影队列突发控制（比带缓冲整形高效 `7×`） | 监管器突发参数直接影响实测吞吐锯齿 |
| **戴显龙等**（东南大学 / 紫金山实验室）, **《北航学报》2023**（[DOI](https://doi.org/10.13700/j.bh.1001-5965.2021.0463)） | 基于 TCP 流 RTT 分布的共享热点（Tethering）检测（准确率 `97.50%` 共享 / `85.6%` 总体） | 说明检测手段已从可伪造的 IP `TTL` / `User-Agent` 转向时序特征 |
| **Zhuang et al.**（清华大学 / 北邮）, **Computer Networks '20**（[PDF](https://jessiehuiwang.github.io/files/2020CN_MeasureChina.pdf)） | 63.8 万网站国内多点测量（含北京 CERNET） | DNS 解析是总延迟最大单项贡献；旧 IXP 拥堵造成绕路 |
| **Fang et al.**（复旦大学 / 清华大学 CERNET）, **ACM SIGCOMM '21 Demo**（[PDF](http://user.informatik.uni-goettingen.de/~ychen/papers/IVI-SIGCOMM21_demo.pdf)） | `iFudan6` 无状态双 IVI 对比 CERNET IPv4 与 CERNET2 IPv6 | `99.94%` 转换开销 `<0.04 ms`；CERNET2（100 Gbps）延迟与丢包更低（参见 [RFC 0007](rfc-0007-vps-routing-and-ipv6.md) 中 `133ms/0%` vs `254ms/25%`，边界见第 5 节 `#207`） |
| **Zhou et al.**（复旦大学）, **ACM SenSys '24 Demo**（[DOI](https://doi.org/10.1145/3666025.3699408)） | 复旦校园网双栈自适应负载均衡 | 双栈聚合吞吐由 `393` 增至 `764 Mbps`（`1.9×`），拥塞失败降 `27%` |

## 4. 拥塞控制、PMTU 黑洞与故障检测

| 论文 / 标准 | 核心定量结论 | 对应文档与边界 |
| --- | --- | --- |
| **Zeynali et al.**（MPI / VU）, **PAM '24** *Best Paper*（[PDF](https://pam2024.cs.northwestern.edu/pdfs/paper-59.pdf)） | BBRv2/v3 设 `2%` 丢包率阈值且偏好长 RTT；浅缓冲下 BBRv2 重传低但在高丢包下偏保守 | 对应 [RFC 0014](rfc-0014-v7-mtu-tuic-bbrv1.md) 上行方向 `bbr_meta_v1` 较 `bbr` 高 `3.35×`（边界见 `#209`） |
| **Wang et al.**（UMich / ETH Zürich）, **FOCI '25**（[PDF](https://petsymposium.org/foci/2025/foci-2025-0001.pdf)） | 限速由 `100` 降至 `50 Mbps` 时，BBR 收敛下调，而 Hysteria/Brutal 误判为随机丢包并继续加发 | 对应 [RFC 0009](rfc-0009-negative-results.md) NR-4（勿设过高 Brutal 目标速率） |
| **Binkle et al.**（Saarland / MPI / TU Wien）, **ACM IMC '26**（[PDF](https://zirngibl.github.io/files/binkle2026pmtu.pdf)） | 7.67 万条 RIPE Atlas 路径中接入边缘 `20.6%` 低于 1500 B，MSS 推断不符达 `18.5%`，IPv6 常回落 `1280 B` | 对应 [RFC 0014](rfc-0014-v7-mtu-tuic-bbrv1.md) 与 `mihomo#3441/#3662`（边界见 `#208`） |
| **Zhang et al.**（UMich / USC / UMN）, **ACM WWW '24**（[arXiv](https://arxiv.org/abs/2310.09423)） | 高速链路上用户态 QUIC/H3 较内核 TCP/TLS/H2 慢最高 `45.2%` | 千兆场景下 QUIC 偏慢可能含用户态 CPU 开销（边界见 `#212–#215`） |
| **Xiao et al.**（鹏城实验室 / 清华深研院）, **Computer Networks '24**（[DOI](https://doi.org/10.1016/j.comnet.2024.110836)） | `Themis` 被动筛查与主动精确定位 | 精度 `≥95.63%`，带宽开销省 `87.41%` |
| **Hayashibara et al.**（JAIST）, **IEEE SRDS '04**（[DOI](https://doi.org/10.1109/RELDIS.2004.1353004)） | `φ-accrual` 连续怀疑度故障检测器 | `patches/mihomo-phi-fallback.patch` 理论原型（边界见 `#216`） |
| **IETF 标准** | [RFC 8899](https://www.rfc-editor.org/info/rfc8899)（DPLPMTUD）· [RFC 9000](https://www.rfc-editor.org/info/rfc9000) · [RFC 9002](https://www.rfc-editor.org/info/rfc9002) · [RFC 9218](https://www.rfc-editor.org/info/rfc9218) · [draft-ietf-ccwg-bbr-07](https://datatracker.ietf.org/doc/html/draft-ietf-ccwg-bbr) | 协议与拥塞控制参数定义 |

## 5. 文献外推边界勘误（2026-12-25 审稿复核，`#207–#216`）

下列文献仅提供机制参考，不可直接外推为单链路因果定论。

| 编号 | 外推风险 | 实际边界 |
| --- | --- | --- |
| `#207` | 校内翻译 vs 跨境路由 | `iFudan6`（SIGCOMM '21 Demo）衡量的是校内无状态双栈转换开销（`<0.04 ms`），而跨境链路受国际边界 BGP 对等互联主导，且本机默认 IPv6 路由尚未恢复完成端到端实测。 |
| `#208` | PMTU 硬截断 vs 平滑退化 | Binkle et al.（IMC '26）报告全球接入网低于 1500 B 的路径比例；确定性 PMTU 黑洞表现为硬阶跃截断而非 `1197→1250→1350` 平滑衰减，后者更可能混杂字节桶计费或小样本噪声（参见 [RFC 0014](rfc-0014-v7-mtu-tuic-bbrv1.md) `#081`）。 |
| `#209` | 内核 TCP vs 用户态 `quic-go` | Zeynali et al.（PAM '24）基于 Linux 内核 TCP 评测，而受测对象为用户态 `quic-go` 移植变体，且未独立分离测量去程数据包丢包率与回程 ACK 丢包率。 |
| `#210` | Wehe 失效区间 | `WeHeY`（IMC '23）在 `>20%` 丢包下难以归因；跨境裸链路基线丢包达 `25%–41%` 时，不可直接据之归咎于校园网本地令牌桶整形。 |
| `#211` | 基准率谬误定量示例 | 当 `TPR=70%`、`FPR=0.613%` 且目标先验占比 `π=0.1%` 时，贝叶斯后验 `PPV = 10.25%`（约九成命中为误报）；缺乏双端同步抓包不得凭宏观检出率反推单流成因。 |
| `#212–#215` | 量纲与拓扑不匹配 | 千兆用户态 QUIC 算力瓶颈论文（WWW '24）不适用于数至数十 Mbps 窗口受限域；NR-4 中 `150/250 Mbps` 均超配物理容量 `4–7×` 而未经历容量匹配到过载的相变；单套接字复用隧道屏蔽共享热点检测所需的内层多终端 TCP 握手 RTT 分布；启用百兆 Brutal 时仍需监控对同机国内直连 TCP 流（`FairPolicer`）的并发影响。 |
| `#216` | 故障检测器分布假设 | 经典 `φ-accrual`（SRDS '04）的高斯平稳假设在跨境重尾双峰 RTT 下易因单次毛刺推高 `σ` 而钝化检测斜率。 |
