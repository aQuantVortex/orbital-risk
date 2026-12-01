#!/usr/bin/env python3
"""Full analysis on the real population: panel, models, pricing, figures."""

import logging
import os
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.models import (
    annual_failure_probability,
    evaluate_logistic,
    kaplan_meier_by_group,
    check_proportional_hazards,
    compare_to_market,
    evaluate_cox,
    fit_cox,
    fit_logistic_baseline,
    fit_weibull,
    poisson_rate_ci,
    position_against,
    premium_rate,
    temporal_split,
)
from src.panel_summary import build_panel_from_summary, summarise_panel

warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")

PROC = Path("data/processed")
FIGS = Path("data/figures")
BLUE, RED, ORANGE, GREEN, PURPLE = "#1f77b4", "#d62728", "#ff7f0e", "#2ca02c", "#9467bd"

COVARIATES = ["density", "f107", "age_years", "altitude_km"]
LOADING = 0.4
IN_ORBIT_RATE = 0.012        # annual in-orbit renewal rate [2]
LAUNCH_RATE = 0.085          # launch-plus-first-year rate, reference only


def rule(title):
    print("\n" + "=" * 74)
    print(title)
    print("=" * 74)


def load():
    summary = pd.read_csv(PROC / "real_population_summary.csv")
    for col in ("launch_date", "first_quarter", "last_quarter", "cessation_quarter"):
        if col in summary.columns:
            summary[col] = pd.to_datetime(summary[col], errors="coerce")

    density = pd.read_csv(PROC / "real_density_panel.csv", parse_dates=["period"])
    solar = pd.read_csv(PROC / "real_solar_flux.csv", parse_dates=["period"])
    return summary, density, solar


def main():
    rule("PRICING ORBITAL RISK - FULL PIPELINE ON REAL DATA")

    summary, density, solar = load()

    print(f"\nPopulation      {len(summary)} satellites")
    print(f"Density panel   {len(density)} shell-quarters, "
          f"{density['period'].min().date()} to {density['period'].max().date()}")
    print(f"Solar flux      {len(solar)} quarters, "
          f"F10.7 {solar['f107'].min():.0f} to {solar['f107'].max():.0f}")

    print("\nDetector verdicts across the population:")
    for status, n in summary["status"].value_counts().items():
        print(f"    {status:<28} {n:>4}  ({100*n/len(summary):.1f}%)")

    # ---------------------------------------------------------------- panel
    rule("1. SURVIVAL PANEL")
    panel = build_panel_from_summary(summary, density, solar)
    if panel.empty:
        sys.exit("Panel is empty - nothing to fit.")
    print(summarise_panel(panel))

    n_events = int(panel["event"].sum())
    print(f"\nEvents per covariate: {n_events / len(COVARIATES):.1f} "
          f"(rule of thumb wants >= 10)")
    if n_events < 10 * len(COVARIATES):
        print("  -> Underpowered. Coefficients are reported with that caveat.")

    print("\nShell composition:")
    shells = (
        panel.groupby("shell")
        .agg(satellites=("norad_id", "nunique"), events=("event", "sum"),
             density=("density", "median"))
        .sort_index()
    )
    print(shells.to_string())

    # ------------------------------------------------------------------ cox
    rule("2. COX PROPORTIONAL HAZARDS")
    train, test = temporal_split(panel, cutoff="2020-01-01")
    print(f"Train  {len(train):>7,} rows  {int(train['event'].sum()):>3} events")
    print(f"Test   {len(test):>7,} rows  {int(test['event'].sum()):>3} events")

    fit_on = train if int(train["event"].sum()) >= 15 else panel
    if fit_on is panel:
        print("\nToo few training events for a temporal split; fitting on the full panel.")

    cox = fit_cox(fit_on, covariates=COVARIATES)
    summary_table = cox.summary[["coef", "exp(coef)", "se(coef)", "p", "exp(coef) lower 95%", "exp(coef) upper 95%"]]

    print("\n  covariate        coef     hazard ratio      se        p")
    print("  " + "-" * 60)
    for name, row in summary_table.iterrows():
        star = "***" if row["p"] < 0.001 else "**" if row["p"] < 0.01 else "*" if row["p"] < 0.05 else ""
        print(f"  {name:<14} {row['coef']:+8.4f}   {row['exp(coef)']:>8.3f}   "
              f"{row['se(coef)']:>7.4f}  {row['p']:>8.4f} {star}")


    c_fit = evaluate_cox(cox, fit_on)
    print(f"\n  Concordance (fit)   {c_fit:.3f}")
    if fit_on is not panel and int(test["event"].sum()) >= 3:
        c_test = evaluate_cox(cox, test)
        print(f"  Concordance (test)  {c_test:.3f}")

    ph = check_proportional_hazards(cox, fit_on, covariates=COVARIATES)
    if ph is not None:
        violated = ph.summary[ph.summary["p"] < 0.05]
        print(f"\n  PH assumption: {len(violated)}/{len(ph.summary)} covariates violate "
              f"(p<0.05)")
        for name, row in violated.iterrows():
            print(f"    {name:<14} p={row['p']:.4f}")

    print("\n  Density effect, full panel, with and without adjustment:")
    density_rows = []
    for label, covs in [("density only", ["density"]),
                        ("+ altitude", ["density", "altitude_km"]),
                        ("+ altitude, age, f107", COVARIATES)]:
        r = fit_cox(panel, covariates=covs).summary.loc["density"]
        density_rows.append({"model": label, "hr": r["exp(coef)"], "p": r["p"],
                             "lo": r["exp(coef) lower 95%"], "hi": r["exp(coef) upper 95%"]})
        print(f"    {label:<24} HR {r['exp(coef)']:.3f}  "
              f"[{r['exp(coef) lower 95%']:.3f}, {r['exp(coef) upper 95%']:.3f}]  p={r['p']:.4f}")
    corr = panel[["density", "altitude_km"]].corr().iloc[0, 1]
    print(f"    corr(density, altitude) = {corr:+.2f}")

    # -------------------------------------------------------------- weibull
    rule("3. WEIBULL AFT")
    weibull, collapsed = fit_weibull(panel, covariates=COVARIATES)
    print(f"  Shape rho = {weibull.rho:.2f}")
    print(f"  Fitted on {len(collapsed)} satellites, "
          f"{int(collapsed['event'].sum())} events.")

    # ------------------------------------------------------------- baseline
    rule("4. LOGISTIC BASELINE")
    logit, scaler, base_frame = fit_logistic_baseline(fit_on, covariates=COVARIATES)
    if logit is not None:
        pos = int(base_frame["label"].sum())
        print(f"  {len(base_frame):,} rows, {pos} positives ({100*pos/len(base_frame):.1f}%)")
        coefs = dict(zip(COVARIATES, logit.coef_[0]))
        print("  Standardised coefficients:")
        for k, v in coefs.items():
            print(f"    {k:<14} {v:+.4f}")

        c_logit = evaluate_logistic(logit, scaler, fit_on, covariates=COVARIATES)
        print(f"\n  Concordance, logistic  {c_logit:.3f}")
        print(f"  Concordance, Cox       {c_fit:.3f}")
        if np.isfinite(c_logit):
            print(f"  Difference (Cox - logistic) {c_fit - c_logit:+.3f}")
    else:
        print("  Single-class target; baseline not fittable at this event count.")

    # -------------------------------------------------------------- pricing
    rule("5. PRICING")

    exposure = (
        panel.assign(years=lambda d: (d["t_stop"] - d["t_start"]) / 52.0)
        .groupby("shell")
        .agg(satellites=("norad_id", "nunique"),
             events=("event", "sum"),
             exposure_years=("years", "sum"),
             density=("density", "median"),
             altitude_km=("altitude_km", "median"))
        .reset_index()
    )
    exposure["empirical_rate"] = exposure["events"] / exposure["exposure_years"]
    lo, hi = poisson_rate_ci(exposure["events"], exposure["exposure_years"])
    exposure["rate_lo"], exposure["rate_hi"] = lo, hi
    exposure["modelled_rate"] = exposure["empirical_rate"] * (1 + LOADING)
    exposure["premium_lo"] = exposure["rate_lo"] * (1 + LOADING)
    exposure["premium_hi"] = exposure["rate_hi"] * (1 + LOADING)
    exposure["vs_in_orbit"] = exposure["modelled_rate"] / IN_ORBIT_RATE
    exposure["position"] = position_against(
        exposure["premium_lo"], exposure["premium_hi"], IN_ORBIT_RATE)

    n_events = int(panel["event"].sum())
    n_years = (panel["t_stop"] - panel["t_start"]).sum() / 52.0
    overall = n_events / n_years
    o_lo, o_hi = poisson_rate_ci(n_events, n_years)
    print(f"\n  Observed cessation rate, whole panel: {overall:.3%} per satellite-year"
          f"  (95% CI {float(o_lo):.2%} to {float(o_hi):.2%})\n")

    show = exposure[["shell", "satellites", "events", "exposure_years", "density",
                     "empirical_rate", "rate_lo", "rate_hi", "modelled_rate",
                     "vs_in_orbit", "position"]]
    print(show.to_string(index=False, float_format=lambda v: f"{v:.4f}"))

    print(f"\n  Premium = empirical rate x {1 + LOADING:.1f} (assumed loading)")
    print("  Rate intervals are exact Poisson 95% intervals.")
    print(f"  Benchmark: in-orbit renewal {IN_ORBIT_RATE:.1%} of insured value per year;")
    print("  'position' says whether the premium interval lies above it, below it")
    print(f"  or overlaps it. The {LAUNCH_RATE:.1%} launch-phase rate covers a phase")
    print("  these data do not contain and is shown for reference only.")
    print("  The event is abrupt end of maintenance, not an insured loss, and")
    print("  every event is treated as a total loss: these are technical rates")
    print("  for a proxy event, not market prices.")

    # Calibration check against the parametric model
    print("\n  Calibration check - Weibull vs empirical:")
    rows = []
    for _, r in exposure.iterrows():
        cov = {"density": r["density"], "f107": float(panel["f107"].median()),
               "age_years": 5.0, "altitude_km": r["altitude_km"]}
        pw = annual_failure_probability(weibull, cov, current_age_weeks=260)
        rows.append((r["shell"], r["empirical_rate"], pw))
    for shell, emp, pw in rows:
        print(f"    {shell:<13} empirical {emp:.4f}   Weibull {pw:.4f}   "
              f"ratio {pw/emp if emp else float('nan'):.1f}x")
    print("  Weibull not used for pricing: duration is measured from study entry,")
    print("  not launch, so absolute rates are biased upward.")

    comparison = exposure

    # -------------------------------------------------------------- outputs
    rule("6. WRITING OUTPUTS")
    FIGS.mkdir(parents=True, exist_ok=True)
    panel.to_csv(PROC / "real_panel.csv", index=False)
    comparison.to_csv(PROC / "real_pricing_comparison.csv", index=False)
    summary_table.to_csv(PROC / "real_cox_coefficients.csv")
    print(f"  {PROC/'real_panel.csv'}")
    print(f"  {PROC/'real_pricing_comparison.csv'}")
    print(f"  {PROC/'real_cox_coefficients.csv'}")
    pd.DataFrame(density_rows).to_csv(PROC / "real_density_adjustment.csv", index=False)
    print(f"  {PROC/'real_density_adjustment.csv'}")

    make_figures(panel, density, solar, summary_table, comparison, weibull, cox)
    print(f"  {FIGS/'real_results.png'}")
    print(f"  {FIGS/'real_density_evolution.png'}")

    rule("DONE")
    print(f"{panel['norad_id'].nunique()} satellites | {n_events} failures | "
          f"concordance {c_fit:.3f}")


def make_figures(panel, density, solar, cox_summary, comparison, weibull, cox):
    # ---- Figure 1: four-panel results -------------------------------------
    fig, axes = plt.subplots(2, 2, figsize=(14, 9))

    # (a) density evolution
    ax = axes[0, 0]
    for shell in sorted(density["shell"].unique()):
        sub = density[density["shell"] == shell]
        ax.plot(sub["period"], sub["density"], linewidth=1.3, label=shell)
    ax.set_ylabel("Tracked objects per km of altitude")
    ax.set_title("a. Debris environment by shell, 2002-2026", fontsize=11, loc="left")
    ax.legend(fontsize=6.5, ncol=2)
    ax.grid(alpha=0.25)

    # (b) Cox hazard ratios
    ax = axes[0, 1]
    hr = cox_summary["exp(coef)"]
    lo = np.exp(cox_summary["coef"] - 1.96 * cox_summary["se(coef)"])
    hi = np.exp(cox_summary["coef"] + 1.96 * cox_summary["se(coef)"])
    y = np.arange(len(hr))
    ax.errorbar(hr.values, y, xerr=[hr.values - lo.values, hi.values - hr.values],
                fmt="o", color=BLUE, capsize=4, markersize=7)
    ax.axvline(1.0, color=RED, linestyle="--", linewidth=1.3, label="no effect")
    ax.set_yticks(y)
    ax.set_yticklabels(hr.index)
    ax.set_xlabel("Hazard ratio (95% CI)")
    ax.set_title("b. Cox coefficients - what drives failure", fontsize=11, loc="left")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.25, axis="x")

    # (c) empirical Kaplan-Meier survival by shell
    ax = axes[1, 0]
    curves, collapsed = kaplan_meier_by_group(panel, "shell", min_events=3)
    if curves:
        for shell, kmf in sorted(curves.items()):
            ax.step(kmf.survival_function_.index / 52.0,
                    kmf.survival_function_.iloc[:, 0].values,
                    where="post", linewidth=1.6, label=shell)
        ax.set_title("c. Observed survival by shell (Kaplan-Meier)",
                     fontsize=11, loc="left")
    else:
        ax.text(0.5, 0.5, "too few events per shell\nfor Kaplan-Meier curves",
                ha="center", va="center", transform=ax.transAxes, fontsize=10)
        ax.set_title("c. Observed survival by shell", fontsize=11, loc="left")
    ax.set_xlabel("Years observed")
    ax.set_ylabel("Surviving fraction")
    ax.legend(fontsize=6.5, ncol=2)
    ax.grid(alpha=0.25)
    ax.set_ylim(0, 1.02)

    # (d) pricing
    ax = axes[1, 1]
    ordered = comparison.sort_values("modelled_rate")
    err = np.vstack([ordered["modelled_rate"] - ordered["premium_lo"],
                     ordered["premium_hi"] - ordered["modelled_rate"]]) * 100
    ax.barh(ordered["shell"], ordered["modelled_rate"] * 100, color=BLUE,
            xerr=err, error_kw={"lw": 1, "capsize": 2})
    ax.axvline(IN_ORBIT_RATE * 100, color="black", linestyle="--", linewidth=1.4,
               label=f"In-orbit renewal {IN_ORBIT_RATE:.1%}")
    ax.axvline(LAUNCH_RATE * 100, color="grey", linestyle=":", linewidth=1.4,
               label=f"Launch phase {LAUNCH_RATE:.1%} (reference)")
    ax.set_xlabel("Annual premium (% of insured value, 95% CI)")
    ax.set_title("d. Technical rate per shell vs benchmarks", fontsize=11, loc="left")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.25, axis="x")

    n_sat = panel["norad_id"].nunique()
    n_ev = int(panel["event"].sum())
    fig.suptitle(
        f"Pricing Orbital Risk - real Space-Track data | {n_sat} satellites | "
        f"{n_ev} detected failures",
        fontsize=13, y=0.99,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(FIGS / "real_results.png", dpi=155, bbox_inches="tight")
    plt.close(fig)

    # ---- Figure 2: density + solar ----------------------------------------
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    pivot = density.pivot_table(index="period", columns="shell", values="density")
    axes[0].stackplot(pivot.index, pivot.T.values, labels=pivot.columns, alpha=0.85)
    axes[0].set_ylabel("Objects per km")
    axes[0].set_title("Tracked object density by altitude shell", fontsize=11, loc="left")
    axes[0].legend(fontsize=7, ncol=3, loc="upper left")
    axes[0].grid(alpha=0.25)

    axes[1].plot(solar["period"], solar["f107"], color=ORANGE, linewidth=1.5)
    axes[1].set_ylabel("F10.7 solar flux")
    axes[1].set_title("Solar activity - drives atmospheric drag, included as a covariate",
                      fontsize=11, loc="left")
    axes[1].grid(alpha=0.25)

    plt.tight_layout()
    fig.savefig(FIGS / "real_density_evolution.png", dpi=155, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
