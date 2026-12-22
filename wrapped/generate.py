"""python3 generate.py        real data, needs GITHUB_TOKEN
python3 generate.py --demo  sample data, watermarked"""
import json
import os
import random
import sys
from datetime import date, datetime, timedelta, timezone

from cards import CFG_PATH, DIR, about, hero, journey, stack, stats_card, text, top
from stats import fetch, summarize


def demo_user(today):
    rng = random.Random(7)
    start = date(today.year, 1, 1)
    days = [{"date": str(start + timedelta(i)), "contributionCount": rng.choice([0, 0, 0, 1, 2, 5])}
            for i in range((today - start).days + 1)]
    repos = [("olist-ecommerce-analytics", 42), ("PinjamLab", 31), ("LogikaKu", 18), ("eda-ipm-kemiskinan-ump", 9)]
    return {
        "contributionsCollection": {
            "contributionCalendar": {"weeks": [{"contributionDays": days}]},
            "commitContributionsByRepository": [
                {"repository": {"name": n, "isPrivate": False, "primaryLanguage": {"name": "Python"}},
                 "contributions": {"totalCount": c}} for n, c in repos],
            "totalPullRequestContributions": 3,
            "totalPullRequestReviewContributions": 1,
        },
        "publicRepos": {"totalCount": 10},
        "repositories": {"nodes": [{"stargazerCount": 0, "languages": {"edges": [
            {"size": size, "node": {"name": name}} for name, size in
            [("Python", 40), ("PHP", 30), ("TypeScript", 15), ("Jupyter Notebook", 10), ("Blade", 5)]]}}]},
    }


def main():
    cfg = json.loads(CFG_PATH.read_text())
    demo = "--demo" in sys.argv
    today = datetime.now(timezone(timedelta(hours=7))).date()  # WIB
    year = cfg.get("year") or today.year
    today = min(today, date(year, 12, 31))
    user = demo_user(today) if demo else fetch(cfg["login"], os.environ["GITHUB_TOKEN"], year)
    s = summarize(user, today)

    # Build everything before writing, so a failure never leaves half-updated cards.
    cards = {"hero": hero(cfg, year), "stats": stats_card(cfg, s), "top": top(cfg, s), "journey": journey(cfg), "stack": stack(cfg),
             "about": about((DIR / "about.txt").read_text(encoding="utf-8"))}
    out = DIR / "cards"
    out.mkdir(exist_ok=True)
    for name, svg in cards.items():
        if demo and name in ("stats", "top"):
            mark = text(600, 66, "DEMO DATA", 18, "#FF6B3D", extra='text-anchor="middle"')
            svg = svg.replace("</svg>", mark + "</svg>")
        (out / f"{name}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
