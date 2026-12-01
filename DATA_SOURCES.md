# Data sources

## Original sources

| Source | What was used | Link |
|---|---|---|
| Space-Track.org, `gp_history` class | Historical element sets (epoch, semi-major axis, B*) for each sampled satellite | https://www.space-track.org (free account) |
| Space-Track.org, `satcat` class | Launch date, decay date, apogee, perigee, object type and size for every catalogued object; used to reconstruct debris density | https://www.space-track.org |
| CelesTrak SATCAT and GP | Catalogue record, current orbit and operational status for single-satellite runs | https://celestrak.org/satcat/search.php |
| NOAA SWPC | Monthly F10.7 solar radio flux | https://services.swpc.noaa.gov/json/solar-cycle/observed-solar-cycle-indices.json |
| ESA | Envisat loss of contact, 8 April 2012 (validation) | https://www.esa.int/Applications/Observing_the_Earth/Envisat/ESA_declares_end_of_mission_for_Envisat |
| NASA Earthdata | Terra constellation exit, October 2022 (validation) | https://earthdata.nasa.gov/data/alerts-outages/update-terra-constellation-exit-maneuvers |

Market figures quoted in the report:

| Figure | Source |
|---|---|
| 2023 claims of $995M against about $557M premiums | https://www.theregister.com/2024/05/01/space_insurer_record_loss |
| About 300 satellites with comprehensive in-orbit cover, fewer than 50 in LEO; in-orbit renewal rates 0.6% to 1.2% | https://newspaceeconomy.ca/2026/03/29/the-orbital-insurance-market-how-underwriters-are-pricing-constellation-scale-risk/ |
| Launch-plus-one rates of 2–3% for mature designs | https://aerospace.org/sites/default/files/2019-11/Chaney_SatelliteInsurance_11132019.pdf |
| Premium range of about 5–20% depending on heritage | https://payloadspace.com/the-space-insurance-landscape/ |

Space-Track data are provided under the Space-Track user agreement. The files here are derived summaries
(daily medians, quarterly fractions, counts per shell), not redistributed element sets.

## Files in this repository

| File | Rows | Contents | Derived from |
|---|---|---|---|
| `data/processed/raw_population_packed.txt` | 535 | One compact detector record per sampled satellite | `gp_history`, detector run next to the data |
| `data/processed/real_population_summary.csv` | 535 | Shell, altitude, launch date, verdict, cessation quarter | `decode_population.py` |
| `data/processed/real_density_panel.csv` | 1,000 | Tracked objects per km, per shell per quarter, 2002–2026 | `satcat` launch and decay dates |
| `data/processed/real_solar_flux.csv` | 89 | Quarterly mean F10.7, Oct 2004 onward | NOAA SWPC |
| `data/processed/real_quarterly_activity.csv` | 319 | Quarterly manoeuvre fraction for Envisat, Terra, Aura, GOCE | `gp_history` |
| `data/processed/validation_observations.csv` | — | Measured burn sizes and decay rates used to calibrate tests | `gp_history` |
| `data/examples/27386_history.csv` | 8,946 | Envisat daily median semi-major axis, 2002–2026 | `gp_history` (29,639 element sets) |
| `data/examples/25994_history.csv` | 9,799 | Terra daily median semi-major axis, 1999–2026 | `gp_history` (33,241 element sets) |
| `data/raw/celestrak/*.json` | — | Cached CelesTrak responses for offline runs | CelesTrak |

Outputs written by the scripts:

| File | Contents |
|---|---|
| `data/processed/real_panel.csv` | The counting-process survival panel (12,793 rows) |
| `data/processed/real_cox_coefficients.csv` | Adjusted Cox model: coefficients, hazard ratios, 95% CI, p |
| `data/processed/real_density_adjustment.csv` | Density hazard ratio unadjusted and with controls |
| `data/processed/real_pricing_comparison.csv` | Per-shell events, exposure, rates and premiums with exact 95% intervals |
| `data/processed/sensitivity_analysis.csv` | Density hazard ratio in each of 16 configurations |
| `data/processed/detector_validation.csv` | Detector against documented outcomes |
