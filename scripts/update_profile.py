#!/usr/bin/env python3
"""Generate dark (星夜) and light (朝凪) SVG cards for MejiroRina's GitHub Profile.

Zero third-party dependencies — uses Python 3 standard library only so it runs in ~3s
on GitHub Actions. Color tokens are aligned with https://seiun.io.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import pathlib
import sys
import urllib.request

USERNAME = os.environ.get("PROFILE_USER", "MejiroRina")
ORGS = [o.strip() for o in os.environ.get("PROFILE_ORGS", "Team-Haruki,seiunx-dev").split(",") if o.strip()]

THEMES = {
    "dark": {
        "bg": "#0e0f2a",
        "surface": "#171941",
        "line": "#2b2e63",
        "ink": "#ecebfa",
        "dim": "#9a9cc7",
        "mint": "#7fe7cf",
        "rose": "#f08bb8",
        "iris": "#9d8cff",
        "dot_r": "#f08bb8",
        "dot_y": "#f2cf7e",
        "dot_g": "#7fe7cf",
    },
    "light": {
        "bg": "#f4f2fb",
        "surface": "#ebe7f7",
        "line": "#d3cdea",
        "ink": "#1f1d47",
        "dim": "#615e8c",
        "mint": "#0c7d6f",
        "rose": "#c2427c",
        "iris": "#5a47d1",
        "dot_r": "#c2427c",
        "dot_y": "#c68b1f",
        "dot_g": "#0c7d6f",
    },
}

LANG_COLORS_DARK = {
    "Go": "#6ad7e5",
    "Rust": "#f2a97e",
    "TypeScript": "#7ab3f8",
    "Python": "#86c57a",
    "Vue": "#7fe7cf",
    "C#": "#b79cff",
    "C++": "#f08bb8",
    "JavaScript": "#f2cf7e",
    "Other": "#9a9cc7",
}

LANG_COLORS_LIGHT = {
    "Go": "#008299",
    "Rust": "#b55628",
    "TypeScript": "#2b6cb0",
    "Python": "#2f7a44",
    "Vue": "#0c7d6f",
    "C#": "#6b46c1",
    "C++": "#c2427c",
    "JavaScript": "#a67612",
    "Other": "#615e8c",
}

MONO_FONT = (
    "'Maple Mono', 'JetBrains Mono', ui-monospace, 'SFMono-Regular', Menlo, Consolas, "
    "'Liberation Mono', 'PingFang SC', 'Hiragino Sans GB', monospace"
)
DISPLAY_FONT = (
    "'Shippori Mincho', 'Hiragino Mincho ProN', 'Yu Mincho', 'Songti SC', "
    "'Noto Serif CJK SC', 'Noto Serif CJK JP', Georgia, serif"
)
SANS_FONT = (
    "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', "
    "'Microsoft YaHei', sans-serif"
)

USER_SUMMARY_QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      restrictedContributionsCount
      contributionCalendar { totalContributions }
    }
    repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST], includeUserRepositories: true) {
      totalCount
    }
  }
}
"""

USER_REPOS_QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(first: 100, after: $cursor, privacy: PUBLIC, isFork: false, ownerAffiliations: [OWNER]) {
      pageInfo { hasNextPage endCursor }
      nodes {
        nameWithOwner
        stargazerCount
        languages(first: 100, orderBy: {field: SIZE, direction: DESC}) {
          pageInfo { hasNextPage endCursor }
          edges { size node { name } }
        }
        latestRelease { tagName publishedAt }
      }
    }
  }
}
"""

ORG_REPOS_QUERY = """
query($org: String!, $cursor: String) {
  organization(login: $org) {
    repositories(first: 100, after: $cursor, privacy: PUBLIC, isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        nameWithOwner
        stargazerCount
        languages(first: 100, orderBy: {field: SIZE, direction: DESC}) {
          pageInfo { hasNextPage endCursor }
          edges { size node { name } }
        }
        latestRelease { tagName publishedAt }
      }
    }
  }
}
"""

REPO_LANGS_QUERY = """
query($owner: String!, $name: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    languages(first: 100, after: $cursor, orderBy: {field: SIZE, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      edges { size node { name } }
    }
  }
}
"""


def graphql_request(token: str, query: str, variables: dict) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "MejiroRina-Profile-Generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if "errors" in body:
        raise RuntimeError(f"GraphQL errors: {body['errors']}")
    return body["data"]


def complete_repo_languages(token: str, node: dict) -> None:
    langs = node.get("languages") or {}
    page_info = langs.get("pageInfo") or {}
    edges = list(langs.get("edges") or [])
    if not page_info.get("hasNextPage"):
        return

    owner, name = node["nameWithOwner"].split("/", 1)
    cursor = page_info.get("endCursor")
    while cursor:
        data = graphql_request(token, REPO_LANGS_QUERY, {"owner": owner, "name": name, "cursor": cursor})
        conn = (data.get("repository") or {}).get("languages") or {}
        edges.extend(conn.get("edges") or [])
        pi = conn.get("pageInfo") or {}
        cursor = pi.get("endCursor") if pi.get("hasNextPage") else None
    node["languages"] = {"edges": edges}


def fetch_paginated_repos(token: str, query: str, base_vars: dict, root_key: str) -> list[dict]:
    nodes: list[dict] = []
    cursor: str | None = None
    while True:
        data = graphql_request(token, query, {**base_vars, "cursor": cursor})
        parent = data.get(root_key)
        if not parent or not parent.get("repositories"):
            break
        conn = parent["repositories"]
        for node in conn.get("nodes") or []:
            complete_repo_languages(token, node)
            nodes.append(node)
        page_info = conn.get("pageInfo") or {}
        if not page_info.get("hasNextPage"):
            break
        cursor = page_info.get("endCursor")
        if not cursor:
            break
    return nodes


def fetch_github_data(token: str) -> dict:
    summary = graphql_request(token, USER_SUMMARY_QUERY, {"login": USERNAME})
    repo_nodes = fetch_paginated_repos(token, USER_REPOS_QUERY, {"login": USERNAME}, "user")
    for org in ORGS:
        repo_nodes.extend(fetch_paginated_repos(token, ORG_REPOS_QUERY, {"org": org}, "organization"))
    return {"user": summary["user"], "repos": repo_nodes}


def aggregate_metrics(raw: dict) -> dict:
    user = raw["user"]
    contrib = user["contributionsCollection"]
    contributions_1y = contrib["contributionCalendar"]["totalContributions"]
    prs_1y = contrib["totalPullRequestContributions"]
    repos_contributed = user["repositoriesContributedTo"]["totalCount"]

    repo_nodes = []
    seen = set()
    for node in raw["repos"]:
        name = node["nameWithOwner"]
        if name not in seen:
            seen.add(name)
            repo_nodes.append(node)

    total_stars = sum(n["stargazerCount"] for n in repo_nodes)

    lang_bytes: dict[str, int] = {}
    ignored_langs = {"HTML", "CSS", "Shell", "Dockerfile", "Makefile", "Batchfile", "PowerShell"}
    for n in repo_nodes:
        for edge in n["languages"]["edges"]:
            lang = edge["node"]["name"]
            if lang in ignored_langs:
                continue
            lang_bytes[lang] = lang_bytes.get(lang, 0) + edge["size"]

    total_bytes = sum(lang_bytes.values())
    languages: list[tuple[str, float]] = []
    if total_bytes > 0:
        sorted_langs = sorted(lang_bytes.items(), key=lambda x: -x[1])
        top5 = sorted_langs[:5]
        other_bytes = sum(v for _, v in sorted_langs[5:])
        languages = [(k, round(v * 100.0 / total_bytes, 1)) for k, v in top5]
        if other_bytes > 0:
            other_pct = round(max(0.0, 100.0 - sum(p for _, p in languages)), 1)
            if other_pct > 0:
                languages.append(("Other", other_pct))

    releases = []
    for n in repo_nodes:
        rel = n.get("latestRelease")
        if rel and rel.get("publishedAt") and rel.get("tagName"):
            releases.append(
                {
                    "repo": n["nameWithOwner"],
                    "tag": rel["tagName"],
                    "date": rel["publishedAt"][:10],
                    "publishedAt": rel["publishedAt"],
                }
            )
    releases.sort(key=lambda r: r["publishedAt"], reverse=True)

    return {
        "contributions_1y": contributions_1y,
        "prs_1y": prs_1y,
        "total_stars": total_stars,
        "repos_contributed": repos_contributed,
        "languages": languages,
        "recent_releases": releases[:5],
        "updated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d UTC"),
    }


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def truncate_text(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return text[: max(1, max_chars - 1)] + "…"


def render_hero_svg(theme_name: str) -> str:
    """Typographic hero with separate desktop and mobile (<=520px) SVG compositions.

    Echoes seiun.io's 星夜/朝凪 palette and `❯ ~/seiun` terminal signature. Desktop shows
    the identity block alongside a decorative constellation + baseline wave; narrow viewports
    switch via internal CSS `@media (max-width: 520px)` to a full-width, large-type layout
    so every line stays legible at 360px width without relying on GitHub `<source media>`.
    """
    t = THEMES[theme_name]
    w, h = 840, 184
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="星雲希凪 · Seiun Kinagi — Founder of Seiunx Network and Haruki Dev Team">
  <style>
    .hero-mobile {{ display: none; }}
    @media (max-width: 520px) {{
      .hero-desktop {{ display: none; }}
      .hero-mobile {{ display: inline; }}
    }}
  </style>
  <defs>
    <radialGradient id="nebula-glow-{theme_name}" cx="82%" cy="46%" r="44%">
      <stop offset="0%" stop-color="{t["iris"]}" stop-opacity="0.22"/>
      <stop offset="55%" stop-color="{t["mint"]}" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="{t["bg"]}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="wave-stroke-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t["mint"]}" stop-opacity="0.18"/>
      <stop offset="45%" stop-color="{t["mint"]}" stop-opacity="0.72"/>
      <stop offset="78%" stop-color="{t["iris"]}" stop-opacity="0.82"/>
      <stop offset="100%" stop-color="{t["rose"]}" stop-opacity="0.45"/>
    </linearGradient>
    <clipPath id="hero-clip-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12"/>
    </clipPath>
  </defs>

  <g clip-path="url(#hero-clip-{theme_name})">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t["bg"]}"/>
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#nebula-glow-{theme_name})"/>

    <!-- Desktop composition -->
    <g class="hero-desktop">
      <text x="34" y="38" font-family="{MONO_FONT}" font-size="13.5" letter-spacing="0.2">
        <tspan fill="{t["mint"]}" font-weight="700">❯</tspan>
        <tspan fill="{t["dim"]}"> ~/seiun</tspan>
        <tspan fill="{t["line"]}">  ·  </tspan>
        <tspan fill="{t["dim"]}">seiun@nebula</tspan>
      </text>

      <text x="34" y="92" fill="{t["ink"]}" font-family="{DISPLAY_FONT}" font-size="34" font-weight="600" letter-spacing="1.2">星雲希凪</text>
      <text x="188" y="90" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="18" font-weight="400">·  Seiun Kinagi</text>

      <text x="34" y="128" fill="{t["ink"]}" font-family="{SANS_FONT}" font-size="15.5" opacity="0.92">Founder of Seiunx Network &amp; Haruki Dev Team</text>
      <text x="34" y="155" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="13">Guangzhou · Game community tools · AI-assisted systems &amp; ops</text>

      <g transform="translate(576, 14)" aria-hidden="true">
        <line x1="16" y1="126" x2="232" y2="126" stroke="{t["line"]}" stroke-width="1" stroke-dasharray="3 4"/>
        <path d="M 16 124 C 52 124, 68 122, 92 108 C 114 94, 126 54, 142 54 C 158 54, 170 112, 194 121 C 208 125, 220 124, 232 124"
              fill="none" stroke="url(#wave-stroke-{theme_name})" stroke-width="2" stroke-linecap="round"/>

        <g stroke="{t["iris"]}" stroke-opacity="0.38" stroke-width="1.05" fill="none">
          <polyline points="42,74 86,44 142,32 198,56 176,88 86,44"/>
          <line x1="142" y1="32" x2="176" y2="88"/>
        </g>
        <circle cx="42" cy="74" r="2.6" fill="{t["dim"]}"/>
        <circle cx="86" cy="44" r="3.4" fill="{t["mint"]}"/>
        <circle cx="142" cy="32" r="4.2" fill="{t["iris"]}"/>
        <circle cx="142" cy="32" r="8.5" fill="{t["iris"]}" opacity="0.18"/>
        <circle cx="198" cy="56" r="3.2" fill="{t["rose"]}"/>
        <circle cx="176" cy="88" r="2.8" fill="{t["mint"]}" opacity="0.85"/>
        <circle cx="142" cy="54" r="3.2" fill="{t["rose"]}"/>
        <circle cx="212" cy="124" r="3" fill="{t["mint"]}"/>
        <circle cx="24" cy="30" r="1.2" fill="{t["dim"]}" opacity="0.6"/>
        <circle cx="224" cy="28" r="1.3" fill="{t["mint"]}" opacity="0.65"/>
        <circle cx="116" cy="18" r="1.1" fill="{t["dim"]}" opacity="0.55"/>
      </g>
    </g>

    <!-- Mobile composition (<=520px): full-width large typography, minimal decorative footprint -->
    <g class="hero-mobile">
      <text x="32" y="42" font-family="{MONO_FONT}" font-size="22" letter-spacing="0.2">
        <tspan fill="{t["mint"]}" font-weight="700">❯</tspan>
        <tspan fill="{t["dim"]}"> ~/seiun · seiun@nebula</tspan>
      </text>
      <circle cx="776" cy="34" r="5" fill="{t["iris"]}"/>
      <circle cx="798" cy="34" r="3.8" fill="{t["mint"]}"/>

      <text x="32" y="102" fill="{t["ink"]}" font-family="{DISPLAY_FONT}" font-size="52" font-weight="600" letter-spacing="1.5">星雲希凪</text>
      <text x="262" y="99" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="30" font-weight="400">· Seiun Kinagi</text>

      <text x="32" y="142" fill="{t["ink"]}" font-family="{SANS_FONT}" font-size="26" opacity="0.95">Founder · Seiunx Network &amp; Haruki Dev Team</text>
      <text x="32" y="170" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="21">Guangzhou · Game tools · AI-assisted ops</text>
    </g>
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="{t["line"]}" stroke-width="1"/>
</svg>
'''


def render_stats_svg(theme_name: str, m: dict) -> str:
    """Auto-synced GitHub activity & release card with clear attribution labels."""
    t = THEMES[theme_name]
    lang_colors = LANG_COLORS_DARK if theme_name == "dark" else LANG_COLORS_LIGHT
    w, h = 840, 286

    tiles = [
        (f"{m['contributions_1y']:,}", "My contributions (1y)", t["mint"]),
        (f"{m['prs_1y']:,}", "My pull requests (1y)", t["iris"]),
        (f"{m['total_stars']:,}", "Public project stars", t["rose"]),
        (f"{m['repos_contributed']:,}", "Repos contributed to", t["ink"]),
    ]

    tiles_svg = []
    for idx, (val, label, color) in enumerate(tiles):
        col = idx % 2
        row = idx // 2
        tx = 24 + col * 188
        ty = 78 + row * 58
        tiles_svg.append(
            f'<rect x="{tx}" y="{ty}" width="178" height="50" rx="7" fill="{t["surface"]}" stroke="{t["line"]}" stroke-width="1"/>'
            f'<text x="{tx + 12}" y="{ty + 23}" fill="{color}" font-family="{MONO_FONT}" font-size="16.5" font-weight="700">{esc(val)}</text>'
            f'<text x="{tx + 12}" y="{ty + 41}" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="10">{esc(label)}</text>'
        )

    bar_x, bar_y, bar_w, bar_h = 24, 218, 366, 9
    langs = m.get("languages") or []
    bar_segments = []
    legend_svg = []
    if langs:
        cur_x = float(bar_x)
        total_pct = sum(p for _, p in langs) or 100.0
        for i, (lang, pct) in enumerate(langs):
            seg_w = (bar_w - cur_x + bar_x) if i == len(langs) - 1 else (bar_w * pct / total_pct)
            color = lang_colors.get(lang, lang_colors["Other"])
            bar_segments.append(
                f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{max(0.0, seg_w):.2f}" height="{bar_h}" fill="{color}"/>'
            )
            cur_x += seg_w

        for idx, (lang, pct) in enumerate(langs[:6]):
            col = idx % 3
            row = idx // 3
            lx = 24 + col * 124
            ly = 245 + row * 18
            color = lang_colors.get(lang, lang_colors["Other"])
            legend_svg.append(
                f'<circle cx="{lx + 4}" cy="{ly - 4}" r="3.2" fill="{color}"/>'
                f'<text x="{lx + 11}" y="{ly}" fill="{t["ink"]}" font-family="{MONO_FONT}" font-size="10">{esc(truncate_text(lang, 10))}</text>'
                f'<text x="{lx + 116}" y="{ly}" text-anchor="end" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="9.8">{pct:.1f}%</text>'
            )
    else:
        bar_segments.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="{t["surface"]}"/>')
        legend_svg.append(
            f'<text x="{bar_x}" y="246" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="10.5">No public language data available</text>'
        )

    # Fixed release column geometry:
    # repo text: x=440..672 (max 31 chars), tag pill: x=682..762 (width 80, max 11 chars), date: x=816 (end)
    rel_svg = []
    rel_start_y = 108
    tag_x = 682.0
    tag_w = 80.0
    recent_releases = m.get("recent_releases") or []
    if recent_releases:
        for idx, rel in enumerate(recent_releases[:5]):
            ry = rel_start_y + idx * 30
            short_repo = truncate_text(rel["repo"], 31)
            short_tag = truncate_text(rel["tag"], 11)
            date_str = str(rel.get("date") or "")
            short_date = date_str[5:10] if len(date_str) >= 10 else truncate_text(date_str, 5)
            rel_svg.append(
                f'<circle cx="428" cy="{ry - 4}" r="2.8" fill="{t["mint"]}"/>'
                f'<text x="440" y="{ry}" fill="{t["ink"]}" font-family="{MONO_FONT}" font-size="11">{esc(short_repo)}</text>'
                f'<rect x="{tag_x:.1f}" y="{ry - 13}" width="{tag_w:.1f}" height="18" rx="4" fill="{t["surface"]}" stroke="{t["line"]}" stroke-width="1"/>'
                f'<text x="{tag_x + tag_w / 2:.1f}" y="{ry - 0.5}" text-anchor="middle" fill="{t["iris"]}" font-family="{MONO_FONT}" font-size="10.2" font-weight="600">{esc(short_tag)}</text>'
                f'<text x="816" y="{ry}" text-anchor="end" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="10.2">{esc(short_date)}</text>'
            )
    else:
        rel_svg.append(
            f'<text x="428" y="{rel_start_y}" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="11">No recent public releases found</text>'
        )

    orgs_title = " + ".join(ORGS) if ORGS else USERNAME
    orgs_flag = ",".join(ORGS) if ORGS else USERNAME

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="GitHub activity and recent public releases across {esc(orgs_title)}">
  <defs>
    <clipPath id="stats-win-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12"/>
    </clipPath>
    <clipPath id="bar-clip-{theme_name}">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4.5"/>
    </clipPath>
  </defs>

  <g clip-path="url(#stats-win-{theme_name})">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t["bg"]}"/>

    <rect x="0" y="0" width="{w}" height="34" fill="{t["surface"]}"/>
    <line x1="0" y1="34" x2="{w}" y2="34" stroke="{t["line"]}" stroke-width="1"/>
    <circle cx="20" cy="17" r="4.8" fill="{t["dot_r"]}" opacity="0.85"/>
    <circle cx="37" cy="17" r="4.8" fill="{t["dot_y"]}" opacity="0.85"/>
    <circle cx="54" cy="17" r="4.8" fill="{t["dot_g"]}" opacity="0.85"/>
    <text x="{w // 2}" y="21" text-anchor="middle" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="11.5">activity · {esc(orgs_title)}</text>
    <text x="{w - 18}" y="21" text-anchor="end" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="10.2">updated {esc(m.get("updated_at", ""))}</text>

    <text x="24" y="61" font-family="{MONO_FONT}" font-size="12.5">
      <tspan fill="{t["mint"]}" font-weight="700">❯</tspan>
      <tspan fill="{t["ink"]}"> gh stats</tspan>
      <tspan fill="{t["dim"]}"> --orgs {esc(orgs_flag)} --releases 5</tspan>
    </text>

    {''.join(tiles_svg)}

    <text x="24" y="208" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="10.5">LANGUAGES ACROSS OUR PUBLIC PROJECTS (BY BYTES)</text>
    <g clip-path="url(#bar-clip-{theme_name})">
      {''.join(bar_segments)}
    </g>
    {''.join(legend_svg)}

    <line x1="408" y1="76" x2="408" y2="264" stroke="{t["line"]}" stroke-width="1"/>

    <text x="426" y="86" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="10.5">RECENT PUBLIC RELEASES</text>
    {''.join(rel_svg)}
    <text x="426" y="262" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="9.8">Synced daily via GitHub Actions · non-fork public repos</text>
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="{t["line"]}" stroke-width="1"/>
</svg>
'''


def main() -> int:
    out_dir = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("assets")
    out_dir.mkdir(parents=True, exist_ok=True)

    sample_path = os.environ.get("PROFILE_SAMPLE_JSON")
    if sample_path:
        metrics = json.loads(pathlib.Path(sample_path).read_text(encoding="utf-8"))
    else:
        token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not token:
            print("Missing PROFILE_TOKEN or GITHUB_TOKEN", file=sys.stderr)
            return 1
        raw = fetch_github_data(token)
        metrics = aggregate_metrics(raw)

    for theme in ("dark", "light"):
        (out_dir / f"hero-{theme}.svg").write_text(render_hero_svg(theme), encoding="utf-8")
        (out_dir / f"stats-{theme}.svg").write_text(render_stats_svg(theme, metrics), encoding="utf-8")

    print(f"Generated 4 SVGs in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
