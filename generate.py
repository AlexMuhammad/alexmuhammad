"""
Builds the GitHub profile card: a spinning ASCII torus on the left, neofetch-style info
on the right, rendered as colored SVGs (dark_mode.svg / light_mode.svg).
README.md shows the one that matches the viewer's theme.
GitHub stats are fetched live from the GraphQL API.

GitHub strips colors from HTML in READMEs, which is why the card is an SVG.

Run locally:   GITHUB_TOKEN=$(gh auth token) python3 generate.py
Offline test:  python3 generate.py --offline
"""
import hashlib
import html
import json
import math
import os
import sys
import urllib.request

USERNAME = "AlexMuhammad"
WIDTH = 62  # characters per info line

FONT_SIZE = 16
CHAR_W = FONT_SIZE * 0.602  # monospace advance width
LINE_H = 22
PAD_X, PAD_Y = 36, 40
GAP = 3  # characters between the art and the info column

THEMES = {
    "dark": dict(
        bg="#0d1117", text="#c9d1d9", art="#c9d1d9",
        dot="#484f58", key="#d2a8ff", green="#7ee787", yellow="#e3b341",
        orange="#ffa657", blue="#79c0ff", red="#ff7b72", cyan="#56d4dd",
        muted="#8b949e",
    ),
    "light": dict(
        bg="#ffffff", text="#24292f", art="#57606a",
        dot="#afb8c1", key="#8250df", green="#1a7f37", yellow="#9a6700",
        orange="#bc4c00", blue="#0969da", red="#cf222e", cyan="#1b7c83",
        muted="#6e7781",
    ),
}


# ---------------------------------------------------------------- left: ASCII
def torus(W=48, H=44, A=1.05, B=0.6, YS=0.62):
    chars = ".,-~:;=!*#$@"
    R1, R2, K2 = 1.0, 2.0, 5.0
    K1 = W * K2 * 3 / (8 * (R1 + R2))
    out = [[" "] * W for _ in range(H)]
    zb = [[0.0] * W for _ in range(H)]
    cA, sA, cB, sB = math.cos(A), math.sin(A), math.cos(B), math.sin(B)
    th = 0.0
    while th < 2 * math.pi:
        ct, st = math.cos(th), math.sin(th)
        ph = 0.0
        while ph < 2 * math.pi:
            cp, sp = math.cos(ph), math.sin(ph)
            cx, cy = R2 + R1 * ct, R1 * st
            x = cx * (cB * cp + sA * sB * sp) - cy * cA * sB
            y = cx * (sB * cp - sA * cB * sp) + cy * cA * cB
            z = K2 + cA * cx * sp + cy * sA
            ooz = 1 / z
            xp = int(W / 2 + K1 * ooz * x)
            yp = int(H / 2 - K1 * ooz * y * YS)
            L = cp * ct * sB - cA * ct * sp - sA * st + cB * (cA * st - ct * sA * sp)
            if 0 <= xp < W and 0 <= yp < H and L > 0 and ooz > zb[yp][xp]:
                zb[yp][xp] = ooz
                out[yp][xp] = chars[min(int(L * 8), len(chars) - 1)]
            ph += 0.015
        th += 0.05
    return ["".join(r).rstrip() for r in out]


FRAMES = 60       # frames per full spin
SPIN_SECONDS = 6  # duration of one loop


def torus_frames():
    """Frames of a spinning torus, trimmed to one shared bounding box so the
    donut doesn't jump around between frames."""
    frames = [torus(A=1.05 + 2 * math.pi * i / FRAMES, B=0.6 + 2 * math.pi * i / FRAMES)
              for i in range(FRAMES)]
    used = [y for y in range(len(frames[0])) if any(f[y].strip() for f in frames)]
    top, bottom = used[0], used[-1] + 1
    left = min(len(r) - len(r.lstrip()) for f in frames for r in f if r.strip())
    return [[r[left:] for r in f[top:bottom]] for f in frames]


# ---------------------------------------------------------------- stats
QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    following { totalCount }
    pullRequests { totalCount }
    contributionsCollection { totalCommitContributions restrictedContributionsCount }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) {
      totalCount
      nodes { stargazerCount }
    }
  }
}"""


def fetch_stats():
    if "--offline" in sys.argv:
        return dict(repos="--", stars="--", commits="--", prs="--",
                    followers="--", following="--")
    token = os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        raise SystemExit(f"GitHub API error: {data['errors']}")
    u = data["data"]["user"]
    cc = u["contributionsCollection"]
    return dict(
        repos=f"{u['repositories']['totalCount']:,}",
        stars=f"{sum(n['stargazerCount'] for n in u['repositories']['nodes']):,}",
        commits=f"{cc['totalCommitContributions'] + cc['restrictedContributionsCount']:,}",
        prs=f"{u['pullRequests']['totalCount']:,}",
        followers=f"{u['followers']['totalCount']:,}",
        following=f"{u['following']['totalCount']:,}",
    )


# ---------------------------------------------------------------- right: info
# A line is a list of (text, color-class) segments.

def row(key, val, kc="key", vc="text"):
    dots = WIDTH - len(f". {key}: ") - len(val) - 1
    return [(". ", "text"), (key, kc), (": ", "text"), ("." * dots + " ", "dot"), (val, vc)]


def pair(k1, v1, k2, v2, kc="red", vc="yellow"):
    half = (WIDTH - 3) // 2
    a_dots = half - len(f". {k1}: ") - len(v1) - 1
    b_dots = WIDTH - half - 3 - len(f"{k2}: ") - len(v2) - 1
    return [(". ", "text"), (k1, kc), (": ", "text"), ("." * a_dots + " ", "dot"),
            (v1, vc), (" | ", "dot"), (k2, kc), (": ", "text"),
            ("." * b_dots + " ", "dot"), (v2, vc)]


def section(title):
    return [("- ", "text"), (title, "orange"), (" " + "-" * (WIDTH - len(title) - 3), "dot")]


BLANK = []


def info_lines(s):
    return [
        [("alex", "green"), ("@", "text"), (USERNAME, "blue"),
         (" " + "-" * (WIDTH - len(USERNAME) - 6), "dot")],
        row("Status", "Building (stable)", vc="green"),
        row("OS", "Muh Alex Saputra"),
        row("Host", "Indonesia (local)"),
        row("Kernel", "Fullstack Engineer", vc="yellow"),
        row("Shell", "Web3 Builder", vc="yellow"),
        row("Languages.Programming", "TypeScript, Go, Solidity", vc="blue"),
        row("Stack.Backend", "Node.js, NestJS, Express, Hapi, Go", vc="red"),
        row("Stack.Frontend", "React, Next.js, Astro, Vue, Angular", vc="cyan"),
        row("Stack.Web3", "Solidity, Base, X Layer", vc="blue"),
        row("Focus.Web3", "DeFi, Stablecoin, RWA", vc="green"),
        row("Focus.AI", "AI Agent, AI Trading Infra", vc="orange"),
        BLANK,
        section("Work"),
        row("Company", "IDRX", kc="cyan", vc="green"),
        row("Previously", "Centuari, Base, Astra", kc="cyan"),
        row("Hobbies", "Contributing to open source", kc="cyan"),
        BLANK,
        section("Contact"),
        row("Timezone", "WIB (UTC+7)", kc="cyan"),
        row("Website", "alexmuhammad.tech", kc="cyan", vc="blue"),
        row("LinkedIn", "in/muh-alex-saputra", kc="cyan", vc="blue"),
        row("X", "@alexmuhammaddd", kc="cyan", vc="blue"),
        BLANK,
        section("GitHub"),
        pair("Repos", s["repos"], "Stars", s["stars"]),
        pair("Commits", s["commits"], "PRs", s["prs"]),
        pair("Followers", s["followers"], "Following", s["following"]),
        BLANK,
        [("// ship it, then make it better.".rjust(WIDTH), "muted")],
    ]


# ---------------------------------------------------------------- SVG
e = html.escape


def svg(theme, art, info):
    t = THEMES[theme]
    art_w = max(len(r) for f in art for r in f)
    info_x = PAD_X + (art_w + GAP) * CHAR_W
    width = round(info_x + WIDTH * CHAR_W + PAD_X)
    height = round(2 * PAD_Y + (len(info) - 1) * LINE_H + FONT_SIZE)

    style = "\n".join(f".{k}{{fill:{v}}}" for k, v in t.items() if k != "bg")
    # each frame is visible for 1/FRAMES of the loop; negative delays stagger them
    step = SPIN_SECONDS / FRAMES
    style += (
        f"\n.f{{visibility:hidden;animation:spin {SPIN_SECONDS}s steps(1,end) infinite}}"
        f"\n@keyframes spin{{0%{{visibility:visible}}{100 / FRAMES:.4f}%{{visibility:hidden}}"
        "100%{visibility:hidden}}"
        "\n@media (prefers-reduced-motion:reduce){.f{animation:none}.f0{visibility:visible}}"
    )
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="ui-monospace, SFMono-Regular, '
        f'Menlo, Consolas, \'Liberation Mono\', monospace" font-size="{FONT_SIZE}px">',
        f"<style>\ntext{{white-space:pre}}\n{style}\n</style>",
        f'<rect width="{width}" height="{height}" fill="{t["bg"]}"/>',
    ]

    # art, vertically centered against the info column
    first = PAD_Y + FONT_SIZE
    info_mid = first + (len(info) - 1) * LINE_H / 2
    art_top = info_mid - (len(art[0]) - 1) * LINE_H / 2
    for n, frame in enumerate(art):
        delay = n * step - SPIN_SECONDS
        out.append(f'<text x="{PAD_X}" y="{art_top:.1f}" class="art f f{n}" '
                   f'style="animation-delay:{delay:.2f}s" xml:space="preserve">')
        for i, r in enumerate(frame):
            dy = 0 if i == 0 else LINE_H
            out.append(f'<tspan x="{PAD_X}" dy="{dy}">{e(r)}</tspan>')
        out.append("</text>")

    for i, line in enumerate(info):
        if not line:
            continue
        y = first + i * LINE_H
        spans = "".join(f'<tspan class="{c}">{e(txt)}</tspan>' for txt, c in line)
        out.append(f'<text x="{info_x:.1f}" y="{y}" xml:space="preserve">{spans}</text>')

    out.append("</svg>")
    return "\n".join(out) + "\n"


README = """\
<!-- Generated by generate.py: edit that file, not this one. -->
<a href="https://github.com/{user}#gh-dark-mode-only"><img alt="alex@{user}: Fullstack Engineer and Web3 Builder" src="dark_mode.svg?v={dark_v}#gh-dark-mode-only"></a><a href="https://github.com/{user}#gh-light-mode-only"><img alt="alex@{user}: Fullstack Engineer and Web3 Builder" src="light_mode.svg?v={light_v}#gh-light-mode-only"></a>

<p align="center">
  <a href="https://alexmuhammad.tech">Website</a> ·
  <a href="https://linkedin.com/in/muh-alex-saputra">LinkedIn</a> ·
  <a href="https://x.com/alexmuhammaddd">X</a>
</p>
"""


def build():
    art = torus_frames()
    info = info_lines(fetch_stats())
    versions = {}
    for theme in THEMES:
        content = svg(theme, art, info)
        with open(f"{theme}_mode.svg", "w") as f:
            f.write(content)
        # cache-buster: browsers keep old SVGs at the same URL for a while
        versions[f"{theme}_v"] = hashlib.sha1(content.encode()).hexdigest()[:8]
    with open("README.md", "w") as f:
        f.write(README.format(user=USERNAME, **versions))


if __name__ == "__main__":
    build()
