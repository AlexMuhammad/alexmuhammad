"""
Builds README.md for the GitHub profile: ASCII art on the left, neofetch-style
info on the right, as real (selectable) text in a two-column table.
GitHub stats are fetched live from the GraphQL API.

Run locally:   GITHUB_TOKEN=$(gh auth token) python3 generate.py
Offline test:  python3 generate.py --offline
"""
import html
import json
import math
import os
import sys
import urllib.request

USERNAME = "AlexMuhammad"
WIDTH = 50  # characters per info line


# ---------------------------------------------------------------- left: ASCII
def torus(W=40, H=34, A=1.05, B=0.6, YS=0.62):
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
            ph += 0.02
        th += 0.07
    rows = [r for r in ("".join(r).rstrip() for r in out) if r.strip()]
    left = min(len(r) - len(r.lstrip()) for r in rows)
    return [r[left:] for r in rows]


# ---------------------------------------------------------------- stats
QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    following { totalCount }
    contributionsCollection { totalCommitContributions }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) {
      totalCount
      nodes { stargazerCount }
    }
  }
}"""


def fetch_stats():
    if "--offline" in sys.argv:
        return dict(repos="--", stars="--", commits="--", followers="--", following="--")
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
    return dict(
        repos=f"{u['repositories']['totalCount']:,}",
        stars=f"{sum(n['stargazerCount'] for n in u['repositories']['nodes']):,}",
        commits=f"{u['contributionsCollection']['totalCommitContributions']:,}",
        followers=f"{u['followers']['totalCount']:,}",
        following=f"{u['following']['totalCount']:,}",
    )


# ---------------------------------------------------------------- right: info
e = html.escape


def row(key, val, link=None):
    dots = WIDTH - len(f". {key}:") - len(val) - 2
    v = f'<a href="{link}">{e(val)}</a>' if link else e(val)
    return f". <b>{e(key)}</b>: {'.' * dots} {v}"


def pair(k1, v1, k2, v2):
    # two key/value pairs on one line: ". Repos: .... 12 | Stars: ...... 3"
    half = (WIDTH - 3) // 2
    a_dots = half - len(f". {k1}:") - len(v1) - 2
    b_dots = WIDTH - half - 3 - len(f"{k2}:") - len(v2) - 2
    return (f". <b>{k1}</b>: {'.' * a_dots} {v1} | "
            f"<b>{k2}</b>: {'.' * b_dots} {v2}")


def section(title):
    return f"- <b>{e(title)}</b> " + "-" * (WIDTH - len(title) - 3)


BLANK = "&nbsp;"  # a truly empty line would end the HTML block on GitHub


def info_lines(s):
    head = f"alex@{USERNAME}"
    return [
        f"<b>{head}</b> " + "-" * (WIDTH - len(head) - 1),
        row("Status", "Building (stable)"),
        row("OS", "Muh Alex Saputra"),
        row("Host", "Indonesia (local)"),
        row("Kernel", "Fullstack Engineer"),
        row("Shell", "Web3 Builder"),
        row("Languages", "TypeScript, Go, Solidity"),
        row("Backend", "Node.js, NestJS, Express, Hapi, Go"),
        row("Frontend", "React, Next.js, Astro, Vue, Angular"),
        row("Web3", "Solidity, Base, X Layer"),
        row("Focus.Web3", "DeFi, Stablecoin, RWA"),
        row("Focus.AI", "AI Agent, AI Trading Infra"),
        BLANK,
        section("Work"),
        row("Company", "IDRX"),
        row("Previously", "Centuari, Base, Astra"),
        row("Hobbies", "Contributing to open source"),
        BLANK,
        section("Contact"),
        row("Timezone", "WIB (UTC+7)"),
        row("Website", "alexmuhammad.tech", "https://alexmuhammad.tech"),
        row("LinkedIn", "in/muh-alex-saputra", "https://linkedin.com/in/muh-alex-saputra"),
        row("X", "@alexmuhammaddd", "https://x.com/alexmuhammaddd"),
        BLANK,
        section("GitHub Stats"),
        pair("Repos", s["repos"], "Stars", s["stars"]),
        pair("Commits", s["commits"], "Followers", s["followers"]),
        BLANK,
        e("// ship it, then make it better.".rjust(WIDTH)),
    ]


def build():
    art = "\n".join(e(r) for r in torus())
    info = "\n".join(info_lines(fetch_stats()))
    readme = (
        "<!-- Generated by generate.py: edit that file, not this one. -->\n"
        "<table>\n<tr>\n"
        f'<td valign="middle">\n<pre>\n{art}\n</pre>\n</td>\n'
        f'<td valign="top">\n<pre>\n{info}\n</pre>\n</td>\n'
        "</tr>\n</table>\n"
    )
    with open("README.md", "w") as f:
        f.write(readme)


if __name__ == "__main__":
    build()
