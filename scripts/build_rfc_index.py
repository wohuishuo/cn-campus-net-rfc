"""Build docs/rfc-index.json with plain, direct Chinese titles & summaries, and sync rfc/ -> docs/rfc/."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
VALID_RFC_NAME = re.compile(r'^rfc-\d{4}-[a-z0-9-]+\.md$')

META = {
    'RFC 0001': {
        'short_title': '排障顺序与四条测试路径',
        'summary': '按症状表直接找文档；测速时把直连、VPS 出口、裸路径和代理隧道分开。',
        'badge': '总纲',
        'kind': 'bcp',
        'tags': ['速查表', '测试方法'],
    },
    'RFC 0002': {
        'short_title': '校园网 DNS 与国内直连分流',
        'summary': '外部 UDP/53 不通时改用国内 IP-DoH，内嵌国内域名规则直接走直连。',
        'badge': '配置指南',
        'kind': 'live',
        'tags': ['DNS', 'IP-DoH', '分流'],
    },
    'RFC 0003': {
        'short_title': '17 节点实测与共同依赖',
        'summary': '列出各节点冷连、热复用和上下行数据，标出哪些节点共用了同一第一跳。',
        'badge': '实测数据',
        'kind': 'info',
        'tags': ['节点对比', '冷连延迟'],
    },
    'RFC 0004': {
        'short_title': 'gRPC 故障连接复用与 5 秒握手超时',
        'summary': '在 grpc-opts 加 max-connections: 2 和 ping-interval: 15；附可选 Go 补丁。',
        'badge': '配置 + 补丁',
        'kind': 'exp',
        'tags': ['gRPC', 'gun.go', 'Go补丁'],
    },
    'RFC 0005': {
        'short_title': 'Hysteria2 Brutal 配置与速率测试',
        'summary': '说明服务端带宽协商条件、大写 Mbps 写法和不同目标速率下的实测吞吐。',
        'badge': '配置指南',
        'kind': 'live',
        'tags': ['Hysteria2', 'Brutal'],
    },
    'RFC 0006': {
        'short_title': 'url-test 与 fallback 分组及手机 TCP 备用',
        'summary': '速度差距大的协议改用 fallback，手机配置至少保留独立直连 TCP 节点。',
        'badge': '配置指南',
        'kind': 'live',
        'tags': ['fallback', '手机端'],
    },
    'RFC 0007': {
        'short_title': '跨境路由、IPv6 与晚高峰变化',
        'summary': '用 mtr 区分电信、联通、移动和 CERNET2 路由差异，记录 21:29 丢包升高样本。',
        'badge': '观测记录',
        'kind': 'info',
        'tags': ['MTR', 'IPv6', '晚高峰'],
    },
    'RFC 0008': {
        'short_title': '经代理 SSH 重启容器与超时回滚',
        'summary': '用 systemd-run 脱离 SSH 执行重建，并在切换前先设 180 秒自动回滚定时器。',
        'badge': '运维指南',
        'kind': 'live',
        'tags': ['systemd', '回滚'],
    },
    'RFC 0009': {
        'short_title': '无效或退化的配置清单',
        'summary': '记录 11 项实测后没有变快或反而更慢的配置改动。',
        'badge': '避坑清单',
        'kind': 'info',
        'tags': ['负结果', '不推荐'],
    },
    'RFC 0010': {
        'short_title': '2026-09 至 2026-12 变更记录',
        'summary': '按日期列出已归档的 28 份脱敏 JSON 文件、配置变更与待测项。',
        'badge': '变更记录',
        'kind': 'info',
        'tags': ['时间线', 'JSON'],
    },
    'RFC 0011': {
        'short_title': '开源客户端已知缺陷与安全公告',
        'summary': '按 Mihomo、Hysteria2、Xray、sing-box、FlClash 和 Clash Mi 列出 Issue 与规避。',
        'badge': '缺陷汇总',
        'kind': 'info',
        'tags': ['Issue', 'CVE', 'FlClash'],
    },
    'RFC 0012': {
        'short_title': '新协议与拥塞控制算法对比',
        'summary': '对比 Mieru、ShadowQUIC、TrustTunnel、XHTTP、AnyTLS 和 BBR/CUBIC/Brutal。',
        'badge': '协议对比',
        'kind': 'info',
        'tags': ['Mieru', 'XHTTP', 'AnyTLS'],
    },
    'RFC 0013': {
        'short_title': '社区常见原因、凌晨断网与错误建议',
        'summary': '归纳凌晨断线的 5 类原因、运营商差异和常见错误配置说明。',
        'badge': '经验汇总',
        'kind': 'info',
        'tags': ['凌晨断网', '常见误区'],
    },
    'RFC 0014': {
        'short_title': 'TUIC bbr_meta_v1 与 HY2 udp-mtu 测试',
        'summary': '客户端设 bbr_meta_v1 提高上行（含下行归因勘误）；HY2 保持默认 udp-mtu 1197。',
        'badge': '实测对比',
        'kind': 'live',
        'tags': ['TUIC', 'BBRv1', 'udp-mtu'],
    },
    'RFC 0015': {
        'short_title': '相关学术论文目录',
        'summary': '按加密流量检测、主动探测、限速、CERNET2 和拥塞控制整理 2019–2026 论文。',
        'badge': '文献目录',
        'kind': 'info',
        'tags': ['论文', 'DPI', 'QoS'],
    },
}


META_EN = {
    'RFC 0001': {
        'short_title': 'Troubleshooting Order & Four Measurement Paths',
        'summary': 'Lookup table by symptom; separate direct, VPS-exit, raw-path, and tunnel tests.',
        'badge': 'Overview',
        'kind': 'bcp',
        'tags': ['cheatsheet', 'methodology'],
    },
    'RFC 0002': {
        'short_title': 'Campus Wi-Fi DNS & Domestic Direct Routing',
        'summary': 'Use domestic IP-DoH when UDP/53 is blocked and inline rules for direct traffic.',
        'badge': 'Config Guide',
        'kind': 'live',
        'tags': ['DNS', 'IP-DoH', 'routing'],
    },
    'RFC 0003': {
        'short_title': '17-Node Benchmarks & Shared Dependencies',
        'summary': 'Cold/warm latency, throughput, and shared first-hop dependencies across 17 nodes.',
        'badge': 'Benchmarks',
        'kind': 'info',
        'tags': ['nodes', 'latency'],
    },
    'RFC 0004': {
        'short_title': 'gRPC Failed-Connection Reuse & 5 s Handshake Timeout',
        'summary': 'Add max-connections: 2 and ping-interval: 15 under grpc-opts; includes opt-in Go patch.',
        'badge': 'Config + Patch',
        'kind': 'exp',
        'tags': ['gRPC', 'gun.go', 'Go patch'],
    },
    'RFC 0005': {
        'short_title': 'Hysteria2 Brutal Configuration & Rate Sweep',
        'summary': 'Server bandwidth negotiation, uppercase Mbps syntax, and sweep results under loss.',
        'badge': 'Config Guide',
        'kind': 'live',
        'tags': ['Hysteria2', 'Brutal'],
    },
    'RFC 0006': {
        'short_title': 'url-test vs. fallback Groups & Mobile TCP Backup',
        'summary': 'Use layered fallback for unequal protocols and keep a direct TCP node on mobile.',
        'badge': 'Config Guide',
        'kind': 'live',
        'tags': ['fallback', 'mobile'],
    },
    'RFC 0007': {
        'short_title': 'Cross-Border Routing, IPv6 & Peak-Hour Changes',
        'summary': 'Compare CT/CU/CM/CERNET2 return paths via mtr and log the 21:29 41%-loss capture.',
        'badge': 'Observations',
        'kind': 'info',
        'tags': ['MTR', 'IPv6', 'peak-hour'],
    },
    'RFC 0008': {
        'short_title': 'Safe Container Restarts & Timed Rollback via SSH',
        'summary': 'Detach rebuilds with systemd-run after arming a 180 s auto-rollback timer.',
        'badge': 'Ops Guide',
        'kind': 'live',
        'tags': ['systemd', 'rollback'],
    },
    'RFC 0009': {
        'short_title': 'Negative Results & Ineffective Configurations',
        'summary': '11 measured tweaks that did not improve throughput or caused regressions.',
        'badge': 'Avoid List',
        'kind': 'info',
        'tags': ['negative-results', 'avoid'],
    },
    'RFC 0010': {
        'short_title': 'Change & Measurement Log (2026-09 to 2026-12)',
        'summary': 'Chronological table of 28 sanitized JSON captures, changes, and untested items.',
        'badge': 'Changelog',
        'kind': 'info',
        'tags': ['timeline', 'JSON'],
    },
    'RFC 0011': {
        'short_title': 'Known Client Bugs & Security Advisories',
        'summary': 'Issues and workarounds across Mihomo, Hysteria2, Xray, sing-box, FlClash, and Clash Mi.',
        'badge': 'Known Bugs',
        'kind': 'info',
        'tags': ['Issue', 'CVE', 'FlClash'],
    },
    'RFC 0012': {
        'short_title': 'Protocol & Congestion Control Comparison',
        'summary': 'Compare Mieru, ShadowQUIC, TrustTunnel, XHTTP, AnyTLS, and BBR/CUBIC/Brutal.',
        'badge': 'Protocols',
        'kind': 'info',
        'tags': ['Mieru', 'XHTTP', 'AnyTLS'],
    },
    'RFC 0013': {
        'short_title': 'Common Causes, Midnight Drops & Bad Advice',
        'summary': '5 causes of overnight drops, ISP differences, and misleading community tips.',
        'badge': 'Field Notes',
        'kind': 'info',
        'tags': ['midnight', 'myths'],
    },
    'RFC 0014': {
        'short_title': 'TUIC bbr_meta_v1 & Hysteria2 udp-mtu Tests',
        'summary': 'Client bbr_meta_v1 boosts upload (with DL erratum); keep HY2 udp-mtu at 1197.',
        'badge': 'Benchmarks',
        'kind': 'live',
        'tags': ['TUIC', 'BBRv1', 'udp-mtu'],
    },
    'RFC 0015': {
        'short_title': 'Peer-Reviewed Literature Survey',
        'summary': '2019–2026 papers on traffic classification, probing, policing, CERNET2, and CC.',
        'badge': 'Bibliography',
        'kind': 'info',
        'tags': ['papers', 'DPI', 'QoS'],
    },
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _parse_date(txt: str) -> str:
    m = re.search(r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(20\d{2})\b', txt[:600])
    if m:
        months = {
            'January': '01', 'February': '02', 'March': '03', 'April': '04',
            'May': '05', 'June': '06', 'July': '07', 'August': '08',
            'September': '09', 'October': '10', 'November': '11', 'December': '12',
        }
        return f"{m.group(2)}-{months[m.group(1)]}"
    return '2026-12'


def _sync_and_build(src_dir: Path, dst_dir: Path, meta: dict[str, dict], out_json: Path, default_badge: str) -> int:
    dst_dir.mkdir(parents=True, exist_ok=True)
    src_files = sorted(p for p in src_dir.glob('rfc-*.md') if VALID_RFC_NAME.match(p.name))
    src_names = {p.name for p in src_files}
    for old in dst_dir.glob('rfc-*.md'):
        if old.name not in src_names:
            old.unlink()
    for p in src_files:
        dst = dst_dir / p.name
        shutil.copy2(p, dst)
        if _sha256(p) != _sha256(dst):
            raise RuntimeError(f'Mirror SHA-256 mismatch: {p.relative_to(ROOT)}')

    items = []
    for p in src_files:
        txt = p.read_text(encoding='utf-8')
        m_id = re.search(r'Request for Comments:\s*(\d+)', txt)
        m_cat = re.search(r'Category:\s*([^\n]+?)(?:\s{2,}.*)?$', txt, re.M)
        m_title = re.search(r'^#\s*RFC\s+\d+:\s*(.+)$', txt, re.M)
        rid = f"RFC {int(m_id.group(1)):04d}" if m_id else p.stem
        info = meta.get(rid, {})
        items.append({
            'id': rid,
            'title': info.get('short_title') or (m_title.group(1).strip() if m_title else p.stem),
            'full_title': m_title.group(1).strip() if m_title else p.stem,
            'category': m_cat.group(1).strip() if m_cat else 'Informational',
            'badge': info.get('badge', default_badge),
            'kind': info.get('kind', 'info'),
            'tags': info.get('tags', []),
            'date': _parse_date(txt),
            'path': p.relative_to(ROOT).as_posix(),
            'summary': info.get('summary', ''),
        })
    out_json.write_text(json.dumps(items, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return len(items)


def _stamp_asset_versions() -> tuple[str, str, str]:
    docs = ROOT / 'docs'
    css_ver = _sha256(docs / 'rfc.css')[:8]
    idx_ver = _sha256(docs / 'rfc-index.json')[:8]
    en_idx_path = docs / 'rfc-index.en.json'
    en_idx_ver = _sha256(en_idx_path)[:8] if en_idx_path.exists() else ''

    css_re = re.compile(r'href="((?:\.\./)?rfc\.css)(?:\?v=[0-9a-f]{8})?"')
    idx_re = re.compile(r"fetch\('rfc-index\.json(?:\?v=[0-9a-f]{8})?'")
    en_idx_re = re.compile(r"fetch\('\.\./rfc-index\.en\.json(?:\?v=[0-9a-f]{8})?'")

    targets = [
        docs / 'index.html',
        docs / 'reader.html',
        docs / 'en' / 'index.html',
    ]
    for p in targets:
        if not p.exists():
            continue
        text = p.read_text(encoding='utf-8')
        updated = css_re.sub(rf'href="\1?v={css_ver}"', text)
        if p.name == 'index.html' and p.parent == docs:
            updated = idx_re.sub(f"fetch('rfc-index.json?v={idx_ver}'", updated)
        if p.name == 'index.html' and p.parent.name == 'en' and en_idx_ver:
            updated = en_idx_re.sub(f"fetch('../rfc-index.en.json?v={en_idx_ver}'", updated)
        if updated != text:
            p.write_text(updated, encoding='utf-8')
    return css_ver, idx_ver, en_idx_ver


def main() -> None:
    docs = ROOT / 'docs'
    zh_count = _sync_and_build(ROOT / 'rfc', docs / 'rfc', META, docs / 'rfc-index.json', '文档')
    en_src = ROOT / 'rfc' / 'en'
    en_count = 0
    if en_src.exists():
        en_count = _sync_and_build(en_src, docs / 'rfc' / 'en', META_EN, docs / 'rfc-index.en.json', 'Doc')
    css_ver, idx_ver, en_idx_ver = _stamp_asset_versions()
    print(f'BUILT_RFC_INDEX zh={zh_count} en={en_count} (mirror SHA-256 verified, css={css_ver}, idx={idx_ver}, en_idx={en_idx_ver})')


if __name__ == '__main__':
    main()
