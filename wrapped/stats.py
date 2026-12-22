"""Fetch a year of GitHub activity and boil it down to the numbers on the cards."""
import json
import urllib.request
from collections import Counter
from datetime import date, timedelta

MONTHS = "January February March April May June July August September October November December".split()
DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
      commitContributionsByRepository(maxRepositories: 100) {
        repository { name isPrivate primaryLanguage { name } }
        contributions { totalCount }
      }
      totalPullRequestContributions
      totalPullRequestReviewContributions
    }
    publicRepos: repositories(privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false) { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      nodes { isPrivate stargazerCount languages(first: 10) { edges { size node { name } } } }
    }
  }
}
"""


def fetch(login, token, year):
    variables = {"login": login, "from": f"{year}-01-01T00:00:00Z", "to": f"{year}-12-31T23:59:59Z"}
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "wrapped-cards"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors") or not (body.get("data") or {}).get("user"):
        raise RuntimeError(f"GitHub API: {body.get('errors') or body}")
    return body["data"]["user"]


def summarize(user, today):
    year = user["contributionsCollection"]
    days = {
        date.fromisoformat(d["date"]): d["contributionCount"]
        for week in year["contributionCalendar"]["weeks"]
        for d in week["contributionDays"]
        if date.fromisoformat(d["date"]) <= today
    }
    total = sum(days.values())
    months, weekdays = [0] * 12, [0] * 7
    longest = run = 0
    previous = None
    for day, n in sorted(days.items()):
        months[day.month - 1] += n
        weekdays[day.weekday()] += n
        run = (run + 1 if previous == day - timedelta(1) else 1) if n else 0
        longest = max(longest, run)
        previous = day

    # A day that is not over yet does not break the streak.
    cursor = today if days.get(today) else today - timedelta(1)
    current = 0
    while days.get(cursor):
        current += 1
        cursor -= timedelta(1)

    sizes = Counter()
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            sizes[edge["node"]["name"]] += edge["size"]
    all_bytes = sum(sizes.values())

    repos = [
        (r["repository"]["name"], r["contributions"]["totalCount"],
         (r["repository"]["primaryLanguage"] or {}).get("name", "Other"))
        for r in year["commitContributionsByRepository"]
        if not r["repository"]["isPrivate"]  # private names must never reach a public card
    ]

    if not total:
        personality = "Just Getting Started"
    elif (weekdays[5] + weekdays[6]) / total > 0.35:
        personality = "Weekend Warrior"
    elif longest >= 7:
        personality = "Streak Keeper"
    else:
        personality = "Burst Builder"

    best_month = months.index(max(months))
    best_day = weekdays.index(max(weekdays))
    biggest = max(days, key=days.get, default=today)
    return {
        "total": total,
        "months": months,
        "longest_streak": longest,
        "current_streak": current,
        "best_month": (MONTHS[best_month], months[best_month]),
        "best_day": (DAYS[best_day], weekdays[best_day]),
        "biggest_day": (biggest, days.get(biggest, 0)),
        "stars": sum(r["stargazerCount"] for r in user["repositories"]["nodes"] if not r.get("isPrivate")),
        "languages": [(name, round(size * 100 / all_bytes)) for name, size in sizes.most_common(5)],
        "top_repos": sorted(repos, key=lambda r: -r[1])[:4],
        "prs": year["totalPullRequestContributions"],
        "reviews": year["totalPullRequestReviewContributions"],
        "personality": personality,
        "today": today,
        "calendar": sorted(days.items()),
        "active_days": sum(1 for n in days.values() if n),
        "public_repos": user["publicRepos"]["totalCount"],
    }
