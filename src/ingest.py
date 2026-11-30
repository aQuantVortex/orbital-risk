"""Stratified sampling and epoch decimation for Space-Track pulls."""

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from .features import shell_from_altitude

LOGGER = logging.getLogger(__name__)

SHELL_EDGES = [200, 400, 500, 600, 700, 800, 900, 1000, 1200, 1500, 2000]


def stratified_object_sample(satcat, per_shell=60, random_state=42):
    """Pick objects for the study population, balanced across altitude shells."""
    frame = satcat.copy()
    for col in ("APOGEE", "PERIGEE"):
        frame[col] = pd.to_numeric(frame.get(col), errors="coerce")

    frame["mean_altitude"] = (frame["APOGEE"] + frame["PERIGEE"]) / 2
    frame = frame.dropna(subset=["mean_altitude"])
    frame = frame[
        (frame["mean_altitude"] >= SHELL_EDGES[0])
        & (frame["mean_altitude"] < SHELL_EDGES[-1])
    ]
    frame["shell"] = frame["mean_altitude"].apply(shell_from_altitude)

    sampled = (
        frame.groupby("shell", group_keys=False)
        .apply(
            lambda g: g.sample(min(len(g), per_shell), random_state=random_state),
            include_groups=True,
        )
        .reset_index(drop=True)
    )
    LOGGER.info(
        "Sampled %d objects across %d shells",
        len(sampled),
        sampled["shell"].nunique(),
    )
    return sampled


def decimate_weekly(history):
    """Resample one object's element history to one row per ISO week."""
    if history.empty:
        return history
    frame = history.dropna(subset=["EPOCH"]).set_index("EPOCH")
    weekly = frame.resample("W").last().dropna(subset=["SEMIMAJOR_AXIS"])
    return weekly.reset_index()


def ingest_population(client, norad_ids, out_dir="data/processed"):
    """Pull and decimate histories for a list of objects."""
    out_path = Path(out_dir) / "histories"
    out_path.mkdir(parents=True, exist_ok=True)

    collected = []
    for index, norad_id in enumerate(norad_ids, start=1):
        target = out_path / f"{norad_id}.parquet"
        if target.exists():
            collected.append(pd.read_parquet(target))
            continue

        try:
            history = client.get_satellite_history(norad_id)
        except Exception as error:  # noqa: BLE001 - log and continue the batch
            LOGGER.warning("Failed to fetch %s: %s", norad_id, error)
            continue

        if history.empty:
            LOGGER.warning("No history returned for %s", norad_id)
            continue

        weekly = decimate_weekly(history)
        weekly["NORAD_CAT_ID"] = norad_id
        weekly.to_parquet(target, index=False)
        collected.append(weekly)

        if index % 25 == 0:
            LOGGER.info("Ingested %d/%d objects", index, len(norad_ids))

    if not collected:
        return pd.DataFrame()
    return pd.concat(collected, ignore_index=True)
