#!/usr/bin/env python3
"""brand/logo-512.png: app-icon style of the Sasa Teguh repos (dark rounded square, off-white strokes, one amber accent).
Three round-trip bars: the amber end is the nearer region. Needs matplotlib (`uvx --with matplotlib python brand/logo.py`)."""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

fig = plt.figure(figsize=(5.12, 5.12), dpi=100)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 512)
ax.set_ylim(0, 512)
ax.axis("off")
ax.add_patch(FancyBboxPatch((36, 36), 440, 440, boxstyle="round,pad=0,rounding_size=96", fc="#1a1d23", ec="#2c2f36", lw=3))
for y, x0, x1 in ((332, 132, 300), (256, 132, 380), (180, 132, 250)):
    ax.plot([x0, x1], [y, y], color="#f3f3ee", lw=14, solid_capstyle="round", zorder=2)
    ax.scatter([x0], [y], s=1500, color="#e8b04b", edgecolor="#1a1d23", linewidth=6, zorder=3)
    ax.scatter([x1], [y], s=1100, color="#8f9095", edgecolor="#1a1d23", linewidth=6, zorder=3)
fig.savefig(pathlib.Path(__file__).with_name("logo-512.png"), transparent=True)
print("ok")
