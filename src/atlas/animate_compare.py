"""Side-by-side animated map: an average weekday next to an average weekend day, on the same clock.

    python src/atlas/animate_compare.py        (after build_more.py)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from animate_day import DATA, SECONDS_PER_HOUR, colour  # noqa: E402

OUT = DATA.parent / "figures" / "weekday_vs_weekend.svg"
W, H, TOP, PANEL = 1100, 560, 110, 520


def main() -> None:
    st = pd.read_csv(DATA / "stations.csv").set_index("station_id")
    day = pd.read_csv(DATA / "station_day.csv")
    fills = {k: day[day.day_type == k].pivot(index="station_id", columns="hour", values="fill")
             for k in ("weekday", "weekend/holiday")}
    ids = st.index.intersection(fills["weekday"].dropna().index).intersection(fills["weekend/holiday"].dropna().index)
    st = st.loc[ids]
    k = math.cos(math.radians(st.lat.mean()))
    x, y = st.lon * k, st.lat
    scale = min((PANEL - 30) / (x.max() - x.min()), (H - TOP - 30) / (y.max() - y.min()))
    px, py = (x - x.min()) * scale, TOP + (y.max() - y) * scale
    dur = f"{24 * SECONDS_PER_HOUR:g}s"

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'font-family="Segoe UI, Helvetica, Arial, sans-serif">', f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
           '<text x="30" y="34" font-size="22" font-weight="700" fill="#191919">Weekday and weekend, on the same clock</text>']
    for i in range(100):
        out.append(f'<rect x="{30 + i * 2}" y="48" width="2.2" height="9" fill="{colour(i / 99)}"/>')
    out += ['<text x="30" y="71" font-size="11" fill="#555">empty</text>',
            '<text x="230" y="71" font-size="11" fill="#555" text-anchor="end">full</text>']
    for h in range(24):
        values = ";".join("1" if i == h else "0" for i in range(24))
        out.append(f'<text x="{W - 30}" y="52" font-size="40" font-weight="700" fill="#191919" text-anchor="end" opacity="{int(h == 0)}">'
                   f'{h:02d}:00<animate attributeName="opacity" calcMode="discrete" dur="{dur}" repeatCount="indefinite" values="{values}"/></text>')
    for panel, (key, title) in enumerate((("weekday", "Weekday"), ("weekend/holiday", "Weekend and holiday"))):
        left = 30 + panel * (PANEL + 20)
        out.append(f'<text x="{left}" y="98" font-size="16" font-weight="700" fill="#191919">{title}</text>')
        for sid in ids:
            cols = [colour(fills[key].at[sid, h]) for h in range(24)]
            cols.append(cols[0])
            r = 2 + math.sqrt(st.capacity[sid]) * 0.4
            out.append(f'<circle cx="{left + px[sid]:.1f}" cy="{py[sid]:.1f}" r="{r:.1f}" fill="{cols[0]}">'
                       f'<animate attributeName="fill" dur="{dur}" repeatCount="indefinite" values="{";".join(cols)}"/></circle>')
    out.append("</svg>")
    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB, {len(ids)} stations)")


if __name__ == "__main__":
    main()
