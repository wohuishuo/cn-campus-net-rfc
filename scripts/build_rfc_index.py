"""Build docs/rfc-index.json with crisp scannable Chinese titles, takeaways, short status badges & topic tags.

Single source of truth: mirrors rfc/*.md -> docs/rfc/*.md and verifies SHA-256 identity.
Enforces strict filename grammar matching docs/reader.html.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
VALID_RFC_NAME_RE = re.compile(r'^rfc-\d{4}-[a-z0-9-]+\.md$')

MONTH_MAP = {
    'january': '01', 'february': '02', 'march': '03', 'april': '04',
    'may': '05', 'june': '06', 'july': '07', 'august': '08',
    'september': '09', 'october': '10', 'november': '11', 'december': '12',
}

META = {
    'RFC 0001': {
        'short_title': '排障总纲与四路径测速法',
        'summary': '先按症状表对号入座，严格拆开直连 / VPS 出口 / 裸路径 / 端到端 VPN 四条路。',
        'badge': '必读总纲',
        'kind': 'bcp',
        'tags': ['速查表', '四路径', '有效吞吐'],
    },
    'RFC 0002': {
        'short_title': '校园网 DNS 卡顿与国内直连分流',
        'summary': '解决 UDP/53 被封与国内绕路；零依赖 104 条规则把百度从 260ms+ 降到 13.08ms。',
        'badge': '已上线 V6',
        'kind': 'live',
        'tags': ['DNS', 'IP-DoH', '分流'],
    },
    'RFC 0003': {
        'short_title': '17 节点多协议实测与共同故障点',
        'summary': '查清只有 9 个真正独立节点、冷连比热复用慢 5 倍，暴露旧手机订阅零 TCP 兜底。',
        'badge': '基线数据',
        'kind': 'info',
        'tags': ['17节点', '冷连RTO', 'SRLG'],
    },
    'RFC 0004': {
        'short_title': 'gRPC 小包通、大包连环超时（连接中毒）',
        'summary': '定位 gun.go 单连接不驱逐 + 5s 握手截断；OVH 1M 完成率 0/5 → 4/5（补丁 5/5，影子构建已过 -race）。',
        'badge': '配置上线 · 影子补丁',
        'kind': 'exp',
        'tags': ['gRPC', 'gun.go', 'Go补丁'],
    },
    'RFC 0005': {
        'short_title': 'Hysteria2 Brutal 提速（避开 BBR 丢包塌陷）',
        'summary': '服务端兼容开启 Brutal 后，单流下载 3.77 → 34.06 Mbps，8 并发峰 59M，上传 88–101M。',
        'badge': '已上线 V6',
        'kind': 'live',
        'tags': ['Hysteria2', 'Brutal', '大写Mbps'],
    },
    'RFC 0006': {
        'short_title': 'url-test 误切慢线陷阱 & 手机 6 节点兜底',
        'summary': '改用 fallback 后并发 25.5 → 38.5 Mbps；手机封 UDP 存活率从 0% 升至 100%（5.04s 切换）。',
        'badge': '已上线 V6',
        'kind': 'live',
        'tags': ['url-test', 'fallback', '手机端'],
    },
    'RFC 0007': {
        'short_title': '为何延迟卡在 254ms & 凌晨掉速排查',
        'summary': 'MTR 铁证：电信 259ms / 联通 334ms 绕路，移动 55ms、CERNET2 IPv6 仅 133ms/0% 丢包。',
        'badge': '持续观测',
        'kind': 'info',
        'tags': ['MTR', 'IPv6', '凌晨掉速'],
    },
    'RFC 0008': {
        'short_title': '防断联远程切换与 180s 死人开关',
        'summary': 'SSH 前台重建容器自断的真实复盘：改用 systemd-run 脱离 SSH 切换，断联自动回滚。',
        'badge': '实战验证',
        'kind': 'live',
        'tags': ['运维', '死人开关', '回滚'],
    },
    'RFC 0009': {
        'short_title': '负结果登记簿：11 个实测越调越慢的坑',
        'summary': '汇总 client aggressive BBR、reduce-rtt、win8M、udp-mtu>1197、phi-fallback 等翻车参数。',
        'badge': '避坑必看',
        'kind': 'info',
        'tags': ['负结果', '辟谣', '别乱调'],
    },
    'RFC 0010': {
        'short_title': '4 个月演进日志（2026-09 ~ 2026-12）',
        'summary': '按时间线收录全部 28 份脱敏原始 JSON、上线节点与后续凌晨/真机测试计划。',
        'badge': '持续更新',
        'kind': 'info',
        'tags': ['时间线', '原始JSON'],
    },
    'RFC 0011': {
        'short_title': 'GitHub 核心已知 Bug 与高危漏洞速查',
        'summary': '整理 Mihomo / FlClash / Clash Mi / Xray / sing-box 真实 Issue（1280B 丢包、锁死、CVE）。',
        'badge': '上游核验',
        'kind': 'info',
        'tags': ['GitHub', 'CVE', 'FlClash'],
    },
    'RFC 0012': {
        'short_title': '2025–2026 新协议与拥塞控制全景对比',
        'summary': '对比 Mieru / ShadowQUIC / TrustTunnel / XHTTP / AnyTLS / Gecko 与 BBRv1-v3 丢包拐点。',
        'badge': '协议矩阵',
        'kind': 'info',
        'tags': ['Mieru', 'XHTTP', 'AnyTLS'],
    },
    'RFC 0013': {
        'short_title': '国内社区经验汇总、凌晨 5 类断流与辟谣',
        'summary': '汇总 B站/知乎/CSDN/NodeSeek/V2EX 实战结论，拆解定时断网、200 劫持页与危险教程。',
        'badge': '社区调研',
        'kind': 'info',
        'tags': ['B站', 'CERNET2', '辟谣'],
    },
    'RFC 0014': {
        'short_title': 'TUIC 换 BBRv1 上传飙 3.35× & MTU 验证',
        'summary': '客户端 bbr_meta_v1 驱动上行 11.5 → 38.7 Mbps（下行待服务端独立验证）；HY2 默认 1197。',
        'badge': '已上线 V7',
        'kind': 'live',
        'tags': ['TUIC', 'BBRv1', 'udp-mtu'],
    },
    'RFC 0015': {
        'short_title': '高校与研究所学术论文综述（~50 篇）',
        'summary': '清华/中科院/复旦/交大 + USENIX/S&P/NDSS/SIGCOMM/IMC，解释检测、限速与丢包原理。',
        'badge': '同行评审',
        'kind': 'info',
        'tags': ['论文', 'DPI', 'QoS'],
    },
}


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def parse_header_date(txt: str) -> str:
    header = '\n'.join(txt.splitlines()[:10])
    m = re.search(
        r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b',
        header,
        re.IGNORECASE,
    )
    if m:
        mm = MONTH_MAP[m.group(1).lower()]
        return f'{m.group(2)}-{mm}'
    return '2026-12'


def main() -> None:
    docs_rfc = ROOT / 'docs' / 'rfc'
    docs_rfc.mkdir(parents=True, exist_ok=True)

    # Strict filename validation matching docs/reader.html allowlist
    src_files = sorted((ROOT / 'rfc').glob('rfc-*.md'))
    invalid = [p.name for p in src_files if not VALID_RFC_NAME_RE.match(p.name)]
    if invalid:
        print(f'ERROR: Invalid RFC filename(s) (must match {VALID_RFC_NAME_RE.pattern}): {invalid}', file=sys.stderr)
        sys.exit(1)

    # Single source of truth: automatically mirror rfc/*.md -> docs/rfc/*.md and verify SHA-256
    src_names = {p.name for p in src_files}
    for old in docs_rfc.glob('rfc-*.md'):
        if old.name not in src_names:
            old.unlink()
    for p in src_files:
        dst = docs_rfc / p.name
        shutil.copy2(p, dst)
        if sha256_file(p) != sha256_file(dst):
            print(f'ERROR: Mirror SHA-256 mismatch for {p.name}', file=sys.stderr)
            sys.exit(1)

    items = []
    for p in src_files:
        txt = p.read_text(encoding='utf-8')
        m_id = re.search(r'Request for Comments:\s*(\d+)', txt)
        m_cat = re.search(r'Category:\s*([^\n]+?)(?:\s{2,}.*)?$', txt, re.M)
        m_title = re.search(r'^#\s*RFC\s+\d+:\s*(.+)$', txt, re.M)
        rid = f'RFC {int(m_id.group(1)):04d}' if m_id else p.stem
        info = META.get(rid, {})
        items.append({
            'id': rid,
            'title': info.get('short_title') or (m_title.group(1).strip() if m_title else p.stem),
            'full_title': m_title.group(1).strip() if m_title else p.stem,
            'category': m_cat.group(1).strip() if m_cat else 'Informational',
            'badge': info.get('badge', '文档'),
            'kind': info.get('kind', 'info'),
            'tags': info.get('tags', []),
            'date': parse_header_date(txt),
            'path': p.relative_to(ROOT).as_posix(),
            'summary': info.get('summary', ''),
        })
    out = ROOT / 'docs' / 'rfc-index.json'
    out.write_text(json.dumps(items, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'BUILT_RFC_INDEX={len(items)} items (mirror SHA-256 verified) -> {out}')


if __name__ == '__main__':
    main()
