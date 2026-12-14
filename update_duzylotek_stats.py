#!/usr/bin/env python3
"""Przelicza statystyki Duzego Lotka z duzylotek.csv i podmienia dane
na stronach statystyk i wynikow, pomiedzy znacznikami
<!--DL:...--> ... <!--/DL:...--> oraz w
<span id="dl-total">/<span id="dl-lastdate">.

Uruchamiane automatycznie przez .github/workflows/aktualizacja_duzylotek.yml
po kazdej aktualizacji duzylotek.csv.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).parent
CSV_PATH = ROOT / "duzylotek.csv"

with open(CSV_PATH, encoding="utf-8") as f:
    draws = []
    for row in csv.reader(f):
        if not row or len(row) < 8:
            continue
        draws.append({
            "date": row[1],
            "main": [int(x) for x in row[2:8]],
        })

total = len(draws)
last_date = draws[-1]["date"]


def freq_and_last():
    freq = {n: 0 for n in range(1, 50)}
    last_seen = {n: -1 for n in range(1, 50)}
    for i, d in enumerate(draws):
        for n in d["main"]:
            freq[n] += 1
            last_seen[n] = i
    return freq, last_seen


main_freq, main_last = freq_and_last()

hot_main = [k for k, _ in sorted(main_freq.items(), key=lambda kv: (-kv[1], kv[0]))[:10]]
cold_main = [k for k, _ in sorted(main_freq.items(), key=lambda kv: (kv[1], kv[0]))[:10]]
overdue_main = sorted(
    {k: total - 1 - v for k, v in main_last.items()}.items(),
    key=lambda kv: (-kv[1], kv[0]),
)[:10]


def kulki_html(numbers):
    spans = "".join(f'<span class="kulka">{n}</span>' for n in numbers)
    return f"\n      {spans}\n    "


OVERDUE_NOTE_TEMPLATES = {
    "pl": "Najdłużej zalegają: {n1} ({c1} losowań), {n2} ({c2} losowań), {n3} ({c3} losowań).",
}


def overdue_note(lang):
    (n1, c1), (n2, c2), (n3, c3) = overdue_main[:3]
    return OVERDUE_NOTE_TEMPLATES[lang].format(n1=n1, c1=c1, n2=n2, c2=c2, n3=n3, c3=c3)


STATS_FILES = {
    "pl": "duzylotek-statystyki.html",
}
RESULTS_FILES = {
    "pl": "duzylotek-wyniki.html",
}


def replace_between(content, start_marker, end_marker, new_inner):
    pattern = re.compile(re.escape(start_marker) + r".*?" + re.escape(end_marker), re.DOTALL)
    replacement = start_marker + new_inner + end_marker
    new_content, count = pattern.subn(lambda m: replacement, content, count=1)
    if count == 0:
        raise RuntimeError(f"Nie znaleziono znacznika {start_marker} ... {end_marker}")
    return new_content


def replace_span(content, span_id, new_text):
    pattern = re.compile(r'(<span id="' + re.escape(span_id) + r'">).*?(</span>)')
    new_content, count = pattern.subn(lambda m: m.group(1) + new_text + m.group(2), content, count=1)
    if count == 0:
        raise RuntimeError(f"Nie znaleziono span#{span_id}")
    return new_content


for lang, relpath in STATS_FILES.items():
    path = ROOT / relpath
    content = path.read_text(encoding="utf-8")
    content = replace_span(content, "dl-total", str(total))
    content = replace_span(content, "dl-lastdate", last_date)
    content = replace_between(content, "<!--DL:HOT_MAIN-->", "<!--/DL:HOT_MAIN-->", kulki_html(hot_main))
    content = replace_between(content, "<!--DL:COLD_MAIN-->", "<!--/DL:COLD_MAIN-->", kulki_html(cold_main))
    content = replace_between(
        content, "<!--DL:OVERDUE_MAIN-->", "<!--/DL:OVERDUE_MAIN-->",
        kulki_html([n for n, _ in overdue_main]),
    )
    content = replace_between(
        content, "<!--DL:OVERDUE_NOTE-->", "<!--/DL:OVERDUE_NOTE-->",
        f"\n      {overdue_note(lang)}\n    ",
    )
    path.write_text(content, encoding="utf-8")


def results_rows_html():
    rows = []
    for d in reversed(draws[-15:]):
        main_spans = "".join(f'<span class="mini-kulka">{n}</span>' for n in d["main"])
        rows.append(
            f'        <tr><td class="data">{d["date"]}</td><td>\n'
            f'          {main_spans}\n'
            f'        </td></tr>'
        )
    return "\n" + "\n".join(rows) + "\n      "


for lang, relpath in RESULTS_FILES.items():
    path = ROOT / relpath
    content = path.read_text(encoding="utf-8")
    content = replace_span(content, "dl-total", str(total))
    content = replace_span(content, "dl-lastdate", last_date)
    content = replace_between(content, "<!--DL:RESULTS_ROWS-->", "<!--/DL:RESULTS_ROWS-->", results_rows_html())
    path.write_text(content, encoding="utf-8")

print(f"Zaktualizowano statystyki Duzy Lotek: {total} losowan, ostatnia data {last_date}")
