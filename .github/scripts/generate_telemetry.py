#!/usr/bin/env python3
"""Generate dark and light GitHub telemetry & top-languages bento SVGs."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import urllib.error
import urllib.request

WORKSPACE_ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_DIST_DIR = WORKSPACE_ROOT / "dist"
GRAPHQL_ENDPOINT = "https://api.github.com/graphql"
USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "mazenaymn")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("SNK_GITHUB_TOKEN")

# Per-repo language byte caps so generated UI scaffolding or notebook outputs do not distort shares.
DEFAULT_REPO_LANG_CAP = 50_000
JUPYTER_REPO_LANG_CAP = 15_000

FALLBACK_LANG_COLORS = {
    "Python": "#3572A5",
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "Jupyter Notebook": "#DA5B0B",
    "Shell": "#89E051",
    "PowerShell": "#012456",
    "C++": "#F34B7D",
    "CSS": "#663399",
    "HTML": "#E34C26",
    "SQL": "#E38C00",
    "Dockerfile": "#384D54",
    "Astro": "#FF5A03",
}

THEMES = {
    "dark": {
        "bg": "#0a0a0a",
        "surface": "#141414",
        "tile_bg": "#111111",
        "border": "#222222",
        "tile_border": "#222222",
        "accent": "#ffee00",
        "accent_soft": "#ffee0014",
        "accent_border": "#ffee0044",
        "accent_text": "#ffee00",
        "text_primary": "#ffffff",
        "text_secondary": "#e4e4e7",
        "text_muted": "#8a8a8a",
        "bar_track": "#1f1f23",
    },
    "light": {
        "bg": "#fafafa",
        "surface": "#ffffff",
        "tile_bg": "#ffffff",
        "border": "#e4e4e7",
        "tile_border": "#e4e4e7",
        "accent": "#ca8a04",
        "accent_soft": "#fef9c3",
        "accent_border": "#eab30880",
        "accent_text": "#a16207",
        "text_primary": "#09090b",
        "text_secondary": "#27272a",
        "text_muted": "#71717a",
        "bar_track": "#e4e4e7",
    },
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
    repositories(
      first: 100
      ownerAffiliations: OWNER
      isFork: false
      orderBy: {field: PUSHED_AT, direction: DESC}
    ) {
      totalCount
      nodes {
        name
        isPrivate
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""


def escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def fetch_graphql(login: str) -> dict:
    if not TOKEN:
        raise RuntimeError(
            "GITHUB_TOKEN or SNK_GITHUB_TOKEN is required to generate telemetry SVGs"
        )

    payload = json.dumps({"query": QUERY, "variables": {"login": login}}).encode("utf-8")
    request = urllib.request.Request(
        GRAPHQL_ENDPOINT,
        data=payload,
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "mazenaymn-profile-telemetry",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        error_body = ""
        try:
            error_body = error.read().decode("utf-8")
        except Exception:
            error_body = ""
        if error.code == 401:
            raise RuntimeError(
                "GitHub API request failed with status 401 (unauthorized). "
                "Check that SNK_GITHUB_TOKEN is valid and not expired."
            ) from error
        raise RuntimeError(
            f"GitHub API request failed with status {error.code}: {error_body}"
        ) from error

    data = json.loads(body)
    if data.get("errors"):
        messages = "; ".join(item.get("message", "unknown error") for item in data["errors"])
        raise RuntimeError(f"GitHub API returned errors: {messages}")

    user = data.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"Could not load GitHub user data for '{login}'")
    return user


def compute_metrics(user: dict) -> dict:
    collection = user["contributionsCollection"]
    calendar = collection["contributionCalendar"]
    days = [
        day
        for week in calendar["weeks"]
        for day in week["contributionDays"]
    ]

    total_12m = int(calendar["totalContributions"])
    restricted = int(collection.get("restrictedContributionsCount") or 0)
    active_days = sum(1 for d in days if int(d["contributionCount"]) > 0)
    last_30d = sum(int(d["contributionCount"]) for d in days[-30:])
    avg_active = round(total_12m / max(active_days, 1), 1)

    longest_streak = 0
    running = 0
    for d in days:
        if int(d["contributionCount"]) > 0:
            running += 1
            longest_streak = max(longest_streak, running)
        else:
            running = 0

    current_streak = 0
    for i in range(len(days) - 1, -1, -1):
        if int(days[i]["contributionCount"]) > 0:
            current_streak += 1
        elif i == len(days) - 1:
            # Allow today to still be in progress without breaking an active streak
            continue
        else:
            break

    # Aggregate languages across owned non-fork repos with notebook-bloat protection
    lang_totals: dict[str, int] = {}
    lang_colors: dict[str, str] = {}
    repo_nodes = user.get("repositories", {}).get("nodes", [])
    repos_with_code = 0
    private_repos_visible = 0

    for repo in repo_nodes:
        if not repo:
            continue
        if repo.get("isPrivate"):
            private_repos_visible += 1
        edges = repo.get("languages", {}).get("edges", [])
        if edges:
            repos_with_code += 1
        for edge in edges:
            size = int(edge.get("size") or 0)
            node = edge.get("node") or {}
            name = node.get("name")
            if not name or size <= 0:
                continue
            cap = JUPYTER_REPO_LANG_CAP if name == "Jupyter Notebook" else DEFAULT_REPO_LANG_CAP
            weighted = min(size, cap)
            lang_totals[name] = lang_totals.get(name, 0) + weighted
            if node.get("color"):
                lang_colors[name] = node["color"]

    total_lang_bytes = sum(lang_totals.values())
    sorted_langs = sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True)

    top_langs = []
    if total_lang_bytes > 0:
        primary = sorted_langs[:5]
        other_bytes = sum(val for _, val in sorted_langs[5:])
        for name, val in primary:
            pct = (val / total_lang_bytes) * 100.0
            color = lang_colors.get(name) or FALLBACK_LANG_COLORS.get(name, "#8a8a8a")
            top_langs.append({"name": name, "pct": pct, "color": color})
        if other_bytes > 0 and (other_bytes / total_lang_bytes) * 100.0 >= 0.5:
            top_langs.append(
                {
                    "name": "Other",
                    "pct": (other_bytes / total_lang_bytes) * 100.0,
                    "color": "#71717a",
                }
            )

    now_utc = dt.datetime.now(dt.timezone.utc)
    return {
        "username": USERNAME,
        "total_12m": total_12m,
        "last_30d": last_30d,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "active_days": active_days,
        "avg_active": avg_active,
        "has_private": restricted > 0 or private_repos_visible > 0,
        "repos_with_code": repos_with_code,
        "private_repos_visible": private_repos_visible,
        "top_langs": top_langs,
        "synced_at": now_utc.strftime("%b %d, %Y · %H:%M UTC").upper(),
    }


def render_telemetry(metrics: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    width = 880
    height = 256

    # Build stacked language bar segments (width = 372px)
    bar_x = 472
    bar_y = 92
    bar_w = 372
    bar_h = 10

    bar_segments = []
    cursor_x = float(bar_x)
    langs = metrics["top_langs"]
    for idx, lang in enumerate(langs):
        seg_w = (lang["pct"] / 100.0) * bar_w
        if idx == len(langs) - 1:
            seg_w = max(0.0, (bar_x + bar_w) - cursor_x)
        if seg_w > 0.5:
            bar_segments.append(
                f'<rect x="{cursor_x:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" fill="{escape(lang["color"])}"/>'
            )
            cursor_x += seg_w

    # Language legend rows (clean 2-column grid for up to 6 items)
    legend_rows = []
    for idx, lang in enumerate(langs[:6]):
        col = idx % 2
        row = idx // 2
        lx = 472 + col * 196
        ly = 126 + row * 28
        label = lang["name"]
        if len(label) > 16:
            label = label[:15] + "…"
        pct_text = f'{lang["pct"]:.1f}%'
        legend_rows.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<circle cx="5" cy="-4" r="4.5" fill="{escape(lang["color"])}"/>'
            f'<text x="16" y="0" class="sans" font-size="12.5" font-weight="500" fill="{t["text_secondary"]}">{escape(label)}</text>'
            f'<text x="176" y="0" text-anchor="end" class="mono" font-size="12" fill="{t["text_muted"]}">{pct_text}</text>'
            f"</g>"
        )

    lang_scope_note = (
        f"Across {metrics['repos_with_code']} owned repos · incl. private"
        if metrics["private_repos_visible"] > 0
        else f"Normalized across {metrics['repos_with_code']} public repos"
    )
    private_pill = "INCL. PRIVATE" if metrics["has_private"] else "PUBLIC ACTIVITY"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none" role="img" aria-label="GitHub Telemetry and Top Languages for {escape(metrics['username'])}">
  <defs>
    <clipPath id="card-{theme_name}">
      <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="16"/>
    </clipPath>
    <clipPath id="lang-bar-{theme_name}">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5"/>
    </clipPath>
  </defs>

  <style>
    .mono {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}
    .sans {{
      font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    }}
  </style>

  <g clip-path="url(#card-{theme_name})">
    <!-- Background -->
    <rect width="{width}" height="{height}" fill="{t['bg']}"/>

    <!-- Header bar -->
    <rect x="0" y="0" width="{width}" height="42" fill="{t['surface']}"/>
    <line x1="0" y1="42" x2="{width}" y2="42" stroke="{t['border']}" stroke-width="1"/>
    <circle cx="26" cy="21" r="4" fill="{t['accent']}"/>
    <text x="40" y="25" class="mono" font-size="11.5" font-weight="700" letter-spacing="0.06em" fill="{t['text_primary']}">TELEMETRY</text>
    <text x="122" y="25" class="mono" font-size="11.5" fill="{t['text_muted']}">// {escape(metrics['username'].upper())}</text>

    <!-- Right status pill -->
    <rect x="742" y="11" width="114" height="20" rx="10" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="1"/>
    <text x="799" y="24.5" text-anchor="middle" class="mono" font-size="10" font-weight="600" fill="{t['accent_text']}">{private_pill}</text>

    <!-- Vertical divider between Activity and Languages -->
    <line x1="444" y1="58" x2="444" y2="216" stroke="{t['border']}" stroke-width="1"/>

    <!-- LEFT PANEL: ACTIVITY KPI BENTO -->
    <text x="28" y="72" class="mono" font-size="11" font-weight="600" letter-spacing="0.08em" fill="{t['text_muted']}">ACTIVITY · ROLLING 12M</text>

    <!-- Tile 1: Total Contributions -->
    <rect x="28" y="86" width="190" height="60" rx="10" fill="{t['tile_bg']}" stroke="{t['tile_border']}" stroke-width="1"/>
    <text x="42" y="114" class="sans" font-size="24" font-weight="800" fill="{t['text_primary']}">{metrics['total_12m']:,}</text>
    <text x="42" y="134" class="mono" font-size="10" fill="{t['text_muted']}">CONTRIBUTIONS</text>
    <text x="204" y="111" text-anchor="end" class="mono" font-size="10.5" font-weight="600" fill="{t['accent_text']}">+{metrics['last_30d']:,} / 30d</text>

    <!-- Tile 2: Current Streak (accent highlight) -->
    <rect x="230" y="86" width="190" height="60" rx="10" fill="{t['tile_bg']}" stroke="{t['accent_border']}" stroke-width="1"/>
    <text x="244" y="114" class="sans" font-size="24" font-weight="800" fill="{t['accent_text']}">{metrics['current_streak']}d</text>
    <text x="244" y="134" class="mono" font-size="10" fill="{t['text_muted']}">CURRENT STREAK</text>
    <text x="406" y="111" text-anchor="end" class="mono" font-size="10" font-weight="600" fill="{t['accent_text']}">ACTIVE</text>

    <!-- Tile 3: Longest Streak -->
    <rect x="28" y="156" width="190" height="60" rx="10" fill="{t['tile_bg']}" stroke="{t['tile_border']}" stroke-width="1"/>
    <text x="42" y="184" class="sans" font-size="24" font-weight="800" fill="{t['text_primary']}">{metrics['longest_streak']}d</text>
    <text x="42" y="204" class="mono" font-size="10" fill="{t['text_muted']}">LONGEST STREAK</text>

    <!-- Tile 4: Active Days -->
    <rect x="230" y="156" width="190" height="60" rx="10" fill="{t['tile_bg']}" stroke="{t['tile_border']}" stroke-width="1"/>
    <text x="244" y="184" class="sans" font-size="24" font-weight="800" fill="{t['text_primary']}">{metrics['active_days']}</text>
    <text x="244" y="204" class="mono" font-size="10" fill="{t['text_muted']}">ACTIVE DAYS</text>
    <text x="406" y="181" text-anchor="end" class="mono" font-size="10.5" fill="{t['text_muted']}">{metrics['avg_active']}/day</text>

    <!-- RIGHT PANEL: TOP LANGUAGES -->
    <text x="472" y="72" class="mono" font-size="11" font-weight="600" letter-spacing="0.08em" fill="{t['text_muted']}">LANGUAGE DISTRIBUTION</text>

    <!-- Stacked pill bar -->
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" fill="{t['bar_track']}"/>
    <g clip-path="url(#lang-bar-{theme_name})">
      {"".join(bar_segments)}
    </g>

    <!-- Legend -->
    {"".join(legend_rows)}

    <!-- Scope caption -->
    <text x="472" y="212" class="mono" font-size="10.5" fill="{t['text_muted']}">{escape(lang_scope_note)}</text>

    <!-- Footer sync strip -->
    <line x1="0" y1="226" x2="{width}" y2="226" stroke="{t['border']}" stroke-width="1"/>
    <rect x="0" y="226" width="{width}" height="30" fill="{t['surface']}"/>
    <text x="28" y="245" class="mono" font-size="10" fill="{t['text_muted']}">AUTO-GENERATED VIA GITHUB ACTIONS · ZERO THIRD-PARTY PROXY</text>
    <text x="852" y="245" text-anchor="end" class="mono" font-size="10" fill="{t['text_muted']}">SYNCED {escape(metrics['synced_at'])}</text>
  </g>

  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="16" stroke="{t['border']}" stroke-width="1"/>
</svg>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate GitHub telemetry SVGs.")
    parser.add_argument(
        "--output-dir",
        type=pathlib.Path,
        default=DEFAULT_DIST_DIR,
        help="Directory to write telemetry-dark.svg and telemetry-light.svg",
    )
    parser.add_argument(
        "--from-json",
        type=pathlib.Path,
        default=None,
        help="Optional local GraphQL JSON file (for offline testing)",
    )
    args = parser.parse_args()

    if args.from_json:
        raw = json.loads(args.from_json.read_text(encoding="utf-8"))
        user = raw["data"]["user"] if "data" in raw else raw
    else:
        user = fetch_graphql(USERNAME)

    metrics = compute_metrics(user)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for theme_name in ("dark", "light"):
        out_path = args.output_dir / f"telemetry-{theme_name}.svg"
        out_path.write_text(render_telemetry(metrics, theme_name), encoding="utf-8")
        print(f"Wrote {out_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
