#!/usr/bin/env python3
"""Generate Integrity Technical Monograph SVG assets for evidence-gate.

Follows the unified Integrity Technical Monograph design system:
- GitHub-native surfaces (#0d1117 dark / #ffffff light)
- Verified Emerald signature accent (#3fb950 dark / #1a7f37 light)
- Concentric border radii (16 -> 12 -> 6)
- Zero eyebrows, zero one-sided accent bars, zero macOS traffic-light dots
- Strict GitHub CSP safety (no external fonts, @import, scripts, or remote URLs)
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

OUT_DIR = Path(__file__).resolve().parent

FONT_SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif'
FONT_MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'

THEMES = {
    "dark": {
        "bg_canvas": "#0d1117",
        "bg_surface": "#161b22",
        "bg_elevated": "#1c2128",
        "bg_inset": "#0d1117",
        "border": "#30363d",
        "border_strong": "#484f58",
        "text_primary": "#f0f6fc",
        "text_secondary": "#9198a1",
        "text_muted": "#6e7681",
        "grid_dot": "#21262d",
        "grid_opacity": "0.45",
        "accent": "#3fb950",
        "accent_fill": "rgba(63,185,80,0.12)",
        "accent_border": "rgba(63,185,80,0.38)",
        "block": "#f85149",
        "block_fill": "rgba(248,81,73,0.12)",
        "block_border": "rgba(248,81,73,0.35)",
    },
    "light": {
        "bg_canvas": "#ffffff",
        "bg_surface": "#f6f8fa",
        "bg_elevated": "#ffffff",
        "bg_inset": "#f6f8fa",
        "border": "#d0d7de",
        "border_strong": "#afb8c1",
        "text_primary": "#1f2328",
        "text_secondary": "#59636e",
        "text_muted": "#6e7781",
        "grid_dot": "#e6ebf1",
        "grid_opacity": "0.65",
        "accent": "#1a7f37",
        "accent_fill": "#dafbe1",
        "accent_border": "#82e596",
        "block": "#cf222e",
        "block_fill": "#ffebe9",
        "block_border": "#ffaba8",
    },
}


def pill(
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    fill: str,
    stroke: str,
    text_fill: str,
    font_size: float = 11.5,
    font_weight: int = 600,
) -> str:
    cx = x + w / 2
    cy = y + h / 2 + font_size * 0.35
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>\n'
        f'<text x="{cx:.1f}" y="{cy:.1f}" text-anchor="middle" '
        f'font-family="{FONT_MONO}" font-size="{font_size}" '
        f'font-weight="{font_weight}" fill="{text_fill}">{escape(text)}</text>'
    )


def hash_seal_icon(x: float, y: float, size: float, t: dict[str, str], rx: int = 12) -> str:
    """Crisp 1.5px-stroke emerald hash-seal vector mark."""
    cx = x + size / 2
    cy = y + size / 2
    s = size / 48.0
    return f'''<g>
    <rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{rx}" fill="{t['accent_fill']}" stroke="{t['accent_border']}" stroke-width="1"/>
    <g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})" fill="none" stroke="{t['accent']}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
      <polygon points="0,-14 12,-7 12,7 0,14 -12,7 -12,-7"/>
      <path d="M -5 0.5 L -1.5 4 L 6 -4"/>
    </g>
  </g>'''


def build_hero(mode: str) -> str:
    t = THEMES[mode]
    uid = f"eg-hero-{mode}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 400" role="img" aria-labelledby="{uid}-title {uid}-desc">
  <title id="{uid}-title">evidence-gate — SHA-256 Digest-Bound Test Cache and Anti-Loop Monitor Gate</title>
  <desc id="{uid}-desc">Hero visual showing evidence-gate v0.1.1 install command and side-by-side Cold-Run versus Cached-Pass (0.04s) and Anti-Loop Monitor FSM verdict proof.</desc>
  <defs>
    <pattern id="{uid}-dots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{t['grid_dot']}" opacity="{t['grid_opacity']}"/>
    </pattern>
  </defs>

  <!-- Outer Monograph Frame (rx=16) -->
  <rect x="0.5" y="0.5" width="1159" height="399" rx="16" fill="{t['bg_canvas']}" stroke="{t['border']}" stroke-width="1"/>
  <rect x="1" y="1" width="1158" height="398" rx="15" fill="url(#{uid}-dots)"/>

  <!-- LEFT EDITORIAL COLUMN -->
  {hash_seal_icon(36, 48, 52, t, rx=12)}
  <text x="106" y="75" font-family='{FONT_SANS}' font-size="28" font-weight="700" letter-spacing="-0.02em" fill="{t['text_primary']}">evidence-gate</text>
  {pill(304, 54, 68, 24, "v0.1.1", t['accent_fill'], t['accent_border'], t['accent'], 11.5, 700)}
  <text x="106" y="96" font-family='{FONT_MONO}' font-size="12" fill="{t['text_muted']}">PyPI: integrity-evidence-gate</text>

  <text x="36" y="142" font-family='{FONT_SANS}' font-size="15.5" font-weight="400" fill="{t['text_secondary']}">SHA-256 digest-bound test execution ledger &amp; anti-loop</text>
  <text x="36" y="166" font-family='{FONT_SANS}' font-size="15.5" font-weight="400" fill="{t['text_secondary']}">monitor gate — zero wasted re-runs on unchanged trees.</text>

  <!-- Install Command Box (rx=12) -->
  <rect x="36" y="198" width="516" height="54" rx="12" fill="{t['bg_surface']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="56" y="229" font-family='{FONT_MONO}' font-size="13.5" fill="{t['text_muted']}">$ <tspan fill="{t['text_primary']}" font-weight="700">pip install integrity-evidence-gate</tspan></text>
  {pill(452, 213, 84, 24, "0 deps", t['accent_fill'], t['accent_border'], t['accent'], 11.5, 700)}

  <!-- Clean Mechanical Spec Rows (no 4-card AI slop) -->
  <g font-family='{FONT_MONO}' font-size="12" fill="{t['text_secondary']}">
    <text x="36" y="286"><tspan fill="{t['accent']}" font-weight="700">✓</tspan> Python 3.10+ stdlib · <tspan fill="{t['text_primary']}">shell=False</tspan> always · 35 tests</text>
    <text x="36" y="310"><tspan fill="{t['accent']}" font-weight="700">✓</tspan> Atomic <tspan fill="{t['text_primary']}">O_CREAT|O_EXCL</tspan> lease (<tspan fill="{t['text_primary']}">exit 75</tspan> on duplicate run)</text>
    <text x="36" y="334"><tspan fill="{t['accent']}" font-weight="700">✓</tspan> Failed runs never cache · 1-byte diff invalidates key</text>
  </g>

  <!-- RIGHT VERDICT PROOF PANEL (rx=12, NO macOS dots, NO eyebrows) -->
  <rect x="580" y="28" width="552" height="344" rx="12" fill="{t['bg_surface']}" stroke="{t['border']}" stroke-width="1"/>
  <path d="M 580 40 Q 580 28 592 28 L 1120 28 Q 1132 28 1132 40 L 1132 64 L 580 64 Z" fill="{t['bg_elevated']}"/>
  <line x1="580" y1="64" x2="1132" y2="64" stroke="{t['border']}" stroke-width="1"/>

  <text x="600" y="50" font-family='{FONT_MONO}' font-size="12" font-weight="600" fill="{t['text_primary']}">evidence-gate run -- pytest</text>
  {pill(994, 35, 120, 22, "SHA-256 bound", t['accent_fill'], t['accent_border'], t['accent'], 11.5, 600)}

  <!-- Side-by-side Cold Run vs Cached Pass (rx=6) -->
  <!-- Cold Run -->
  <rect x="600" y="80" width="248" height="132" rx="6" fill="{t['bg_elevated']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="616" y="104" font-family='{FONT_SANS}' font-size="14" font-weight="600" fill="{t['text_primary']}">Cold Run</text>
  {pill(748, 88, 86, 22, "EXECUTED", t['bg_inset'], t['border'], t['text_secondary'], 11, 700)}
  <line x1="616" y1="118" x2="832" y2="118" stroke="{t['border']}" stroke-width="1"/>
  <g font-family='{FONT_MONO}' font-size="12" fill="{t['text_secondary']}">
    <text x="616" y="140">command_calls = <tspan fill="{t['text_primary']}" font-weight="700">1</tspan></text>
    <text x="616" y="162">duration      = <tspan fill="{t['text_primary']}" font-weight="700">7.203s</tspan></text>
    <text x="616" y="184">digest key    = <tspan fill="{t['text_muted']}">8250334f</tspan></text>
    <text x="616" y="202" font-size="11.5" fill="{t['text_muted']}">Records PASS in ledger.jsonl</text>
  </g>

  <!-- Cached Pass -->
  <rect x="864" y="80" width="248" height="132" rx="6" fill="{t['accent_fill']}" stroke="{t['accent_border']}" stroke-width="1"/>
  <text x="880" y="104" font-family='{FONT_SANS}' font-size="14" font-weight="600" fill="{t['accent']}">Cached Pass</text>
  {pill(978, 88, 120, 22, "SKIP_CACHED_PASS", t['bg_elevated'], t['accent_border'], t['accent'], 10.5, 700)}
  <line x1="880" y1="118" x2="1096" y2="118" stroke="{t['accent_border']}" stroke-width="1"/>
  <g font-family='{FONT_MONO}' font-size="12" fill="{t['text_secondary']}">
    <text x="880" y="140">command_calls = <tspan fill="{t['accent']}" font-weight="700">0</tspan></text>
    <text x="880" y="162">duration      = <tspan fill="{t['accent']}" font-weight="700">0.04s</tspan></text>
    <text x="880" y="184">digest key    = <tspan fill="{t['text_primary']}">8250334f</tspan></text>
    <text x="880" y="202" font-size="11.5" fill="{t['accent']}">Zero re-execution on same tree</text>
  </g>

  <!-- Loop-Breaker Verdict Strip (rx=6) -->
  <rect x="600" y="226" width="512" height="126" rx="6" fill="{t['bg_elevated']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="616" y="250" font-family='{FONT_SANS}' font-size="14" font-weight="600" fill="{t['text_primary']}">Anti-Loop Monitor FSM</text>
  <text x="794" y="250" font-family='{FONT_MONO}' font-size="12" fill="{t['text_muted']}">evidence-gate observe</text>
  <line x1="616" y1="262" x2="1096" y2="262" stroke="{t['border']}" stroke-width="1"/>

  {pill(616, 276, 132, 26, "SKIP_TOO_SOON", t['bg_inset'], t['border'], t['text_secondary'], 11.5, 600)}
  {pill(758, 276, 144, 26, "STOP_UNCHANGED", t['accent_fill'], t['accent_border'], t['accent'], 11.5, 700)}
  {pill(912, 276, 132, 26, "STOP_DEADLINE", t['bg_inset'], t['border'], t['text_secondary'], 11.5, 600)}

  <text x="616" y="324" font-family='{FONT_SANS}' font-size="12.5" fill="{t['text_secondary']}">Caps polling rate, stops after <tspan font-family='{FONT_MONO}' font-size="12" fill="{t['text_primary']}">--max-unchanged</tspan> identical samples,</text>
  <text x="616" y="342" font-family='{FONT_SANS}' font-size="12.5" fill="{t['text_secondary']}">and halts cleanly at <tspan font-family='{FONT_MONO}' font-size="12" fill="{t['text_primary']}">--deadline-utc</tspan> (<tspan font-family='{FONT_MONO}' font-size="12" fill="{t['text_primary']}">exit 0</tspan>).</text>
</svg>
'''


def build_architecture(mode: str) -> str:
    t = THEMES[mode]
    uid = f"eg-arch-{mode}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 520" role="img" aria-labelledby="{uid}-title {uid}-desc">
  <title id="{uid}-title">evidence-gate Architecture — SHA-256 Digest Cache and Anti-Loop Monitor FSM</title>
  <desc id="{uid}-desc">Architecture diagram showing SHA-256 Digest Keying, Atomic FileLease and Append-Only JSONL Ledger Gate, Safe Subprocess Execution, Anti-Loop Monitor FSM, and Evidence Ladder E0-E4.</desc>
  <defs>
    <pattern id="{uid}-dots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{t['grid_dot']}" opacity="{t['grid_opacity']}"/>
    </pattern>
    <marker id="{uid}-arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{t['border_strong']}"/>
    </marker>
    <marker id="{uid}-arrow-accent" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{t['accent']}"/>
    </marker>
  </defs>

  <!-- Outer Monograph Frame (rx=16) -->
  <rect x="0.5" y="0.5" width="1159" height="519" rx="16" fill="{t['bg_canvas']}" stroke="{t['border']}" stroke-width="1"/>
  <rect x="1" y="1" width="1158" height="518" rx="15" fill="url(#{uid}-dots)"/>

  <!-- Header (No eyebrow) -->
  {hash_seal_icon(28, 26, 38, t, rx=8)}
  <text x="80" y="45" font-family='{FONT_SANS}' font-size="21" font-weight="700" letter-spacing="-0.02em" fill="{t['text_primary']}">evidence-gate — Digest Cache &amp; Anti-Loop Monitor Architecture</text>
  <text x="80" y="66" font-family='{FONT_SANS}' font-size="13.5" fill="{t['text_secondary']}">Deterministic SHA-256 PASS reuse, atomic O_CREAT | O_EXCL file leasing, and bounded monitor polling.</text>
  {pill(934, 30, 198, 26, "0 deps · shell=False · v0.1.1", t['bg_surface'], t['border'], t['text_secondary'], 11.5, 600)}

  <!-- TOP PLANE: 3 Spacious Pipeline Cards (y=90..286, h=196, rx=12) -->

  <!-- Card 1: SHA-256 Digest & Env Key -->
  <rect x="28" y="90" width="336" height="196" rx="12" fill="{t['bg_surface']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="48" y="118" font-family='{FONT_SANS}' font-size="15" font-weight="600" fill="{t['text_primary']}">1. SHA-256 Digest &amp; Env Key</text>
  <line x1="48" y1="132" x2="344" y2="132" stroke="{t['border']}" stroke-width="1"/>
  <g font-family='{FONT_SANS}' font-size="12.5" fill="{t['text_secondary']}">
    <text x="48" y="157"><tspan font-weight="600" fill="{t['text_primary']}">Artifacts:</tspan> symlink-safe file/dir SHA-256</text>
    <text x="48" y="181"><tspan font-weight="600" fill="{t['text_primary']}">Context:</tspan> OS, Python version, cwd, argv</text>
    <text x="48" y="205"><tspan font-weight="600" fill="{t['text_primary']}">Ignores:</tspan> <tspan font-family='{FONT_MONO}' font-size="12">.git · __pycache__ · node_modules</tspan></text>
    <text x="48" y="229"><tspan font-weight="600" fill="{t['text_primary']}">Freshness:</tspan> <tspan font-family='{FONT_MONO}' font-size="12">artifact</tspan> · <tspan font-family='{FONT_MONO}' font-size="12">ttl</tspan> · <tspan font-family='{FONT_MONO}' font-size="12">volatile</tspan></text>
  </g>
  {pill(48, 246, 296, 26, "1-byte artifact diff -> instant cache miss", t['bg_inset'], t['border'], t['text_muted'], 11.5, 500)}

  <!-- Arrow 1 -> 2 -->
  <line x1="364" y1="188" x2="398" y2="188" stroke="{t['accent']}" stroke-width="1.5" marker-end="url(#{uid}-arrow-accent)"/>

  <!-- Card 2: Atomic Lease & Ledger Gate -->
  <rect x="404" y="90" width="352" height="196" rx="12" fill="{t['bg_surface']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="424" y="118" font-family='{FONT_SANS}' font-size="15" font-weight="600" fill="{t['text_primary']}">2. Atomic Lease &amp; Ledger Gate</text>
  <line x1="424" y1="132" x2="736" y2="132" stroke="{t['border']}" stroke-width="1"/>
  <g font-family='{FONT_SANS}' font-size="12.5" fill="{t['text_secondary']}">
    <text x="424" y="157"><tspan font-weight="600" fill="{t['text_primary']}">FileLease:</tspan> <tspan font-family='{FONT_MONO}' font-size="12">O_CREAT | O_EXCL</tspan> (<tspan font-family='{FONT_MONO}' font-size="12" fill="{t['block']}">exit 75</tspan> busy)</text>
    <text x="424" y="181"><tspan font-weight="600" fill="{t['text_primary']}">Ledger:</tspan> append-only <tspan font-family='{FONT_MONO}' font-size="12">ledger.jsonl</tspan> (<tspan font-family='{FONT_MONO}' font-size="12">0o600</tspan>)</text>
    <text x="424" y="205"><tspan font-weight="600" fill="{t['text_primary']}">Cache Hit:</tspan> <tspan font-family='{FONT_MONO}' font-size="12" fill="{t['accent']}">SKIP_CACHED_PASS</tspan> (0 calls)</text>
    <text x="424" y="229"><tspan font-weight="600" fill="{t['text_primary']}">Atomicity:</tspan> stale-lock reclaim + <tspan font-family='{FONT_MONO}' font-size="12">os.replace</tspan></text>
  </g>
  {pill(424, 246, 312, 26, "PASS hit -> exit 0 in ~0.04s (0 calls)", t['accent_fill'], t['accent_border'], t['accent'], 11.5, 700)}

  <!-- Arrow 2 -> 3 -->
  <line x1="756" y1="188" x2="790" y2="188" stroke="{t['border_strong']}" stroke-width="1.5" marker-end="url(#{uid}-arrow)"/>

  <!-- Card 3: Safe Subprocess & Audit -->
  <rect x="796" y="90" width="336" height="196" rx="12" fill="{t['bg_surface']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="816" y="118" font-family='{FONT_SANS}' font-size="15" font-weight="600" fill="{t['text_primary']}">3. Safe Subprocess &amp; Audit</text>
  <line x1="816" y1="132" x2="1112" y2="132" stroke="{t['border']}" stroke-width="1"/>
  <g font-family='{FONT_SANS}' font-size="12.5" fill="{t['text_secondary']}">
    <text x="816" y="157"><tspan font-weight="600" fill="{t['text_primary']}">Exec:</tspan> <tspan font-family='{FONT_MONO}' font-size="12">subprocess.run(..., shell=False)</tspan></text>
    <text x="816" y="181"><tspan font-weight="600" fill="{t['text_primary']}">On PASS:</tspan> record SHA-256 PASS receipt</text>
    <text x="816" y="205"><tspan font-weight="600" fill="{t['text_primary']}">On FAIL:</tspan> never cached · prints <tspan font-family='{FONT_MONO}' font-size="12">failure_tail</tspan></text>
    <text x="816" y="229"><tspan font-weight="600" fill="{t['text_primary']}">Override:</tspan> <tspan font-family='{FONT_MONO}' font-size="12">--force</tspan> requires <tspan font-family='{FONT_MONO}' font-size="12">--force-reason</tspan></text>
  </g>
  {pill(816, 246, 296, 26, "Zero shell injection · full audit trail", t['bg_inset'], t['border'], t['text_muted'], 11.5, 500)}

  <!-- BOTTOM PLANE: 2 Spacious Cards (y=312..494, h=182, rx=12) -->

  <!-- Bottom Left: Anti-Loop Monitor FSM -->
  <rect x="28" y="312" width="540" height="182" rx="12" fill="{t['bg_surface']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="48" y="340" font-family='{FONT_SANS}' font-size="15" font-weight="600" fill="{t['text_primary']}">Anti-Loop Monitor FSM</text>
  {pill(386, 322, 162, 24, "evidence-gate observe", t['bg_elevated'], t['border'], t['text_secondary'], 11.5, 600)}
  <line x1="48" y1="354" x2="548" y2="354" stroke="{t['border']}" stroke-width="1"/>

  <!-- Clean 3-state flow pills -->
  {pill(48, 370, 146, 28, "SKIP_TOO_SOON", t['bg_elevated'], t['border'], t['text_secondary'], 11.5, 600)}
  <line x1="194" y1="384" x2="216" y2="384" stroke="{t['border_strong']}" stroke-width="1.5" marker-end="url(#{uid}-arrow)"/>
  {pill(222, 370, 152, 28, "STOP_UNCHANGED", t['accent_fill'], t['accent_border'], t['accent'], 11.5, 700)}
  <line x1="374" y1="384" x2="396" y2="384" stroke="{t['border_strong']}" stroke-width="1.5" marker-end="url(#{uid}-arrow)"/>
  {pill(402, 370, 146, 28, "STOP_DEADLINE", t['bg_elevated'], t['border'], t['text_secondary'], 11.5, 600)}

  <g font-family='{FONT_SANS}' font-size="12.5" fill="{t['text_secondary']}">
    <text x="48" y="424">Enforces <tspan font-family='{FONT_MONO}' font-size="12" fill="{t['text_primary']}">--min-interval-seconds</tspan>, <tspan font-family='{FONT_MONO}' font-size="12" fill="{t['text_primary']}">--max-unchanged</tspan>, and <tspan font-family='{FONT_MONO}' font-size="12" fill="{t['text_primary']}">--deadline-utc</tspan>.</text>
    <text x="48" y="448">Breaks tight CI/deploy polling loops deterministically before agents burn context.</text>
    <text x="48" y="472" font-family='{FONT_MONO}' font-size="12" fill="{t['text_muted']}">State persisted atomically under ~/.evidence-gate (0o700 / 0o600)</text>
  </g>

  <!-- Bottom Right: Evidence Ladder & Exit Contract -->
  <rect x="592" y="312" width="540" height="182" rx="12" fill="{t['bg_surface']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="612" y="340" font-family='{FONT_SANS}' font-size="15" font-weight="600" fill="{t['text_primary']}">Evidence Ladder (E0–E4) &amp; Exit Contract</text>
  {pill(1018, 322, 94, 24, "35 tests", t['accent_fill'], t['accent_border'], t['accent'], 11.5, 700)}
  <line x1="612" y1="354" x2="1112" y2="354" stroke="{t['border']}" stroke-width="1"/>

  <!-- Ladder strip (rx=6) -->
  <rect x="612" y="368" width="500" height="44" rx="6" fill="{t['bg_elevated']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="628" y="395" font-family='{FONT_MONO}' font-size="12" fill="{t['text_primary']}"><tspan fill="{t['accent']}" font-weight="700">E0</tspan> static  ·  <tspan fill="{t['accent']}" font-weight="700">E1</tspan> targeted  ·  <tspan fill="{t['accent']}" font-weight="700">E2</tspan> impacted  ·  <tspan fill="{t['accent']}" font-weight="700">E3</tspan> smoke  ·  <tspan fill="{t['accent']}" font-weight="700">E4</tspan> full</text>

  <!-- Exit codes -->
  <g font-family='{FONT_MONO}' font-size="12" fill="{t['text_secondary']}">
    <text x="612" y="438"><tspan fill="{t['accent']}" font-weight="700">exit 0 </tspan>  PASS · SKIP_CACHED_PASS · SKIP_TOO_SOON · STOP_*</text>
    <text x="612" y="460"><tspan fill="{t['block']}" font-weight="700">exit 2 </tspan>  PolicyError (missing artifact, --force without reason)</text>
    <text x="612" y="482"><tspan fill="{t['block']}" font-weight="700">exit 75</tspan>  BusyError (SKIP_BUSY — active FileLease held)</text>
  </g>
</svg>
'''


def build_demo(mode: str) -> str:
    t = THEMES[mode]
    uid = f"eg-demo-{mode}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 376" role="img" aria-labelledby="{uid}-title {uid}-desc">
  <title id="{uid}-title">evidence-gate Live CLI Capture — Cold Run, Cached Pass Hit, and Status</title>
  <desc id="{uid}-desc">Swiss terminal capture showing cold EXECUTED run, warm SKIP_CACHED_PASS reuse with 0 command calls, and evidence-gate status.</desc>
  <defs>
    <pattern id="{uid}-dots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{t['grid_dot']}" opacity="{t['grid_opacity']}"/>
    </pattern>
  </defs>

  <!-- Outer Monograph Frame (rx=16) -->
  <rect x="0.5" y="0.5" width="1159" height="375" rx="16" fill="{t['bg_canvas']}" stroke="{t['border']}" stroke-width="1"/>
  <rect x="1" y="1" width="1158" height="374" rx="15" fill="url(#{uid}-dots)"/>

  <!-- Swiss Terminal Frame (rx=12, NO macOS traffic lights) -->
  <rect x="20" y="20" width="1120" height="336" rx="12" fill="{t['bg_surface']}" stroke="{t['border']}" stroke-width="1"/>
  <path d="M 20 32 Q 20 20 32 20 L 1128 20 Q 1140 20 1140 32 L 1140 56 L 20 56 Z" fill="{t['bg_elevated']}"/>
  <line x1="20" y1="56" x2="1140" y2="56" stroke="{t['border']}" stroke-width="1"/>

  <path d="M 38 33 L 44 38 L 38 43 M 47 43 L 54 43" fill="none" stroke="{t['accent']}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
  <text x="64" y="42" font-family='{FONT_MONO}' font-size="12" font-weight="600" fill="{t['text_primary']}">evidence-gate — verified CLI capture</text>
  <text x="352" y="42" font-family='{FONT_MONO}' font-size="12" fill="{t['text_muted']}">Python 3.10+ stdlib · shell=False</text>
  {pill(974, 27, 150, 22, "v0.1.1 · 35 tests", t['bg_inset'], t['border'], t['text_secondary'], 11.5, 600)}

  <!-- Terminal Body (12.5px mono, 22px line height) -->
  <g font-family='{FONT_MONO}' font-size="12.5">
    <!-- Step 1: Cold Run -->
    <text x="40" y="86" fill="{t['text_muted']}"># 1. Cold run: executes suite once and records SHA-256 PASS digest</text>
    <text x="40" y="108" fill="{t['text_muted']}">$ <tspan fill="{t['text_primary']}" font-weight="700">evidence-gate run --kind targeted --suite-id core-unit --artifact evidence_gate/core.py -- pytest</tspan></text>
    <text x="40" y="130" fill="{t['text_secondary']}">evidence decision=<tspan fill="{t['text_primary']}" font-weight="700">EXECUTED</tspan> status=<tspan fill="{t['accent']}">pass</tspan> command_calls=1 duration=7.203s key=8250334fe04e</text>
    {pill(1012, 112, 108, 24, "EXECUTED", t['bg_elevated'], t['border'], t['text_secondary'], 11.5, 700)}

    <line x1="40" y1="150" x2="1120" y2="150" stroke="{t['border']}" stroke-width="1" stroke-dasharray="4 4"/>

    <!-- Step 2: Immediate Warm Repeat -->
    <text x="40" y="176" fill="{t['text_muted']}"># 2. Immediate repeat (unchanged artifact): instant PASS cache hit, 0 command calls</text>
    <text x="40" y="198" fill="{t['text_muted']}">$ <tspan fill="{t['text_primary']}" font-weight="700">evidence-gate run --kind targeted --suite-id core-unit --artifact evidence_gate/core.py -- pytest</tspan></text>
    <text x="40" y="220" fill="{t['accent']}" font-weight="700">evidence decision=SKIP_CACHED_PASS status=pass command_calls=0 duration=0.04s key=8250334fe04e</text>
    {pill(1012, 202, 108, 24, "0.04s HIT", t['accent_fill'], t['accent_border'], t['accent'], 11.5, 700)}

    <line x1="40" y1="240" x2="1120" y2="240" stroke="{t['border']}" stroke-width="1" stroke-dasharray="4 4"/>

    <!-- Step 3: Ledger Status -->
    <text x="40" y="266" fill="{t['text_muted']}"># 3. Inspect local append-only ledger</text>
    <text x="40" y="288" fill="{t['text_muted']}">$ <tspan fill="{t['text_primary']}" font-weight="700">evidence-gate status</tspan></text>
    <text x="40" y="310" fill="{t['text_secondary']}">Ledger:     <tspan fill="{t['text_primary']}">~/.evidence-gate/ledger.jsonl</tspan> (2 entries, 1 recorded PASS)</text>
    <text x="40" y="332" fill="{t['text_secondary']}">Quickstart: <tspan fill="{t['text_primary']}">evidence-gate run -- pytest</tspan></text>
    {pill(1012, 304, 108, 24, "LEDGER OK", t['accent_fill'], t['accent_border'], t['accent'], 11.5, 700)}
  </g>
</svg>
'''


def build_banner(mode: str) -> str:
    t = THEMES[mode]
    uid = f"eg-banner-{mode}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 180" role="img" aria-labelledby="{uid}-title {uid}-desc">
  <title id="{uid}-title">evidence-gate — SHA-256 Digest-Bound Test Cache and Anti-Loop Monitor Gate</title>
  <desc id="{uid}-desc">Integrity Technical Monograph masthead for evidence-gate v0.1.1.</desc>
  <defs>
    <pattern id="{uid}-dots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{t['grid_dot']}" opacity="{t['grid_opacity']}"/>
    </pattern>
  </defs>

  <rect x="0.5" y="0.5" width="1159" height="179" rx="16" fill="{t['bg_canvas']}" stroke="{t['border']}" stroke-width="1"/>
  <rect x="1" y="1" width="1158" height="178" rx="15" fill="url(#{uid}-dots)"/>

  {hash_seal_icon(32, 42, 52, t, rx=12)}

  <text x="102" y="68" font-family='{FONT_SANS}' font-size="26" font-weight="700" letter-spacing="-0.02em" fill="{t['text_primary']}">evidence-gate</text>
  {pill(288, 47, 68, 24, "v0.1.1", t['accent_fill'], t['accent_border'], t['accent'], 11.5, 700)}
  <text x="102" y="96" font-family='{FONT_SANS}' font-size="14" fill="{t['text_secondary']}">SHA-256 digest-bound test execution ledger &amp; anti-loop monitor gate.</text>
  {pill(102, 114, 314, 28, "$ pipx install integrity-evidence-gate", t['bg_surface'], t['border'], t['text_primary'], 12, 600)}

  <!-- Right Spec Card (rx=12) -->
  <rect x="720" y="30" width="408" height="120" rx="12" fill="{t['bg_surface']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="742" y="58" font-family='{FONT_MONO}' font-size="12" font-weight="600" fill="{t['accent']}">CACHE</text>
  <text x="822" y="58" font-family='{FONT_SANS}' font-size="13" fill="{t['text_primary']}">SHA-256 PASS reuse (0.04s, 0 calls)</text>
  <line x1="742" y1="74" x2="1106" y2="74" stroke="{t['border']}" stroke-width="1"/>
  <text x="742" y="98" font-family='{FONT_MONO}' font-size="12" font-weight="600" fill="{t['accent']}">MONITOR</text>
  <text x="822" y="98" font-family='{FONT_SANS}' font-size="13" fill="{t['text_primary']}">Anti-loop FSM + O_CREAT|O_EXCL lease</text>
  <text x="742" y="130" font-family='{FONT_MONO}' font-size="11.5" fill="{t['text_muted']}">Python 3.10+ stdlib · 0 deps · shell=False · 35 tests</text>
</svg>
'''


def build_badge(label: str, value: str, value_color: str, value_bg: str) -> str:
    label_w = max(54, int(len(label) * 6.8) + 20)
    value_w = max(46, int(len(value) * 6.8) + 20)
    total_w = label_w + value_w
    lx = label_w / 2
    vx = label_w + value_w / 2
    cid = "r-" + "".join(ch for ch in label.lower() if ch.isalnum())
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="24" viewBox="0 0 {total_w} 24" role="img" aria-label="{escape(label)}: {escape(value)}">
  <title>{escape(label)}: {escape(value)}</title>
  <clipPath id="{cid}"><rect width="{total_w}" height="24" rx="6" fill="#fff"/></clipPath>
  <g clip-path="url(#{cid})">
    <rect width="{label_w}" height="24" fill="#161b22"/>
    <rect x="{label_w}" width="{value_w}" height="24" fill="{value_bg}"/>
    <line x1="{label_w}" y1="0" x2="{label_w}" y2="24" stroke="#30363d" stroke-width="1"/>
  </g>
  <rect x="0.5" y="0.5" width="{total_w - 1}" height="23" rx="5.5" fill="none" stroke="#30363d" stroke-width="1"/>
  <g font-family='{FONT_SANS}' font-size="11.5" font-weight="600" text-anchor="middle">
    <text x="{lx:.1f}" y="16" fill="#9198a1">{escape(label)}</text>
    <text x="{vx:.1f}" y="16" fill="{value_color}">{escape(value)}</text>
  </g>
</svg>
'''


def main() -> None:
    for mode in ("dark", "light"):
        (OUT_DIR / f"hero-{mode}.svg").write_text(build_hero(mode), encoding="utf-8")
        (OUT_DIR / f"architecture-{mode}.svg").write_text(build_architecture(mode), encoding="utf-8")
        (OUT_DIR / f"demo-{mode}.svg").write_text(build_demo(mode), encoding="utf-8")
        (OUT_DIR / f"banner-{mode}.svg").write_text(build_banner(mode), encoding="utf-8")

    badges = {
        "badge-python.svg": ("python", "3.10+", "#f0f6fc", "#0d1117"),
        "badge-deps.svg": ("deps", "0 (stdlib)", "#3fb950", "#0f1e16"),
        "badge-tests.svg": ("tests", "35 tests", "#3fb950", "#0f1e16"),
        "badge-platforms.svg": ("platforms", "Win · Linux · macOS", "#f0f6fc", "#0d1117"),
        "badge-license.svg": ("license", "MIT", "#f0f6fc", "#0d1117"),
    }
    for filename, (label, val, col, bg) in badges.items():
        (OUT_DIR / filename).write_text(build_badge(label, val, col, bg), encoding="utf-8")

    print(f"Generated Monograph SVGs in {OUT_DIR}")


if __name__ == "__main__":
    main()
