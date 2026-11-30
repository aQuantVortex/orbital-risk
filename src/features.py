"""Altitude, shell assignment and debris density features."""

import logging

import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde

LOGGER = logging.getLogger(__name__)

EARTH_RADIUS_KM = 6378.137

SHELL_EDGES = [200, 400, 500, 600, 700, 800, 900, 1000, 1200, 1500, 2000]


def altitude_from_sma(semimajor_axis_km):
    """Mean altitude above a spherical Earth, from semi-major axis in km."""
    return semimajor_axis_km - EARTH_RADIUS_KM


def shell_from_altitude(altitude_km):
    """Label the altitude shell an object belongs to, e.g. '700-800km'."""
    if pd.isna(altitude_km):
        return None
    for lower, upper in zip(SHELL_EDGES[:-1], SHELL_EDGES[1:]):
        if lower <= altitude_km < upper:
            return f"{lower}-{upper}km"
    return None


def add_geometry(frame):
    """Attach altitude and shell columns to an element-set DataFrame."""
    out = frame.copy()
    out["altitude_km"] = altitude_from_sma(out["SEMIMAJOR_AXIS"])
    out["shell"] = out["altitude_km"].apply(shell_from_altitude)
    return out


def shell_density_kde(altitudes, grid=None, bandwidth=None, weights=None):
    """Estimate object density as a function of altitude."""
    altitudes = np.asarray(altitudes, dtype=float)
    altitudes = altitudes[np.isfinite(altitudes)]

    if len(altitudes) < 5:
        return None, None

    if grid is None:
        grid = np.arange(SHELL_EDGES[0], SHELL_EDGES[-1], 10.0)

    kde = gaussian_kde(altitudes, bw_method=bandwidth, weights=weights)
    density = kde(grid) * len(altitudes)  # scale to objects per km
    return grid, density


def density_by_shell(altitudes, bandwidth=None, weights=None):
    """Mean KDE density within each altitude shell."""
    grid, density = shell_density_kde(altitudes, bandwidth=bandwidth, weights=weights)
    if grid is None:
        return {}

    result = {}
    for lower, upper in zip(SHELL_EDGES[:-1], SHELL_EDGES[1:]):
        mask = (grid >= lower) & (grid < upper)
        if mask.any():
            result[f"{lower}-{upper}km"] = float(density[mask].mean())
    return result


def build_density_panel(histories, freq="Q", bandwidth=None):
    """Debris density per shell per time period, across the whole population."""
    frame = add_geometry(histories).dropna(subset=["altitude_km", "EPOCH"])
    frame["period"] = frame["EPOCH"].dt.to_period(freq).dt.to_timestamp()

    rows = []
    for period, group in frame.groupby("period"):
        # One altitude per object per period, so a satellite with more
        # element sets does not count more than once.
        per_object = group.groupby("NORAD_CAT_ID")["altitude_km"].median()
        densities = density_by_shell(per_object.values, bandwidth=bandwidth)
        for shell, value in densities.items():
            rows.append({"period": period, "shell": shell, "density": value})

    panel = pd.DataFrame(rows)
    LOGGER.info(
        "Built density panel: %d periods x %d shells",
        panel["period"].nunique() if not panel.empty else 0,
        panel["shell"].nunique() if not panel.empty else 0,
    )
    return panel
