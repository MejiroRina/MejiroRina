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
    "'JetBrains Mono', 'Maple Mono', ui-monospace, 'SFMono-Regular', Menlo, Consolas, "
    "'Liberation Mono', 'PingFang SC', 'Hiragino Sans GB', monospace"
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

    total_bytes = sum(lang_bytes.values()) or 1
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
    return text[: max_chars - 1] + "…"


def render_hero_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 860, 252
    rows = [
        ("name", "星雲希凪 · Seiun Kinagi", t["ink"]),
        ("orgs", "Team-Haruki · seiunx-dev  (Founder & Lead Dev)", t["ink"]),
        ("focus", "Game Asset/Codec Pipelines · Distributed Infra · Browser Runtimes", t["ink"]),
        ("stack", "Rust · Go · TypeScript · Python 3.14t · Vue · C# · C++", t["mint"]),
        ("based", "Guangzhou, China (UTC+8)  ·  zh-CN / yue / ja / en", t["ink"]),
        ("web", "seiun.io  ·  seiun@seiun.io", t["iris"]),
    ]

    rows_svg = []
    start_y = 104
    for idx, (label, val, val_color) in enumerate(rows):
        y = start_y + idx * 21
        rows_svg.append(
            f'<text x="234" y="{y}" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="12.5">{esc(label)}</text>'
            f'<text x="294" y="{y}" fill="{val_color}" font-family="{MONO_FONT}" font-size="12.5">{esc(val)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Seiun Kinagi developer terminal profile">
  <defs>
    <radialGradient id="nebula-{theme_name}" cx="50%" cy="50%" r="52%">
      <stop offset="0%" stop-color="{t["iris"]}" stop-opacity="0.22"/>
      <stop offset="55%" stop-color="{t["mint"]}" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="{t["bg"]}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="win-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10"/>
    </clipPath>
  </defs>

  <g clip-path="url(#win-{theme_name})">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t["bg"]}"/>
    <circle cx="116" cy="144" r="88" fill="url(#nebula-{theme_name})"/>

    <rect x="0" y="0" width="{w}" height="34" fill="{t["surface"]}"/>
    <line x1="0" y1="34" x2="{w}" y2="34" stroke="{t["line"]}" stroke-width="1"/>
    <circle cx="20" cy="17" r="5" fill="{t["dot_r"]}" opacity="0.85"/>
    <circle cx="38" cy="17" r="5" fill="{t["dot_y"]}" opacity="0.85"/>
    <circle cx="56" cy="17" r="5" fill="{t["dot_g"]}" opacity="0.85"/>
    <text x="{w // 2}" y="21" text-anchor="middle" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="12">seiun@nebula: ~/seiun</text>
    <text x="{w - 18}" y="21" text-anchor="end" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="11">zsh</text>

    <text x="24" y="61" font-family="{MONO_FONT}" font-size="13">
      <tspan fill="{t["mint"]}" font-weight="700">❯</tspan>
      <tspan fill="{t["ink"]}"> fastfetch</tspan>
      <tspan fill="{t["dim"]}"> --profile seiun</tspan>
    </text>

    <g transform="translate(26, 78)">
      <rect x="0" y="0" width="180" height="148" rx="8" fill="{t["surface"]}" fill-opacity="0.55" stroke="{t["line"]}" stroke-width="1"/>
      <g stroke="{t["iris"]}" stroke-opacity="0.48" stroke-width="1.15" fill="none">
        <polyline points="34,98 62,56 96,42 138,58 148,96 106,112 62,92 34,98"/>
        <line x1="62" y1="56" x2="106" y2="112"/>
        <line x1="96" y1="42" x2="106" y2="112"/>
        <line x1="62" y1="92" x2="138" y2="58"/>
      </g>
      <ellipse cx="91" cy="76" rx="64" ry="26" transform="rotate(-18 91 76)" fill="none" stroke="{t["mint"]}" stroke-opacity="0.28" stroke-width="1" stroke-dasharray="3 4"/>
      <circle cx="34" cy="98" r="2.6" fill="{t["dim"]}"/>
      <circle cx="62" cy="56" r="3.4" fill="{t["mint"]}"/>
      <circle cx="96" cy="42" r="4.2" fill="{t["iris"]}"/>
      <circle cx="96" cy="42" r="8" fill="{t["iris"]}" opacity="0.2"/>
      <circle cx="138" cy="58" r="3.2" fill="{t["rose"]}"/>
      <circle cx="148" cy="96" r="2.4" fill="{t["dim"]}"/>
      <circle cx="106" cy="112" r="3.6" fill="{t["mint"]}"/>
      <circle cx="62" cy="92" r="2.6" fill="{t["ink"]}" opacity="0.85"/>
      <circle cx="28" cy="36" r="1.1" fill="{t["dim"]}" opacity="0.6"/>
      <circle cx="152" cy="30" r="1.2" fill="{t["dim"]}" opacity="0.6"/>
      <circle cx="122" cy="24" r="1" fill="{t["mint"]}" opacity="0.7"/>
      <circle cx="44" cy="124" r="1.1" fill="{t["rose"]}" opacity="0.6"/>
      <text x="90" y="137" text-anchor="middle" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="10" letter-spacing="1.8">SEIUN · NEBULA</text>
    </g>

    <text x="234" y="84" font-family="{MONO_FONT}" font-size="13.5" font-weight="700">
      <tspan fill="{t["mint"]}">seiun</tspan><tspan fill="{t["dim"]}">@</tspan><tspan fill="{t["iris"]}">nebula</tspan>
    </text>
    <line x1="234" y1="91" x2="834" y2="91" stroke="{t["line"]}" stroke-width="1"/>
    {''.join(rows_svg)}

    <text x="234" y="232" font-family="{MONO_FONT}" font-size="11.5" fill="{t["dim"]}">"Pursuing infinite possibilities within a finite life"</text>
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="none" stroke="{t["line"]}" stroke-width="1"/>
</svg>
'''


def render_stats_svg(theme_name: str, m: dict) -> str:
    t = THEMES[theme_name]
    lang_colors = LANG_COLORS_DARK if theme_name == "dark" else LANG_COLORS_LIGHT
    w, h = 860, 276

    tiles = [
        (f"{m['contributions_1y']:,}", "Contributions (1y)", t["mint"]),
        (f"{m['prs_1y']:,}", "Pull Requests (1y)", t["iris"]),
        (f"{m['total_stars']:,}", "Total Stars", t["rose"]),
        (f"{m['repos_contributed']:,}", "Repos Contributed", t["ink"]),
    ]

    tiles_svg = []
    for idx, (val, label, color) in enumerate(tiles):
        col = idx % 2
        row = idx // 2
        tx = 24 + col * 194
        ty = 76 + row * 56
        tiles_svg.append(
            f'<rect x="{tx}" y="{ty}" width="184" height="48" rx="6" fill="{t["surface"]}" stroke="{t["line"]}" stroke-width="1"/>'
            f'<text x="{tx + 12}" y="{ty + 22}" fill="{color}" font-family="{MONO_FONT}" font-size="16" font-weight="700">{esc(val)}</text>'
            f'<text x="{tx + 12}" y="{ty + 39}" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="10.5">{esc(label)}</text>'
        )

    bar_x, bar_y, bar_w, bar_h = 24, 210, 378, 9
    bar_segments = []
    cur_x = float(bar_x)
    langs = m["languages"]
    total_pct = sum(p for _, p in langs) or 100.0
    for i, (lang, pct) in enumerate(langs):
        seg_w = (bar_w - cur_x + bar_x) if i == len(langs) - 1 else (bar_w * pct / total_pct)
        color = lang_colors.get(lang, lang_colors["Other"])
        bar_segments.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{max(0.0, seg_w):.2f}" height="{bar_h}" fill="{color}"/>'
        )
        cur_x += seg_w

    legend_svg = []
    for idx, (lang, pct) in enumerate(langs[:6]):
        col = idx % 3
        row = idx // 3
        lx = 24 + col * 129
        ly = 236 + row * 18
        color = lang_colors.get(lang, lang_colors["Other"])
        legend_svg.append(
            f'<circle cx="{lx + 4}" cy="{ly - 4}" r="3.2" fill="{color}"/>'
            f'<text x="{lx + 11}" y="{ly}" fill="{t["ink"]}" font-family="{MONO_FONT}" font-size="10.2">{esc(lang)}</text>'
            f'<text x="{lx + 120}" y="{ly}" text-anchor="end" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="10">{pct:.1f}%</text>'
        )

    # Fixed release column geometry so long tags never overlap repo names or the divider:
    # repo text: x=458..690 (max 32 chars), tag pill: x=698..778 (width 80, max 11 chars), date: x=836 (end)
    rel_svg = []
    rel_start_y = 106
    tag_x = 698.0
    tag_w = 80.0
    for idx, rel in enumerate(m["recent_releases"][:5]):
        ry = rel_start_y + idx * 30
        short_repo = truncate_text(rel["repo"], 30)
        short_tag = truncate_text(rel["tag"], 11)
        date = rel["date"]
        rel_svg.append(
            f'<circle cx="446" cy="{ry - 4}" r="2.8" fill="{t["mint"]}"/>'
            f'<text x="458" y="{ry}" fill="{t["ink"]}" font-family="{MONO_FONT}" font-size="11.3">{esc(short_repo)}</text>'
            f'<rect x="{tag_x:.1f}" y="{ry - 13}" width="{tag_w:.1f}" height="18" rx="4" fill="{t["surface"]}" stroke="{t["line"]}" stroke-width="1"/>'
            f'<text x="{tag_x + tag_w / 2:.1f}" y="{ry - 0.5}" text-anchor="middle" fill="{t["iris"]}" font-family="{MONO_FONT}" font-size="10.3" font-weight="600">{esc(short_tag)}</text>'
            f'<text x="836" y="{ry}" text-anchor="end" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="10.3">{esc(date[5:])}</text>'
        )

    orgs_title = " + ".join(ORGS)
    orgs_flag = ",".join(ORGS)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="GitHub telemetry and recent releases">
  <defs>
    <clipPath id="stats-win-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10"/>
    </clipPath>
    <clipPath id="bar-clip-{theme_name}">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4.5"/>
    </clipPath>
  </defs>

  <g clip-path="url(#stats-win-{theme_name})">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t["bg"]}"/>

    <rect x="0" y="0" width="{w}" height="34" fill="{t["surface"]}"/>
    <line x1="0" y1="34" x2="{w}" y2="34" stroke="{t["line"]}" stroke-width="1"/>
    <circle cx="20" cy="17" r="5" fill="{t["dot_r"]}" opacity="0.85"/>
    <circle cx="38" cy="17" r="5" fill="{t["dot_y"]}" opacity="0.85"/>
    <circle cx="56" cy="17" r="5" fill="{t["dot_g"]}" opacity="0.85"/>
    <text x="{w // 2}" y="21" text-anchor="middle" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="12">telemetry · {esc(orgs_title)}</text>
    <text x="{w - 18}" y="21" text-anchor="end" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="10.5">updated {esc(m["updated_at"])}</text>

    <text x="24" y="61" font-family="{MONO_FONT}" font-size="13">
      <tspan fill="{t["mint"]}" font-weight="700">❯</tspan>
      <tspan fill="{t["ink"]}"> gh stats</tspan>
      <tspan fill="{t["dim"]}"> --orgs {esc(orgs_flag)} --releases 5</tspan>
    </text>

    {''.join(tiles_svg)}

    <text x="24" y="201" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="11">PUBLIC CODEBASE LANGUAGES</text>
    <g clip-path="url(#bar-clip-{theme_name})">
      {''.join(bar_segments)}
    </g>
    {''.join(legend_svg)}

    <line x1="424" y1="74" x2="424" y2="256" stroke="{t["line"]}" stroke-width="1"/>

    <text x="444" y="84" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="11">RECENT PUBLIC RELEASES</text>
    {''.join(rel_svg)}
    <text x="444" y="254" fill="{t["dim"]}" font-family="{MONO_FONT}" font-size="10.2">Synced daily via GitHub Actions · public org &amp; personal repos</text>
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="none" stroke="{t["line"]}" stroke-width="1"/>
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
