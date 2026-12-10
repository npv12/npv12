#!/usr/bin/env python3
"""Regenerate assets/aurora.svg from live GitHub data.

GITHUB_TOKEN must be a user token (a classic PAT with no scopes works):
the Actions-issued token cannot read a user's contribution calendar.
"""
import json
import os
import urllib.request
from pathlib import Path

USER = "npv12"
OUT = Path(__file__).resolve().parent.parent / "assets" / "aurora.svg"

W, H = 880, 270
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SANS = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

# Catppuccin Mocha
CRUST = "#11111b"
TEXT = "#cdd6f4"
SUBTEXT = "#a6adc8"
SURFACE = "#313244"
PEACH = "#fab387"
MAROON = "#eba0ac"
PINK = "#f5c2e7"
MAUVE = "#cba6f7"
YELLOW = "#f9e2af"
FLAMINGO = "#f2cdcd"
ACCENTS = [PEACH, MAUVE, YELLOW, MAROON, PINK, FLAMINGO]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar { totalContributions }
    }
    repositories(first: 100, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER) {
      totalCount
      nodes { stargazerCount primaryLanguage { name } }
    }
  }
}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(req) as resp:
        user = json.load(resp)["data"]["user"]

    cc = user["contributionsCollection"]
    repos = user["repositories"]
    langs = {}
    for r in repos["nodes"]:
        if r["primaryLanguage"]:
            name = r["primaryLanguage"]["name"]
            langs[name] = langs.get(name, 0) + 1

    return {
        "stats": [
            (cc["contributionCalendar"]["totalContributions"], "CONTRIBUTIONS"),
            (cc["totalCommitContributions"], "COMMITS"),
            (cc["totalPullRequestContributions"], "PULL REQUESTS"),
            (sum(r["stargazerCount"] for r in repos["nodes"]), "STARS"),
            (repos["totalCount"], "PUBLIC REPOS"),
        ],
        "langs": sorted(langs.items(), key=lambda t: -t[1])[:6],
    }


def render(d):
    blobs = [
        (90, 40, 300, 150, PEACH, 0.42, "cx", 90, 150, 17),
        (820, 230, 300, 150, MAUVE, 0.40, "cx", 820, 760, 21),
        (760, 20, 220, 110, PINK, 0.30, "cy", 20, 55, 15),
        (140, 260, 240, 110, MAROON, 0.32, "cx", 140, 200, 19),
        (440, -20, 200, 80, YELLOW, 0.16, "cx", 440, 500, 23),
    ]
    blob_svg = "".join(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{col}" opacity="{op}">'
        f'<animate attributeName="{axis}" values="{a};{b};{a}" dur="{dur}s" repeatCount="indefinite"/>'
        "</ellipse>"
        for cx, cy, rx, ry, col, op, axis, a, b, dur in blobs
    )

    cell = W / len(d["stats"])
    stat_svg = ""
    for i, ((value, label), col) in enumerate(zip(d["stats"], ACCENTS)):
        cx = cell * (i + 0.5)
        stat_svg += (
            f'<text x="{cx:.1f}" y="166" text-anchor="middle" font-family="{SANS}" font-size="24" '
            f'font-weight="700" fill="{TEXT}">{value:,}</text>'
            f'<rect x="{cx - 9:.1f}" y="174" width="18" height="2" rx="1" fill="{col}"/>'
            f'<text x="{cx:.1f}" y="190" text-anchor="middle" font-size="8.5" letter-spacing="1.6" '
            f'fill="{SUBTEXT}">{label}</text>'
        )
        if i:
            stat_svg += (
                f'<line x1="{cell * i:.1f}" y1="146" x2="{cell * i:.1f}" y2="190" '
                f'stroke="{SURFACE}" stroke-width="1"/>'
            )

    total = sum(c for _, c in d["langs"])
    bar_w, bar_x = 560, (W - 560) / 2
    bar_svg, x = "", bar_x
    for (_, count), col in zip(d["langs"], ACCENTS):
        seg = bar_w * count / total
        bar_svg += f'<rect x="{x:.1f}" y="210" width="{seg:.1f}" height="6" fill="{col}"/>'
        x += seg

    chip_fs, gap = 12, 26
    widths = [14 + len(f"{n} {c}") * chip_fs * 0.6 for n, c in d["langs"]]
    x = (W - sum(widths) - gap * (len(widths) - 1)) / 2
    chip_svg = ""
    for (name, count), col, w in zip(d["langs"], ACCENTS, widths):
        chip_svg += (
            f'<circle cx="{x + 4:.1f}" cy="240" r="4" fill="{col}"/>'
            f'<text x="{x + 14:.1f}" y="244" font-size="{chip_fs}" fill="{TEXT}">'
            f'{name} <tspan fill="{SUBTEXT}">{count}</tspan></text>'
        )
        x += w + gap

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{MONO}">
  <defs>
    <clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath>
    <clipPath id="bar"><rect x="{bar_x}" y="210" width="{bar_w}" height="6" rx="3"/></clipPath>
    <filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="60"/></filter>
    <filter id="grain">
      <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" stitchTiles="stitch"/>
      <feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.06 0"/>
    </filter>
    <filter id="lift" x="-10%" y="-30%" width="120%" height="160%">
      <feDropShadow dx="0" dy="1" stdDeviation="2.5" flood-color="{CRUST}" flood-opacity="0.85"/>
    </filter>
    <radialGradient id="focus" cx="0.5" cy="0.5" r="0.5" gradientTransform="translate(-0.25 0) scale(1.5 1)">
      <stop offset="0%" stop-color="{CRUST}" stop-opacity="0.85"/>
      <stop offset="60%" stop-color="{CRUST}" stop-opacity="0.6"/>
      <stop offset="100%" stop-color="{CRUST}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="name" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{PEACH}"/>
      <stop offset="50%" stop-color="{MAROON}"/>
      <stop offset="100%" stop-color="{MAUVE}"/>
    </linearGradient>
    <linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{PEACH}" stop-opacity="0.7"/>
      <stop offset="50%" stop-color="{SURFACE}" stop-opacity="0.6"/>
      <stop offset="100%" stop-color="{MAUVE}" stop-opacity="0.7"/>
    </linearGradient>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="{CRUST}"/>
    <g filter="url(#blur)">{blob_svg}</g>
    <rect width="{W}" height="{H}" fill="url(#focus)"/>
    <rect width="{W}" height="{H}" filter="url(#grain)"/>

    <g filter="url(#lift)">
    <text x="{W / 2}" y="86" text-anchor="middle" font-family="{SANS}" font-size="54" font-weight="800" letter-spacing="-1.5" fill="url(#name)">npv12</text>
    <text x="{W / 2}" y="116" text-anchor="middle" font-size="14" letter-spacing="0.5" fill="{TEXT}">backend engineer <tspan fill="{PEACH}">·</tspan> python / go / typescript</text>

    {stat_svg}

    <rect x="{bar_x}" y="210" width="{bar_w}" height="6" rx="3" fill="{SURFACE}"/>
    <g clip-path="url(#bar)">{bar_svg}</g>
    {chip_svg}
    </g>
  </g>
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="15.5" fill="none" stroke="url(#edge)" stroke-width="1.5"/>
</svg>
'''


if __name__ == "__main__":
    OUT.write_text(render(fetch()))
    print(f"wrote {OUT}")
