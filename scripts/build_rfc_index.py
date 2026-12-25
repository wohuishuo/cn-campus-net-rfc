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


def _stamp_asset_versions() -> tuple[str, str]:
    docs = ROOT / 'docs'
    css_ver = _sha256(docs / 'rfc.css')[:8]
    idx_ver = _sha256(docs / 'rfc-index.json')[:8]
    css_re = re.compile(r'href="rfc\.css(?:\?v=[0-9a-f]{8})?"')
    idx_re = re.compile(r"fetch\('rfc-index\.json(?:\?v=[0-9a-f]{8})?'")

    for html_name in ('index.html', 'reader.html'):
        p = docs / html_name
        if not p.exists():
            continue
        text = p.read_text(encoding='utf-8')
        updated = css_re.sub(f'href="rfc.css?v={css_ver}"', text)
        if html_name == 'index.html':
            updated = idx_re.sub(f"fetch('rfc-index.json?v={idx_ver}'", updated)
        if updated != text:
            p.write_text(updated, encoding='utf-8')
    return css_ver, idx_ver


def main() -> None:
    docs_rfc = ROOT / 'docs' / 'rfc'
    docs_rfc.mkdir(parents=True, exist_ok=True)
    src_files = sorted(p for p in (ROOT / 'rfc').glob('rfc-*.md') if VALID_RFC_NAME.match(p.name))
    src_names = {p.name for p in src_files}
    for old in docs_rfc.glob('rfc-*.md'):
        if old.name not in src_names:
            old.unlink()
    for p in src_files:
        dst = docs_rfc / p.name
        shutil.copy2(p, dst)
        if _sha256(p) != _sha256(dst):
            raise RuntimeError(f'Mirror SHA-256 mismatch: {p.name}')

    items = []
    for p in src_files:
        txt = p.read_text(encoding='utf-8')
        m_id = re.search(r'Request for Comments:\s*(\d+)', txt)
        m_cat = re.search(r'Category:\s*([^\n]+?)(?:\s{2,}.*)?$', txt, re.M)
        m_title = re.search(r'^#\s*RFC\s+\d+:\s*(.+)$', txt, re.M)
        rid = f"RFC {int(m_id.group(1)):04d}" if m_id else p.stem
        info = META.get(rid, {})
        items.append({
            'id': rid,
            'title': info.get('short_title') or (m_title.group(1).strip() if m_title else p.stem),
            'full_title': m_title.group(1).strip() if m_title else p.stem,
            'category': m_cat.group(1).strip() if m_cat else 'Informational',
            'badge': info.get('badge', '文档'),
            'kind': info.get('kind', 'info'),
            'tags': info.get('tags', []),
            'date': _parse_date(txt),
            'path': p.relative_to(ROOT).as_posix(),
            'summary': info.get('summary', ''),
        })
    out = ROOT / 'docs' / 'rfc-index.json'
    out.write_text(json.dumps(items, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    css_ver, idx_ver = _stamp_asset_versions()
    print(f'BUILT_RFC_INDEX={len(items)} items (mirror SHA-256 verified, css={css_ver}, idx={idx_ver}) -> {out}')


if __name__ == '__main__':
    main()
