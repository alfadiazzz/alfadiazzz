"""Draw the wrapped cards as self-contained SVG."""
import base64
import re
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
        rect(round(40 + i * 188.7, 1), 36, 176.7, 6, foreground, 3, "" if i <= index else 'opacity=".2"')
        for i in range(6)
    )
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
            f'viewBox="0 0 {WIDTH} {height}" role="img" aria-label="{escape(label)}">'
            f"<style>{STYLE}</style>{rect(0, 0, WIDTH, height, background, 36)}{bars}{''.join(parts)}</svg>")


def hero(cfg, year):
    name = cut(cfg["displayName"], 8)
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


def sparkle(x, y, r, fill):
    k = r / 6
    return (f'<path d="M{x} {y - r}Q{x + k} {y - k} {x + r} {y}Q{x + k} {y + k} {x} {y + r}'
            f'Q{x - k} {y + k} {x - r} {y}Q{x - k} {y - k} {x} {y - r}Z" fill="{fill}"/>')


def heatmap(calendar, y):
    """GitHub-style grid: one column per week, Sunday on top."""
    if not calendar:
        return ""
    first = calendar[0][0]
    offset = (first.weekday() + 1) % 7
    peak = max(n for _, n in calendar) or 1
    cells = []
    for i, (_, n) in enumerate(calendar):
        column, row = divmod(i + offset, 7)
        fill, opacity = (LIME, 0.4 + 0.6 * n / peak) if n else (PAPER, 0.08)
        cells.append(rect(42 + column * 21, y + row * 21, 17, 17, fill, 4, f'opacity="{opacity:.2f}"'))
    return "".join(cells)


def stats_card(cfg, s):
    peak = max(s["months"]) or 1
    bars = []
    for i, n in enumerate(s["months"]):
        h = 8 + 92 * n / peak
        x = 74 + i * 54
        opacity = "" if n == peak else 'opacity=".35"'
        bars.append(rect(x, round(372 - h, 1), 40, round(h, 1), INK, 8, opacity))
        bars.append(text(x + 20, 406, "JFMAMJJASOND"[i], 18, INK, extra='text-anchor="middle"'))

    def tile(x, fill, ink, label, big, note):
        return (rect(x, 454, 362, 286, fill) + text(x + 36, 506, label, 20, ink)
                + text(x + 32, 656, big, 110, ink, "black")
                + text(x + 36, 710, note, 18, ink))

    languages, legend, x, cx = [], [], 40, 40
    total_pct = sum(p for _, p in s["languages"]) or 1
    for i, (name, pct) in enumerate(s["languages"]):
        w = 1120 * pct / total_pct
        languages.append(rect(round(x, 1), 846, round(max(w - 3, 2), 1), 36, SERIES[i], 8))
        label = f"{cut(name, 10)} {pct}%".upper()
        legend.append(rect(cx, 912, 18, 18, SERIES[i], 4) + text(cx + 28, 928, label, 18, PAPER))
        x += w
        cx += 56 + len(label) * 13
    leader = s["languages"][0][0] if s["languages"] else "None yet"

    year = s["today"].year
    return card(
        1, 1440, INK, PAPER, f"GitHub stats {year}: {s['total']} contributions",
        fade(0, rect(40, 70, 700, 360, LIME), text(74, 122, "CONTRIBUTIONS", 20, INK),
             text(68, 262, s["total"], 160, INK, "black"), *bars),
        fade(1, rect(764, 70, 396, 360, PINK), text(800, 122, "LONGEST STREAK", 20, INK),
             text(794, 262, s["longest_streak"], 160, INK, "black"),
             text(800, 320, "days in a row", 40, INK, "semi"),
             text(800, 398, f"CURRENT STREAK: {s['current_streak']} DAYS", 20, INK)),
        fade(2, tile(40, LILAC, INK, "BEST MONTH", s["best_month"][0][:3],
                     f"{s['best_month'][1]} CONTRIBUTIONS")),
        fade(3, tile(419, ORANGE, INK, "BEST DAY", s["best_day"][0][:3],
                     f"{s['best_day'][1]} ON {s['best_day'][0].upper()}S")),
        fade(4, tile(798, BLUE, PAPER, "STARS", s["stars"], f"ACROSS {s['public_repos']} PUBLIC REPOS"),
             sparkle(1100, 514, 34, LIME)),
        fade(5, text(40, 812, "TOP LANGUAGES", 20, PAPER),
             text(1160, 818, cut(leader, 20), 52, PAPER, "black", 'text-anchor="end"'),
             *languages, *legend),
        fade(6, rect(40, 978, 1120, 114, "none", 57, f'stroke="{PAPER}" stroke-width="4"'),
             text(88, 1042, "CODING PERSONALITY", 20, PAPER),
             text(1112, 1052, s["personality"], 52, PAPER, "black", 'text-anchor="end"'),
             text(600, 1146, f"Active on {s['active_days']} days this year.", 30, PAPER, "semi",
                  'text-anchor="middle" opacity=".75"')),
        fade(7, heatmap(s["calendar"], 1190)),
        text(40, 1400, f"GITHUB.COM/{cfg['login'].upper()}", 16, PAPER, extra='opacity=".55"'),
        text(1160, 1400, f"1 JAN TO {s['today']:%-d %b %Y}".upper(), 16, PAPER,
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
    numbers = [(s["active_days"], "DAYS YOU SHIPPED CODE"), (s["prs"], "PULL REQUESTS OPENED"), (s["reviews"], "CODE REVIEWS"),
               (count, f"ON {day:%-d %b}, YOUR BIGGEST DAY".upper())]
    right = [fade(i + 2, text(720, 200 + i * 104, n, 56, PAPER, "black"),
                  text(722, 232 + i * 104, label, 18, PAPER))
             for i, (n, label) in enumerate(numbers)]
    return card(
        2, 610, BLUE, PAPER, "Top repos and numbers this year",
        fade(0, text(64, 112, "TOP REPOS", 20, LIME), text(720, 112, "BY THE NUMBERS", 20, LIME)),
        *repos, *right,
    )


def journey(cfg):
    rows = []
    for i, item in enumerate(cfg["journey"]):
        y = 222 + i * 100
        name = cut(item["name"], 24)
        right = f"{cut(item['role'], 34)} · {item['period']}".upper()
        ongoing = item["period"].lower().endswith("now")
        # shortcut: widths estimated from character counts; measure glyphs if rows ever overlap.
        end = 136 + len(name) * 23 + (100 if ongoing else 0)
        below = end + 20 > 1136 - len(right) * 11
        parts = [rect(64, y, 1072, 2, INK, 1, 'opacity=".15"'),
                 text(66, y + 66, f"{i + 1:02}", 22, INK, extra='opacity=".5"'),
                 text(136, y + (54 if below else 68), name, 46, INK, "black"),
                 text(138 if below else 1136, y + (84 if below else 64), right, 16, INK,
                      extra='opacity=".7"' + ('' if below else ' text-anchor="end"'))]
        if ongoing:
            px, py = 136 + len(name) * 23 + 20, y + (22 if below else 36)
            parts += [rect(px, py, 76, 34, LIME, 17),
                      text(px + 38, py + 23, "NOW", 16, INK, extra='text-anchor="middle"')]
        rows.append(fade(i + 2, *parts))
    return card(
        3, 260 + 100 * len(cfg["journey"]), PAPER, INK, "Journey so far",
        fade(0, text(64, 126, "ALL TIME", 20, INK)),
        fade(1, text(60, 190, "Top artists, journey edition", 68, INK, "black")),
        *rows,
    )


# Chip label -> file in icons/ (Simple Icons 11, CC0).
SLUGS = {"scikit-learn": "scikitlearn", "Tailwind CSS": "tailwindcss", "Power BI": "powerbi",
         "Excel": "microsoftexcel", "VS Code": "visualstudiocode"}
# SQL is a language without a logo, so it gets a plain database cylinder.
DATABASE = ("M12 1C6.5 1 3 2.600 3 4.500S6.500 8 12 8s9-1.600 9-3.500S17.500 1 12 1ZM3 7.500V12c0 1.900 3.500 3.500 9 3.500s9-1.600 9-3.500"
            "V7.500c-2 1.600-5.300 2.500-9 2.500S5 9.100 3 7.500ZM3 15v4.500C3 21.400 6.500 23 12 23s9-1.600 9-3.500V15c-2 1.600-5.300 2.500-9 2.500S5 16.600 3 15Z")


def logo(name):
    """Path data for a technology, or None when there is no logo (the chip then shows text only)."""
    if name == "SQL":
        return DATABASE
    file = DIR / "icons" / f"{SLUGS.get(name, name.lower())}.svg"
    if not file.is_file():
        return None
    return re.search(r'<path d="([^"]+)"', file.read_text(encoding="utf-8")).group(1)


def stack(cfg):
    """Sixth card: one colour per group, chips wrap inside the margins."""
    parts, y = [], 200
    for i, (group, items) in enumerate(cfg["stack"].items()):
        fill = SERIES[i % len(SERIES)]
        ink = PAPER if fill == BLUE else INK
        row = [text(64, y + 24, group.upper(), 20, PAPER)]
        x, y = 64, y + 44
        for item in items:
            label = cut(item, 24)
            path = logo(item)
            pad = 38 if path else 0
            w = len(label) * 16 + 48 + pad  # mono font: every glyph is the same width
            if x + w > 1136:
                x, y = 64, y + 66
            row.append(rect(x, y, w, 54, fill, 27))
            if path:
                row.append(f'<path class="logo" transform="translate({x + 24} {y + 14}) scale(1.1)" '
                           f'fill="{ink}" d="{path}"/>')
            row.append(text(x + pad + (w - pad) / 2, y + 35, label, 23, ink, extra='text-anchor="middle"'))
            x += w + 12
        parts.append(fade(i + 2, *row))
        y += 100
    return card(
        5, y, INK, PAPER, "Tech stack: " + ", ".join(n for items in cfg["stack"].values() for n in items),
        fade(0, text(64, 112, "THE LINEUP", 20, LIME)),
        fade(1, text(60, 176, "Tech stack", 60, PAPER, "black")),
        *parts,
    )


def about(code):
    """The About me Python snippet, shown as a code card. Lines longer than 76 characters are cut."""
    lines = code.rstrip().splitlines()
    rows = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        fill = BLUE if stripped.startswith(("class ", "def ")) else INK
        rows.append(text(64, 232 + i * 32, cut(line, 76), 20, fill, extra='xml:space="preserve"')
                    .replace(f'letter-spacing="{FONTS["mono"][1] * 20:.2f}"', 'letter-spacing="1.20"'))
    return card(
        4, 260 + 32 * len(lines), LILAC, INK, "About me, the Python version",
        fade(0, text(64, 112, "ABOUT ME", 20, INK)),
        fade(1, text(60, 176, "The Python version", 60, INK, "black")),
        fade(2, *rows),
    )
