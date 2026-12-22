"""Render public GitHub activity as self-contained SVGs using the standard library."""
import json
import sys
from collections import Counter
from pathlib import Path
from html import escape

target = Path(__file__).resolve().parents[1] / "assets"
target.mkdir(exist_ok=True)
data = json.load(sys.stdin)
user = data["data"]["user"]
calendar = user["contributionsCollection"]["contributionCalendar"]
weeks = calendar["weeks"]
days = [d for week in weeks for d in week["contributionDays"]]
counts = [d["contributionCount"] for d in days]
assert len(days) >= 365 and sum(counts) == calendar["totalContributions"]
repos = user["repositories"]["nodes"]
languages = Counter()
for repo in repos:
    for edge in repo["languages"]["edges"]:
        languages[edge["node"]["name"]] += edge["size"]
run = longest = 0
for count in counts:
    run = run + 1 if count else 0
    longest = max(longest, run)
blue, purple, white, muted = "#66ceff", "#b79aff", "#f6f8ff", "#aebdd9"

def label(x, y, s, size=17, color=white, weight=500, align="start"):
    return f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(s))}</text>'

def save(name, w, h, body, bg="#0d1632"):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="Segoe UI,Arial,sans-serif"><rect width="100%" height="100%" rx="16" fill="{bg}"/>{body}</svg>'
    (target / (name + ".svg")).write_text(svg, encoding="utf8")

def card(name, title, pairs, color):
    content = label(22, 33, title, 21, white, 650)
    for x, (value, text) in zip([22, 211], pairs):
        content += label(x, 84, value, 40, color, 700) + label(x, 111, text, 18, muted)
    save(name, 408, 134, content)

card("stats", "GitHub activity", [(sum(counts),"Contributions"), (len(repos),"Public repos")], blue)
card("streak", "Daily streak", [(run,"Current · days"),(longest,"Longest · days")], purple)
total = sum(languages.values())
top = languages.most_common(3)
items = top + [("Other", total - sum(n for _, n in top))]
body = label(22, 30, "Repository languages by file size", 20, white, 650)
x = 22
for i, ((name, n), color) in enumerate(zip(items, [blue, purple, "#ffce75", "#77e8c3"])):
    width = 788 * n / total
    body += f'<rect x="{x}" y="49" width="{width}" height="12" fill="{color}"/>'
    x += width
    body += label([22,307,478,681][i], 94, f"{name}  {100*n/total:.1f}%", 18, color, 600)
save("languages", 832, 118, body)
weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
body = label(22, 31, "Weekly contributions", 20, white, 650)
body += label(810, 31, days[0]["date"] + "  /  " + days[-1]["date"], 16, muted, 500, "end")
step = 760 / len(weeks)
for i, count in enumerate(weekly):
    x = 36 + i * step
    h = 91 * count / max(1, max(weekly))
    body += f'<rect x="{x}" y="{151-h}" width="{step-3}" height="{h+3}" rx="2" fill="{purple if count else "#304066"}"><title>{count} contributions</title></rect>'
    if count:
        body += label(x+5, 143-h-(i%2)*8, count, 12, blue, 600, "middle")
    if i % 13 == 0:
        body += label(x+4, 180, weeks[i]["contributionDays"][0]["date"][:7], 14, muted, 500, "middle")
save("graph", 832, 199, body)

# Sweep each week in alternating directions, following the actual weekday rows.
from datetime import date
points = []
for i, week in enumerate(weeks):
    column = week["contributionDays"]
    for d in (column[::-1] if i % 2 else column):
        y = (date.fromisoformat(d["date"]).weekday()+1)%7
        points.append((16 + 15*i, 16 + 15*y, d))
path = "M" + " L".join(f"{x} {y}" for x,y,_ in points)
for mode, bg, empty in [("light","#f5f7ff","#e1e7f5"),("dark","#0d1632","#233052")]:
    body = ""
    for i,(x,y,d) in enumerate(points):
        n = d["contributionCount"]
        fill = [empty,"#3c90ec","#6862ef","#995bea","#c079ff"][min(n,4)]
        body += f'<rect x="{x-6}" y="{y-6}" width="12" height="12" rx="3" fill="{fill}"><title>{d["date"]} · {n}</title>'
        if n:
            t = min(.998, i/(len(points)-1))
            body += f'<animate attributeName="fill" values="{fill};{empty};{fill}" keyTimes="0;{max(.001,t)};1" calcMode="discrete" begin="-0.75s" dur="26s" repeatCount="indefinite"/>'
        body += "</rect>"
    for i in range(9,-1,-1):
        color = ["#346bef","#4472ff","#6263ff","#7454ed","#8551e9","#9855f6","#ae67fa","#b975ff","#bf8aff","#c69cff"][i]
        body += f'<circle r="{7-i*.32}" fill="{color}"><animateMotion path="{path}" dur="26s" begin="{-0.75+i*.068}s" repeatCount="indefinite"/></circle>'
    save("snake-"+mode, 32+15*(len(weeks)-1), 122, body, bg)


