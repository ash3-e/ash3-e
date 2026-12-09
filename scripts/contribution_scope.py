"""Render the profile's oscilloscope from GitHub's public daily contribution counts."""

import argparse
import math
import re
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


DAYS = 30
ONE_DAY = timedelta(days=1)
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


def load_samples(login, end, saved_calendars):
    dates = [end - ONE_DAY * offset for offset in reversed(range(DAYS))]
    pages = [path.read_text(encoding="utf-8") for path in saved_calendars]
    if not pages:
        for year in sorted({day.year for day in dates}):
            stop = min(end, date(year, 12, 31))
            url = f"https://github.com/users/{login}/contributions?from={year}-01-01&to={stop}"
            request = Request(url, headers={"Accept-Language": "en", "User-Agent": "GitHub-profile-scope"})
            with urlopen(request, timeout=30) as response:
                pages.append(response.read().decode("utf-8"))
    counts = {}
    for page in pages:
        calendar = Calendar()
        calendar.feed(page)
        counts.update(calendar.days())
    missing = [str(day) for day in dates if day not in counts]
    if missing:
        raise ValueError(f"GitHub calendar is missing exact counts for {', '.join(missing)}")
    return [(day, counts[day]) for day in dates]


def day_label(day):
    return day.strftime("%b %d").upper()


def path_from(points):
    return "M" + " ".join(f"{x:.2f},{y:.2f}" for x, y in points)


def scope_svg(samples, width):
    compact = width < 500
    left, right = 12, width - 12
    span = right - left
    top, bottom = 48, 272
    center_y = 127
    history_y = 234
    peak = max(count for _, count in samples)
    total = sum(count for _, count in samples)
    scale = max(1, peak)
    peak_index = next(i for i, (_, count) in enumerate(samples) if count == peak)
    # Start on the most active day. Subsequent frames follow calendar order and wrap.
    order = list(range(peak_index, DAYS)) + list(range(peak_index))
    duration = DAYS * 1.8
    bin_width = span / DAYS
    history = []
    for i, (_, count) in enumerate(samples):
        # sin³ has a horizontal tangent at either end, even when the next day is quiet.
        for j in range(24):
            t = j / 24
            history.append((left + (i + t) * bin_width,
                            history_y - 23 * count / scale * math.sin(2 * math.pi * t) ** 3))
    history.append((right, history_y))
    history_path = path_from(history)
    # Keep the carrier phase locked while the selected day's amplitude changes.
    carrier = path_from((left + span * i / 300, -41 * math.sin(2 * math.pi * 2.2 * i / 300))
                        for i in range(301))
    grid = []
    ticks = []
    for i in range(1, 10):
        x, y = left + span * i / 10, top + (bottom - top) * i / 10
        grid.extend((f"M{x:.1f} {top}V{bottom}", f"M{left} {y:.1f}H{right}"))
    for i in range(1, 50):
        x, y = left + span * i / 50, top + (bottom - top) * i / 50
        ticks.extend((f"M{x:.1f} {center_y-2.5}v5", f"M{width / 2-2.5} {y:.1f}h5"))
    # A tiny nonzero scale keeps the horizontal beam visible on zero-count days.
    def gain(i):
        return f"{max(0.00001, samples[i][1] / scale):.6f}"

    def trace(trace_id):
        return (f'<use href="#{trace_id}" stroke="#50ff96" opacity=".17" stroke-width="8" filter="url(#halo)"/>'
                f'<use href="#{trace_id}" stroke="#78ffaf" opacity=".65" stroke-width="3"/>'
                f'<use href="#{trace_id}" stroke="#dfffeb" stroke-width="1.15"/>')

    keyframes = []
    readouts = []
    for idx, sample_index in enumerate(order):
        day, count = samples[sample_index]
        start = 100 * idx / DAYS
        hold = 100 * (idx + 0.55) / DAYS
        keyframes.append(f"{start:.5f}%,{hold:.5f}%{{transform:scaleY({gain(sample_index)})}}")
        x = left + (sample_index + 0.5) * bin_width
        cursor = (f'<path d="M{x:.2f} 202V268" stroke="#b4ffc8" stroke-opacity=".55" stroke-dasharray="2 3"/>'
                  f'<path d="M{x-3.5:.2f} 266h7l-3.5 4z" fill="#b4ffc8"/>')
        readouts.append(f'<g class="frame f{idx}" style="animation-delay:{1.8 * idx:.1f}s">'
                        f'<text x="{right-10}" y="72" text-anchor="end">{day_label(day)} · {count} / DAY</text>'
                        f'{cursor}</g>')
    keyframes.append(f"100%{{transform:scaleY({gain(peak_index)})}}")
    first, last = samples[0][0], samples[-1][0]
    desc = (f"Across 30 days, {first} through {last}, GitHub recorded {total} contributions. "
            f"The peak was {peak} on {samples[peak_index][0]}. The upper channel replays each day's count as "
            "sine-wave amplitude. The lower channel shows all 30 days in calendar order, one cycle per day.")
    heading = "PHOSPHOR SCOPE"
    statistic = f"{total} CONTRIBUTIONS"
    frame_css = f"""@keyframes amplitude{{{''.join(keyframes)}}}
    @keyframes readout{{0%{{opacity:1}} {100/DAYS:.6f}%,100%{{opacity:0}}}}
    @media (prefers-reduced-motion:no-preference){{
      #beam{{animation:amplitude {duration:g}s ease-in-out infinite}}
      .frame,.frame.f0{{opacity:0;animation:readout {duration:g}s step-end infinite}}
    }}"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 302" width="{width}" height="302" role="img" aria-labelledby="title description">
  <title id="title">Contribution oscilloscope</title><desc id="description">{escape(desc)}</desc>
  <style>
    text{{font-family:ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",monospace}}
    .readout{{font-size:{12 if compact else 13}px;fill:#98d9ab}}
    #beam{{transform:scaleY({gain(peak_index)})}} .frame{{opacity:0}} .frame.f0{{opacity:1}}
    {frame_css}
  </style>
  <defs>
    <clipPath id="glass"><rect x="{left}" y="{top}" width="{span}" height="{bottom-top}" rx="5"/></clipPath>
    <radialGradient id="phosphor"><stop stop-color="#07180d"/><stop offset=".62" stop-color="#040f09"/><stop offset="1" stop-color="#020a05"/></radialGradient>
    <pattern id="scanlines" width="1" height="3" patternUnits="userSpaceOnUse"><path d="M0 .5h1" stroke="#000" opacity=".14"/></pattern>
    <filter id="halo" x="-5%" y="-80%" width="110%" height="260%"><feGaussianBlur stdDeviation="2.4"/></filter>
    <path id="carrier" d="{carrier}" vector-effect="non-scaling-stroke"/>
    <path id="history" d="{history_path}"/>
  </defs>
  <rect x=".5" y=".5" width="{width-1}" height="301" rx="10" fill="#0b110e" stroke="#314337"/>
  <circle cx="23" cy="25" r="3" fill="#a8ffc1"/>
  <text x="35" y="30" fill="#d8efde" font-weight="bold" letter-spacing="1.1" font-size="{16 if compact else 18}">{heading}</text>
  <text x="{right-3}" y="29" text-anchor="end" fill="#adc4b3" font-size="{12 if compact else 14}">{statistic}</text>
  <rect x="{left}" y="{top}" width="{span}" height="{bottom-top}" rx="5" fill="url(#phosphor)" stroke="#3b5744"/>
  <g clip-path="url(#glass)">
    <path d="{' '.join(grid)}" fill="none" stroke="#30c86e" stroke-opacity=".12"/>
    <path d="{' '.join(ticks)}" stroke="#50dc82" stroke-opacity=".26"/>
    <path d="M{left} {center_y}H{right}M{left} {history_y}H{right}" stroke="#50dc82" stroke-opacity=".15"/>
    <path d="M{left} 182H{right}" stroke="#35543d"/>
    <g transform="translate(0 {center_y})"><g id="beam" fill="none" stroke-linejoin="round">{trace('carrier')}</g></g>
    <g fill="none" stroke-linejoin="round">{trace('history')}</g>
    <rect x="{left}" y="{top}" width="{span}" height="{bottom-top}" fill="url(#scanlines)"/>
    <g class="readout">
      <text x="{left+10}" y="72">CH 1  DAILY REPLAY ▸T</text>
      <text x="{left+10}" y="202">CH 2  HISTORY</text>
      <text x="{right-10}" y="202" text-anchor="end">1 CYCLE / DAY</text>
      {''.join(readouts)}
    </g>
  </g>
  <g fill="#b2c7b8" font-size="{11.5 if compact else 13}">
    <text x="{left+1}" y="291">{first.strftime("%d %b %Y").upper()}</text>
    <text x="{width/2}" y="291" text-anchor="middle">30 DAYS</text>
    <text x="{right-1}" y="291" text-anchor="end">{last.strftime("%d %b %Y").upper()}</text>
  </g>
</svg>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("login")
    parser.add_argument("--through", type=date.fromisoformat,
                        default=datetime.now(timezone.utc).date() - ONE_DAY)
    parser.add_argument("--calendar", type=Path, action="append", default=[],
                        help="Read a saved public GitHub contribution calendar (repeat across year boundaries).")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9-]{1,39}", args.login):
        parser.error("Invalid GitHub login")
    samples = load_samples(args.login, args.through, args.calendar)
    total = sum(count for _, count in samples)
    table = "\n".join(f"| {day} | {count} |" for day, count in samples)
    url = f"https://github.com/{args.login}?tab=overview&from={samples[0][0]}&to={samples[-1][0]}"
    summary = (f"# Contribution oscilloscope\n\n"
               f"{total} contributions over the 30 calendar days from {samples[0][0]} through {samples[-1][0]}. "
               f"[GitHub contribution calendar]({url})\n\n"
               "The upper trace replays one day at a time, starting with the busiest day. "
               "Its amplitude scales linearly with the day's count. The lower trace shows all 30 days "
               "from left to right, with a cursor on the day being replayed. Zero contributions give a flat trace.\n\n"
               "| Day | Contributions |\n| --- | ---: |\n" + table + "\n")
    for filename, content in (("contributions.svg", scope_svg(samples, 800)),
                              ("contributions-mobile.svg", scope_svg(samples, 400)),
                              ("contributions.md", summary)):
        (ASSETS / filename).write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
