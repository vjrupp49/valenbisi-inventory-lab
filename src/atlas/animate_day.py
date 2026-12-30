"""Animated map of an average weekday: every station coloured by how full it is, hour by hour.

Writes a self-contained SVG (no JavaScript, no libraries), which GitHub plays inside a page.

    python src/atlas/animate_day.py
"""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "docs" / "atlas" / "data"
OUT = ROOT / "docs" / "atlas" / "figures" / "day_in_valencia.svg"

# Diverging ramp around "half full": red = nearly empty, grey = balanced, blue = nearly full.
STOPS = [(0.0, (178, 24, 43)), (0.2, (232, 130, 100)), (0.45, (198, 198, 198)),
         (0.65, (103, 160, 205)), (1.0, (21, 76, 140))]
SECONDS_PER_HOUR = 0.6
W, H, LEFT, TOP, PLOT_W = 900, 760, 40, 110, 820


def colour(x: float) -> str:
    x = min(max(x, 0.0), 1.0)
    for (a, ca), (b, cb) in zip(STOPS, STOPS[1:]):
        if x <= b:
            t = (x - a) / (b - a)
            return "#%02x%02x%02x" % tuple(round(p + t * (q - p)) for p, q in zip(ca, cb))
    return "#%02x%02x%02x" % STOPS[-1][1]


def main() -> None:
    st = pd.read_csv(DATA / "stations.csv").set_index("station_id")
    fill = pd.read_csv(DATA / "station_hour_weekday.csv").pivot(index="station_id", columns="hour", values="fill")
    fill = fill.loc[fill.index.intersection(st.index)]
    st = st.loc[fill.index]
    k = math.cos(math.radians(st.lat.mean()))  # one degree of longitude is shorter than one of latitude
    x, y = st.lon * k, st.lat
    scale = min(PLOT_W / (x.max() - x.min()), (H - TOP - 30) / (y.max() - y.min()))
    px = LEFT + (x - x.min()) * scale + (PLOT_W - (x.max() - x.min()) * scale) / 2
    py = TOP + (y.max() - y) * scale
    dur = f"{24 * SECONDS_PER_HOUR:g}s"
    meta = pd.read_csv(DATA / "meta.csv").iloc[0]
    period = f"{pd.Timestamp(meta.first_day):%d %b} to {pd.Timestamp(meta.last_day):%d %b %Y}"

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'font-family="Segoe UI, Helvetica, Arial, sans-serif">',
           f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
           '<text x="40" y="38" font-size="24" font-weight="700" fill="#191919">A weekday in Valencia, hour by hour</text>',
           f'<text x="40" y="62" font-size="14" fill="#555">Each dot is a bike station. Average of weekdays, {period}.</text>']
    # colour legend
    for i in range(100):
        out.append(f'<rect x="{40 + i * 2}" y="76" width="2.2" height="10" fill="{colour(i / 99)}"/>')
    out += ['<text x="40" y="101" font-size="12" fill="#555">empty</text>',
            '<text x="140" y="101" font-size="12" fill="#555" text-anchor="middle">half full</text>',
            '<text x="240" y="101" font-size="12" fill="#555" text-anchor="end">full</text>']
    # clock: 24 labels, one visible at a time
    for h in range(24):
        values = ";".join("1" if i == h else "0" for i in range(24))
        out.append(f'<text x="860" y="62" font-size="44" font-weight="700" fill="#191919" text-anchor="end" opacity="{int(h == 0)}">'
                   f'{h:02d}:00<animate attributeName="opacity" calcMode="discrete" dur="{dur}" repeatCount="indefinite" values="{values}"/></text>')
    for sid, row in fill.iterrows():
        cols = [colour(row[h]) for h in range(24)]
        cols.append(cols[0])
        radius = 3 + math.sqrt(st.capacity[sid]) * 0.55
        out.append(f'<circle cx="{px[sid]:.1f}" cy="{py[sid]:.1f}" r="{radius:.1f}" fill="{cols[0]}" stroke="#ffffff" stroke-width="1">'
                   f'<animate attributeName="fill" dur="{dur}" repeatCount="indefinite" values="{";".join(cols)}"/></circle>')
    # 1 km scale bar (one degree of latitude is about 111.2 km)
    km = scale / 111.2
    out += [f'<line x1="40" y1="{H - 24}" x2="{40 + km:.1f}" y2="{H - 24}" stroke="#191919" stroke-width="2"/>',
            f'<text x="{46 + km:.1f}" y="{H - 20}" font-size="12" fill="#555">1 km (north is up)</text>', "</svg>"]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB, {len(fill)} stations)")


if __name__ == "__main__":
    main()
