#!/usr/bin/env python3
"""Cover image (1200 x 675, no text) from data/summary.json: the per-network dumbbells of the article chart, unlabelled
(rows under 40 ms).
Needs matplotlib (e.g. `uvx --with matplotlib python cover.py`)."""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = pathlib.Path(__file__).parent
rows = sorted((g for g in json.loads((HERE / "data" / "summary.json").read_text())["EC2"]["groups"] if g["sg_median"] < 40 and abs(g["sg_minus_my"]) > 2),
              key=lambda g: g["sg_minus_my"])   # decorative: rows above 40 ms and overlapping (within 2 ms) rows are left off
fig, ax = plt.subplots(figsize=(12, 6.75), dpi=100)
fig.patch.set_facecolor("#ffffff")
ax.set_facecolor("#ffffff")
for i, g in enumerate(rows):
    ax.plot([g["my_median"], g["sg_median"]], [i, i], color="#d6d6d6", lw=4, solid_capstyle="round", zorder=1)
ax.scatter([g["my_median"] for g in rows], range(len(rows)), s=150, color="#257de0", edgecolor="#ffffff", linewidth=2.5, zorder=3)
ax.scatter([g["sg_median"] for g in rows], range(len(rows)), s=150, marker="D", color="#f47230", edgecolor="#ffffff",
           linewidth=2.5, zorder=3)
ax.set_xlim(-1, 36)
ax.set_ylim(-1, len(rows))
ax.axis("off")
fig.subplots_adjust(left=0.06, right=0.97, top=0.94, bottom=0.06)
fig.savefig(HERE / "cover.png", facecolor="#ffffff")
print("ok")
