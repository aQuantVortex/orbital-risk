#!/usr/bin/env python3
"""Figures for the written report (vector PDF, IEEE column widths)."""

import os
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
warnings.filterwarnings("ignore")

PROC = Path("data/processed")
EXAMPLES = Path("data/examples")
OUT = Path("report/figures")
OUT.mkdir(parents=True, exist_ok=True)

COL = 3.5
FULL = 7.16
EARTH_RADIUS_KM = 6378.137
IN_ORBIT_RATE = 0.012
LAUNCH_RATE = 0.085

INK = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"
CHARCOAL = "#3a3a3a"
BRICK, TEAL, OCHRE = "#b4442a", "#008a72", "#a9821a"

plt.rcParams.update({
    "font.family": "STIXGeneral",
    "mathtext.fontset": "stix",
    "font.size": 8,
    "axes.titlesize": 8,
    "axes.labelsize": 8,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "axes.edgecolor": MUTED,
    "axes.labelcolor": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.5,
    "axes.axisbelow": True,
    "lines.linewidth": 1.2,
    "legend.frameon": False,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42,
})


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf")
    fig.savefig(OUT / f"{name}.png", dpi=300)
    plt.close(fig)
    print("wrote", OUT / f"{name}.pdf")


def panel_label(ax, text):
    ax.text(0.0, 1.02, text, transform=ax.transAxes, fontsize=8,
            fontweight="bold", color=INK, va="bottom")


def shell_lo(shell):
    return int(shell.split("-")[0])


def fig_detector():
    validation = pd.read_csv(PROC / "detector_validation.csv").set_index("name")
    quarterly = pd.read_csv(PROC / "real_quarterly_activity.csv", parse_dates=["period"])

    cases = [("Envisat", 27386, "2012-04-08", "loss of contact"),
             ("Terra", 25994, None, None)]
    fig, axes = plt.subplots(2, 2, figsize=(FULL, 3.3), sharex="col",
                             gridspec_kw={"height_ratios": [1, 1.15], "hspace": 0.12, "wspace": 0.18})

    for col, (name, norad, documented, doc_label) in enumerate(cases):
        daily = pd.read_csv(EXAMPLES / f"{norad}_history.csv", parse_dates=["EPOCH"])
        daily["alt"] = daily["SEMIMAJOR_AXIS"] - EARTH_RADIUS_KM
        q = quarterly[quarterly["name"] == name]
        row = validation.loc[name]
        baseline = row["baseline_pos_frac"]
        cutoff = 0.35 * baseline
        detected = pd.Timestamp(row["detected"])

        ax = axes[0, col]
        ax.plot(daily["EPOCH"], daily["alt"], color=INK, lw=0.6)
        ax.set_ylabel("Mean altitude (km)")
        ax.set_title(f"{name}", loc="left", fontweight="bold")
        ax.axvline(detected, color=BRICK, lw=1.0)
        if name == "Envisat":
            ax.annotate("planned orbit lowering\n(Oct 2010)", xy=(pd.Timestamp("2010-10-01"), 776),
                        xytext=(pd.Timestamp("2003-06-01"), 772), fontsize=6.5, color=MUTED,
                        arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.6))

        ax = axes[1, col]
        ax.bar(q["period"], q["pos_frac"], width=80, color=CHARCOAL, lw=0)
        ax.axhline(baseline, color=INK, lw=0.8, ls=(0, (4, 2)))
        ax.axhline(cutoff, color=MUTED, lw=0.8, ls=(0, (1, 1.5)))
        ax.axvline(detected, color=BRICK, lw=1.0)
        x_text = q["period"].max() + pd.Timedelta(days=400)
        box = dict(facecolor="white", edgecolor="none", pad=0.6)
        ax.text(x_text, baseline, f"baseline {baseline:.3f}", color=INK, fontsize=6.5,
                ha="right", va="bottom", bbox=box)
        ax.text(x_text, cutoff, f"cut-off {cutoff:.3f}", color=MUTED, fontsize=6.5,
                ha="right", va="bottom", bbox=box)
        ax.set_ylabel("Fraction of days altitude rose")
        ax.set_ylim(0, 0.55)
        ax.xaxis.set_major_locator(mdates.YearLocator(4))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

        label = (f"detected {detected:%b %Y}" +
                 (f"\n{doc_label} {pd.Timestamp(documented):%d %b %Y}" if documented else
                  f"\nwind-down over {row['transition_quarters']:.0f} quarters"))
        axes[1, col].text(detected + pd.Timedelta(days=150), 0.47, label,
                          color=BRICK, fontsize=6.5, va="top")

    save(fig, "fig_detector")


def fig_environment():
    density = pd.read_csv(PROC / "real_density_panel.csv", parse_dates=["period"])
    solar = pd.read_csv(PROC / "real_solar_flux.csv", parse_dates=["period"])
    shells = sorted(density["shell"].unique(), key=shell_lo)
    grid = density.pivot(index="shell", columns="period", values="density").loc[shells]

    fig = plt.figure(figsize=(COL, 3.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[2.4, 1], width_ratios=[1, 0.035],
                          hspace=0.28, wspace=0.04)
    ax, cax, ax2 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 0])

    x = mdates.date2num(grid.columns.to_pydatetime())
    x_edges = np.append(x, x[-1] + 91)
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
        "warm", ["#fbf7ef", "#ecd29a", "#cf8a3c", "#a8442a", "#5c2316"])
    mesh = ax.pcolormesh(x_edges, np.arange(len(shells) + 1), np.log10(grid.values),
                         cmap=cmap, shading="flat", rasterized=True)
    ax.set_yticks(np.arange(len(shells)) + 0.5)
    ax.set_yticklabels([s.replace("km", "") for s in shells])
    ax.set_ylabel("Altitude shell (km)")
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)

    cb = fig.colorbar(mesh, cax=cax)
    ticks = [1, 3, 10, 30, 100]
    cb.set_ticks(np.log10(ticks))
    cb.set_ticklabels([str(t) for t in ticks])
    cb.set_label("Tracked objects per km", fontsize=7)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=6.5)
    panel_label(ax, "(a) Tracked-object density by shell")

    ax2.plot(mdates.date2num(solar["period"].dt.to_pydatetime()), solar["f107"], color=BRICK, lw=1.0)
    ax2.set_ylabel("F10.7 (sfu)")
    panel_label(ax2, "(b) Solar radio flux")

    for axis in (ax, ax2):
        axis.set_xlim(x_edges[0], x_edges[-1])
        axis.xaxis.set_major_locator(mdates.YearLocator(4))
        axis.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.tick_params(axis="x", labelbottom=False)
    save(fig, "fig_environment")


def fig_km():
    panel = pd.read_csv(PROC / "real_panel.csv")
    last = panel.sort_values("t_stop").groupby("norad_id").tail(1)
    last = last.assign(years=last["t_stop"] / 52.0)

    def band(shell):
        lo = shell_lo(shell)
        return "below 700 km" if lo < 700 else ("700-1000 km" if lo < 1000 else "above 1000 km")

    last["band"] = last["shell"].map(band)
    fig, ax = plt.subplots(figsize=(COL, 2.3))
    for colour, name in zip([BRICK, OCHRE, TEAL], ["below 700 km", "700-1000 km", "above 1000 km"]):
        sub = last[last["band"] == name]
        km = KaplanMeierFitter().fit(sub["years"], sub["event"])
        sf = km.survival_function_.iloc[:, 0]
        ci = km.confidence_interval_
        ax.step(sf.index, sf.values, where="post", color=colour, lw=1.3)
        ax.fill_between(ci.index, ci.iloc[:, 0], ci.iloc[:, 1], step="post", color=colour, alpha=0.12, lw=0)
        ax.text(sf.index[-1] + 0.3, sf.values[-1],
                f"{name}\n(n={len(sub)}, {int(sub['event'].sum())} events)",
                color=INK, fontsize=6.5, va="center")
    ax.set_xlim(0, 30)
    ax.set_ylim(0.2, 1.01)
    ax.set_xlabel("Years since study entry")
    ax.set_ylabel("Fraction still maintained")
    save(fig, "fig_km")


def fig_confounding():
    pricing = pd.read_csv(PROC / "real_pricing_comparison.csv")
    pricing = pricing[(pricing["events"] > 0) & (pricing["satellites"] >= 10)].copy()
    pricing["rate_pct"] = pricing["empirical_rate"] * 100

    fig, axes = plt.subplots(1, 2, figsize=(COL, 1.85), sharey=True,
                             gridspec_kw={"wspace": 0.12})
    for ax, xcol, xlabel in [(axes[0], "density", "Median density (objects/km)"),
                             (axes[1], "altitude_km", "Median altitude (km)")]:
        size = 8 + pricing["exposure_years"] / 8
        ax.scatter(pricing[xcol], pricing["rate_pct"], s=size, color=CHARCOAL,
                   edgecolor="white", linewidth=0.8, zorder=3)
        r = np.corrcoef(pricing[xcol], pricing["rate_pct"])[0, 1]
        ax.text(0.97, 0.95, f"r = {r:+.2f}", transform=ax.transAxes, ha="right", va="top",
                fontsize=7, color=INK)
        ax.set_xlabel(xlabel)
    axes[0].set_ylabel("Cessation rate (%/yr)")
    offsets = {"600-700km": (4, 2, "left"), "700-800km": (-3, 6, "right"), "1200-1500km": (5, 3, "left")}
    for _, row in pricing.iterrows():
        if row["shell"] in offsets:
            dx, dy, ha = offsets[row["shell"]]
            for ax, xcol in [(axes[0], "density"), (axes[1], "altitude_km")]:
                ax.annotate(row["shell"].replace("km", " km"), (row[xcol], row["rate_pct"]),
                            xytext=(dx, dy), textcoords="offset points", fontsize=6,
                            color=MUTED, ha=ha)
    panel_label(axes[0], "(a)")
    panel_label(axes[1], "(b)")
    save(fig, "fig_confounding")


SENS_LABELS = {
    "coarse (5 shells, 200-400km)": "5 wider shells",
    "shifted +50km": "shell edges +50 km",
    "shifted -50km": "shell edges \u221250 km",
    "start 2008-01": "window from 2008",
    "start 2012-01": "window from 2012",
    "start 2016-01": "window from 2016",
    "launch >= 1995": "launched 1995 or later",
    "launch >= 2005": "launched 2005 or later",
    "altitude <= 1000 km": "below 1000 km only",
    "altitude 500-1000 km": "500\u20131000 km only",
    "LARGE mass class only": "large objects only",
    "excl. gradual wind-downs": "wind-downs excluded",
}


def fig_forest():
    adj = pd.read_csv(PROC / "real_density_adjustment.csv")
    sens = pd.read_csv(PROC / "sensitivity_analysis.csv").dropna(subset=["hr_density"])
    sens = sens.drop_duplicates(subset=["hr_density", "p_density"])
    sens = sens[sens["configuration"] != adj["model"].iloc[-1]]

    rows = [(f"Density only", r.hr, r.lo, r.hi, r.p, "main") for r in adj.iloc[[0]].itertuples()]
    rows += [(f"+ altitude", r.hr, r.lo, r.hi, r.p, "main") for r in adj.iloc[[1]].itertuples()]
    rows += [(f"+ altitude, age, F10.7", r.hr, r.lo, r.hi, r.p, "main") for r in adj.iloc[[2]].itertuples()]
    family_name = {"shell boundaries": "shells", "study window": "window", "population": "subset"}
    for r in sens.itertuples():
        if r.configuration.startswith("baseline"):
            continue
        label = SENS_LABELS.get(r.configuration, r.configuration)
        rows.append((label, r.hr_density, r.hr_lower, r.hr_upper, r.p_density, "sens"))

    fig, ax = plt.subplots(figsize=(COL, 3.6))
    fig.subplots_adjust(left=0.34, right=0.78)
    y = np.arange(len(rows))[::-1].astype(float)
    y[3:] -= 0.6
    for yi, (label, hr, lo, hi, p, kind) in zip(y, rows):
        colour = BRICK if (kind == "main" and p < 0.05) else (TEAL if kind == "main" else INK)
        ax.plot([lo, hi], [yi, yi], color=colour, lw=1.1, solid_capstyle="round")
        ax.plot(hr, yi, "o", ms=4.2, color=colour, mec="white", mew=0.7, zorder=3)
        ax.text(1.115, yi, f"{hr:.3f}", va="center", fontsize=6.5, color=INK)
        ax.text(1.17, yi, f"{p:.3f}" if p >= 0.001 else "<0.001", va="center", fontsize=6.5,
                color=BRICK if p < 0.05 else MUTED)
    ax.axvline(1.0, color=MUTED, lw=0.8, ls=(0, (3, 2)))
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlim(0.88, 1.10)
    ax.set_xlabel("Hazard ratio for density, per object/km (95% CI)")
    ax.text(1.115, y[0] + 1.0, "HR", fontsize=6.5, color=MUTED)
    ax.text(1.17, y[0] + 1.0, "p", fontsize=6.5, color=MUTED)
    ax.axhline(y[2] - 0.8, color=GRID, lw=0.8)
    ax.text(0.885, y[0] + 1.0, "Full panel", fontsize=6.5, color=MUTED)
    ax.text(0.885, y[3] + 0.62, "Sensitivity (fully adjusted)", fontsize=6.5, color=MUTED)
    ax.grid(axis="y", visible=False)
    ax.set_ylim(y[-1] - 0.8, y[0] + 1.6)
    ax.tick_params(axis="y", length=0)
    save(fig, "fig_forest")


def fig_pricing():
    pricing = pd.read_csv(PROC / "real_pricing_comparison.csv")
    pricing = pricing[(pricing["events"] > 0) & (pricing["satellites"] >= 10)].copy()
    pricing = pricing.sort_values("altitude_km")
    pricing["pct"] = pricing["modelled_rate"] * 100
    pricing["lo"] = pricing["premium_lo"] * 100
    pricing["hi"] = pricing["premium_hi"] * 100

    fig, ax = plt.subplots(figsize=(COL, 2.4))
    y = np.arange(len(pricing))
    ax.barh(y, pricing["pct"], height=0.6, color="#cfcac0", lw=0)
    ax.errorbar(pricing["pct"], y, xerr=[pricing["pct"] - pricing["lo"], pricing["hi"] - pricing["pct"]],
                fmt="o", ms=3, color=CHARCOAL, elinewidth=0.9, capsize=1.8)
    for yi, (_, row) in zip(y, pricing.iterrows()):
        ax.text(row["hi"] + 0.2, yi, f"{row['pct']:.1f}%", va="center", fontsize=6.5, color=INK,
                bbox={"fc": "white", "ec": "none", "pad": 0.4}, zorder=4)
        ax.text(13.9, yi, f"{row['density']:.1f}", va="center", ha="right", fontsize=6.5, color=MUTED)
    ax.axvline(IN_ORBIT_RATE * 100, color=TEAL, lw=1.2)
    ax.text(IN_ORBIT_RATE * 100, -0.6, "in-orbit 1.2%", color=TEAL,
            fontsize=6.5, ha="center", va="bottom")
    ax.axvline(LAUNCH_RATE * 100, color=BRICK, lw=1.0, ls=(0, (3, 2)))
    ax.text(LAUNCH_RATE * 100, -0.6, "launch phase 8.5%", color=BRICK,
            fontsize=6.5, ha="center", va="bottom")
    ax.text(13.9, -0.6, "obj/km", ha="right", va="bottom", fontsize=6.5, color=MUTED)
    ax.set_yticks(y)
    ax.set_yticklabels([s.replace("km", " km") for s in pricing["shell"]])
    ax.invert_yaxis()
    ax.set_xlim(0, 14)
    ax.set_xlabel("Risk-loaded annual premium (% of insured value, 95% CI)")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    save(fig, "fig_pricing")


if __name__ == "__main__":
    fig_detector()
    fig_environment()
    fig_km()
    fig_confounding()
    fig_forest()
    fig_pricing()
