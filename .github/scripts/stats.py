"""生成主页数据卡 assets/stats.svg（配色跟 hero.svg / footer.svg 一致）。

只用标准库；需要环境变量 GITHUB_TOKEN，可选 GH_LOGIN（默认 yile2020）。
数字取访客在主页上能看到的口径：近一年贡献、commit、PR、自有仓库 Star / Fork 合计。
"""

import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

LOGIN = os.environ.get("GH_LOGIN", "yile2020")
OUT = Path(__file__).resolve().parents[2] / "assets" / "stats.svg"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      nodes { stargazerCount forkCount }
    }
  }
}
"""

LEVEL = {
    "NONE": ("#ffffff", "0.06"),
    "FIRST_QUARTILE": ("#065f46", "1"),
    "SECOND_QUARTILE": ("#059669", "1"),
    "THIRD_QUARTILE": ("#10b981", "1"),
    "FOURTH_QUARTILE": ("#6ee7b7", "1"),
}


def fetch() -> dict:
    token = os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if body.get("errors"):
        sys.exit(f"GraphQL errors: {body['errors']}")
    return body["data"]["user"]


def fmt(n: int) -> str:
    return f"{n:,}"


def render(user: dict) -> str:
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    repos = user["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)
    forks = sum(r["forkCount"] for r in repos)

    tiles = [
        (fmt(cal["totalContributions"]), "近一年贡献"),
        (fmt(cc["totalCommitContributions"]), "Commit"),
        (fmt(cc["totalPullRequestContributions"]), "Pull Request"),
        (fmt(stars), "Star"),
        (fmt(forks), "Fork"),
    ]

    w, h = 1000, 340
    parts: list[str] = []

    # 数字区：五等分
    pad, gap = 40, 14
    tw = (w - 2 * pad - gap * (len(tiles) - 1)) / len(tiles)
    for i, (num, label) in enumerate(tiles):
        x = pad + i * (tw + gap)
        parts.append(
            f'<rect x="{x:.1f}" y="62" width="{tw:.1f}" height="92" rx="14" '
            f'fill="#ffffff" fill-opacity="0.035" stroke="#ffffff" stroke-opacity="0.08"/>'
        )
        parts.append(
            f'<text x="{x + 20:.1f}" y="112" class="sans num" fill="url(#accent)">{num}</text>'
        )
        parts.append(
            f'<text x="{x + 20:.1f}" y="138" class="sans lbl" fill="#94a3b8">{label}</text>'
        )

    # 热力图
    weeks = cal["weeks"][-53:]
    cell, step = 12, 15.4
    gx = (w - (len(weeks) - 1) * step - cell) / 2
    gy = 196
    last_month = None
    for wi, week in enumerate(weeks):
        days = week["contributionDays"]
        first = datetime.fromisoformat(days[0]["date"])
        if first.month != last_month and first.day <= 7 and wi < len(weeks) - 2:
            parts.append(
                f'<text x="{gx + wi * step:.1f}" y="{gy - 10}" class="sans mon" fill="#64748b">{first.month}月</text>'
            )
        last_month = first.month
        for d in days:
            dow = (datetime.fromisoformat(d["date"]).weekday() + 1) % 7  # 周日在最上
            color, op = LEVEL.get(d["contributionLevel"], LEVEL["NONE"])
            parts.append(
                f'<rect x="{gx + wi * step:.1f}" y="{gy + dow * step:.1f}" width="{cell}" height="{cell}" '
                f'rx="2.5" fill="{color}" fill-opacity="{op}"><title>{d["date"]}：{d["contributionCount"]}</title></rect>'
            )

    # 图例
    ly = gy + 7 * step + 14
    lx = w - pad - 5 * 15 - 22
    parts.append(f'<text x="{lx - 8}" y="{ly + 10}" class="sans mon" fill="#64748b" text-anchor="end">少</text>')
    for i, key in enumerate(LEVEL):
        color, op = LEVEL[key]
        parts.append(
            f'<rect x="{lx + i * 15}" y="{ly}" width="11" height="11" rx="2.5" fill="{color}" fill-opacity="{op}"/>'
        )
    parts.append(f'<text x="{lx + 5 * 15 + 4}" y="{ly + 10}" class="sans mon" fill="#64748b">多</text>')

    today = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d")
    parts.append(
        f'<text x="{pad}" y="{ly + 10}" class="mono mon" fill="#475569">updated {today} · 每日自动生成</text>'
    )

    body = "\n  ".join(parts)
    desc = "，".join(f"{label} {num}" for num, label in tiles)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d">
  <title id="t">GitHub 活动</title>
  <desc id="d">{desc}</desc>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#0c1222"/>
      <stop offset="1" stop-color="#060910"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.1" cy="0" r="0.7">
      <stop offset="0" stop-color="#10b981" stop-opacity="0.22"/>
      <stop offset="1" stop-color="#10b981" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#34d399"/>
      <stop offset="0.6" stop-color="#2dd4bf"/>
      <stop offset="1" stop-color="#fbbf24"/>
    </linearGradient>
    <clipPath id="card"><rect width="{w}" height="{h}" rx="22"/></clipPath>
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif; }}
      .mono {{ font-family: "JetBrains Mono", "SF Mono", Menlo, Consolas, "Liberation Mono", monospace; }}
      .num {{ font-size: 34px; font-weight: 700; letter-spacing: -0.5px; }}
      .lbl {{ font-size: 14px; }}
      .mon {{ font-size: 11px; }}
      .ttl {{ font-size: 13px; letter-spacing: 1px; }}
    </style>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{w}" height="{h}" fill="url(#bg)"/>
    <rect width="{w}" height="{h}" fill="url(#glow)"/>
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="21.5" fill="none" stroke="#ffffff" stroke-opacity="0.09"/>
  <text x="{pad}" y="40" class="mono ttl" fill="#34d399">// GITHUB 活动</text>
  <text x="{w - pad}" y="40" class="mono ttl" fill="#64748b" text-anchor="end">@{LOGIN}</text>
  {body}
</svg>
"""


if __name__ == "__main__":
    OUT.write_text(render(fetch()), encoding="utf-8")
    print(f"wrote {OUT}")
