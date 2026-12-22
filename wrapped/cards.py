"""Draw the four wrapped cards as self-contained SVG."""
import base64
from html import escape
from pathlib import Path

DIR = Path(__file__).parent
CFG_PATH = DIR / "config.json"

INK, PAPER = "#121212", "#F4F1EA"
LIME, PINK, LILAC, ORANGE, BLUE = "#CDF564", "#F573A0", "#C4B5FD", "#FF6B3D", "#4100F5"
SERIES = [LIME, PINK, LILAC, ORANGE, BLUE]
WIDTH = 1200

FONTS = {"black": ("display-800", -0.035), "semi": ("display-600", -0.015), "mono": ("mono-500", 0.08)}


def _face(key):
    data = base64.b64encode((DIR / "fonts" / f"{FONTS[key][0]}.woff2").read_bytes()).decode()
    return f"@font-face{{font-family:{key};src:url(data:font/woff2;base64,{data}) format('woff2')}}"


STYLE = "".join(map(_face, FONTS)) + (
    ".in{animation:in .6s ease-out both}"
    "@keyframes in{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}"
    "@media(prefers-reduced-motion:reduce){.in{animation:none}}"
)


def cut(value, limit):
    value = str(value)
    return value if len(value) <= limit else value[: limit - 1] + "…"


def text(x, y, value, size, fill, font="mono", extra=""):
    spacing = FONTS[font][1] * size
    fallback = "monospace" if font == "mono" else "sans-serif"
    return (f'<text x="{x}" y="{y}" font-family="{font},{fallback}" font-size="{size}" '
            f'letter-spacing="{spacing:.2f}" fill="{fill}" {extra}>{escape(str(value))}</text>')


def rect(x, y, w, h, fill, r=28, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {extra}/>'


def fade(step, *parts):
    return f'<g class="in" style="animation-delay:{step * 0.12:.2f}s">{"".join(parts)}</g>'


def card(index, height, background, foreground, label, *parts):
    """Rounded card with the story-style progress bar; segments up to `index` are filled."""
    bars = "".join(
        rect(40 + i * 226, 36, 214, 6, foreground, 3, "" if i <= index else 'opacity=".2"')
        for i in range(5)
    )
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
            f'viewBox="0 0 {WIDTH} {height}" role="img" aria-label="{escape(label)}">'
            f"<style>{STYLE}</style>{rect(0, 0, WIDTH, height, background, 36)}{bars}{''.join(parts)}</svg>")


def hero(cfg, year):
    name = cut(cfg["displayName"], 12)
    return card(
        0, 640, INK, PAPER, f"{name}'s GitHub Wrapped {year}",
        fade(0, text(64, 130, f"GITHUB WRAPPED · @{cfg['login'].upper()}", 22, LIME)),
        fade(1, text(60, 248, f"{name}’s", 128, PAPER, "black")),
        fade(2, text(60, 368, year, 128, LIME, "black")),
        fade(3, text(60, 488, "Wrapped", 128, PAPER, "black")),
        fade(4, text(64, 570, cut(cfg["tagline"], 70), 28, PAPER, "semi", 'opacity=".75"')),
        fade(1, f'<circle cx="970" cy="245" r="185" fill="{LIME}"/>'),
        fade(2, f'<path d="M925 640V628C925 494 1034 385 1190 385V604Q1190 640 1154 640Z" fill="{PINK}"/>'),
        fade(3, rect(800, 370, 175, 175, BLUE, 34, 'transform="rotate(-11 888 458)"')),
        fade(4, f'<path d="M1105 345Q1113 385 1153 393Q1113 401 1105 441Q1097 401 1057 393Q1097 385 1105 345Z" '
                f'fill="{PAPER}"/>'),
    )


def stats_card(cfg, s):
    peak = max(s["months"]) or 1
    bars = []
    for i, n in enumerate(s["months"]):
        h = 8 + 92 * n / peak
        x = 74 + i * 54
        opacity = "" if n == peak else 'opacity=".35"'
        bars.append(rect(x, round(442 - h, 1), 40, round(h, 1), INK, 8, opacity))
        bars.append(text(x + 20, 478, "JFMAMJJASOND"[i], 18, INK, extra='text-anchor="middle"'))

    def tile(x, y, w, h, fill, label, big, note, size=110):
        return (rect(x, y, w, h, fill) + text(x + 36, y + 52, label, 20, INK)
                + text(x + 32, y + h - 74, big, size, INK, "black")
                + text(x + 36, y + h - 30, note, 20, INK))

    languages, x = [], 40
    total_pct = sum(p for _, p in s["languages"]) or 1
    for i, (name, pct) in enumerate(s["languages"]):
        w = 1120 * pct / total_pct
        languages.append(rect(round(x, 1), 820, round(max(w - 6, 2), 1), 28, SERIES[i], 8))
        cx = 40 + i * 226
        languages.append(f'<circle cx="{cx + 8}" cy="884" r="8" fill="{SERIES[i]}"/>')
        languages.append(text(cx + 26, 892, f"{cut(name, 10)} {pct}%", 19, PAPER))
        x += w

    year = s["today"].year
    return card(
        1, 1000, INK, PAPER, f"GitHub stats {year}: {s['total']} contributions",
        fade(0, rect(40, 76, 700, 430, LIME), text(74, 132, "CONTRIBUTIONS", 20, INK),
             text(68, 310, s["total"], 180, INK, "black"), *bars),
        fade(1, rect(764, 76, 396, 430, PINK), text(800, 132, "LONGEST STREAK", 20, INK),
             text(794, 310, s["longest_streak"], 180, INK, "black"),
             text(800, 380, "days in a row", 40, INK, "semi"),
             text(800, 468, f"CURRENT STREAK: {s['current_streak']} DAYS", 20, INK)),
        fade(2, tile(40, 530, 368, 240, LILAC, "BEST MONTH", s["best_month"][0][:3],
                     f"{s['best_month'][1]} CONTRIBUTIONS")),
        fade(3, tile(426, 530, 314, 240, ORANGE, "BEST DAY", s["best_day"][0][:3],
                     f"{s['best_day'][1]} CONTRIBUTIONS")),
        fade(4, tile(764, 530, 396, 240, PAPER, "STARS EARNED", s["stars"], "ACROSS YOUR REPOS")),
        fade(5, text(40, 804, "TOP LANGUAGES", 20, PAPER), *languages),
        fade(6, text(40, 946, "CODING PERSONALITY", 20, LIME),
             text(1160, 950, s["personality"], 46, PAPER, "black", 'text-anchor="end"')),
        text(40, 982, f"GITHUB.COM/{cfg['login'].upper()}", 16, PAPER, extra='opacity=".55"'),
        text(1160, 982, f"1 JAN TO {s['today']:%-d %b %Y}".upper(), 16, PAPER,
             extra='opacity=".55" text-anchor="end"'),
    )


def top(cfg, s):
    repos = []
    for i, (name, commits, language) in enumerate(s["top_repos"]):
        y = 190 + i * 100
        repos.append(fade(i + 1, text(64, y + 12, i + 1, 64, LIME, "black"),
                          text(130, y, cut(name, 24), 38, PAPER, "semi"),
                          text(132, y + 32, f"{commits} COMMITS · {language.upper()}", 18, PAPER)))
    if not repos:
        repos = [fade(1, text(64, 200, "No public commits yet", 38, PAPER, "semi"))]

    day, count = s["biggest_day"]
    numbers = [(s["prs"], "PULL REQUESTS OPENED"), (s["reviews"], "CODE REVIEWS"),
               (count, f"ON {day:%-d %b}, YOUR BIGGEST DAY".upper())]
    right = [fade(i + 2, text(720, 208 + i * 125, n, 64, PAPER, "black"),
                  text(722, 244 + i * 125, label, 18, PAPER))
             for i, (n, label) in enumerate(numbers)]
    return card(
        2, 580, BLUE, PAPER, "Top repos and numbers this year",
        fade(0, text(64, 112, "TOP REPOS", 20, LIME), text(720, 112, "BY THE NUMBERS", 20, LIME)),
        *repos, *right,
    )


def journey(cfg):
    rows = []
    for i, item in enumerate(cfg["journey"]):
        y = 260 + i * 110
        rows.append(fade(
            i + 2,
            rect(64, y - 44, 1072, 2, INK, 1, 'opacity=".15"'),
            f'<circle cx="84" cy="{y + 6}" r="16" fill="{SERIES[i % len(SERIES)]}"/>',
            text(128, y + 8, cut(item["name"], 30), 40, INK, "black"),
            text(130, y + 40, cut(item["role"], 50), 22, INK, "semi", 'opacity=".7"'),
            text(1136, y + 14, item["period"].upper(), 20, INK, extra='text-anchor="end"'),
        ))
    return card(
        3, 200 + 110 * len(cfg["journey"]), PAPER, INK, "Journey so far",
        fade(0, text(64, 112, "ALL TIME", 20, INK)),
        fade(1, text(60, 176, "The journey so far", 60, INK, "black")),
        *rows,
    )
