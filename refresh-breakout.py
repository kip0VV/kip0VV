"""Render Breakout from the public GitHub contribution calendar."""
import argparse
import re
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import ImageColor

LOGIN = "kip0VV"
GITHUB = "https://github.com"


class ProfileMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.dark_stylesheet = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "ContributionCalendar-day" in attrs.get("class", "").split():
            day = date.fromisoformat(attrs["data-date"])
            level = int(attrs["data-level"])
            if day in self.days or level not in range(5):
                raise ValueError(f"Unexpected contribution cell for {day}: {level}")
            self.days[day] = level
        if tag == "link" and attrs.get("data-color-theme") == "dark":
            self.dark_stylesheet = attrs.get("href") or attrs.get("data-href")


def read_public(url):
    # No account or repository token: use precisely the public calendar.
    request = Request(url, headers={"User-Agent": f"{LOGIN}-profile-breakout"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def fetch_calendar():
    markup = ProfileMarkup()
    markup.feed(read_public(f"{GITHUB}/users/{LOGIN}/contributions"))
    levels = markup.days
    if not 360 <= len(levels) <= 375:
        raise ValueError(f"Incomplete public calendar: {len(levels)} dates")
    start, end = min(levels), max(levels)
    if len(levels) != (end - start).days + 1:
        raise ValueError("Missing or repeated dates in public calendar")
    return levels, start - timedelta(days=(start.weekday() + 1) % 7), end


def dark_colors():
    markup = ProfileMarkup()
    markup.feed(read_public(f"{GITHUB}/{LOGIN}"))
    url = markup.dark_stylesheet or ""
    if not re.fullmatch(r"https://github\.githubassets\.com/assets/dark-[a-f0-9]+\.css", url):
        raise ValueError("Could not verify the public GitHub Dark stylesheet")
    css = read_public(url)

    def color(name):
        match = re.search(rf"(?:[;{{]){name}:\s*(#[a-fA-F0-9]{{6}})(?=[;}}])", css)
        if not match:
            raise ValueError(f"GitHub Dark stylesheet has no literal RGB for {name}")
        return ImageColor.getrgb(match.group(1))

    return color("--bgColor-default"), [color(f"--contribution-default-bgColor-{i}") for i in range(5)]


if __name__ == "__main__":
    from sim import run

    parser = argparse.ArgumentParser()
    parser.add_argument("provider", choices=["github"])
    parser.add_argument("--out", type=Path, default=Path("breakout.gif"))
    args = parser.parse_args()
    levels, start, end = fetch_calendar()
    background, palette = dark_colors()
    run(levels, start, end, args.out, background=background, colors=palette)
