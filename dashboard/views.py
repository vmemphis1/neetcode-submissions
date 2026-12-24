"""Server-rendered views. Escape all names, paths and submission text."""

from collections import Counter
from datetime import timedelta
from html import escape as esc
from urllib.parse import urlencode

from .model import DIFFICULTIES, INTERVALS, RATINGS, STATUSES, advance, queue


def page(content, today):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NeetCode · Practice dashboard</title>
<link rel="stylesheet" href="/style.css">
</head>
<body>
<header><nav>
  <a href="/" class="brand"><span>&lt;/&gt;</span> NeetCode <b>Practice</b></a>
  <time>{today:%a, %d %b %Y}</time>
</nav></header>
<main>{content}</main>
<footer>Stored locally in .practice/progress.sqlite3 · Refresh to rescan submissions</footer>
</body></html>"""


def link(p):
    return "/problem?" + urlencode({"id": p.key})


def breakdown(title, values):
    counts = Counter(values)
    total = counts.total()
    rows = "".join(f"""<div class="bar"><div>{esc(name)} <b>{n}</b></div>
        <progress value="{n}" max="{total}">{n}</progress></div>"""
                   for name, n in counts.most_common())
    return f"<section><h3>{title}</h3>{rows or 'No data'}</section>"


def activity(items, days, today):
    reviews = Counter(d for p in items for d, _ in p.history)
    added = Counter(days.values())
    dates = [today - timedelta(days=i) for i in reversed(range(14))]
    peak = max(1, *(reviews[d] + added[d] for d in dates))
    bars = "".join(f"""
        <div title="{d} · {reviews[d]} reviews · {added[d]} added">
          <i style="height:{100 * reviews[d] / peak}%"></i>
          <i style="height:{100 * added[d] / peak}%"></i>
        </div>""" for d in dates)
    rows = "".join(f"<tr><td>{d}</td><td>{reviews[d]}</td><td>{added[d]}</td></tr>"
                   for d in sorted(set(reviews) | set(added), reverse=True))
    missing = sum(len(p.files) for p in items) - len(days)
    note = f" · {missing} undated" if missing else ""
    return f"""<section class="card">
        <h2>Activity</h2>
        <div class="legend"><span>Reviews</span><span>Git additions{note}</span></div>
        <div class="chart">{bars}</div>
        <div class="edges"><span>{dates[0]:%d %b}</span><span>Today</span></div>
        <details><summary>Full history</summary>
        <p>Git dates show when files entered the archive. A sync can include earlier work.</p>
        <table><thead><tr><th>Date</th><th>Reviews</th><th>Added</th></tr></thead>
        <tbody>{rows or '<tr><td colspan="3">No dates recorded</td></tr>'}</tbody></table>
        </details></section>"""


def row(p, today):
    if not p.due:
        label, color = "New", "new"
    elif p.due <= today:
        label, color = ("Due today" if p.due == today else f"{(today - p.due).days}d overdue"), "due"
    else:
        label, color = f"{p.due:%d %b}", "later"
    solved = "" if p.status == "Unknown" else f" · {esc(p.status)}"
    return f"""<a class="row" href="{link(p)}">
        <div><strong>{esc(p.title)}</strong>
        <small>{esc(p.topic)} · {esc(', '.join(p.languages))}{solved}</small></div>
        <span class="tag {color}">{label}</span><span aria-hidden="true">›</span></a>"""


def dashboard(problems, days, today, tab):
    items = problems.values()
    groups = queue(problems, today)
    ready = groups["Due"] + groups["New"]
    groups = {"All": ready + groups["Upcoming"], **groups}
    if tab not in groups:
        tab = "All"
    tabs = "".join(f'<a href="/?tab={key}" aria-current="{str(tab == key).lower()}">'
                   f'{key} {len(group)}</a>' for key, group in groups.items())
    rows = "".join(row(p, today) for p in groups[tab])
    if not items:
        rows = "<p>No submissions found. Add a topic/problem/submission-0.py file and refresh.</p>"
    elif not rows:
        rows = "<p>No problems in this group.</p>"
    action = ""
    if ready:
        action = f'<a class="primary" href="{link(ready[0])}">Start review &nbsp; →</a>'
    statuses = Counter(p.status for p in items)
    metrics = [
        ("Problems", len(items), f"{sum(len(p.files) for p in items)} submissions"),
        ("Marked solved", statuses["Solved"], f"{statuses['Unknown']} unknown · {statuses['Unsolved']} unsolved"),
        ("Due now", len(groups["Due"]), f"{len(groups['New'])} new to review"),
        ("Reviews", sum(len(p.history) for p in items),
         f"{sum(bool(p.history) for p in items)} problems reviewed"),
    ]
    stats = "".join(f"<div>{label}<strong>{n}</strong><small>{detail}</small></div>"
                    for label, n, detail in metrics)
    return page(f"""
        <div class="heading"><h1>Progress dashboard</h1>{action}</div>
        <section class="stats">{stats}</section>
        <div class="columns">
          <section class="card queue">
            <h2>Review queue</h2><div class="tabs">{tabs}</div>{rows}
          </section>
          <aside>
            {activity(items, days, today)}
            <section class="card">
              <h2>Problem breakdown</h2>
              {breakdown("Topic", (p.topic for p in items))}
              {breakdown("Difficulty", (p.difficulty for p in items))}
              {breakdown("Language", (lang for p in items for lang in p.languages))}
              <small>Each problem counts once per language. Set difficulty and solve status on its review page.</small>
            </section>
          </aside>
        </div>""", today)


def select(name, choices, value):
    options = "".join(f'<option{" selected" if v == value else ""}>{v}</option>' for v in choices)
    return f'<label>{name.title()}<select name="{name}">{options}</select></label>'


def submission(path):
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        source = "Unable to read this submission."
    return f"<details><summary>{esc(path.name)}</summary><pre><code>{esc(source)}</code></pre></details>"


def review(p, today, next_problem, saved=None):
    notice = {
        "labels": "Labels saved.",
        "undo": "Today's review removed.",
        "review": f"Review saved. Next review on {p.due}." if p.due else "",
    }.get(saved)
    message = f'<p role="status">{notice}</p>' if notice else ""
    step = p.step(before=today)
    ratings = "".join(f"""<button name="action" value="{r}">{r}
        <small>{INTERVALS[advance(step, r)]}d</small></button>""" for r in RATINGS)
    history = "".join(f"<li><time>{day}</time> {esc(rating)}</li>"
                      for day, rating in reversed(p.history))
    correction = ""
    if p.history and p.history[-1][0] == today:
        correction = """<p>Rating again replaces today's review.</p>
            <button name="action" value="Undo">Undo today's review</button>"""
    follow = '<a class="primary" href="/">Back to dashboard</a>'
    if next_problem:
        follow = f'<a class="primary" href="{link(next_problem)}">Next problem &nbsp; →</a>'
    due = f"Next review · {p.due}" if p.due else "New · No reviews yet"
    return page(f"""
        <a class="back" href="/">← Dashboard</a>
        <h1>{esc(p.title)}</h1><p>{esc(p.key)} · {esc(', '.join(p.languages))}</p>
        <div class="columns">
          <div>
            {message}
            <form class="card" action="{link(p)}" method="post">
              <h2>Problem details</h2>
              <div class="fields">
                {select('status', STATUSES, p.status)}
                {select('difficulty', DIFFICULTIES, p.difficulty)}
                <button name="action" value="Save">Save labels</button>
              </div>
              <h2>How did recall feel?</h2>
              <p>Rate your attempt to save your labels and schedule the next review.
              Each button shows the interval in days.</p>
              <div class="ratings">{ratings}</div>{correction}
            </form>
            <section class="card"><h2>Saved submissions</h2>
              <p>Try the problem from memory before revealing your code.</p>
              {''.join(submission(path) for path in p.files)}
            </section>
          </div>
          <aside><section class="card history">
            <h2>Review history</h2><p>{due}</p><ul>{history}</ul>{follow}
          </section></aside>
        </div>""", today)
