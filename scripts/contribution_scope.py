"""Render the profile's oscilloscope from GitHub's public daily contribution counts."""

import argparse
import math
import re
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


ONE_DAY = timedelta(days=1)
START_DATE = date(2026, 1, 1)
ASSETS = Path(__file__).resolve().parents[1] / "assets"


class Calendar(HTMLParser):
    """Join the date cells and exact-count tooltips by their HTML IDs."""

    def __init__(self):
        super().__init__()
        self.dates = {}
        self.counts = {}
        self.tip = None
        self.caption = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs:
            self.dates[attrs["id"]] = date.fromisoformat(attrs["data-date"])
        if tag == "tool-tip":
            self.tip = attrs.get("for")
            self.caption = []

    def handle_data(self, data):
        if self.tip:
            self.caption.append(data)

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self.tip:
            count = re.match(r"(No|[\d,]+) contributions? on\b", "".join(self.caption).strip())
            if count:
                number = count.group(1)
                self.counts[self.tip] = 0 if number == "No" else int(number.replace(",", ""))
            self.tip = None

    def days(self):
        return {day: self.counts[key] for key, day in self.dates.items() if key in self.counts}


def fetch_text(url):
    request = Request(url, headers={"Accept-Language": "en", "User-Agent": "GitHub-profile-scope"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def load_samples(login, start, end, saved_calendars):
    if start > end:
        raise ValueError("Start date must be on or before the end date")
    if saved_calendars:
        pages = (path.read_text(encoding="utf-8") for path in saved_calendars)
    else:
        pages = (
            fetch_text(f"https://github.com/users/{login}/contributions?"
                       f"from={max(start, date(year, 1, 1))}&to={min(end, date(year, 12, 31))}")
            for year in range(start.year, end.year + 1)
        )
    counts = {}
    for page in pages:
        calendar = Calendar()
        calendar.feed(page)
        counts.update(calendar.days())
    dates = [start + ONE_DAY * offset for offset in range((end - start).days + 1)]
    missing = [str(day) for day in dates if day not in counts]
    if missing:
        raise ValueError(f"GitHub calendar is missing exact counts for {', '.join(missing)}")
    return [(day, counts[day]) for day in dates]


def curve(points):
    """Cubic Hermite interpolation with monotone tangents for evenly spaced days."""
    first_x, first_y = points[0]
    commands = [f"M{first_x:.3f},{first_y:.3f}"]
    if len(points) == 1:
        return commands[0] + "h0"
    dy = [b[1] - a[1] for a, b in zip(points, points[1:])]
    # Harmonic-mean slopes keep flat days flat and preserve each local extremum.
    slopes = [dy[0]]
    for before, after in zip(dy, dy[1:]):
        slopes.append(2 * before * after / (before + after) if before * after > 0 else 0)
    slopes.append(dy[-1])
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(points, points[1:])):
        if y0 == y1:
            commands.append(f"H{x1:.3f}")
            continue
        third = (x1 - x0) / 3
        commands.append(f"C{x0 + third:.3f},{y0 + slopes[i]/3:.3f} "
                        f"{x1 - third:.3f},{y1 - slopes[i+1]/3:.3f} {x1:.3f},{y1:.3f}")
    return "".join(commands)


def scope_svg(samples, width):
    compact = width <= 450
    peak = max(count for _, count in samples)
    power = 10 ** max(0, math.floor(math.log10(max(1, peak / 4))))
    step = next(power * factor for factor in (1, 2, 5, 10) if power * factor >= peak / 4)
    ceiling = max(step, math.ceil(peak / step) * step)
    height = 140 if compact else 142
    top, baseline = 28, height - 25
    font = 10 if compact else 11
    left, right = 15 + len(str(ceiling)) * 7, width - 11
    span = right - left
    trail = span * 0.18
    first, last = samples[0][0], samples[-1][0]
    duration = max(1, (last - first).days)

    def x(day):
        return left + (right - left) * (day - first).days / duration

    def y(count):
        return baseline - (baseline - top) * count / ceiling

    horizontal = []
    labels = []
    for tick in range(0, ceiling + 1, step):
        pos = y(tick)
        horizontal.append(f"M{left} {pos:.2f}H{right}")
        labels.append(f'<text x="{left-6}" y="{pos+3.4:.2f}" text-anchor="end">{tick}</text>')

    # Use true month boundaries and reserve space for the exact endpoint dates.
    months = [day for day, _ in samples if day.day == 1 and first < day < last]
    vertical = [f"M{x(day):.2f} {top}V{baseline}" for day in months]
    vertical.append(f"M{left} {top}V{baseline}M{right} {top}V{baseline}")
    def date_text(day, anchor, label):
        return f'<text x="{x(day):.2f}" y="{height-8}" text-anchor="{anchor}">{label}</text>'

    labels.append(date_text(first, "start", first.strftime("%d %b %Y").upper()))
    if last != first:
        labels.append(date_text(last, "end", last.strftime("%d %b %Y").upper()))
    edge = 11 * font * 0.61 + 10
    occupied = [(left, left + edge), (right - edge, right)]
    for day in sorted(months, key=lambda d: (d.month != 1, d.month != 7, d)):
        if day.month not in (1, 4, 7, 10):
            continue
        half = 4 * font * 0.61 + 15
        start, end = x(day) - half, x(day) + half
        if any(start <= b and a <= end for a, b in occupied):
            continue
        occupied.append((start, end))
        labels.append(date_text(day, "middle", day.strftime("%b %Y").upper()))

    trace = curve([(x(day), y(count)) for day, count in samples])
    desc = (f"Daily public GitHub contributions from {first} through {last}. "
            f"The vertical scale runs from zero to {ceiling} contributions per day, in steps of {step}.")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="title description">
  <title id="title">Daily GitHub contributions</title><desc id="description">{escape(desc)}</desc>
  <style>
    .excitation {{ display: none }}
    @media (prefers-reduced-motion: no-preference) {{
      .excitation {{ display: inline }}
      #write-head {{ animation: sweep 6s linear -2s infinite }}
      @keyframes sweep {{ from {{ transform: translateX(0) }} to {{ transform: translateX({span}px) }} }}
    }}
  </style>
  <defs>
    <linearGradient id="glass" x2="0" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="#05150d"/><stop offset="1" stop-color="#020a06"/></linearGradient>
    <pattern id="scanlines" width="1" height="3" patternUnits="userSpaceOnUse"><path d="M0 .5h1" stroke="#000" opacity=".14"/></pattern>
    <filter id="bloom" filterUnits="userSpaceOnUse" x="0" y="0" width="{width}" height="{height}"><feGaussianBlur stdDeviation="1.25"/></filter>
    <filter id="halo" filterUnits="userSpaceOnUse" x="0" y="0" width="{width}" height="{height}"><feGaussianBlur stdDeviation="2.4"/></filter>
    <linearGradient id="persistence">
      <stop stop-color="white" stop-opacity="0"/><stop offset=".42" stop-color="white" stop-opacity=".12"/>
      <stop offset=".72" stop-color="white" stop-opacity=".36"/><stop offset=".94" stop-color="white"/>
      <stop offset=".985" stop-color="white"/><stop offset="1" stop-color="white" stop-opacity="0"/>
    </linearGradient>
    <mask id="excited-region" maskUnits="userSpaceOnUse" x="0" y="0" width="{width}" height="{height}">
      <g id="write-head" fill="url(#persistence)">
        <rect x="{left-trail:.2f}" y="0" width="{trail:.2f}" height="{height}"/>
        <rect x="{right-trail:.2f}" y="0" width="{trail:.2f}" height="{height}"/>
      </g>
    </mask>
    <path id="daily-counts" d="{trace}"/>
  </defs>
  <rect x=".5" y=".5" width="{width-1}" height="{height-1}" rx="4" fill="url(#glass)" stroke="#2b4935"/>
  <g font-family="ui-monospace,Consolas,monospace">
    <text x="{left}" y="16" font-size="{font}" letter-spacing=".7" fill="#b0e8c0">CONTRIBUTIONS / DAY</text>
    <path d="{' '.join(vertical)}" stroke="#3dba72" stroke-opacity=".15"/>
    <path d="{' '.join(horizontal)}" stroke="#67be81" stroke-opacity=".21"/>
    <g fill="none" stroke-linejoin="round" stroke-linecap="round">
      <use href="#daily-counts" stroke="#50ff96" opacity=".23" stroke-width="{2.1 if compact else 3}" filter="url(#bloom)"/>
      <use href="#daily-counts" stroke="#78ffaf" opacity=".40" stroke-width="{1.15 if compact else 1.65}"/>
      <use href="#daily-counts" stroke="#a6e5ba" stroke-width="{.75 if compact else .95}"/>
      <g class="excitation" mask="url(#excited-region)">
        <use href="#daily-counts" stroke="#50ff96" opacity=".55" stroke-width="{5 if compact else 8}" filter="url(#halo)"/>
        <use href="#daily-counts" stroke="#78ffaf" opacity=".85" stroke-width="{1.9 if compact else 2.4}"/>
        <use href="#daily-counts" stroke="#effff4" stroke-width="{.9 if compact else 1.15}"/>
      </g>
    </g>
    <rect x="{left}" y="{top-2}" width="{right-left}" height="{baseline-top+4}" fill="url(#scanlines)"/>
    <g fill="#a2c9ae" font-size="{font}">{''.join(labels)}</g>
  </g>
</svg>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("login")
    parser.add_argument("--through", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    parser.add_argument("--calendar", type=Path, action="append", default=[],
                        help="Read saved public GitHub calendars, one per year in the requested range.")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9-]{1,39}", args.login):
        parser.error("Invalid GitHub login")
    start = START_DATE
    samples = load_samples(args.login, start, args.through, args.calendar)
    table = "\n".join(f"| {day} | {count} |" for day, count in samples)
    year_links = []
    for year in range(start.year, args.through.year + 1):
        url = (f"https://github.com/{args.login}?tab=overview&from={max(start, date(year, 1, 1))}"
               f"&to={min(args.through, date(year, 12, 31))}")
        year_links.append(f"[{year}]({url})")
    summary = (f"# Contributions per day\n\n"
               f"Daily counts from the public GitHub calendar, {start} through {args.through}. "
               "The latest day can change as GitHub records activity. " + " · ".join(year_links) + "\n\n"
               "| Date | Contributions |\n| --- | ---: |\n" + table + "\n")
    for filename, content in (("contributions.svg", scope_svg(samples, 864)),
                              ("contributions-mobile.svg", scope_svg(samples, 400)),
                              ("contributions.md", summary)):
        (ASSETS / filename).write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
