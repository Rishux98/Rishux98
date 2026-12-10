"""Generate an animated SVG profile card with an ASCII-art portrait of the GitHub avatar.

Run:  python scripts/generate_card.py
Needs: pip install pillow
Optional env: GITHUB_TOKEN (enables the contributions count + higher rate limits)
"""

import io
import json
import os
import urllib.request
from xml.sax.saxutils import escape

from PIL import Image, ImageEnhance, ImageOps

# ----------------------------------------------------------------- edit me
USERNAME = "Rishux98"
DISPLAY_NAME = ["Rishav", "Raj"]          # one line per entry
TAGLINE = "Python / JavaScript / Web"     # shown under the name
LOCATION = ""                             # e.g. "Bihar, India" ("" hides it)
ACCENT = "#3b82f6"                        # blue accent, like the reference
INVERT = True                             # True if your photo comes out "negative"
OUT = "assets/profile-card.svg"
# -------------------------------------------------------------------------

W, H = 1200, 720
RAMP = " .'`^\",:;Il!i><~+_-?][}{1)(|tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
COLS, ROWS = 96, 60
CHAR_W, LINE_H = 4.6, 7.6
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def http(url, data=None):
    headers = {"User-Agent": "profile-card-generator", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def stats():
    user = json.loads(http(f"https://api.github.com/users/{USERNAME}"))
    stars, page = 0, 1
    while True:
        repos = json.loads(http(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&page={page}"))
        stars += sum(r.get("stargazers_count", 0) for r in repos if not r.get("fork"))
        if len(repos) < 100:
            break
        page += 1
    contributions = "—"
    if TOKEN:
        q = {"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions}}}}",
             "variables": {"u": USERNAME}}
        try:
            res = json.loads(http("https://api.github.com/graphql", json.dumps(q).encode()))
            contributions = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
        except Exception as e:  # keep the card working even if GraphQL fails
            print("contributions lookup failed:", e)
    return user, {
        "REPOSITORIES": user.get("public_repos", 0),
        "STARS": stars,
        "CONTRIBUTIONS": contributions,
        "FOLLOWERS": user.get("followers", 0),
    }


def ascii_rows(avatar_url):
    img = Image.open(io.BytesIO(http(avatar_url + "&s=460"))).convert("L")
    img = ImageOps.autocontrast(img, cutoff=2)
    img = ImageEnhance.Contrast(img).enhance(1.25)
    if INVERT:
        img = ImageOps.invert(img)
    # crop to the drawn content (square, with a little padding) so it fills the frame
    box = img.point(lambda v: 255 if v > 60 else 0).getbbox()
    if box:
        l, t, r, b = box
        side = int(max(r - l, b - t) * 1.08)
        cx, cy = (l + r) // 2, (t + b) // 2
        img = ImageOps.expand(img, border=side // 2, fill=0)
        cx, cy = cx + side // 2, cy + side // 2
        img = img.crop((cx - side // 2, cy - side // 2, cx + side // 2, cy + side // 2))
    img = img.resize((COLS, ROWS), Image.LANCZOS)
    px = img.load()
    cx, cy = (COLS - 1) / 2, (ROWS - 1) / 2
    rows = []
    for y in range(ROWS):
        line = []
        for x in range(COLS):
            # soft circular vignette so the portrait melts into the background
            d = (((x - cx) / cx) ** 2 + ((y - cy) / cy) ** 2) ** 0.5
            fade = max(0.0, min(1.0, (1.15 - d) / 0.2))
            v = px[x, y] / 255 * fade
            line.append(RAMP[int(v * (len(RAMP) - 1))])
        rows.append("".join(line))
    return rows


def fmt(n):
    return f"{n:,}" if isinstance(n, int) else str(n)


def build_svg(rows, numbers):
    pw, ph = COLS * CHAR_W, ROWS * LINE_H
    px0, py0 = 1110 - pw, 80 + (470 - ph) / 2
    pcx, pcy = px0 + pw / 2, py0 + ph / 2

    art = []
    for i, r in enumerate(rows):
        art.append(
            f'<text x="{px0:.1f}" y="{py0 + (i + 1) * LINE_H:.1f}" textLength="{pw:.1f}" '
            f'lengthAdjust="spacing" class="a" style="animation-delay:{i * 0.025:.3f}s">{escape(r)}</text>'
        )

    name = "".join(
        f'<text x="80" y="{250 + i * 92}" class="name" style="animation-delay:{0.3 + i * 0.25}s">{escape(n)}</text>'
        for i, n in enumerate(DISPLAY_NAME)
    )
    sub_y = 250 + len(DISPLAY_NAME) * 92 - 20
    loc = f'<text x="80" y="{sub_y + 32}" class="mono dim">{escape(LOCATION)}</text>' if LOCATION else ""

    cells = []
    for i, (label, val) in enumerate(numbers.items()):
        x = 80 + i * 262
        cells.append(
            f'<g class="stat" style="animation-delay:{1.2 + i * 0.15}s">'
            f'<text x="{x}" y="622" class="label">{label}</text>'
            f'<circle cx="{x + 225}" cy="618" r="3" fill="{ACCENT}" class="blink" style="animation-delay:{i * 0.4}s"/>'
            f'<text x="{x}" y="664" class="num">{escape(fmt(val))}</text></g>'
        )

    ink, soft, line = "#0b0f19", "#6b7280", "#e3e6ec"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
  <pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">
    <path d="M24 0H0V24" fill="none" stroke="#eef0f4" stroke-width="0.8"/>
  </pattern>
  <pattern id="hatch" width="4" height="3.2" patternUnits="userSpaceOnUse">
    <rect width="4" height="1.9" fill="{ink}"/>
  </pattern>
  <clipPath id="dclip"><circle cx="{pcx:.1f}" cy="{pcy:.1f}" r="{ph / 2 + 5:.0f}"/></clipPath>
</defs>
<style>
  .mono,.label,.num,.a{{font-family:'JetBrains Mono','Fira Code',Consolas,'Courier New',monospace}}
  .tiny{{font:600 11px 'Courier New',monospace;letter-spacing:4px;fill:{soft}}}
  .hello{{font:600 13px 'Courier New',monospace;letter-spacing:5px;fill:{ACCENT}}}
  .name{{font:700 96px 'Courier New',Consolas,monospace;fill:url(#hatch);animation:fade 1s ease backwards}}
  .mono{{font-size:17px;font-weight:700;fill:{ink}}}
  .dim{{font-size:13px;font-weight:400;fill:{soft}}}
  .label{{font-size:11px;letter-spacing:4px;fill:{soft}}}
  .num{{font-size:30px;fill:{ink}}}
  .a{{font-size:7.4px;fill:{ink};white-space:pre;animation:fade .5s ease backwards}}
  .stat{{animation:fade .6s ease backwards}}
  .blink{{animation:blink 2.4s ease-in-out infinite}}
  .spin{{transform-origin:{pcx:.1f}px {pcy:.1f}px;animation:spin 40s linear infinite}}
  .spin2{{transform-origin:{pcx:.1f}px {pcy:.1f}px;animation:spin 60s linear infinite reverse}}
  @keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
  @keyframes blink{{0%,100%{{opacity:1}}50%{{opacity:.15}}}}
  @keyframes spin{{to{{transform:rotate(360deg)}}}}
</style>

<rect width="{W}" height="{H}" rx="18" fill="#ffffff"/>
<rect width="{W}" height="{H}" rx="18" fill="url(#grid)"/>
<rect x="24" y="24" width="{W - 48}" height="{H - 48}" rx="14" fill="none" stroke="{line}"/>

<text x="80" y="80" class="tiny">{escape(USERNAME.upper())} / LIVING IDENTITY</text>
<text x="{W - 80}" y="80" class="tiny" text-anchor="end">@{escape(USERNAME.lower())}</text>

<text x="80" y="160" class="hello">HELLO, WORLD. I'M</text>
{name}
<text x="80" y="{sub_y}" class="mono">{escape(TAGLINE)}</text>
{loc}

<circle cx="{pcx:.1f}" cy="{pcy:.1f}" r="{ph / 2 + 18:.0f}" fill="none" stroke="#c9ced8" stroke-dasharray="2 6" class="spin"/>
<circle cx="{pcx:.1f}" cy="{pcy:.1f}" r="{ph / 2 + 34:.0f}" fill="none" stroke="#dde1e8" stroke-dasharray="40 14 4 14" class="spin2"/>
<g clip-path="url(#dclip)">{"".join(art)}</g>

<line x1="60" y1="580" x2="{W - 60}" y2="580" stroke="{line}"/>
{"".join(cells)}
<text x="{W - 60}" y="{H - 40}" class="dim" text-anchor="end" font-size="11">github.com/{escape(USERNAME)}</text>
</svg>'''


def main():
    user, numbers = stats()
    rows = ascii_rows(user["avatar_url"])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(build_svg(rows, numbers))
    print("wrote", OUT, numbers)


if __name__ == "__main__":
    main()
