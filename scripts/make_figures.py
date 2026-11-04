from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from opening_analyzer.analysis.stability import build_report, load_series
from opening_analyzer.config import DB_PATH, PROJECT_ROOT, STOCKFISH_MAIN
from opening_analyzer.data.db import connect

REF = 24
OUT = PROJECT_ROOT / "figures"
OUT.mkdir(exist_ok=True)

conn = connect(DB_PATH)
engine = conn.execute("SELECT engine FROM analysis_cache LIMIT 1").fetchone()[0]
report = build_report(load_series(conn, engine, REF), REF)
print(f"Pozycji: {report.n_positions}, silnik: {engine}")

# 1. Odchylenie oceny od referencji w funkcji głębokości
fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(report.depths, report.mean_abs_dev, label="średnia")
ax.plot(report.depths, report.median_abs_dev, label="mediana")
ax.plot(report.depths, report.p90_abs_dev, label="90. percentyl", linestyle="--")
ax.set_xlabel("głębokość")
ax.set_ylabel(f"|ocena(d) − ocena({REF})| [cp]")
ax.set_title("Zbieżność oceny silnika wraz z głębokością")
ax.grid(alpha=0.3)
ax.legend()
fig.tight_layout()
fig.savefig(OUT / "convergence_deviation.png", dpi=200)

# 2. Histogramy głębokości zbieżności
fig, axes = plt.subplots(1, 2, figsize=(9, 3.5), sharey=True)
bins = np.arange(1, REF + 2) - 0.5
axes[0].hist(report.score_conv, bins=bins)
axes[0].set_title("Stabilizacja oceny (±10 cp)")
axes[1].hist(report.move_conv, bins=bins, color="tab:orange")
axes[1].set_title("Stabilizacja pierwszego ruchu")
for a in axes:
    a.set_xlabel("głębokość")
axes[0].set_ylabel("liczba pozycji")
fig.tight_layout()
fig.savefig(OUT / "convergence_histograms.png", dpi=200)

print(f"Zbieżność oceny:   mediana {np.median(report.score_conv):.0f}, "
      f"średnia {np.mean(report.score_conv):.1f}")
print(f"Zbieżność ruchu:   mediana {np.median(report.move_conv):.0f}, "
      f"średnia {np.mean(report.move_conv):.1f}")
print(f"Korelacja obu miar: {np.corrcoef(report.score_conv, report.move_conv)[0, 1]:.2f}")