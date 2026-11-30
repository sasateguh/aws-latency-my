#!/usr/bin/env python3
"""Draw the article's chart from data/summary.json: one row per network and city (EC2 endpoint), median round trip to the
Malaysia and Singapore regions. Needs matplotlib (e.g. `uvx --with matplotlib python chart.py`)."""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = pathlib.Path(__file__).parent
S = json.loads((HERE / "data" / "summary.json").read_text())
INK, INK2, GRID, LINE, SURFACE = "#191919", "#666666", "#ececec", "#c8c8c8", "#ffffff"
MY, SG = "#257de0", "#f47230"          # categorical slots 1 and 2 (validated: CVD ΔE 26.6; orange needs labels, given below)
NAMES = {4788: "TM", 9534: "Maxis", 9930: "TIME", 38466: "U Mobile", 4818: "DiGi", 137552: "Terabix", 45352: "IP ServerOne",
         23678: "MYKRIS", 132372: "GB Network", 136258: "BrainStorm", 138995: "Antbox", 47583: "Hostinger",
         147040: "Nebula", 219206: "AS219206"}

rows = sorted(S["EC2"]["groups"], key=lambda g: g["sg_minus_my"])          # top: largest Malaysia advantage; bottom: Singapore faster
labels = [(f'AS{g["asn"]}' if g["asn"] not in NAMES or NAMES[g["asn"]].startswith('AS') else f'{NAMES[g["asn"]]} (AS{g["asn"]})')
          + f', {g["city"]}' for g in rows]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
fig, ax = plt.subplots(figsize=(8, 7.2), dpi=200)
fig.patch.set_facecolor(SURFACE)
ax.set_facecolor(SURFACE)
for i, g in enumerate(rows):
    ax.plot([g["my_median"], g["sg_median"]], [i, i], color=LINE, lw=2, zorder=1, solid_capstyle="round")
ax.scatter([g["my_median"] for g in rows], range(len(rows)), s=46, color=MY, marker="o", edgecolor=SURFACE, linewidth=1.6,
           zorder=3, label="AWS Malaysia (ap-southeast-5)")
ax.scatter([g["sg_median"] for g in rows], range(len(rows)), s=52, color=SG, marker="D", edgecolor=SURFACE, linewidth=1.6,
           zorder=3, label="AWS Singapore (ap-southeast-1)")
for i, g in enumerate(rows):                                            # selective labels: rows where Singapore wins
    if g["sg_minus_my"] < -2 or abs(g["sg_minus_my"]) <= 2:
        note = "Singapore faster" if g["sg_minus_my"] < -2 else "about the same"
        ax.annotate(note, (max(g["my_median"], g["sg_median"]) + 1.5, i), va="center", fontsize=8, color=INK2)
ax.set_yticks(range(len(rows)), labels, color=INK2, fontsize=8)
ax.set_xlim(0, 80)
ax.set_xlabel("Median TCP connect time to the EC2 API endpoint (ms), lower is faster", color=INK2)
ax.xaxis.grid(True, color=GRID, lw=0.8)
ax.set_axisbelow(True)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(LINE)
ax.tick_params(axis="x", colors=INK2)
ax.tick_params(axis="y", length=0)
ax.legend(loc="lower center", bbox_to_anchor=(0.42, 0.995), ncol=2, frameon=False, fontsize=8.5, labelcolor=INK,
          handletextpad=0.4, columnspacing=1.6)
fig.suptitle("Most networks in Malaysia reach AWS Malaysia about 6 ms faster than Singapore", x=0.02, ha="left", y=0.995,
             fontsize=11.5, fontweight="bold", color=INK)
fig.text(0.02, 0.952, "Globalping probes in Malaysia, 22 to 30 November 2026. One row per network and city; "
         "one mislocated probe left out.", fontsize=8, color=INK2)
fig.tight_layout(rect=(0, 0, 1, 0.965))
fig.savefig(HERE / "chart-latency.png", facecolor=SURFACE)
print("ok", len(rows), "baris")
