# Results

All numbers below are printed by the scripts; the logs are in `outputs/`.

## Detector validation (`run_real_validation.py`)

| Satellite | Documented | Detected | Baseline | Decline | Verdict |
|---|---|---|---|---|---|
| Envisat | contact lost 2012-04-08 | 2012-04-01 | 0.212 | 1 quarter | failed_abrupt |
| Terra | operating; constellation exit Oct 2022 | 2022-07-01 | 0.089 | 8 quarters | maintenance_ended_gradual |
| Aura | operating | 2023-04-01 | 0.072 | 6 quarters | maintenance_ended_gradual |
| GOCE | re-entered 2013-11-11, below 300 km | — | — | — | abstain |

Envisat over 29,574 element sets: maintained quarters average 0.244, dead quarters 0.018 (13.6×).

## Population and panel (`run_full_analysis.py`)

535 satellites: 93 failed_abrupt, 115 maintenance_ended_gradual, 79 active, 248 abstain.
Panel: 12,793 satellite-quarters, 264 satellites, 83 events, 68.6% censored, median follow-up 43 quarters,
20.8 events per covariate.

## Cox model, adjusted (train: before 2020, 52 events)

| Covariate | HR | 95% CI | p |
|---|---|---|---|
| Density (per object/km) | 1.029 | 0.989–1.071 | 0.159 |
| F10.7 (per 10 sfu) | 1.490 | 1.323–1.677 | <0.001 |
| Age (per year) | 0.946 | 0.904–0.989 | 0.015 |
| Altitude (per 100 km) | 0.888 | 0.788–1.000 | 0.050 |

Concordance 0.713 on training data and 0.515 on 2020–2026. Proportional hazards fails for F10.7 (p = 0.001)
and age (p < 0.001).

## Density with and without adjustment (full panel)

| Model | HR | 95% CI | p |
|---|---|---|---|
| Density only | 1.035 | 1.012–1.059 | 0.003 |
| + altitude | 0.998 | 0.969–1.028 | 0.900 |
| + altitude, age, F10.7 | 0.986 | 0.957–1.016 | 0.361 |

corr(density, altitude) = −0.68. At shell level, the cessation rate correlates −0.06 with density and −0.76 with altitude.

## Sensitivity (`sensitivity_analysis.py`)

16 configurations (13 distinct fits) across shell boundaries, study-window start and population subsets.
Density HR from 0.946 to 1.006. One configuration (launched 2005 or later) has p = 0.027, with HR 0.946, below 1.
About 0.8 false positives are expected from 16 tests at α = 0.05.

## Baselines

Logistic regression: concordance 0.696, against 0.713 for Cox on the same rows.
Weibull AFT: shape ρ = 2.48, absolute rates 2.3–7.2× the empirical rates, so it is not used for pricing.

## Synthetic recovery (`pipeline_smoke_test.py`)

160 synthetic satellites with lifetimes shortened by shell density: planted effect recovered,
HR 1.40, p = 0.003, with all four covariates in the model.

## Pricing

Pooled cessation rate: 2.59% per satellite-year.

| Shell | Satellites | Events | Sat-years | Density | Rate | Premium (×1.4) |
|---|---|---|---|---|---|---|
| 500–600 km | 23 | 13 | 283 | 9.0 | 4.6% | 6.4% |
| 600–700 km | 43 | 19 | 362 | 13.8 | 5.2% | 7.3% |
| 700–800 km | 45 | 11 | 438 | 24.1 | 2.5% | 3.5% |
| 800–900 km | 41 | 17 | 501 | 23.1 | 3.4% | 4.8% |
| 900–1000 km | 33 | 7 | 343 | 16.2 | 2.0% | 2.9% |
| 1000–1200 km | 17 | 8 | 202 | 6.2 | 4.0% | 5.5% |
| 1200–1500 km | 37 | 7 | 608 | 5.7 | 1.2% | 1.6% |

400–500 km (3 satellites) and 1500–2000 km (no events) are not priced.

Every shell is below a flat 8.5% launch-phase benchmark. Six of seven shells' raw rates are above current
annual in-orbit renewal rates of about 1.2%, but the detector counts every abrupt end of maintenance,
not only insurable failures.

## Correction

An earlier version fitted Cox with a ridge penalty of 0.1 on unstandardised covariates. That shrank every
coefficient towards zero and reported density as HR 1.002 (p = 0.49) with intervals that were too narrow.
The synthetic recovery test failed under the penalty and passes without it. All results above are unpenalised.
