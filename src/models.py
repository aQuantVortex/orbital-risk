"""Survival models (Cox, Weibull AFT), logistic baseline and pricing."""

import logging

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter, CoxTimeVaryingFitter, WeibullAFTFitter
from lifelines.statistics import proportional_hazard_test
from lifelines.utils import concordance_index
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

LOGGER = logging.getLogger(__name__)

DEFAULT_COVARIATES = ["density", "f107", "age_years", "altitude_km"]


def temporal_split(panel, cutoff="2020-01-01"):
    """Split by calendar time, not at random."""
    cutoff = pd.Timestamp(cutoff)
    train = panel[panel["period"] < cutoff].copy()
    test = panel[panel["period"] >= cutoff].copy()
    LOGGER.info(
        "Train: %d rows / %d events | Test: %d rows / %d events",
        len(train),
        int(train["event"].sum()),
        len(test),
        int(test["event"].sum()),
    )
    return train, test


def fit_cox(panel, covariates=None, penalizer=0.0):
    """Fit Cox PH with time-varying covariates in counting-process format."""
    covariates = covariates or DEFAULT_COVARIATES
    columns = ["norad_id", "t_start", "t_stop", "event"] + covariates
    frame = panel[columns].dropna()

    n_events = int(frame["event"].sum())
    if n_events < 10 * len(covariates):
        LOGGER.warning(
            "Only %d events for %d covariates. Rule of thumb wants >=%d; "
            "estimates will be unstable.",
            n_events,
            len(covariates),
            10 * len(covariates),
        )

    model = CoxTimeVaryingFitter(penalizer=penalizer)
    model.fit(
        frame,
        id_col="norad_id",
        start_col="t_start",
        stop_col="t_stop",
        event_col="event",
        show_progress=False,
    )
    return model


def check_proportional_hazards(model, panel, covariates=None):
    """Schoenfeld residual test of the proportional hazards assumption."""
    covariates = covariates or DEFAULT_COVARIATES

    collapsed = (
        panel.groupby("norad_id")
        .agg(
            duration=("t_stop", "max"),
            event=("event", "max"),
            **{c: (c, "mean") for c in covariates},
        )
        .reset_index()
        .dropna()
    )
    collapsed = collapsed[collapsed["duration"] > 0].drop(columns=["norad_id"])

    try:
        static = CoxPHFitter()
        static.fit(collapsed, duration_col="duration", event_col="event")
        return proportional_hazard_test(static, collapsed, time_transform="rank")
    except Exception as error:  # noqa: BLE001
        LOGGER.warning("PH test failed: %s", error)
        return None


class WeibullPricer:
    """Weibull AFT with covariate standardisation, for the pricing layer."""

    def __init__(self, model, scaler, covariates, collapsed):
        self.model = model
        self.scaler = scaler
        self.covariates = covariates
        self.collapsed = collapsed

    @property
    def rho(self):
        """Weibull shape."""
        return float(np.exp(self.model.params_[("rho_", "Intercept")]))

    def _standardise(self, covariate_row):
        values = np.array([[covariate_row[c] for c in self.covariates]])
        scaled = self.scaler.transform(values)
        return pd.DataFrame(scaled, columns=self.covariates)

    def survival_at(self, covariate_row, times):
        frame = self._standardise(covariate_row)
        return self.model.predict_survival_function(frame, times=times)


def fit_weibull(panel, covariates=None):
    """Weibull AFT on one interval per satellite, for extrapolation."""
    covariates = covariates or DEFAULT_COVARIATES

    collapsed = (
        panel.groupby("norad_id")
        .agg(
            duration=("t_stop", "max"),
            event=("event", "max"),
            **{c: (c, "mean") for c in covariates},
        )
        .reset_index()
        .dropna()
    )
    collapsed = collapsed[collapsed["duration"] > 0]

    scaler = StandardScaler().fit(collapsed[covariates].values)
    scaled = pd.DataFrame(
        scaler.transform(collapsed[covariates].values), columns=covariates
    )
    scaled["duration"] = collapsed["duration"].values
    scaled["event"] = collapsed["event"].values

    model = WeibullAFTFitter()
    model.fit(scaled, duration_col="duration", event_col="event")

    return WeibullPricer(model, scaler, covariates, collapsed), collapsed


def fit_logistic_baseline(panel, covariates=None, horizon_weeks=52):
    """Logistic baseline: does the satellite fail within the next 52 weeks."""
    covariates = covariates or DEFAULT_COVARIATES

    frame = panel[["norad_id", "t_start", "t_stop", "event"] + covariates].dropna()
    frame = frame.copy()

    # Failure time per satellite, where one occurred.
    failure_times = (
        frame[frame["event"] == 1].groupby("norad_id")["t_stop"].max().to_dict()
    )

    def label_row(row):
        failure_time = failure_times.get(row["norad_id"])
        if failure_time is None:
            return 0
        return int(0 <= failure_time - row["t_start"] <= horizon_weeks)

    frame["label"] = frame.apply(label_row, axis=1)

    X = frame[covariates].values
    y = frame["label"].values

    if len(np.unique(y)) < 2:
        LOGGER.warning("Baseline has a single class; skipping.")
        return None, None, frame

    scaler = StandardScaler().fit(X)
    model = LogisticRegression(max_iter=1000, class_weight="balanced")
    model.fit(scaler.transform(X), y)
    LOGGER.info(
        "Baseline fitted: %d rows, %d positives (%.1f%%)",
        len(frame),
        int(y.sum()),
        100 * y.mean(),
    )
    return model, scaler, frame


def evaluate_cox(model, panel, covariates=None):
    """Concordance index on held-out data."""
    covariates = covariates or DEFAULT_COVARIATES

    collapsed = (
        panel.groupby("norad_id")
        .agg(
            duration=("t_stop", "max"),
            event=("event", "max"),
            **{c: (c, "mean") for c in covariates},
        )
        .reset_index()
        .dropna()
    )

    if collapsed["event"].sum() < 2:
        return np.nan

    risk = model.predict_partial_hazard(collapsed[covariates])
    return concordance_index(collapsed["duration"], -risk, collapsed["event"])


def evaluate_logistic(model, scaler, panel, covariates=None):
    """Concordance of the logistic baseline, comparable to the Cox C-index."""
    covariates = covariates or DEFAULT_COVARIATES

    collapsed = (
        panel.groupby("norad_id")
        .agg(
            duration=("t_stop", "max"),
            event=("event", "max"),
            **{c: (c, "mean") for c in covariates},
        )
        .reset_index()
        .dropna()
    )

    if model is None or collapsed["event"].sum() < 2:
        return np.nan

    risk = model.predict_proba(scaler.transform(collapsed[covariates].values))[:, 1]
    return concordance_index(collapsed["duration"], -risk, collapsed["event"])


def kaplan_meier_by_group(panel, group_col="shell", min_events=3):
    """Empirical survival curves per group, with no model in between."""
    from lifelines import KaplanMeierFitter

    collapsed = (
        panel.groupby(["norad_id", group_col])
        .agg(duration=("t_stop", "max"), event=("event", "max"))
        .reset_index()
    )

    curves = {}
    for group, sub in collapsed.groupby(group_col):
        if sub["event"].sum() < min_events:
            continue
        kmf = KaplanMeierFitter()
        kmf.fit(sub["duration"], sub["event"], label=str(group))
        curves[group] = kmf
    return curves, collapsed


def bandwidth_sensitivity(panel_builder, bandwidths):
    """Refit across KDE bandwidths and report the density coefficient."""
    rows = []
    for bw in bandwidths:
        try:
            panel = panel_builder(bw)
            model = fit_cox(panel)
            summary = model.summary
            rows.append(
                {
                    "bandwidth": bw,
                    "density_coef": summary.loc["density", "coef"],
                    "density_hr": summary.loc["density", "exp(coef)"],
                    "density_p": summary.loc["density", "p"],
                    "n_events": int(panel["event"].sum()),
                }
            )
        except Exception as error:  # noqa: BLE001
            LOGGER.warning("Bandwidth %s failed: %s", bw, error)
    return pd.DataFrame(rows)


def annual_failure_probability(pricer, covariates_row, current_age_weeks):
    """P(fail within the next year | survived to current age)."""
    t0 = float(current_age_weeks)
    t1 = t0 + 52.0

    curve = pricer.survival_at(covariates_row, times=[t0, t1])
    s0 = float(curve.values[0][0])
    s1 = float(curve.values[1][0])

    if s0 <= 1e-9:
        return 1.0
    return float(np.clip(1.0 - (s1 / s0), 0.0, 1.0))


def premium_rate(failure_probability, risk_loading=0.4):
    """Risk-adjusted premium as a fraction of insured value."""
    return float(failure_probability * (1 + risk_loading))


def poisson_rate_ci(events, exposure, level=0.95):
    """Exact (Garwood) interval for a Poisson rate: events / exposure."""
    from scipy.stats import chi2

    events = np.asarray(events, dtype=float)
    exposure = np.asarray(exposure, dtype=float)
    alpha = 1.0 - level
    lower = np.where(events > 0, chi2.ppf(alpha / 2, 2 * events) / 2, 0.0)
    upper = chi2.ppf(1 - alpha / 2, 2 * events + 2) / 2
    return lower / exposure, upper / exposure


def position_against(lower, upper, benchmark):
    """Where an interval sits relative to a benchmark rate."""
    lower = np.asarray(lower, dtype=float)
    upper = np.asarray(upper, dtype=float)
    return np.where(lower > benchmark, "above",
                    np.where(upper < benchmark, "below", "overlaps"))


def compare_to_market(shell_rates, benchmark=0.012):
    """Rate per shell against a benchmark rate, as a ratio."""
    frame = pd.DataFrame(
        [{"shell": k, "modelled_rate": v} for k, v in shell_rates.items()]
    )
    frame["benchmark"] = benchmark
    frame["ratio"] = frame["modelled_rate"] / benchmark
    return frame.sort_values("ratio", ascending=False)
