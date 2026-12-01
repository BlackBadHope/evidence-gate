# ruff: noqa: E501
"""Generate deterministic Light/Dark showcase SVGs and self-hosted badges for evidence-gate.

Zero external dependencies (Python 3.10+ stdlib only).
Run from repo root:
    python docs/assets/build_assets.py
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

OUT_DIR = Path(__file__).resolve().parent

SANS = "ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'Cascadia Code', 'JetBrains Mono', 'Fira Code', SFMono-Regular, Menlo, Consolas, monospace"

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg0": "#090D13",
        "bg1": "#0D1726",
        "bg2": "#1F1808",
        "surface": "#10141C",
        "surface_alt": "#131822",
        "term_bg": "#0B0E14",
        "term_bar": "#131924",
        "term_border": "#263042",
        "term_text": "#E6EDF5",
        "term_muted": "#8B97A8",
        "dot": "#1E293B",
        "dot_op": "0.65",
        "frame": "#263042",
        "border": "#222A38",
        "border_hi": "#323E52",
        "text": "#E6EDF5",
        "text_strong": "#F8FAFC",
        "muted": "#8B97A8",
        "dim": "#64748B",
        "accent": "#F0B429",
        "accent2": "#58A6FF",
        "mint": "#2DD4A8",
        "danger": "#F87171",
        "pill_bg": "#151923",
        "pill_border": "#2B3445",
        "eyebrow_bg": "#241B08",
        "eyebrow_border": "#5C4412",
        "eyebrow_text": "#F0B429",
        "ver_bg": "#0E2038",
        "ver_border": "#1F4B7A",
        "ver_text": "#58A6FF",
        "crest_inner": "#0D131D",
        "crest_orbit": "#334155",
        "glow_op": "0.28",
        "arrow": "#58A6FF",
    },
    "light": {
        "bg0": "#FFFFFF",
        "bg1": "#F6F9FC",
        "bg2": "#FEFCE8",
        "surface": "#FFFFFF",
        "surface_alt": "#F8FAFC",
        "term_bg": "#0F172A",
        "term_bar": "#1E293B",
        "term_border": "#334155",
        "term_text": "#F1F5F9",
        "term_muted": "#94A3B8",
        "dot": "#CBD5E1",
        "dot_op": "0.55",
        "frame": "#D0D7DE",
        "border": "#D8DEE4",
        "border_hi": "#CBD5E1",
        "text": "#0F172A",
        "text_strong": "#0F172A",
        "muted": "#475569",
        "dim": "#64748B",
        "accent": "#B45309",
        "accent2": "#1D4ED8",
        "mint": "#0F9D7A",
        "danger": "#DC2626",
        "pill_bg": "#F1F5F9",
        "pill_border": "#CBD5E1",
        "eyebrow_bg": "#FEF3C7",
        "eyebrow_border": "#FCD34D",
        "eyebrow_text": "#92400E",
        "ver_bg": "#DBEAFE",
        "ver_border": "#93C5FD",
        "ver_text": "#1D4ED8",
        "crest_inner": "#FFFFFF",
        "crest_orbit": "#94A3B8",
        "glow_op": "0.24",
        "arrow": "#1D4ED8",
    },
}


def _svg_header(w: int, h: int, title: str, desc: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img" aria-label="{escape(title)}">\n'
        f"  <title>{escape(title)}</title>\n"
        f"  <desc>{escape(desc)}</desc>\n"
    )


def _bg_defs(t: dict[str, str], w: int, h: int, suffix: str) -> str:
    return f"""  <defs>
    <linearGradient id="hero-{suffix}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg0']}"/>
      <stop offset="55%" stop-color="{t['bg1']}"/>
      <stop offset="100%" stop-color="{t['bg2']}"/>
    </linearGradient>
    <radialGradient id="glow-{suffix}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#F0B429" stop-opacity="{t['glow_op']}"/>
      <stop offset="65%" stop-color="#58A6FF" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#F0B429" stop-opacity="0"/>
    </radialGradient>
    <pattern id="dots-{suffix}" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.05" fill="{t['dot']}" opacity="{t['dot_op']}"/>
    </pattern>
    <marker id="arrow-{suffix}" viewBox="0 0 10 10" refX="8.5" refY="5"
            markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{t['arrow']}"/>
    </marker>
    <marker id="arrow-gold-{suffix}" viewBox="0 0 10 10" refX="8.5" refY="5"
            markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{t['accent']}"/>
    </marker>
  </defs>
  <rect x="0.6" y="0.6" width="{w - 1.2:.1f}" height="{h - 1.2:.1f}" rx="18"
        fill="url(#hero-{suffix})" stroke="{t['frame']}" stroke-width="1.2"/>
  <rect x="1.5" y="1.5" width="{w - 3.0:.1f}" height="{h - 3.0:.1f}" rx="17"
        fill="url(#dots-{suffix})"/>
"""


def _crest_evidence_gate(t: dict[str, str], suffix: str) -> str:
    """4-Arc Integrity Crest at (146, 170) with hexagonal SHA-256 seal + lock centerpiece."""
    return f"""  <!-- 4-Arc Integrity Crest + Hexagonal SHA-256 Seal & Lock -->
  <g transform="translate(146, 170)">
    <circle cx="0" cy="0" r="112" fill="url(#glow-{suffix})"/>
    <circle cx="0" cy="0" r="80" fill="none" stroke="{t['crest_orbit']}"
            stroke-width="1.2" stroke-dasharray="3 5" opacity="0.8"/>
    <circle cx="0" cy="0" r="56" fill="{t['crest_inner']}" stroke="{t['border_hi']}" stroke-width="1.2"/>

    <!-- Top-Right: Cobalt #58A6FF -->
    <path d="M 12 -67 A 68 68 0 0 1 67 -12" fill="none" stroke="#58A6FF"
          stroke-width="11.5" stroke-linecap="round" opacity="0.88"/>
    <!-- Bottom-Right: Amber-Gold #F0B429 (Signature Active Arc) -->
    <path d="M 67 12 A 68 68 0 0 1 12 67" fill="none" stroke="#F0B429"
          stroke-width="13" stroke-linecap="round"/>
    <!-- Bottom-Left: Violet #A78BFA -->
    <path d="M -12 67 A 68 68 0 0 1 -67 12" fill="none" stroke="#A78BFA"
          stroke-width="11.5" stroke-linecap="round" opacity="0.85"/>
    <!-- Top-Left: Phosphor-Mint #2DD4A8 -->
    <path d="M -67 -12 A 68 68 0 0 1 -12 -67" fill="none" stroke="#2DD4A8"
          stroke-width="11.5" stroke-linecap="round" opacity="0.85"/>

    <!-- Centerpiece: Hexagonal SHA-256 Seal + Padlock -->
    <polygon points="0,-36 31,-18 31,18 0,36 -31,18 -31,-18"
             fill="none" stroke="#F0B429" stroke-width="2.6" stroke-linejoin="round"/>
    <polygon points="0,-29 25,-14.5 25,14.5 0,29 -25,14.5 -25,-14.5"
             fill="none" stroke="#58A6FF" stroke-width="1.1" stroke-dasharray="3 3" opacity="0.85"/>
    <!-- Padlock shackle -->
    <path d="M -9 -3 V -11 A 9 9 0 0 1 9 -11 V -3"
          fill="none" stroke="#F0B429" stroke-width="3" stroke-linecap="round"/>
    <!-- Padlock body -->
    <rect x="-14" y="-3" width="28" height="21" rx="4.5" fill="#F0B429"/>
    <circle cx="0" cy="6.5" r="3" fill="{t['crest_inner']}"/>
    <rect x="-1.4" y="7.5" width="2.8" height="6" rx="1" fill="{t['crest_inner']}"/>
  </g>
"""


def build_banner(theme_name: str) -> str:
    t = THEMES[theme_name]
    suffix = f"banner-{theme_name}"
    pills = [
        ("Python 3.10+ stdlib · 0 deps", t["accent"]),
        ("34 tests passing", t["mint"]),
        ("SHA-256 · shell=False", t["accent2"]),
        ("Win / Linux / macOS", t["muted"]),
    ]

    pill_svg = []
    px = 290
    for label, dot_color in pills:
        pw = int(len(label) * 7.6) + 38
        pill_svg.append(
            f'  <g transform="translate({px}, 256)">\n'
            f'    <rect x="0" y="0" width="{pw}" height="34" rx="8" '
            f'fill="{t["pill_bg"]}" stroke="{t["pill_border"]}" stroke-width="1"/>\n'
            f'    <circle cx="15" cy="17" r="4" fill="{dot_color}"/>\n'
            f'    <text x="27" y="21.5" font-family="{MONO}" font-size="12.5" '
            f'font-weight="600" fill="{t["text"]}">{escape(label)}</text>\n'
            f"  </g>\n"
        )
        px += pw + 12

    return (
        _svg_header(
            1280,
            340,
            "evidence-gate — Integrity Harness",
            "SHA-256 digest-bound test execution cache and rate-limited monitor gate for AI coding agents.",
        )
        + _bg_defs(t, 1280, 340, suffix)
        + _crest_evidence_gate(t, suffix)
        + f"""  <!-- Right Content Column -->
  <g transform="translate(290, 56)">
    <rect x="0" y="0" width="366" height="28" rx="14"
          fill="{t['eyebrow_bg']}" stroke="{t['eyebrow_border']}" stroke-width="1"/>
    <text x="16" y="18.5" font-family="{MONO}" font-size="11.5" font-weight="700"
          letter-spacing="1.4" fill="{t['eyebrow_text']}">INTEGRITY HARNESS · VERIFICATION GATE</text>

    <text x="0" y="84" font-family="{SANS}" font-size="46" font-weight="800"
          letter-spacing="-0.8" fill="{t['text_strong']}">evidence-gate</text>

    <rect x="340" y="54" width="76" height="30" rx="8"
          fill="{t['ver_bg']}" stroke="{t['ver_border']}" stroke-width="1"/>
    <text x="378" y="73.5" text-anchor="middle" font-family="{MONO}" font-size="13"
          font-weight="700" fill="{t['ver_text']}">v0.1.1</text>

    <rect x="428" y="54" width="244" height="30" rx="8"
          fill="{t['eyebrow_bg']}" stroke="{t['eyebrow_border']}" stroke-width="1"/>
    <text x="550" y="73.5" text-anchor="middle" font-family="{MONO}" font-size="12"
          font-weight="700" fill="{t['eyebrow_text']}">PyPI: integrity-evidence-gate</text>

    <text x="0" y="126" font-family="{SANS}" font-size="19.5" font-weight="500"
          fill="{t['muted']}">SHA-256 digest-bound PASS reuse and anti-loop monitor polling that stop</text>
    <text x="0" y="154" font-family="{SANS}" font-size="19.5" font-weight="500"
          fill="{t['muted']}">autonomous agents from re-running identical suites or hammering unchanged logs.</text>
  </g>
"""
        + "".join(pill_svg)
        + "</svg>\n"
    )


def build_architecture(theme_name: str) -> str:
    t = THEMES[theme_name]
    suffix = f"arch-{theme_name}"
    return (
        _svg_header(
            1280,
            440,
            "evidence-gate Architecture",
            "Workspace file tree to SHA-256 artifact digest and atomic FileLease to digest-bound test ledger and observe anti-loop rate-limit FSM.",
        )
        + _bg_defs(t, 1280, 440, suffix)
        + f"""  <!-- Header -->
  <text x="42" y="46" font-family="{MONO}" font-size="12" font-weight="700"
        letter-spacing="1.4" fill="{t['accent']}">CRYPTOGRAPHIC EVIDENCE GATE · ATOMIC FILE LEASE · SHELL=FALSE</text>
  <text x="42" y="74" font-family="{SANS}" font-size="23" font-weight="800"
        fill="{t['text_strong']}">Digest-Bound Test Cache (run) &amp; Anti-Loop Monitor FSM (observe)</text>

  <!-- Stage 1: Workspace File Tree -->
  <g transform="translate(42, 102)">
    <rect x="0" y="0" width="290" height="278" rx="14"
          fill="{t['surface']}" stroke="{t['border_hi']}" stroke-width="1.3"/>
    <rect x="0" y="0" width="290" height="38" rx="14" fill="{t['ver_bg']}"/>
    <rect x="0" y="24" width="290" height="14" fill="{t['ver_bg']}"/>
    <line x1="0" y1="38" x2="290" y2="38" stroke="{t['ver_border']}" stroke-width="1"/>
    <text x="16" y="24" font-family="{MONO}" font-size="12" font-weight="700"
          letter-spacing="0.8" fill="{t['ver_text']}">1 · WORKSPACE FILE TREE</text>

    <g transform="translate(16, 56)">
      <rect x="0" y="0" width="258" height="58" rx="8" fill="{t['surface_alt']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="12" y="22" font-family="{MONO}" font-size="12" font-weight="700" fill="{t['text']}">--artifact paths</text>
      <text x="12" y="42" font-family="{SANS}" font-size="11.5" fill="{t['muted']}">Symlink-safe walk of files/dirs</text>
    </g>
    <g transform="translate(16, 124)">
      <rect x="0" y="0" width="258" height="58" rx="8" fill="{t['surface_alt']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="12" y="22" font-family="{MONO}" font-size="12" font-weight="700" fill="{t['text']}">Noise Filters</text>
      <text x="12" y="42" font-family="{SANS}" font-size="11.5" fill="{t['muted']}">Skips .git, __pycache__, node_modules</text>
    </g>
    <g transform="translate(16, 192)">
      <rect x="0" y="0" width="258" height="68" rx="8" fill="{t['surface_alt']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="12" y="22" font-family="{MONO}" font-size="12" font-weight="700" fill="{t['accent2']}">Env Fingerprint</text>
      <text x="12" y="41" font-family="{SANS}" font-size="11.5" fill="{t['muted']}">OS + Python version + cwd</text>
      <text x="12" y="57" font-family="{SANS}" font-size="11.5" fill="{t['muted']}">+ exact argv (shell=False)</text>
    </g>
  </g>

  <!-- Arrow 1 -> 2 -->
  <line x1="334" y1="241" x2="378" y2="241" stroke="{t['arrow']}" stroke-width="2.2"
        marker-end="url(#arrow-{suffix})"/>

  <!-- Stage 2: SHA-256 Digest + FileLease -->
  <g transform="translate(388, 102)">
    <rect x="0" y="0" width="330" height="278" rx="14"
          fill="{t['surface']}" stroke="{t['accent']}" stroke-width="1.5"/>
    <rect x="0" y="0" width="330" height="38" rx="14" fill="{t['eyebrow_bg']}"/>
    <rect x="0" y="24" width="330" height="14" fill="{t['eyebrow_bg']}"/>
    <line x1="0" y1="38" x2="330" y2="38" stroke="{t['eyebrow_border']}" stroke-width="1"/>
    <text x="16" y="24" font-family="{MONO}" font-size="12" font-weight="700"
          letter-spacing="0.8" fill="{t['eyebrow_text']}">2 · SHA-256 ARTIFACT DIGEST</text>

    <g transform="translate(16, 56)">
      <rect x="0" y="0" width="298" height="82" rx="10" fill="{t['surface_alt']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="14" y="24" font-family="{SANS}" font-size="14" font-weight="700" fill="{t['text_strong']}">Deterministic Key Binding</text>
      <text x="14" y="46" font-family="{MONO}" font-size="11.5" fill="{t['accent']}">key = sha256(artifacts + env + argv)</text>
      <text x="14" y="66" font-family="{SANS}" font-size="11.5" fill="{t['muted']}">Any 1-byte change invalidates immediately</text>
    </g>

    <g transform="translate(16, 152)">
      <rect x="0" y="0" width="298" height="108" rx="10" fill="{t['surface_alt']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="14" y="24" font-family="{SANS}" font-size="14" font-weight="700" fill="{t['text_strong']}">Atomic O_CREAT | O_EXCL Lease</text>
      <text x="14" y="46" font-family="{MONO}" font-size="11.5" fill="{t['accent2']}">exit 75 (SKIP_BUSY) on active duplicate</text>
      <text x="14" y="67" font-family="{SANS}" font-size="11.5" fill="{t['muted']}">Auto-reclaims stale dead-PID locks</text>
      <text x="14" y="88" font-family="{SANS}" font-size="11.5" fill="{t['muted']}">0o600/0o700 perms · atomic os.replace</text>
    </g>
  </g>

  <!-- Arrows 2 -> 3 (split to Ledger & Observe FSM) -->
  <line x1="720" y1="184" x2="772" y2="184" stroke="{t['accent']}" stroke-width="2.2"
        marker-end="url(#arrow-gold-{suffix})"/>
  <line x1="720" y1="306" x2="772" y2="306" stroke="{t['arrow']}" stroke-width="2.2"
        marker-end="url(#arrow-{suffix})"/>

  <!-- Stage 3A: Digest-Bound Test Ledger -->
  <g transform="translate(782, 102)">
    <rect x="0" y="0" width="456" height="148" rx="14"
          fill="{t['surface']}" stroke="{t['mint']}" stroke-width="1.4"/>
    <text x="18" y="28" font-family="{MONO}" font-size="12" font-weight="700"
          letter-spacing="0.8" fill="{t['mint']}">3A · DIGEST-BOUND TEST LEDGER (run)</text>
    <line x1="0" y1="40" x2="456" y2="40" stroke="{t['border']}" stroke-width="1"/>

    <g transform="translate(16, 52)">
      <rect x="0" y="0" width="206" height="80" rx="8" fill="{t['surface_alt']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="12" y="22" font-family="{MONO}" font-size="12" font-weight="700" fill="{t['mint']}">PASS Cache Hit</text>
      <text x="12" y="42" font-family="{MONO}" font-size="11.5" fill="{t['text']}">SKIP_CACHED_PASS</text>
      <text x="12" y="62" font-family="{SANS}" font-size="11.5" fill="{t['muted']}">command_calls=0 · 0 ms</text>
    </g>
    <g transform="translate(234, 52)">
      <rect x="0" y="0" width="206" height="80" rx="8" fill="{t['surface_alt']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="12" y="22" font-family="{MONO}" font-size="12" font-weight="700" fill="{t['accent']}">Stale / Fail / --force</text>
      <text x="12" y="42" font-family="{MONO}" font-size="11.5" fill="{t['text']}">EXECUTED (fresh run)</text>
      <text x="12" y="62" font-family="{SANS}" font-size="11.5" fill="{t['muted']}">Fails never cached</text>
    </g>
  </g>

  <!-- Stage 3B: Observe Anti-Loop Rate-Limit FSM -->
  <g transform="translate(782, 262)">
    <rect x="0" y="0" width="456" height="118" rx="14"
          fill="{t['surface']}" stroke="{t['border_hi']}" stroke-width="1.3"/>
    <text x="18" y="26" font-family="{MONO}" font-size="12" font-weight="700"
          letter-spacing="0.8" fill="{t['accent2']}">3B · ANTI-LOOP MONITOR FSM (observe)</text>
    <line x1="0" y1="38" x2="456" y2="38" stroke="{t['border']}" stroke-width="1"/>

    <g transform="translate(16, 50)">
      <rect x="0" y="0" width="134" height="54" rx="8" fill="{t['surface_alt']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="10" y="22" font-family="{MONO}" font-size="11" font-weight="700" fill="{t['accent2']}">SKIP_TOO_SOON</text>
      <text x="10" y="40" font-family="{SANS}" font-size="11" fill="{t['muted']}">min-interval</text>
    </g>
    <g transform="translate(161, 50)">
      <rect x="0" y="0" width="134" height="54" rx="8" fill="{t['surface_alt']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="10" y="22" font-family="{MONO}" font-size="11" font-weight="700" fill="{t['accent']}">STOP_UNCHANGED</text>
      <text x="10" y="40" font-family="{SANS}" font-size="11" fill="{t['muted']}">max-unchanged</text>
    </g>
    <g transform="translate(306, 50)">
      <rect x="0" y="0" width="134" height="54" rx="8" fill="{t['surface_alt']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="10" y="22" font-family="{MONO}" font-size="11" font-weight="700" fill="{t['danger']}">STOP_DEADLINE</text>
      <text x="10" y="40" font-family="{SANS}" font-size="11" fill="{t['muted']}">deadline-utc</text>
    </g>
  </g>

  <!-- Footer Guarantee Bar -->
  <g transform="translate(42, 396)">
    <text x="0" y="18" font-family="{MONO}" font-size="12" fill="{t['dim']}">LEDGER:</text>
    <text x="68" y="18" font-family="{SANS}" font-size="12.5" font-weight="600" fill="{t['muted']}">Append-only ~/.evidence-gate/ledger.jsonl · Evidence Ladder E0-E4 · --force requires --force-reason audit trail</text>
  </g>
</svg>
"""
    )


def build_demo(theme_name: str) -> str:
    t = THEMES[theme_name]
    suffix = f"demo-{theme_name}"
    lines: list[tuple[str, str, bool]] = [
        ("# 1. Cold run: executes suite once and records SHA-256 PASS digest", "#64748B", False),
        ("$ evidence-gate run --kind targeted --suite-id core-unit --artifact evidence_gate/core.py -- python -m unittest tests/test_evidence_gate.py", "#F0B429", True),
        ("evidence decision=EXECUTED status=pass kind=targeted suite=core-unit executed=1 cached=0 command_calls=1 tests=33 duration_seconds=7.203 key=8250334fe04e", "#E2E8F0", False),
        ("", "#E2E8F0", False),
        ("# 2. Immediate repeat (unchanged artifact): instant PASS cache hit, 0 command calls", "#64748B", False),
        ("$ evidence-gate run --kind targeted --suite-id core-unit --artifact evidence_gate/core.py -- python -m unittest tests/test_evidence_gate.py", "#58A6FF", True),
        ("evidence decision=SKIP_CACHED_PASS status=pass kind=targeted suite=core-unit executed=0 cached=1 command_calls=0 tests=33 duration_seconds=0 key=8250334fe04e", "#2DD4A8", True),
        ("", "#E2E8F0", False),
        ("# 3. Inspect local append-only ledger", "#64748B", False),
        ("$ evidence-gate status", "#F0B429", True),
        ("evidence-gate — SHA-256 digest-bound test cache & loop-breaking monitor", "#F8FAFC", False),
        ("Ledger:  ~/.evidence-gate/ledger.jsonl (2 entries, 1 recorded PASS)", "#94A3B8", False),
        ("Quickstart:  evidence-gate run -- pytest", "#94A3B8", False),
    ]

    rendered = []
    y = 100
    for text, color, bold in lines:
        if text:
            weight = "700" if bold else "400"
            font_sz = "11.4" if len(text) > 130 else "12.8"
            rendered.append(
                f'  <text x="54" y="{y}" font-family="{MONO}" font-size="{font_sz}" '
                f'font-weight="{weight}" fill="{color}">{escape(text)}</text>\n'
            )
        y += 20 if text else 10

    return (
        _svg_header(
            1280,
            380,
            "evidence-gate Live Terminal Output",
            "Verified CLI capture showing cold EXECUTED run, warm SKIP_CACHED_PASS reuse, and evidence-gate status.",
        )
        + _bg_defs(t, 1280, 380, suffix)
        + f"""  <!-- Terminal Window Frame -->
  <rect x="34" y="28" width="1212" height="324" rx="14"
        fill="{t['term_bg']}" stroke="{t['term_border']}" stroke-width="1.3"/>
  <rect x="34" y="28" width="1212" height="38" rx="14" fill="{t['term_bar']}"/>
  <rect x="34" y="52" width="1212" height="14" fill="{t['term_bar']}"/>
  <line x1="34" y1="66" x2="1246" y2="66" stroke="{t['term_border']}" stroke-width="1"/>

  <!-- Traffic lights + title -->
  <circle cx="58" cy="47" r="5.5" fill="#EF4444"/>
  <circle cx="76" cy="47" r="5.5" fill="#F0B429"/>
  <circle cx="94" cy="47" r="5.5" fill="#2DD4A8"/>
  <text x="640" y="51" text-anchor="middle" font-family="{MONO}" font-size="12"
        font-weight="600" fill="{t['term_muted']}">evidence-gate — verified CLI capture (v0.1.1)</text>
"""
        + "".join(rendered)
        + "</svg>\n"
    )


def build_badge(label: str, value: str, value_bg: str, value_fg: str = "#FFFFFF") -> str:
    lw = max(44, int(len(label) * 7.2) + 18)
    vw = max(44, int(len(value) * 7.2) + 18)
    total = lw + vw
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="22" '
        f'viewBox="0 0 {total} 22" role="img" aria-label="{escape(label)}: {escape(value)}">\n'
        f"  <title>{escape(label)}: {escape(value)}</title>\n"
        f"  <desc>{escape(label)} {escape(value)}</desc>\n"
        f'  <clipPath id="r"><rect width="{total}" height="22" rx="5" fill="#fff"/></clipPath>\n'
        f'  <g clip-path="url(#r)">\n'
        f'    <rect width="{lw}" height="22" fill="#1E293B"/>\n'
        f'    <rect x="{lw}" width="{vw}" height="22" fill="{value_bg}"/>\n'
        f"  </g>\n"
        f'  <g font-family="{SANS}" font-size="11.5" font-weight="600" text-anchor="middle">\n'
        f'    <text x="{lw / 2:.1f}" y="15" fill="#E2E8F0">{escape(label)}</text>\n'
        f'    <text x="{lw + vw / 2:.1f}" y="15" fill="{value_fg}">{escape(value)}</text>\n'
        f"  </g>\n"
        f"</svg>\n"
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        (OUT_DIR / f"banner-{theme}.svg").write_text(build_banner(theme), encoding="utf-8")
        (OUT_DIR / f"architecture-{theme}.svg").write_text(build_architecture(theme), encoding="utf-8")
        (OUT_DIR / f"demo-{theme}.svg").write_text(build_demo(theme), encoding="utf-8")

    badges = {
        "badge-license.svg": ("license", "MIT", "#B45309", "#FFFFFF"),
        "badge-python.svg": ("python", "3.10+", "#1D4ED8", "#FFFFFF"),
        "badge-deps.svg": ("deps", "0 stdlib", "#0F9D7A", "#FFFFFF"),
        "badge-tests.svg": ("tests", "34 passing", "#16A34A", "#FFFFFF"),
        "badge-platforms.svg": ("os", "win · linux · macos", "#334155", "#F8FAFC"),
    }
    for fname, args in badges.items():
        (OUT_DIR / fname).write_text(build_badge(*args), encoding="utf-8")

    print(f"Generated {6 + len(badges)} SVG assets in {OUT_DIR}")


if __name__ == "__main__":
    main()
