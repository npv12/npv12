#!/usr/bin/env python3
"""Regenerate assets/aurora.svg from live GitHub data.

Needs a token that can read user-level data (a classic PAT with no scopes
is enough for public data). Pass it as GITHUB_TOKEN in the environment.
"""
import json
import os
import urllib.request
from pathlib import Path

TOKEN = os.environ.get("GITHUB_TOKEN", "")
USER = "npv12"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "aurora.svg"

W, H = 880, 250
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SANS = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

LANG_COLORS = {
    "Python": "#89b4fa",
    "TypeScript": "#74c7ec",
    "JavaScript": "#f9e2af",
    "Shell": "#a6e3a1",
    "Go": "#94e2d5",
    "C": "#9399b2",
    "Makefile": "#cba6f7",
    "Java": "#f38ba8",
    "MATLAB": "#fab387",
    "Astro": "#eba0ac",
}

BASE = "#1e1e2e"      # catppuccin mocha base
TEXT = "#cdd6f4"      # text
SUBTEXT = "#a6adc8"   # subtext0
OVERLAY = "#7f849c"   # overlay1
SURFACE = "#45475a"   # surface1
SURFACE0 = "#313244"  # surface0


def api(path, payload=None):
    url = "https://api.github.com" + path
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode() if payload else None,
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
        method="POST" if payload else "GET",
    )
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def fetch_data():
    repos = []
    page = 1
    while True:
        batch = api(f"/users/{USER}/repos?per_page=100&page={page}")
        if not batch:
            break
        repos.extend(batch)
        page += 1
    repos = [r for r in repos if not r["fork"]]

    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          totalCommitContributions
          totalIssueContributions
          totalPullRequestContributions
        }
      }
    }"""
    gql = api("/graphql", {"query": query, "variables": {"login": USER}})
    cc = gql["data"]["user"]["contributionsCollection"]

    langs = {}
    for r in repos:
        if r["language"]:
            langs[r["language"]] = langs.get(r["language"], 0) + 1

    return {
        "contributions": None if False else None,  # filled below
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "stars": sum(r["stargazers_count"] for r in repos),
        "repos": len(repos),
        "langs": sorted(langs.items(), key=lambda t: -t[1]),
    }


def fetch_contributions():
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar { totalContributions }
        }
      }
    }"""
    gql = api("/graphql", {"query": query, "variables": {"login": USER}})
    return gql["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]


def render(d):
    blobs = [
        (120, 200, 260, 140, "#fab387", 0.26, "cx", 120, 150, 16),   # peach
        (300, 40, 240, 130, "#eba0ac", 0.28, "cx", 300, 260, 19),    # maroon
        (560, 210, 280, 150, "#f9e2af", 0.16, "cx", 560, 600, 22),   # yellow
        (720, 50, 240, 130, "#f5c2e7", 0.18, "cy", 50, 75, 15),      # pink
        (450, 110, 210, 120, "#cba6f7", 0.20, "cy", 110, 85, 18),    # mauve
    ]
    blob_svg = "".join(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{col}" opacity="{op}">'
        f'<animate attributeName="{axis}" values="{a};{b};{a}" dur="{dur}s" repeatCount="indefinite"/>'
        f"</ellipse>"
        for cx, cy, rx, ry, col, op, axis, a, b, dur in blobs
    )

    stats = [
        (f"{d['contributions']:,}", "CONTRIBUTIONS"),
        (f"{d['commits']:,}", "COMMITS"),
        (f"{d['prs']:,}", "PULL REQUESTS"),
        (f"{d['stars']:,}", "STARS"),
        (f"{d['repos']:,}", "PUBLIC REPOS"),
    ]
    stat_svg = ""
    cell = W / len(stats)
    for i, (val, label) in enumerate(stats):
        cx = cell * (i + 0.5)
        stat_svg += (
            f'<text x="{cx:.1f}" y="180" text-anchor="middle" font-family="{SANS}" font-size="20" font-weight="600" fill="#cdd6f4">{val}</text>'
            f'<text x="{cx:.1f}" y="196" text-anchor="middle" font-size="8" letter-spacing="1.4" fill="#7f849c" font-family="{MONO}">{label}</text>'
        )

    chips = [(name, count, LANG_COLORS.get(name, "#8b949e")) for name, count in d["langs"][:6]]
    chip_fs = 12.5
    cw = chip_fs * 0.6023
    gap = 28
    widths = [10 + len(f"{n} {c}") * cw for n, c, _ in chips]
    total_w = sum(widths) + gap * (len(chips) - 1)
    x = (W - total_w) / 2
    chip_svg = ""
    for (name, count, col), w in zip(chips, widths):
        chip_svg += (
            f'<circle cx="{x + 5:.1f}" cy="230" r="5" fill="{col}"/>'
            f'<text x="{x + 16:.1f}" y="234" font-size="{chip_fs}" fill="#a6adc8">{name} {count}</text>'
        )
        x += w + gap

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <defs>
    <clipPath id="card"><rect x="0" y="0" width="{W}" height="{H}" rx="14"/></clipPath>
    <filter id="blur" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="55"/>
    </filter>
    <linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#1e1e2e" stop-opacity="0"/>
      <stop offset="100%" stop-color="#1e1e2e" stop-opacity="0.55"/>
    </linearGradient>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="#1e1e2e"/>
    <g filter="url(#blur)">{blob_svg}</g>
    <rect width="{W}" height="{H}" fill="url(#fade)"/>

    <text x="{W / 2}" y="92" text-anchor="middle" font-family="{SANS}" font-size="46" font-weight="700" fill="#cdd6f4">npv12</text>
    <text x="{W / 2}" y="124" text-anchor="middle" font-size="15" fill="#a6adc8" opacity="0.9" font-family="{MONO}">backend engineer · python / go / typescript</text>

    <g font-family="{MONO}">{stat_svg}</g>

    <line x1="46" y1="210" x2="834" y2="210" stroke="#45475a" stroke-width="0.8" opacity="0.7"/>
    <g font-family="{MONO}">{chip_svg}</g>
  </g>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14" fill="none" stroke="#45475a"/>
</svg>
'''


if __name__ == "__main__":
    data = fetch_data()
    data["contributions"] = fetch_contributions()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(data))
    print(f"wrote {OUT}")
