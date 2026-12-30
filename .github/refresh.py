"""Run from the repo root with an authenticated GitHub CLI."""
import json
from silk import silk
import re
import subprocess
from datetime import date, timedelta
from pathlib import Path
from string import Template
from xml.etree import ElementTree

query = """
query {
  user(login: "zeniqen") {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""
response = subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + query])
calendar = json.loads(response)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
days = [day for week in calendar["weeks"] for day in week["contributionDays"]]
dates = [date.fromisoformat(day["date"]) for day in days]
total = calendar["totalContributions"]
if not 365 <= len(days) <= 372 or sum(d["contributionCount"] for d in days) != total:
    raise ValueError("Incomplete contribution calendar")
if any(b - a != timedelta(days=1) for a, b in zip(dates, dates[1:])):
    raise ValueError("Missing or duplicate contribution dates")

colors = dict(zip(
    ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"],
    ["#26252b", "#56202c", "#942336", "#da293f", "#ff5361"],
))
cells, months = [], []
first_label = dates[0].month if dates[0].day == 1 else dates[0].month + 1
offset = (dates[0].weekday() + 1) % 7
for i, (day, when) in enumerate(zip(days, dates)):
    week, row = divmod(i + offset, 7)
    x, y = 27 + 18 * week, 101 + 18 * row
    color = colors[day["contributionLevel"]]
    cells.append(f'<rect x="{x}" y="{y}" width="14" height="14" rx="3" fill="{color}"/>')
    # Leave room for the legend on the right.
    if when.day == 1 and x <= 730 and (when.month - first_label) % 3 == 0:
        label = when.strftime("%b").upper()
        months.append(f'<tspan x="{x}">{label}</tspan>')

first, last = dates[0], dates[-1]
period = f"{first:%d %b %Y} – {last:%d %b %Y}".upper()
template = Template(Path(".github/activity.svg.template").read_text())
svg = template.substitute(**silk(days, offset), total=total, period=period, cells="\n".join(cells), months="".join(months))
graph = ElementTree.fromstring(svg)
assert len(graph.findall(".//{*}rect[@width='14']")) == len(days)
assert svg.count(" contributions</text>") == 1 and f">{total} contributions</text>" in svg
readme = Path("README.md")
alt = f"{total} GitHub contributions from {first:%d %B %Y} to {last:%d %B %Y}"
body, matched = re.subn(r'src="assets/activity.svg" alt="[^"]*"', f'src="assets/activity.svg" alt="{alt}"', readme.read_text())
if matched != 1:
    raise ValueError("Expected one contribution graph in README.md")
Path("assets/activity.svg").write_text(svg)
readme.write_text(body)
print(alt)
