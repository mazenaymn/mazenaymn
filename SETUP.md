# GitHub Profile Automation Guide

This profile repository (`mazenaymn/mazenaymn`) stays fresh automatically via GitHub Actions, matching the obsidian-and-gold visual design of [mazenaymn.me](https://mazenaymn.me).

## Dynamic Components

| Component | Script / Action | Output | Refresh |
| :--- | :--- | :--- | :--- |
| **Animated Hero Banner** | `.github/scripts/generate_hero.py` | `assets/hero-dark.svg`, `assets/hero-light.svg` | Run locally when editing copy |
| **Telemetry & Top Languages** | `.github/scripts/generate_telemetry.py` | `output` branch → `telemetry-{dark,light}.svg` | Every 12h + push to `main` |
| **Contribution Snake** | `Platane/snk/svg-only@v3` | `output` branch → `github-contribution-grid-snake*.svg` | Every 12h + push to `main` |
| **Latest Writing** | `.github/scripts/sync_blog.py` | Updates `<!-- WRITING:START/END -->` in `README.md` | Every 12h + push to `main` |

## Required Settings

1. **Workflow Permissions**: Repository **Settings → Actions → General → Workflow permissions** → enable **Read and write permissions**.
2. **Private Contributions & Repos (`SNK_GITHUB_TOKEN`)**:
   - Enable **"Include private contributions on my profile"** in GitHub profile settings.
   - Store a Personal Access Token with `read:user` (and `repo` if you want private repository languages included) in **Settings → Secrets and variables → Actions** as `SNK_GITHUB_TOKEN`.
   - If `SNK_GITHUB_TOKEN` is unset, the workflow falls back to `GITHUB_TOKEN` (public data only).

## Local Regeneration & Testing

```bash
# Regenerate hero banners (dark & light)
python3 .github/scripts/generate_hero.py

# Test telemetry SVGs locally (requires GITHUB_TOKEN or SNK_GITHUB_TOKEN)
python3 .github/scripts/generate_telemetry.py --output-dir dist

# Sync latest writing from mazenaymn.me/blog
python3 .github/scripts/sync_blog.py
```
