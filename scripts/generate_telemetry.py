#!/usr/bin/env python3
"""
Generate bespoke Cyber-Obsidian themed SVG telemetry cards for KLOKESHWARREDDY.
Zero external dependencies (Python 3 stdlib only).
Produces:
  - assets/stats-card.svg
  - assets/langs-card.svg
  - assets/activity-graph.svg
"""

import datetime
import json
import math
import os
import urllib.error
import urllib.request

USERNAME = os.environ.get("GH_USERNAME", "KLOKESHWARREDDY")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

# Solo Leveling / Shadow Monarch language palette
LANG_COLORS = {
    "JavaScript": "#00d4ff",
    "TypeScript": "#9d4edd",
    "Python": "#4361ee",
    "HTML": "#f5b700",
    "CSS": "#48bfe3",
    "Java": "#7400b8",
    "C": "#5e60ce",
    "C++": "#c77dff",
    "Shell": "#64dfdf",
    "Dockerfile": "#4ea8de",
    "SQL": "#ff2a6d",
}

EXCLUDE_LANGS = {"Jupyter Notebook", "Batchfile", "Makefile", "Procfile"}


def api_get(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "KLOKESHWARREDDY-Telemetry-Generator",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def graphql_query(query: str, variables: dict):
    if not TOKEN:
        return None
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "KLOKESHWARREDDY-Telemetry-Generator",
    }
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request("https://api.github.com/graphql", data=payload, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_data():
    user = api_get(f"https://api.github.com/users/{USERNAME}")
    repos = api_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")

    own_repos = [r for r in repos if not r.get("fork")]
    total_stars = sum(r.get("stargazers_count", 0) for r in own_repos)
    total_forks = sum(r.get("forks_count", 0) for r in own_repos)

    lang_bytes = {}
    for r in own_repos:
        try:
            rl = api_get(r["languages_url"])
            for lang, b in rl.items():
                if lang in EXCLUDE_LANGS:
                    continue
                lang_bytes[lang] = lang_bytes.get(lang, 0) + b
        except Exception:
            pass

    total_contributions = None
    daily_counts = []
    gql = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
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
      }
    }
    """
    try:
        res = graphql_query(gql, {"login": USERNAME})
        if res and "data" in res and res["data"].get("user"):
            cal = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            total_contributions = cal.get("totalContributions")
            for w in cal.get("weeks", []):
                for d in w.get("contributionDays", []):
                    daily_counts.append((d["date"], d["contributionCount"]))
    except Exception:
        pass

    if not daily_counts:
        today = datetime.date.today()
        by_day = {(today - datetime.timedelta(days=i)).isoformat(): 0 for i in range(29, -1, -1)}
        try:
            events = api_get(f"https://api.github.com/users/{USERNAME}/events/public?per_page=100")
            for ev in events:
                day = ev.get("created_at", "")[:10]
                if day in by_day:
                    if ev.get("type") == "PushEvent":
                        by_day[day] += max(1, len(ev.get("payload", {}).get("commits", [])))
                    else:
                        by_day[day] += 1
        except Exception:
            pass
        daily_counts = sorted(by_day.items())
    else:
        daily_counts = daily_counts[-30:]

    if total_contributions is None:
        total_contributions = sum(c for _, c in daily_counts)

    created = user.get("created_at", "2024-07-17T00:00:00Z")[:10]
    try:
        dt = datetime.datetime.strptime(created, "%Y-%m-%d")
        since_label = dt.strftime("%b %Y")
    except Exception:
        since_label = "Jul 2024"

    return {
        "public_repos": user.get("public_repos", len(repos)),
        "own_repos": len(own_repos),
        "followers": user.get("followers", 0),
        "stars": total_stars,
        "forks": total_forks,
        "total_contributions": total_contributions,
        "since_label": since_label,
        "lang_bytes": lang_bytes,
        "daily_counts": daily_counts,
    }


def render_stats_card(data: dict) -> str:
    repos = data["public_repos"]
    own = data["own_repos"]
    stars = data["stars"]
    contribs = data["total_contributions"]
    since = data["since_label"]

    score = min(0.95, max(0.35, (contribs / 300.0) * 0.55 + (repos / 20.0) * 0.35 + (stars / 10.0) * 0.10))
    circ = 2 * math.pi * 34
    dashoffset = circ * (1 - score)
    rank = "S" if contribs >= 400 else ("A" if contribs >= 150 else ("B" if contribs >= 40 else ("C" if contribs >= 10 else "E")))

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 380 195" width="380" height="195" role="img" aria-label="Player Status: {repos} public repositories, {own} original projects, {stars} stars, {contribs} contributions">
<defs>
  <linearGradient id="card" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b1133"/><stop offset="1" stop-color="#02030a"/></linearGradient>
  <linearGradient id="shim" x1="0" x2="1"><stop offset="0" stop-color="#00d4ff" stop-opacity="0"/><stop offset=".5" stop-color="#eef8ff"/><stop offset="1" stop-color="#9d4edd" stop-opacity="0"/></linearGradient>
  <linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#00d4ff"/><stop offset="1" stop-color="#9d4edd"/></linearGradient>
  <clipPath id="clip"><rect width="380" height="195" rx="12"/></clipPath>
</defs>
<style>
  .mono{{font-family:'SFMono-Regular',Consolas,'Liberation Mono','Courier New',monospace}}
  .sans{{font-family:'Segoe UI','Helvetica Neue',Arial,sans-serif}}
  @keyframes sweep{{0%{{transform:translateX(-160px);opacity:0}}15%{{opacity:1}}85%{{opacity:1}}100%{{transform:translateX(480px);opacity:0}}}}
  @keyframes pulse{{0%,100%{{opacity:.55}}50%{{opacity:1}}}}
  @keyframes spin{{to{{transform:rotate(360deg)}}}}
  .sh{{animation:sweep 6s ease-in-out infinite}}
  .gp{{animation:pulse 2.8s ease-in-out infinite}}
  .orb{{transform-box:fill-box;transform-origin:center;animation:spin 18s linear infinite}}
</style>
<g clip-path="url(#clip)">
  <rect width="380" height="195" fill="url(#card)"/>
  <rect class="sh" x="0" y="0" width="120" height="2.2" fill="url(#shim)"/>
  <path d="M12 26 L12 12 L26 12" fill="none" stroke="#00d4ff" stroke-width="1.4" stroke-linecap="round"/>
  <path d="M368 169 L368 183 L354 183" fill="none" stroke="#9d4edd" stroke-width="1.4" stroke-linecap="round"/>

  <text class="mono" x="24" y="34" font-size="11.5" font-weight="700" letter-spacing="2.8" fill="#00d4ff">PLAYER STATUS</text>
  <line x1="24" y1="45" x2="242" y2="45" stroke="#1c2d6e"/>

  <g font-size="12.5">
    <polygon points="30,66 34,70 30,74 26,70" fill="#00d4ff"/>
    <text class="sans" x="42" y="73" fill="#a9c8f5">Public Gates (Repos)</text>
    <text class="mono" x="238" y="73" font-weight="700" text-anchor="end" fill="#eef8ff">{repos}</text>

    <polygon points="30,93 34,97 30,101 26,97" fill="#4361ee"/>
    <text class="sans" x="42" y="100" fill="#a9c8f5">Original Projects</text>
    <text class="mono" x="238" y="100" font-weight="700" text-anchor="end" fill="#eef8ff">{own}</text>

    <polygon points="30,120 34,124 30,128 26,124" fill="#9d4edd"/>
    <text class="sans" x="42" y="127" fill="#a9c8f5">Stars Earned</text>
    <text class="mono" x="238" y="127" font-weight="700" text-anchor="end" fill="#eef8ff">{stars}</text>

    <polygon points="30,147 34,151 30,155 26,151" fill="#00d4ff"/>
    <text class="sans" x="42" y="154" fill="#a9c8f5">Mana Activity</text>
    <text class="mono" x="238" y="154" font-weight="700" text-anchor="end" fill="#eef8ff">{contribs}</text>

    <polygon points="30,173 34,177 30,181 26,177" fill="#f5b700"/>
    <text class="sans" x="42" y="180" fill="#a9c8f5">Awakened</text>
    <text class="mono" x="238" y="180" font-weight="700" text-anchor="end" fill="#00d4ff">{since}</text>
  </g>

  <line x1="258" y1="30" x2="258" y2="176" stroke="#1c2d6e"/>
  <g transform="translate(318,102)">
    <circle class="orb" r="41" fill="none" stroke="#9d4edd" stroke-opacity=".55" stroke-width="1.2" stroke-dasharray="4 6"/>
    <circle r="34" fill="#02030a" stroke="#152254" stroke-width="5"/>
    <circle r="34" fill="none" stroke="url(#ringGrad)" stroke-width="5" stroke-linecap="round"
            stroke-dasharray="{circ:.1f}" stroke-dashoffset="{dashoffset:.1f}" transform="rotate(-90)" class="gp"/>
    <text class="sans" x="0" y="9" font-size="26" font-weight="800" text-anchor="middle" fill="#eef8ff">{rank}</text>
    <text class="mono" x="0" y="58" font-size="9" letter-spacing="2.2" text-anchor="middle" fill="#9d4edd">RANK</text>
  </g>
</g>
<rect x=".5" y=".5" width="379" height="194" rx="12" fill="none" stroke="#1c2d6e"/>
</svg>
'''


def render_langs_card(data: dict) -> str:
    lang_bytes = data["lang_bytes"]
    sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:6]
    if not sorted_langs:
        sorted_langs = [("JavaScript", 1), ("TypeScript", 1)]
    total = sum(v for _, v in sorted_langs) or 1

    bar_x = 24
    bar_w = 332
    bar_y = 56
    bar_h = 10
    cur_x = float(bar_x)
    segments = []
    for i, (lang, val) in enumerate(sorted_langs):
        pct = val / total
        w = (bar_x + bar_w - cur_x) if i == len(sorted_langs) - 1 else max(4.0, bar_w * pct)
        color = LANG_COLORS.get(lang, "#00d4ff")
        segments.append(f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{w:.1f}" height="{bar_h}" fill="{color}"/>')
        cur_x += w

    legend = []
    for i, (lang, val) in enumerate(sorted_langs):
        pct = (val / total) * 100.0
        col = i % 2
        row = i // 2
        lx = 24 + col * 174
        ly = 96 + row * 31
        color = LANG_COLORS.get(lang, "#00d4ff")
        legend.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>'
            f'<text class="sans" x="{lx + 17}" y="{ly}" font-size="12.5" fill="#eef8ff">{lang}</text>'
            f'<text class="mono" x="{lx + 158}" y="{ly}" font-size="11.5" font-weight="700" text-anchor="end" fill="#a9c8f5">{pct:.1f}%</text>'
        )

    top_summary = ", ".join(f"{l} {(v/total)*100:.1f}%" for l, v in sorted_langs[:3])

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 380 195" width="380" height="195" role="img" aria-label="Top Languages: {top_summary}">
<defs>
  <linearGradient id="card" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b1133"/><stop offset="1" stop-color="#02030a"/></linearGradient>
  <linearGradient id="shim" x1="0" x2="1"><stop offset="0" stop-color="#00d4ff" stop-opacity="0"/><stop offset=".5" stop-color="#eef8ff"/><stop offset="1" stop-color="#9d4edd" stop-opacity="0"/></linearGradient>
  <clipPath id="clip"><rect width="380" height="195" rx="12"/></clipPath>
  <clipPath id="barclip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5"/></clipPath>
</defs>
<style>
  .mono{{font-family:'SFMono-Regular',Consolas,'Liberation Mono','Courier New',monospace}}
  .sans{{font-family:'Segoe UI','Helvetica Neue',Arial,sans-serif}}
  @keyframes sweep{{0%{{transform:translateX(-160px);opacity:0}}15%{{opacity:1}}85%{{opacity:1}}100%{{transform:translateX(480px);opacity:0}}}}
  .sh{{animation:sweep 6s ease-in-out 1.5s infinite}}
</style>
<g clip-path="url(#clip)">
  <rect width="380" height="195" fill="url(#card)"/>
  <rect class="sh" x="0" y="0" width="120" height="2.2" fill="url(#shim)"/>
  <path d="M12 26 L12 12 L26 12" fill="none" stroke="#00d4ff" stroke-width="1.4" stroke-linecap="round"/>
  <path d="M368 169 L368 183 L354 183" fill="none" stroke="#9d4edd" stroke-width="1.4" stroke-linecap="round"/>

  <text class="mono" x="24" y="34" font-size="11.5" font-weight="700" letter-spacing="2.8" fill="#00d4ff">SKILL LANGUAGES</text>
  <text class="mono" x="356" y="34" font-size="9.5" letter-spacing="1.5" text-anchor="end" fill="#5e75ad">SOURCE CODE</text>

  <g clip-path="url(#barclip)">
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="#141e4a"/>
    {''.join(segments)}
  </g>

  {''.join(legend)}

  <line x1="24" y1="174" x2="356" y2="174" stroke="#1c2d6e" stroke-opacity=".7"/>
  <text class="mono" x="190" y="187" font-size="9" letter-spacing="2" text-anchor="middle" fill="#5e75ad">AUTO-SYNCED FROM GITHUB REPOS</text>
</g>
<rect x=".5" y=".5" width="379" height="194" rx="12" fill="none" stroke="#1c2d6e"/>
</svg>
'''


def render_activity_graph(data: dict) -> str:
    daily = data["daily_counts"]
    if not daily:
        today = datetime.date.today()
        daily = [((today - datetime.timedelta(days=i)).isoformat(), 0) for i in range(29, -1, -1)]

    n = len(daily)
    counts = [c for _, c in daily]
    max_c = max(max(counts), 4)
    y_max = int(math.ceil(max_c / 4.0) * 4)
    total_30d = sum(counts)
    peak_c = max(counts)
    active_days = sum(1 for c in counts if c > 0)

    pad_l, pad_r, pad_t, pad_b = 76, 44, 72, 56
    w, h = 1200, 310
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b

    pts = []
    for i, (d_str, c) in enumerate(daily):
        x = pad_l + (plot_w * i / max(1, n - 1))
        y = pad_t + plot_h - (plot_h * (c / y_max))
        pts.append((x, y, d_str, c))

    line_parts = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(len(pts) - 1):
        x0, y0 = pts[i][0], pts[i][1]
        x1, y1 = pts[i + 1][0], pts[i + 1][1]
        cx = (x0 + x1) / 2.0
        line_parts.append(f"C {cx:.1f} {y0:.1f}, {cx:.1f} {y1:.1f}, {x1:.1f} {y1:.1f}")
    line_d = " ".join(line_parts)
    area_d = f"{line_d} L {pts[-1][0]:.1f} {pad_t + plot_h:.1f} L {pts[0][0]:.1f} {pad_t + plot_h:.1f} Z"

    grid_svg = []
    for step in range(5):
        val = int(y_max * step / 4)
        gy = pad_t + plot_h - (plot_h * step / 4)
        grid_svg.append(
            f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{w - pad_r}" y2="{gy:.1f}" stroke="#172459" stroke-dasharray="4 6"/>'
            f'<text class="mono" x="{pad_l - 14}" y="{gy + 4:.1f}" font-size="10.5" text-anchor="end" fill="#5e75ad">{val}</text>'
        )

    x_labels = []
    for i in range(0, n, 5):
        x, _, d_str, _ = pts[i]
        short = d_str[5:]
        x_labels.append(f'<text class="mono" x="{x:.1f}" y="{h - 24}" font-size="10" text-anchor="middle" fill="#5e75ad">{short}</text>')
    if (n - 1) % 5 != 0:
        x, _, d_str, _ = pts[-1]
        x_labels.append(f'<text class="mono" x="{x:.1f}" y="{h - 24}" font-size="10" text-anchor="middle" fill="#00d4ff">{d_str[5:]}</text>')

    nodes_svg = []
    for x, y, _, c in pts:
        if c > 0:
            r = 4.8 if c == peak_c and peak_c > 0 else 3.4
            fill = "#eef8ff" if c == peak_c and peak_c > 0 else "#00d4ff"
            nodes_svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="#02030a" stroke-width="1.6"/>')
        else:
            nodes_svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2" fill="#203070"/>')

    updated = datetime.datetime.now(datetime.timezone.utc).strftime("%b %d, %Y")

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Activity Log over the last 30 days: {total_30d} events across {active_days} active days, peak {peak_c}">
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#02030a"/><stop offset="1" stop-color="#110929"/></linearGradient>
  <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#00d4ff" stop-opacity=".34"/><stop offset=".6" stop-color="#9d4edd" stop-opacity=".14"/><stop offset="1" stop-color="#02030a" stop-opacity="0"/></linearGradient>
  <linearGradient id="lineGrad" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#9d4edd"/><stop offset=".5" stop-color="#4361ee"/><stop offset="1" stop-color="#00d4ff"/></linearGradient>
  <linearGradient id="shim" x1="0" x2="1"><stop offset="0" stop-color="#00d4ff" stop-opacity="0"/><stop offset=".5" stop-color="#eef8ff"/><stop offset="1" stop-color="#9d4edd" stop-opacity="0"/></linearGradient>
  <clipPath id="clip"><rect width="{w}" height="{h}" rx="16"/></clipPath>
</defs>
<style>
  .mono{{font-family:'SFMono-Regular',Consolas,'Liberation Mono','Courier New',monospace}}
  .sans{{font-family:'Segoe UI','Helvetica Neue',Arial,sans-serif}}
  @keyframes sweep{{0%{{transform:translateX(-260px);opacity:0}}10%{{opacity:1}}90%{{opacity:1}}100%{{transform:translateX(1460px);opacity:0}}}}
  .sh{{animation:sweep 7.5s ease-in-out infinite}}
</style>
<g clip-path="url(#clip)">
  <rect width="{w}" height="{h}" fill="url(#sky)"/>
  <rect class="sh" x="0" y="0" width="220" height="2.4" fill="url(#shim)"/>

  <path d="M16 38 L16 16 L38 16" fill="none" stroke="#00d4ff" stroke-width="1.6" stroke-linecap="round"/>
  <path d="M1184 38 L1184 16 L1162 16" fill="none" stroke="#9d4edd" stroke-width="1.6" stroke-linecap="round"/>
  <path d="M16 272 L16 294 L38 294" fill="none" stroke="#9d4edd" stroke-width="1.6" stroke-linecap="round"/>
  <path d="M1184 272 L1184 294 L1162 294" fill="none" stroke="#00d4ff" stroke-width="1.6" stroke-linecap="round"/>

  <text class="mono" x="34" y="42" font-size="12" font-weight="700" letter-spacing="3.2" fill="#00d4ff">30-DAY MANA WAVE</text>
  <text class="mono" x="252" y="42" font-size="10.5" letter-spacing="2" fill="#5e75ad">SYNCED {updated.upper()}</text>

  <rect x="752" y="24" width="134" height="26" rx="4" fill="#02030a" fill-opacity=".85" stroke="#1c2d6e"/>
  <text class="mono" x="819" y="41" font-size="10.5" text-anchor="middle" fill="#eef8ff">30D: <tspan fill="#00d4ff" font-weight="700">{total_30d}</tspan></text>

  <rect x="896" y="24" width="134" height="26" rx="4" fill="#02030a" fill-opacity=".85" stroke="#1c2d6e"/>
  <text class="mono" x="963" y="41" font-size="10.5" text-anchor="middle" fill="#eef8ff">PEAK: <tspan fill="#9d4edd" font-weight="700">{peak_c}/DAY</tspan></text>

  <rect x="1040" y="24" width="124" height="26" rx="4" fill="#02030a" fill-opacity=".85" stroke="#1c2d6e"/>
  <text class="mono" x="1102" y="41" font-size="10.5" text-anchor="middle" fill="#eef8ff">ACTIVE: <tspan fill="#f5b700" font-weight="700">{active_days}D</tspan></text>

  {''.join(grid_svg)}
  <path d="{area_d}" fill="url(#areaGrad)"/>
  <path d="{line_d}" fill="none" stroke="url(#lineGrad)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
  {''.join(nodes_svg)}
  {''.join(x_labels)}
</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="16" fill="none" stroke="#1c2d6e"/>
</svg>
'''


def main():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    data = fetch_github_data()

    outputs = {
        "stats-card.svg": render_stats_card(data),
        "langs-card.svg": render_langs_card(data),
        "activity-graph.svg": render_activity_graph(data),
    }
    for fname, content in outputs.items():
        path = os.path.join(ASSETS_DIR, fname)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print(f"Generated {path}")


if __name__ == "__main__":
    main()
