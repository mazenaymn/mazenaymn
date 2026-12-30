#!/usr/bin/env python3
"""Generate dark and light animated hero banner SVGs matching mazenaymn.me."""

from __future__ import annotations

import pathlib

WORKSPACE_ROOT = pathlib.Path(__file__).resolve().parents[2]
ASSETS_DIR = WORKSPACE_ROOT / "assets"

THEMES = {
    "dark": {
        "bg": "#0a0a0a",
        "surface": "#141414",
        "surface_alt": "#111111",
        "border": "#222222",
        "grid": "#ffee00",
        "grid_opacity": "0.045",
        "glow_opacity": "0.10",
        "accent": "#ffee00",
        "accent_soft": "#ffee0018",
        "accent_border": "#ffee0055",
        "accent_text": "#ffee00",
        "text_primary": "#ffffff",
        "text_secondary": "#e4e4e7",
        "text_muted": "#8a8a8a",
        "pill_bg": "#181818",
        "pill_border": "#27272a",
        "pill_text": "#d4d4d8",
        "dot_1": "#2a2a2a",
        "dot_2": "#3a3a3a",
        "dot_3": "#ffee00",
        "status_bg": "#ffee0014",
        "status_border": "#ffee0044",
        "status_text": "#ffee00",
    },
    "light": {
        "bg": "#fafafa",
        "surface": "#ffffff",
        "surface_alt": "#f4f4f5",
        "border": "#e4e4e7",
        "grid": "#18181b",
        "grid_opacity": "0.04",
        "glow_opacity": "0.12",
        "accent": "#ca8a04",
        "accent_soft": "#fef9c3",
        "accent_border": "#eab30880",
        "accent_text": "#a16207",
        "text_primary": "#09090b",
        "text_secondary": "#27272a",
        "text_muted": "#71717a",
        "pill_bg": "#f4f4f5",
        "pill_border": "#e4e4e7",
        "pill_text": "#3f3f46",
        "dot_1": "#e4e4e7",
        "dot_2": "#d4d4d8",
        "dot_3": "#eab308",
        "status_bg": "#fef9c3",
        "status_border": "#eab30880",
        "status_text": "#854d0e",
    },
}


def render_hero(theme_name: str) -> str:
    t = THEMES[theme_name]
    width = 880
    height = 246

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none" role="img" aria-label="Mazen Ayman — AI Engineer">
  <defs>
    <pattern id="grid-{theme_name}" width="36" height="36" patternUnits="userSpaceOnUse">
      <path d="M 36 0 L 0 0 0 36" fill="none" stroke="{t['grid']}" stroke-opacity="{t['grid_opacity']}" stroke-width="1"/>
    </pattern>
    <radialGradient id="glow-{theme_name}" cx="86%" cy="18%" r="58%">
      <stop offset="0%" stop-color="#ffee00" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="60%" stop-color="#ffee00" stop-opacity="0.02"/>
      <stop offset="100%" stop-color="#ffee00" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="scan-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['accent']}" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="card-clip-{theme_name}">
      <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="16"/>
    </clipPath>
  </defs>

  <style>
    .mono {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}
    .sans {{
      font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    }}
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    @keyframes pulse {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.35; }}
    }}
    @keyframes scanline {{
      0% {{ transform: translateX(-280px); opacity: 0; }}
      15% {{ opacity: 1; }}
      85% {{ opacity: 1; }}
      100% {{ transform: translateX(880px); opacity: 0; }}
    }}
    @keyframes ticker1 {{
      0%, 28% {{ opacity: 1; }}
      33%, 95% {{ opacity: 0; }}
      100% {{ opacity: 1; }}
    }}
    @keyframes ticker2 {{
      0%, 28% {{ opacity: 0; }}
      33%, 61% {{ opacity: 1; }}
      66%, 100% {{ opacity: 0; }}
    }}
    @keyframes ticker3 {{
      0%, 61% {{ opacity: 0; }}
      66%, 95% {{ opacity: 1; }}
      100% {{ opacity: 0; }}
    }}
    .cursor {{ animation: blink 1.05s steps(1, end) infinite; }}
    .pulse {{ animation: pulse 2.2s ease-in-out infinite; }}
    .scan {{ animation: scanline 5.5s ease-in-out infinite; }}
    .t1 {{ animation: ticker1 12s ease-in-out infinite; }}
    .t2 {{ animation: ticker2 12s ease-in-out infinite; }}
    .t3 {{ animation: ticker3 12s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#card-clip-{theme_name})">
    <!-- Canvas & subtle architectural grid -->
    <rect width="{width}" height="{height}" fill="{t['bg']}"/>
    <rect width="{width}" height="{height}" fill="url(#grid-{theme_name})"/>
    <rect width="{width}" height="{height}" fill="url(#glow-{theme_name})"/>

    <!-- Top terminal header strip -->
    <rect x="0" y="0" width="{width}" height="42" fill="{t['surface']}"/>
    <line x1="0" y1="42" x2="{width}" y2="42" stroke="{t['border']}" stroke-width="1"/>
    <rect class="scan" x="0" y="41" width="260" height="2" fill="url(#scan-{theme_name})"/>

    <!-- Terminal dots -->
    <circle cx="24" cy="21" r="4.5" fill="{t['dot_1']}"/>
    <circle cx="40" cy="21" r="4.5" fill="{t['dot_2']}"/>
    <circle cx="56" cy="21" r="4.5" fill="{t['dot_3']}"/>

    <!-- Path label -->
    <text x="76" y="25" class="mono" font-size="12" fill="{t['text_muted']}">~/mazenaymn</text>
    <text x="164" y="25" class="mono" font-size="12" fill="{t['border']}">/</text>
    <text x="176" y="25" class="mono" font-size="12" fill="{t['text_secondary']}">ai-engineer</text>

    <!-- Live status badge -->
    <rect x="652" y="10" width="204" height="22" rx="11" fill="{t['status_bg']}" stroke="{t['status_border']}" stroke-width="1"/>
    <circle class="pulse" cx="668" cy="21" r="3.5" fill="{t['accent']}"/>
    <text x="680" y="25" class="mono" font-size="11" font-weight="600" fill="{t['status_text']}">SHIPPING AGENTS · EGYPT</text>

    <!-- Prompt eyebrow -->
    <text x="36" y="76" class="mono" font-size="12.5" font-weight="600" fill="{t['accent_text']}">$</text>
    <text x="50" y="76" class="mono" font-size="12.5" fill="{t['text_muted']}">whoami --verbose</text>

    <!-- Display Name -->
    <text x="36" y="122" class="sans" font-size="38" font-weight="800" letter-spacing="-0.03em" fill="{t['text_primary']}">Mazen Ayman</text>

    <!-- Core tagline -->
    <text x="36" y="152" class="sans" font-size="16.5" font-weight="500" fill="{t['text_secondary']}">
      AI Engineer — building <tspan fill="{t['accent_text']}" font-weight="700">agents that actually work.</tspan>
    </text>

    <!-- Rotating focus ticker inside terminal prompt -->
    <g transform="translate(36, 174)">
      <text x="0" y="12" class="mono" font-size="12.5" fill="{t['text_muted']}">&gt;</text>
      <text x="16" y="12" class="mono t1" font-size="12.5" fill="{t['text_secondary']}">Multi-agent systems · LangGraph · MCP · FastAPI · Local LLMs</text>
      <text x="16" y="12" class="mono t2" font-size="12.5" fill="{t['text_secondary']}">Voice AI agents · Autonomous trading · Computer vision</text>
      <text x="16" y="12" class="mono t3" font-size="12.5" fill="{t['text_secondary']}">Turning LLMs from prototypes into production systems</text>
      <rect class="cursor" x="480" y="1" width="7.5" height="14" rx="1.5" fill="{t['accent']}"/>
    </g>

    <!-- Role & site tags -->
    <g transform="translate(36, 200)">
      <rect x="0" y="0" width="194" height="26" rx="6" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
      <text x="97" y="17" text-anchor="middle" class="mono" font-size="11" fill="{t['pill_text']}">Technical Lead @ SynerIA</text>

      <rect x="204" y="0" width="206" height="26" rx="6" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
      <text x="307" y="17" text-anchor="middle" class="mono" font-size="11" fill="{t['pill_text']}">TA, AI Engineering @ HUE</text>

      <rect x="420" y="0" width="214" height="26" rx="6" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
      <text x="527" y="17" text-anchor="middle" class="mono" font-size="11" fill="{t['pill_text']}">Independent AI Systems Dev</text>

      <rect x="692" y="0" width="116" height="26" rx="6" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="1"/>
      <text x="750" y="17" text-anchor="middle" class="mono" font-size="11" font-weight="600" fill="{t['accent_text']}">mazenaymn.me</text>
    </g>
  </g>

  <!-- Crisp outer border -->
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="16" stroke="{t['border']}" stroke-width="1"/>
</svg>
"""


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for name in ("dark", "light"):
        output = ASSETS_DIR / f"hero-{name}.svg"
        output.write_text(render_hero(name), encoding="utf-8")
        print(f"Wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
