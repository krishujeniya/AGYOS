#!/usr/bin/env python3
"""Build a public-only AGYOS documentation site from an explicit allowlist."""
from __future__ import annotations
import argparse
import html
import json
import posixpath
import re
import shutil
from collections import Counter
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

import mistune

ROOT = Path(__file__).resolve().parents[1]
GITHUB = 'https://github.com/krishujeniya/AGYOS/blob/main/'
URL = 'https://agyos.pages.dev/'


def slugify(text: str) -> str:
    value = re.sub(r'<[^>]*>', '', text)
    value = re.sub(r'[^a-zA-Z0-9\s_-]', '', value).strip().lower()
    return re.sub(r'[\s_]+', '-', value) or 'section'


def plain(text: str) -> str:
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]*>', ' ', text))).strip()


def safe_path(path: str) -> str:
    p = Path(path)
    if p.is_absolute() or '..' in p.parts or not re.fullmatch(r'[\w./-]+', path):
        raise ValueError('Unsafe document path: ' + path)
    return p.as_posix()


def read_config() -> dict:
    config = json.loads((ROOT / 'scripts/site_templates/public-docs.json').read_text(encoding='utf-8'))
    approved = list(config['documents'])
    used = {d['source'] for d in approved}
    public_root_cfg = config.get('public_root')
    if public_root_cfg:
        public_root = ROOT / safe_path(public_root_cfg)
        if public_root.exists():
            for md in sorted(public_root.rglob('*.md')):
                relative = md.relative_to(ROOT).as_posix()
                if relative in used:
                    continue
                slug = relative.removeprefix(public_root_cfg.rstrip('/') + '/').removesuffix('.md')
                if slug.casefold() == 'readme':
                    slug = 'readme'
                approved.append({'source': relative, 'slug': 'guides/' + slug, 'title': md.stem.replace('-', ' ').title(), 'category': 'Guides', 'description': 'Public AGYOS guide.'})
                used.add(relative)
    slugs = set()
    for doc in approved:
        source = safe_path(doc['source'])
        slug = safe_path(doc['slug']).strip('/')
        if slug in slugs or not slug:
            raise ValueError('Duplicate or invalid slug: ' + slug)
        slugs.add(slug)
        path = ROOT / source
        if not path.is_file() or not path.resolve().is_relative_to(ROOT):
            raise FileNotFoundError('Approved documentation missing: ' + source)
        if path.suffix.lower() not in ('.md', '.mdx'):
            raise ValueError('Only Markdown/MDX are supported: ' + source)
        doc['slug'] = slug
        doc['source'] = source
    config['documents'] = approved
    return config


def _arch_flowchart_html() -> str:
    """Return the monochrome 6-layer AGYOS architecture flowchart HTML."""
    return (
        '<div class="arch-flowchart doc-flowchart" aria-label="AGYOS System Architecture Flowchart">'
        '<div class="flow-trigger"><div class="flow-pill operator-node">'
        '<span class="flow-pill-tag">Operator Input</span>'
        '<strong>Operator / User Request</strong>'
        '<span class="flow-pill-sub">Natural Language Prompt</span>'
        '</div><div class="flow-arrow-down" aria-hidden="true">↓ <span>Routes via CLI &amp; MCP Syscall Bus</span></div></div>'
        '<div class="flow-subgraph"><div class="subgraph-header"><span class="subgraph-num">L0 / L2</span>'
        '<h3>Kernel Hooks &amp; Syscall Bus</h3>'
        '<span class="subgraph-sub">bin/agyos • state-server.cjs • hooks/</span></div>'
        '<div class="subgraph-cards double-grid">'
        '<div class="flow-card"><span class="card-kicker">Layer 2 • Syscall Bus</span><strong>CLI &amp; MCP Daemon</strong>'
        '<p><code>bin/agyos</code> dispatcher and zero-dependency stdio JSON-RPC 2.0 <code>state-server.cjs</code></p></div>'
        '<div class="flow-card"><span class="card-kicker">Layer 0 • Safety Interceptor</span><strong>Dual Hook Boundary</strong>'
        '<p>Fail-closed <code>authorizer.py</code> (R3 outbox blocking) and fail-open <code>agy_os_hook.py</code></p></div>'
        '</div></div>'
        '<div class="flow-connector" aria-hidden="true">↓ <span>Compiles Intent, EVPI &amp; Role Assignment</span></div>'
        '<div class="flow-subgraph"><div class="subgraph-header"><span class="subgraph-num">L4 / L5</span>'
        '<h3>Governance, 104-Role Matrix &amp; EVPI</h3>'
        '<span class="subgraph-sub">agyos_decision/ • 12 Departments • 5 Pods</span></div>'
        '<div class="subgraph-cards triple-grid">'
        '<div class="flow-card"><span class="card-kicker">Layer 5 • EVPI Gate</span><strong>Intent &amp; EVPI Compiler</strong>'
        '<p>Compiles prompt into typed <code>TaskContract</code> and computes Howard 1966 EVPI</p></div>'
        '<div class="flow-card"><span class="card-kicker">Layer 4 • Hierarchy</span><strong>104-Role Virtual Org</strong>'
        '<p>12 functional departments partitioned into 5 governing operational pods (<code>roles.py</code>)</p></div>'
        '<div class="flow-card"><span class="card-kicker">Layer 4 • Runbooks</span><strong>TOON Skill Catalog</strong>'
        '<p>2,289 TOON skills across 103 role packs with JIT on-demand runbook retrieval</p></div>'
        '</div></div>'
        '<div class="flow-connector" aria-hidden="true">↓ <span>Dispatches TaskContract to 5-Gate SOP &amp; 7-Step Cycle</span></div>'
        '<div class="flow-subgraph cycle-subgraph"><div class="subgraph-header"><span class="subgraph-num">L3</span>'
        '<h3>7-Step Autonomous Engineering Cycle</h3>'
        '<span class="subgraph-sub">5-Gate SOP Engine • UNDERSTAND → VERIFY</span></div>'
        '<div class="cycle-track">'
        '<div class="cycle-step"><span class="step-num">1</span><strong>Think</strong><small>Role Alignment</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
        '<div class="cycle-step"><span class="step-num">2</span><strong>Plan</strong><small>Checkpoints</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
        '<div class="cycle-step"><span class="step-num">3</span><strong>Build</strong><small>Maker TDD</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
        '<div class="cycle-step"><span class="step-num">4</span><strong>Review</strong><small>Checker Audit</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
        '<div class="cycle-step"><span class="step-num">5</span><strong>Test</strong><small>Static Gates</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
        '<div class="cycle-step"><span class="step-num">6</span><strong>Ship</strong><small>Commit &amp; Lock</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
        '<div class="cycle-step"><span class="step-num">7</span><strong>Reflect</strong><small>CURRENT.md</small></div>'
        '</div></div>'
        '<div class="flow-connector" aria-hidden="true">↓ <span>Atomic Persistence &amp; Runtime Compression</span></div>'
        '<div class="flow-dual-grid">'
        '<div class="flow-subgraph"><div class="subgraph-header"><span class="subgraph-num">L1</span>'
        '<h3>State, Memory &amp; Vault</h3><span class="subgraph-sub">SQLite • AES-256-GCM</span></div>'
        '<div class="subgraph-cards double-grid">'
        '<div class="flow-card"><span class="card-kicker">Persistence</span><strong>ACID SQLite State</strong><p>Monotonic revisions, CAS checks, and idempotent replay</p></div>'
        '<div class="flow-card"><span class="card-kicker">Safety</span><strong>R3 Outbox &amp; Snapshots</strong><p>Pre-write backups (<code>state_ledger.py</code>) and <code>PENDING_COMMIT</code> holds</p></div>'
        '<div class="flow-card"><span class="card-kicker">Memory Tiers</span><strong>3-Tier Virtual Memory</strong><p><code>memory.json</code> working set, <code>CURRENT.md</code> recall, and archival catalog</p></div>'
        '<div class="flow-card"><span class="card-kicker">Confidentiality</span><strong>Encrypted Private Vault</strong><p>AES-256-GCM vault &amp; X25519 endpoint-side envelopes</p></div>'
        '</div></div>'
        '<div class="flow-subgraph"><div class="subgraph-header"><span class="subgraph-num">CODEC</span>'
        '<h3>Model Router &amp; TOON</h3><span class="subgraph-sub">T0–T3 • Exact Encoding</span></div>'
        '<div class="subgraph-cards vertical-grid">'
        '<div class="flow-card"><span class="card-kicker">Routing Policy</span><strong>Skill &amp; Model Router</strong><p>T0–T3 complexity tiers with privacy gating and KV-cache prefixing</p></div>'
        '<div class="flow-card"><span class="card-kicker">Data Protocol</span><strong>TOON Codec Engine</strong><p>Typed Token-Oriented Object Notation parsing and compression</p></div>'
        '<div class="flow-card"><span class="card-kicker">Static Portal</span><strong>Docs &amp; Catalog Builder</strong><p>Allowlisted Markdown site generator (<code>build_docs_site.py</code>)</p></div>'
        '</div></div></div>'
        '<div class="flow-connector" aria-hidden="true">↓ <span>Monotonic Ratchet Verification &amp; Release</span></div>'
        '<div class="flow-subgraph delivery-subgraph"><div class="subgraph-header"><span class="subgraph-num">SHIP</span>'
        '<h3>Gated Verification &amp; Delivery</h3><span class="subgraph-sub">Single main Branch • Cloudflare Pages</span></div>'
        '<div class="subgraph-cards double-grid">'
        '<div class="flow-card highlight-card"><span class="card-kicker">CI/CD Pipeline</span><strong>GitHub Actions Verification</strong><p><code>ci.yml</code>, <code>deploy.yml</code>, and <code>codeql.yml</code> with monotonic test ratchets</p></div>'
        '<div class="flow-card highlight-card"><span class="card-kicker">Protected Deployment</span><strong>Single main Branch &amp; Edge</strong><p>Verified author lock (Krish Ujeniya) deploying to <code>agyos.pages.dev</code></p></div>'
        '</div></div></div>\n'
    )


def _render_ascii_diagram(code: str) -> str | None:
    """Render known ASCII architecture/pipeline blocks as monochrome flowcharts."""
    if '[GATE 1: UNDERSTAND]' in code:
        return (
            '<div class="arch-flowchart doc-flowchart" aria-label="AGYOS 5-Gate SOP Flow">'
            '<div class="flow-subgraph"><div class="subgraph-header"><span class="subgraph-num">SOP</span>'
            '<h3>5-Gate Deterministic Pipeline</h3><span class="subgraph-sub">Code = SOP(Team)</span></div>'
            '<div class="cycle-track">'
            '<div class="cycle-step"><span class="step-num">1</span><strong>Understand</strong><small>Gate 1</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
            '<div class="cycle-step"><span class="step-num">2</span><strong>Analyze</strong><small>Gate 2</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
            '<div class="cycle-step"><span class="step-num">3</span><strong>Plan</strong><small>Gate 3</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
            '<div class="cycle-step"><span class="step-num">4</span><strong>Implement</strong><small>Gate 4</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
            '<div class="cycle-step"><span class="step-num">5</span><strong>Verify</strong><small>Gate 5</small></div>'
            '</div>'
            '<div class="flow-connector" aria-hidden="true">↳ <span>Fast-Path Router (Complexity ≤ 2): Bypasses Gates 1–3 → IMPLEMENT → VERIFY</span></div>'
            '</div></div>\n'
        )
    if '[DISCOVERY]' in code and '[HANDOVER]' in code:
        return (
            '<div class="arch-flowchart doc-flowchart" aria-label="7-Phase Working Backwards SDLC Pipeline">'
            '<div class="flow-subgraph"><div class="subgraph-header"><span class="subgraph-num">SDLC</span>'
            '<h3>7-Phase Working Backwards Pipeline</h3><span class="subgraph-sub">sdlc.py</span></div>'
            '<div class="cycle-track">'
            '<div class="cycle-step"><span class="step-num">1</span><strong>Discovery</strong><small>PR / FAQ</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
            '<div class="cycle-step"><span class="step-num">2</span><strong>PRD</strong><small>Criteria</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
            '<div class="cycle-step"><span class="step-num">3</span><strong>Architecture</strong><small>C4 &amp; ADR</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
            '<div class="cycle-step"><span class="step-num">4</span><strong>TDD Build</strong><small>80%+ Cov</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
            '<div class="cycle-step"><span class="step-num">5</span><strong>Verify</strong><small>Static Proof</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
            '<div class="cycle-step"><span class="step-num">6</span><strong>Release</strong><small>Rollout</small></div><div class="cycle-arrow" aria-hidden="true">→</div>'
            '<div class="cycle-step"><span class="step-num">7</span><strong>Handover</strong><small>CURRENT.md</small></div>'
            '</div></div></div>\n'
        )
    if 'AGYOS Operational Kernel' in code:
        return (
            '<div class="arch-flowchart doc-flowchart" aria-label="AGYOS Operational Kernel Topology">'
            '<div class="flow-subgraph"><div class="subgraph-header"><span class="subgraph-num">KERNEL</span>'
            '<h3>AGYOS Operational Kernel</h3><span class="subgraph-sub">agyos/bin/agyos</span></div>'
            '<div class="subgraph-cards triple-grid">'
            '<div class="flow-card"><span class="card-kicker">Routing</span><strong>Decision Engine</strong><p><code>skills_router.py</code> &amp; <code>model_router.py</code></p></div>'
            '<div class="flow-card"><span class="card-kicker">Syscall Bus</span><strong>FastMCP Daemon</strong><p><code>state-server.cjs</code> (stdio JSON-RPC)</p></div>'
            '<div class="flow-card"><span class="card-kicker">Guardrails</span><strong>Security Hooks</strong><p><code>authorizer.py</code> &amp; <code>agy_os_hook.py</code></p></div>'
            '</div>'
            '<div class="flow-connector" aria-hidden="true">↓ <span>Persists Projections &amp; Secrets</span></div>'
            '<div class="subgraph-cards double-grid">'
            '<div class="flow-card highlight-card"><span class="card-kicker">State Machine</span><strong><code>state.json</code> &amp; SQLite</strong><p><code>PLUGIN_DATA/state.json</code></p></div>'
            '<div class="flow-card highlight-card"><span class="card-kicker">Encrypted Store</span><strong>Private Vault</strong><p><code>~/.local/state/agyos/private-memory.vault.json</code></p></div>'
            '</div></div></div>\n'
        )
    return None


class Renderer(mistune.HTMLRenderer):
    def __init__(self, source: str, routes: dict, base: str):
        super().__init__(escape=True)
        self.source, self.routes, self.base = source, routes, base
        self.headings: list[dict] = []
        self.heading_counts: Counter = Counter()
        self.unsupported: list[str] = []

    def heading(self, text: str, level: int, **attrs) -> str:
        heading = plain(text)
        raw_id = slugify(heading)
        self.heading_counts[raw_id] += 1
        slug = raw_id if self.heading_counts[raw_id] == 1 else f'{raw_id}-{self.heading_counts[raw_id]}'
        self.headings.append({'id':slug,'title':heading,'level':level})
        return f'<h{level} id="{html.escape(slug)}"><a class="heading-anchor" href="#{html.escape(slug)}" aria-label="Link to {html.escape(heading)}">#</a>{text}</h{level}>\n'

    def block_code(self, code: str, info: str | None = None) -> str:
        lang = ((info or '').split() or [''])[0].lower()
        if lang == 'mermaid':
            return _arch_flowchart_html()
        ascii_html = _render_ascii_diagram(code) if not lang else None
        if ascii_html:
            return ascii_html
        if lang == 'plantuml':
            self.unsupported.append(lang + ' diagram rendered as source')
        return f'<div class="code-shell"><div class="code-toolbar"><span>{html.escape(lang or "text")}</span><button type="button" class="code-copy" aria-label="Copy code">Copy</button></div><pre><code class="language-{html.escape(lang)}">{html.escape(code)}</code></pre></div>\n'

    def link(self, text: str, url: str, title: str | None = None) -> str:
        href = self.resolve(url)
        safe = html.escape(href, quote=True)
        attr = f' title="{html.escape(title,quote=True)}"' if title else ''
        if href.startswith('https://'):
            attr += ' target="_blank" rel="noopener noreferrer"'
        return f'<a href="{safe}"{attr}>{text}</a>'

    def image(self, text: str, url: str, title: str | None = None) -> str:
        href = self.resolve(url, image=True)
        return f'<img loading="lazy" src="{html.escape(href, quote=True)}" alt="{html.escape(plain(text),quote=True)}">'

    def resolve(self, target: str, image: bool = False) -> str:
        if target.startswith('#'):
            return '#' + slugify(unquote(target[1:]))
        p = urlsplit(target)
        if p.scheme in ('https', 'http', 'mailto'):
            return target
        if p.scheme or target.startswith('//'):
            return '#'
        if target.startswith('/AGYOS/'):
            return target
        if not p.path:
            return '#'
        source_dir = posixpath.dirname(self.source)
        full = posixpath.normpath(posixpath.join(source_dir, unquote(p.path)))
        if full.startswith('../'):
            return '#'
        if not image and full in self.routes:
            suffix = ('#' + slugify(unquote(p.fragment))) if p.fragment else ''
            return self.base + 'docs/' + self.routes[full] + '/' + suffix
        if full == 'catalog' or full == 'catalog/':
            return self.base + 'catalog/'
        if full in ('assets/logo.svg', 'assets/logo-mark.svg', 'assets/agyos-logo.svg', 'assets/social-card.svg', 'assets/agyos-4k.png', 'assets/agyos-icon.png', 'docs/assets/logo.svg', 'docs/assets/logo-mark.svg', 'docs/assets/agyos-logo.svg'):
            return self.base + 'assets/' + posixpath.basename(full)
        # Source files that are not approved remain on GitHub and are not republished.
        if full.startswith(('http:', 'https:')):
            return '#'
        if full.lower().endswith('.md'):
            return GITHUB + quote(full, safe='/')
        suffix = ('#' + quote(p.fragment)) if p.fragment else ''
        return GITHUB + quote(full, safe='/') + suffix


def source_text(path: Path) -> str:
    source = path.read_text(encoding='utf-8')
    # The GitHub README uses HTML layout wrappers and badges; do not execute raw HTML.
    # Leave all Markdown and fenced code unchanged and omit only the decorative header.
    if path.name == 'README.md' and path.parent == ROOT:
        source = re.sub(r'\A(?:\s*<(?:p|h1)\b[^>]*>.*?</(?:p|h1)>)+', '', source, flags=re.S).lstrip()
    return source


def pages_sidebar(docs: list[dict], active: str, base: str) -> str:
    groups: dict[str, list[dict]] = {}
    for item in docs:
        groups.setdefault(item['category'], []).append(item)
    return ''.join('<section class="side-group"><p class="side-label">' + html.escape(category) + '</p>' + ''.join(
        '<a href="' + base + 'docs/' + doc['slug'] + '/" class="side-link' + (' active' if doc['slug']==active else '') + '"' + (' aria-current="page"' if doc['slug']==active else '') + '>' + html.escape(doc['title']) + '</a>' for doc in items) + '</section>' for category, items in groups.items())


def _json_ld(title: str, description: str, canonical: str, page_class: str) -> str:
    """Build Schema.org JSON-LD graph for SEO, AEO, and GEO."""
    person_id = 'https://krishujeniya.pages.dev/#person'
    author = {
        '@type': 'Person',
        '@id': person_id,
        'name': 'Krish Ujeniya',
        'alternateName': ['krishujeniya', '@krishujeniya'],
        'url': 'https://krishujeniya.pages.dev/',
        'jobTitle': ['AI Researcher', 'Data Scientist', 'AI Systems Architect'],
        'knowsAbout': [
            'Autonomous AI Agents',
            'Multi-Agent Governance',
            'TOON Protocol',
            'Model Context Protocol (MCP)',
            'Large Language Models (LLMs)',
            'Zero-Trust AI Runtimes',
            'Python',
        ],
        'sameAs': [
            'https://github.com/krishujeniya',
            'https://github.com/sponsors/krishujeniya',
            'https://krishujeniya.pages.dev/',
            'https://amberclaw.pages.dev/',
            'https://linkedin.com/in/krishujeniya',
            'https://x.com/krishujeniya',
            'https://huggingface.co/krishujeniya',
            'https://medium.com/@krishujeniya',
        ],
    }
    software = {
        '@type': 'SoftwareApplication',
        '@id': f'{URL}#agyos',
        'name': 'AGYOS',
        'alternateName': ['AGYOS Cognitive Operating System', 'krishujeniya AGYOS'],
        'description': 'Autonomous Cognitive Operating System for AGY CLI with a 6-layer governance architecture, 104-role matrix, and 2,289 TOON skills. Created by Krish Ujeniya (krishujeniya).',
        'applicationCategory': 'DeveloperApplication',
        'operatingSystem': 'Linux, macOS',
        'softwareVersion': '3.1.0',
        'programmingLanguage': 'Python',
        'codeRepository': 'https://github.com/krishujeniya/AGYOS',
        'downloadUrl': 'https://github.com/krishujeniya/AGYOS',
        'screenshot': f'{URL}assets/social-card.png',
        'featureList': '6-layer cognitive architecture, 104 enterprise roles across 5 pods, 2289 TOON-native skills, Howard 1966 EVPI clarification gate, AES-256-GCM encrypted vault, ACID SQLite state store, 5-Gate SOP',
        'url': URL,
        'license': 'https://opensource.org/licenses/Apache-2.0',
        'author': {'@id': person_id},
        'creator': {'@id': person_id},
        'maintainer': {'@id': person_id},
        'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'},
    }
    website = {
        '@type': 'WebSite',
        '@id': f'{URL}#website',
        'name': 'AGYOS by Krish Ujeniya (krishujeniya)',
        'alternateName': ['AGYOS', 'krishujeniya AGYOS', 'krishujeniya'],
        'url': URL,
        'publisher': {'@id': person_id},
        'potentialAction': {
            '@type': 'SearchAction',
            'target': f'{URL}catalog/?q={{search_term_string}}',
            'query-input': 'required name=search_term_string',
        },
    }
    page_type = 'TechArticle' if page_class == 'docs-page' else 'WebPage'
    webpage = {
        '@type': page_type,
        '@id': f'{canonical}#webpage',
        'url': canonical,
        'name': f'{title} | AGYOS' if 'AGYOS' not in title else title,
        'description': description,
        'dateModified': '2026-11-26',
        'primaryImageOfPage': f'{URL}assets/social-card.png',
        'isPartOf': {'@id': f'{URL}#website'},
        'mainEntityOfPage': canonical,
        'about': {'@id': f'{URL}#agyos'},
        'author': {'@id': person_id},
        'publisher': {'@id': person_id},
    }
    if page_type == 'TechArticle':
        webpage['headline'] = title
        webpage['proficiencyLevel'] = 'Advanced'
    breadcrumbs = [
        {'@type': 'ListItem', 'position': 1, 'name': 'Krish Ujeniya', 'item': 'https://krishujeniya.pages.dev/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'AGYOS', 'item': URL},
    ]
    if page_class == 'catalog-page':
        breadcrumbs.append({'@type': 'ListItem', 'position': 3, 'name': 'Skill catalog', 'item': canonical})
    elif page_class == 'docs-page':
        breadcrumbs.append({'@type': 'ListItem', 'position': 3, 'name': 'Documentation', 'item': f'{URL}docs/overview/'})
        breadcrumbs.append({'@type': 'ListItem', 'position': 4, 'name': title, 'item': canonical})
    breadcrumb_list = {
        '@type': 'BreadcrumbList',
        '@id': f'{canonical}#breadcrumbs',
        'itemListElement': breadcrumbs,
    }
    graph = [author, software, website, webpage, breadcrumb_list]
    if canonical.rstrip('/') == f'{URL}docs/setup':
        graph.append({
            '@type': 'HowTo',
            '@id': f'{canonical}#howto',
            'name': 'How to Install and Verify AGYOS',
            'description': 'Install AGYOS as a standalone plugin across Antigravity, Claude Code, Gemini CLI, Codex, Cursor, Copilot, and OpenCode.',
            'author': {'@id': person_id},
            'step': [
                {'@type': 'HowToStep', 'position': 1, 'name': 'Install AGYOS Plugin', 'text': 'Run agy plugin install https://github.com/krishujeniya/AGYOS/tree/main/agyos', 'url': canonical},
                {'@type': 'HowToStep', 'position': 2, 'name': 'Check prerequisites', 'text': 'Verify uv, Python 3.12, and Node.js 22+ are available.', 'url': canonical},
                {'@type': 'HowToStep', 'position': 3, 'name': 'Run loadless checks', 'text': 'Run make check or make verify to validate local AGYOS contracts.', 'url': canonical},
            ],
        })
    if page_class == 'home-page':
        graph.append({
            '@type': 'FAQPage',
            '@id': f'{URL}#faq',
            'mainEntity': [
                {
                    '@type': 'Question',
                    'name': 'What is AGYOS?',
                    'acceptedAnswer': {
                        '@type': 'Answer',
                        'text': 'AGYOS is an Autonomous Cognitive Operating System for AGY CLI built by Krish Ujeniya (krishujeniya). It combines a 6-layer governance architecture, 104 enterprise roles across 5 pods, 2,289 TOON-native skills, and an automated 7-step engineering cycle.',
                    },
                },
                {
                    '@type': 'Question',
                    'name': 'Who created AGYOS?',
                    'acceptedAnswer': {
                        '@type': 'Answer',
                        'text': 'AGYOS was created and is maintained by Krish Ujeniya (@krishujeniya), creator of AmberClaw, under the Apache 2.0 license at https://github.com/krishujeniya/AGYOS.',
                    },
                },
                {
                    '@type': 'Question',
                    'name': 'How do you install AGYOS?',
                    'acceptedAnswer': {
                        '@type': 'Answer',
                        'text': 'Run agy plugin install https://github.com/krishujeniya/AGYOS/tree/main/agyos or clone https://github.com/krishujeniya/AGYOS and run make install-plugin.',
                    },
                },
                {
                    '@type': 'Question',
                    'name': 'How does AGYOS relate to AmberClaw?',
                    'acceptedAnswer': {
                        '@type': 'Answer',
                        'text': 'Both are open-source AI agent infrastructure projects created by Krish Ujeniya (krishujeniya): AGYOS provides 6-layer cognitive governance, 104 roles, and 2,289 TOON skills for AGY CLI, while AmberClaw (https://amberclaw.pages.dev/) provides a self-hosted zero-trust runtime for sandboxed tool execution and messaging channels.',
                    },
                },
            ],
        })
    payload = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, separators=(',', ':'))
    return payload.replace('</', '<\\/')


def template(base: str, title: str, description: str, canonical: str, content: str, page_class: str = '') -> str:
    content = content.replace('{{BASE}}', base)
    full_title = f'{title} | AGYOS' if 'AGYOS' not in title else title
    keywords = 'AGYOS, Krish Ujeniya, krishujeniya, krishujeniya AGYOS, Autonomous Cognitive Operating System, AGY CLI, AI agent operating system, TOON skills, multi-agent governance'
    social_alt = 'AGYOS by Krish Ujeniya — Autonomous Cognitive Operating System'
    return (f'<!doctype html><html lang="en" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{html.escape(full_title)}</title><meta name="description" content="{html.escape(description,quote=True)}">'
        f'<meta name="author" content="Krish Ujeniya"><meta name="keywords" content="{keywords}">'
        f'<meta name="theme-color" content="#000000"><meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1">'
        f'<link rel="canonical" href="{html.escape(canonical)}">'
        f'<link rel="alternate" type="text/plain" title="LLMs.txt" href="{base}llms.txt">'
        f'<link rel="alternate" type="text/plain" title="LLMs Full Documentation" href="{base}llms-full.txt">'
        f'<meta property="og:type" content="website"><meta property="og:locale" content="en_US"><meta property="og:site_name" content="AGYOS by Krish Ujeniya">'
        f'<meta property="og:title" content="{html.escape(full_title)}"><meta property="og:description" content="{html.escape(description,quote=True)}">'
        f'<meta property="og:url" content="{html.escape(canonical)}"><meta property="og:image" content="{URL}assets/social-card.png">'
        f'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:type" content="image/png">'
        f'<meta property="og:image:alt" content="{social_alt}">'
        f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:site" content="@krishujeniya"><meta name="twitter:creator" content="@krishujeniya">'
        f'<meta name="twitter:title" content="{html.escape(full_title)}"><meta name="twitter:description" content="{html.escape(description,quote=True)}">'
        f'<meta name="twitter:image" content="{URL}assets/social-card.png"><meta name="twitter:image:alt" content="{social_alt}">'
        f'<link rel="icon" type="image/svg+xml" href="{base}assets/logo-mark.svg">'
        f'<script type="application/ld+json">{_json_ld(title, description, canonical, page_class)}</script>'
        f'<link rel="stylesheet" href="{base}site.css"><script defer src="{base}site.js"></script></head><body class="{html.escape(page_class)}">'
        + content + '</body></html>')


def site_header(base: str, docs: bool = False) -> str:
    return (f'<a href="#main" class="skip-link">Skip to content</a><header class="topbar"><div class="topbar-inner"><a class="wordmark" href="{base}" aria-label="AGYOS home">'
        f'<img src="{base}assets/logo-mark.svg" width="26" height="26" alt=""><span>AGYOS</span></a>'
        f'<nav class="toplinks" id="primary-nav" aria-label="Primary"><a href="{base}#architecture">Architecture</a><a href="{base}docs/overview/" {"aria-current=\"page\"" if docs else ""}>Documentation</a><a href="{base}catalog/">Skill catalog</a></nav>'
        f'<div class="header-actions">'
        f'<button type="button" class="theme-button" data-theme-toggle aria-label="Toggle black and white theme" title="Toggle theme"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 3v18a9 9 0 0 0 0-18Z" fill="currentColor" stroke="none"/></svg></button>'
        f'<a class="sponsor-pill" href="https://github.com/sponsors/krishujeniya" target="_blank" rel="noopener noreferrer" aria-label="Sponsor on GitHub">'
        f'<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 21s-7-4.5-9.5-9A5.5 5.5 0 0 1 12 6.5 5.5 5.5 0 0 1 21.5 12C19 16.5 12 21 12 21Z"/></svg>'
        f'<span>Sponsor</span></a>'
        f'<a class="sponsor-pill header-github" href="https://github.com/krishujeniya/AGYOS" target="_blank" rel="noopener noreferrer" aria-label="GitHub repository">'
        f'<svg viewBox="0 0 24 24" width="14" height="14" fill="currentColor" aria-hidden="true"><path d="M12 .5a12 12 0 0 0-3.79 23.39c.6.11.82-.26.82-.58v-2.04c-3.34.73-4.04-1.61-4.04-1.61-.55-1.39-1.34-1.76-1.34-1.76-1.09-.75.08-.73.08-.73 1.2.09 1.84 1.24 1.84 1.24 1.07 1.83 2.81 1.3 3.49 1 .11-.78.42-1.3.76-1.6-2.67-.3-5.47-1.33-5.47-5.93 0-1.31.47-2.38 1.24-3.22-.13-.3-.54-1.52.12-3.18 0 0 1.01-.32 3.3 1.23a11.5 11.5 0 0 1 6 0c2.29-1.55 3.3-1.23 3.3-1.23.66 1.66.25 2.88.12 3.18.77.84 1.24 1.91 1.24 3.22 0 4.61-2.81 5.63-5.48 5.92.43.37.81 1.1.81 2.22v3.29c0 .32.22.69.82.58A12 12 0 0 0 12 .5Z"/></svg>'
        f'<span>GitHub</span></a>'
        f'<button class="menu-button" type="button" data-menu aria-label="Open navigation" aria-expanded="false" aria-controls="primary-nav"><span></span><span></span></button></div></div></header>')


def footer(base: str) -> str:
    return (f'<footer class="site-footer"><div class="footer-shell"><div class="footer-top">'
        '<p class="footer-tagline">© 2026 AGYOS — Autonomous Cognitive Operating System for AGY CLI</p>'
        f'<nav class="footer-links" aria-label="Footer"><a href="{base}docs/overview/">Docs</a><a href="{base}catalog/">Catalog</a><a href="{base}docs/security/">Security</a><a href="https://amberclaw.pages.dev/" target="_blank" rel="noopener noreferrer">AmberClaw</a><a href="https://github.com/sponsors/krishujeniya" target="_blank" rel="noopener noreferrer">Sponsor</a><a href="https://github.com/krishujeniya/AGYOS" target="_blank" rel="noopener noreferrer">GitHub</a></nav></div>'
        '<div class="footer-banner" aria-hidden="true"><div class="footer-wordmark" id="footer-wordmark"><span class="footer-part footer-left"><span class="footer-letter">A</span><span class="footer-letter">G</span></span><span class="footer-part footer-right"><span class="footer-letter footer-float-1">Y</span><span class="footer-letter footer-float-2">O</span><span class="footer-letter footer-float-3">S</span></span></div></div>'
        '<div class="footer-bottom"><div class="footer-meta"><span>AGYOS</span><span class="footer-sep" aria-hidden="true">/</span><a href="https://krishujeniya.pages.dev/" rel="author">Built by Krish Ujeniya</a></div>'
        f'<a href="{base}" class="back-top" aria-label="Back to top"><span>Back to top</span><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5l0 14"/><path d="M18 11l-6 -6"/><path d="M6 11l6 -6"/></svg></a>'
        '</div></div></footer>')


def search_dialog(base: str) -> str:
    return (f'<dialog class="search-dialog" id="search-dialog" aria-label="Search documentation"><div class="search-dialog-head"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/></svg>'
        '<input id="search-input" aria-label="Search documentation" type="search" placeholder="Search documentation…" autocomplete="off"><button type="button" id="search-close" aria-label="Close search">Esc</button></div>'
        '<div id="search-results" class="search-results" role="listbox" aria-label="Search results"><p class="search-hint">Type to search real documentation content.</p></div><div class="search-dialog-footer">'
        '<span><kbd>↑</kbd><kbd>↓</kbd> Navigate</span><span><kbd>↵</kbd> Open</span><span><kbd>Esc</kbd> Close</span></div></dialog>')


def build(out: Path, base: str) -> dict:
    config = read_config()
    routes = {doc['source']: doc['slug'] for doc in config['documents']}
    templates_dir = ROOT / 'scripts/site_templates'
    frontend_dir = ROOT / 'frontend'
    out.mkdir(parents=True, exist_ok=True)
    if out != frontend_dir:
        for asset in ('site.css', 'site.js'):
            shutil.copy2(frontend_dir / asset, out / asset)
        if (frontend_dir / '_headers').exists():
            shutil.copy2(frontend_dir / '_headers', out / '_headers')
    shutil.copytree(ROOT / 'assets', out / 'assets', dirs_exist_ok=True)
    catalog = out / 'catalog'
    catalog.mkdir(parents=True, exist_ok=True)
    for asset in ('skills-data.json', 'skills-data.toon'):
        src = ROOT / 'docs' / asset
        if src.exists():
            shutil.copy2(src, catalog / asset)
    shutil.copytree(ROOT / 'assets', catalog / 'assets', dirs_exist_ok=True)
    catalog_template = (templates_dir / 'catalog.html').read_text(encoding='utf-8').replace('{{BASE}}', base)
    catalog_template = catalog_template.replace('<!-- SITE-HEADER -->', site_header(base, False)).replace('<!-- SITE-FOOTER -->', footer(base)).replace('<!-- SITE-SEARCH -->', search_dialog(base))
    (catalog / 'index.html').write_text(template(base, 'Skill catalog', 'Search and explore 2,289 modular engineering skills in AGYOS.', URL+'catalog/', catalog_template, 'catalog-page'), encoding='utf-8')
    docs = config['documents']
    search_index = []
    inventory = []
    for i, doc in enumerate(docs):
        source = ROOT / doc['source']
        tracked_source = doc['source']
        raw = source_text(source)
        renderer = Renderer(doc['source'], routes, base)
        md = mistune.create_markdown(renderer=renderer, plugins=['table', 'strikethrough', 'url', 'task_lists'])
        rendered = md(raw)
        if '<script' in rendered.lower():
            raise ValueError('Unexpected script in rendered Markdown ' + doc['source'])
        headings = [h for h in renderer.headings if h['level'] in (2,3)]
        toc = ''.join(f'<a class="toc-level-{h["level"]}" href="#{html.escape(h["id"])}">{html.escape(h["title"])}</a>' for h in headings)
        prev = docs[i-1] if i else None
        nxt = docs[i+1] if i+1<len(docs) else None
        pager = '<div class="doc-pager">' + (f'<a href="{base}docs/{prev["slug"]}/"><span>← Previous</span><strong>{html.escape(prev["title"])}</strong></a>' if prev else '<span></span>') + (f'<a href="{base}docs/{nxt["slug"]}/"><span>Next →</span><strong>{html.escape(nxt["title"])}</strong></a>' if nxt else '<span></span>') + '</div>'
        main = (site_header(base, True) + '<div class="docs-layout"><button type="button" class="mobile-docs-toggle" data-docs-menu aria-expanded="false">Browse documentation <span>☰</span></button>'
            + f'<aside class="docs-sidebar" id="docs-sidebar" aria-label="Documentation navigation"><div class="sidebar-head">Documentation <span>{len(docs)} guides</span></div>{pages_sidebar(docs,doc["slug"],base)}</aside>'
            + f'<main id="main" class="docs-article"><div class="doc-breadcrumb"><a href="{base}docs/overview/">Documentation</a><span>/</span><span>{html.escape(doc["category"])}</span></div>'
            + f'<div class="doc-heading"><p class="eyebrow">{html.escape(doc["category"])}</p><h1>{html.escape(doc["title"])}</h1><p>{html.escape(doc["description"])}</p></div>'
            + f'<article class="prose" id="doc-content">{rendered}</article>{pager}<div class="source-link"><a href="{GITHUB+quote(tracked_source,safe="/")}" target="_blank" rel="noopener noreferrer">View source on GitHub ↗</a></div></main>'
            + f'<aside class="docs-toc" aria-label="On this page"><div class="toc-title">On this page</div>{toc or "<p>No subsections</p>"}</aside></div>' + footer(base) + search_dialog(base))
        dest = out / 'docs' / doc['slug'] / 'index.html'
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(template(base, doc['title'], doc['description'], URL+'docs/'+doc['slug']+'/', main, 'docs-page'), encoding='utf-8')
        search_index.append({'title':doc['title'],'category':doc['category'],'description':doc['description'],'url':base+'docs/'+doc['slug']+'/', 'content': re.sub(r'\s+', ' ', re.sub(r'```[\s\S]*?```',' ',raw))[:24000]})
        inventory.append({'source':doc['source'],'url':base+'docs/'+doc['slug']+'/', 'title':doc['title'],'category':doc['category'],'visibility':'public','imported':True,'headings':len(renderer.headings),'notes':renderer.unsupported})
    home = (templates_dir / 'index.html').read_text(encoding='utf-8').replace('{{BASE}}', base).replace('{{DOCS_COUNT}}', str(len(docs)))
    home = home.replace('<!-- SITE-HEADER -->',site_header(base)).replace('<!-- SITE-FOOTER -->',footer(base)).replace('<!-- SITE-SEARCH -->',search_dialog(base))
    (out / 'index.html').write_text(template(base,'AGYOS by Krish Ujeniya (krishujeniya) — Autonomous Cognitive Operating System','AGYOS by Krish Ujeniya (krishujeniya): 6-layer hierarchical agent operating system, 104 enterprise roles across 5 pods, and 2,289 TOON engineering skills.', URL, home, 'home-page'),encoding='utf-8')
    (out / 'docs/index.html').write_text('<!doctype html><meta http-equiv="refresh" content="0;url='+base+'docs/overview/"><a href="'+base+'docs/overview/">Open documentation</a>',encoding='utf-8')
    (out / 'search-index.json').write_text(json.dumps(search_index,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    (out / 'content-inventory.json').write_text(json.dumps({'published':inventory,'excluded':config['exclude'],'policy':'Explicit allowlist'},indent=2),encoding='utf-8')
    sitemap_entries = [URL, URL+'catalog/'] + [URL+'docs/'+doc['slug']+'/' for doc in docs]
    (out / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url>\n    <loc>{html.escape(u)}</loc>\n    <lastmod>2026-11-26</lastmod>\n  </url>\n' for u in sitemap_entries)+'</urlset>\n',encoding='utf-8')
    (out / 'robots.txt').write_text('User-agent: *\nAllow: /\n\nUser-agent: OAI-SearchBot\nAllow: /\n\nUser-agent: GPTBot\nAllow: /\n\nUser-agent: ChatGPT-User\nAllow: /\n\nUser-agent: Claude-SearchBot\nAllow: /\n\nUser-agent: Claude-User\nAllow: /\n\nUser-agent: ClaudeBot\nAllow: /\n\nUser-agent: PerplexityBot\nAllow: /\n\nUser-agent: Google-Extended\nAllow: /\n\nUser-agent: Applebot-Extended\nAllow: /\n\nSitemap: '+URL+'sitemap.xml\nLlms-txt: '+URL+'llms.txt\n',encoding='utf-8')
    if out != frontend_dir:
        for llms_file in ('llms.txt', 'llms-full.txt'):
            src_llms = frontend_dir / llms_file
            if src_llms.exists():
                shutil.copy2(src_llms, out / llms_file)
    (out / '.nojekyll').touch()
    return {'pages':len(docs),'source_paths':[d['source'] for d in docs],'destination':str(out)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',default='frontend')
    parser.add_argument('--base',default='/AGYOS/')
    args = parser.parse_args()
    base = '/' + args.base.strip('/') + '/' if args.base.strip('/') else '/'
    out = Path(args.out).resolve()
    if out == ROOT or out == ROOT / 'docs' or out == ROOT / 'plugins':
        raise ValueError('Do not overwrite source directories')
    if out == ROOT / 'frontend':
        for subdir in ('docs', 'catalog', 'assets'):
            target = out / subdir
            if target.exists():
                shutil.rmtree(target)
        for gen_file in ('index.html', 'search-index.json', 'content-inventory.json', 'sitemap.xml', 'robots.txt', '.nojekyll'):
            target = out / gen_file
            if target.exists():
                target.unlink()
    elif out.exists():
        shutil.rmtree(out)
    print(json.dumps(build(out,base),indent=2))


if __name__ == '__main__':
    main()
