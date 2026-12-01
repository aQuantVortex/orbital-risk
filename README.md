# Pricing Orbital Risk

Survival analysis of satellite end-of-life in low Earth orbit, using only public tracking data.
Foundations of Data Science course project, BITS Pilani Dubai Campus.

**Report:** [`report/report.pdf`](report/report.pdf) (IEEE format) and [`report/Pricing_Orbital_Risk_Report.docx`](report/Pricing_Orbital_Risk_Report.docx) (standard format)

## Question

Does tracked-debris density in a satellite's altitude shell predict how soon it stops being maintained,
once altitude, solar activity and age are accounted for? And how do the resulting shell-level rates
compare with insurance pricing?

## Approach

1. **Labels from orbital behaviour.** A maintained satellite periodically raises its orbit against drag.
   The detector tracks the fraction of days on which altitude rose, compares it with the satellite's own
   baseline, and separates an abrupt stop (probable failure) from a gradual wind-down (planned retirement).
   Validated on Envisat, Terra, Aura and GOCE: 4/4 correct, Envisat dated to within 7 days.
2. **Survival panel.** 535 stratified LEO satellites become a counting-process panel of 264 satellites,
   12,793 satellite-quarters and 83 events, with debris density and F10.7 solar flux as time-varying covariates.
3. **Models.** Cox proportional hazards (main model), Weibull AFT (absolute rates), logistic regression
   (baseline), with a temporal train/test split, Schoenfeld residual tests and a 16-configuration
   sensitivity analysis.
4. **Pricing.** Empirical cessation rate per shell × 1.4 loading, with exact Poisson intervals, compared with
   market benchmarks. These are technical rates for a proxy event, not market prices.

## Results

| | |
|---|---|
| Density alone | HR 1.035 per object/km, p = 0.003 |
| Density + altitude | HR 0.998, p = 0.90 |
| Density, fully adjusted | HR 0.986, p = 0.36 (15 of 16 sensitivity fits non-significant; the exception has HR < 1) |
| corr(density, altitude) | −0.68 |
| Significant drivers (adjusted) | F10.7 (HR 1.49 per 10 sfu), altitude (HR 0.89 per 100 km), age (HR 0.95 per year) |
| Concordance | Cox 0.713 (train), 0.515 (2020–26 test); logistic 0.696 |
| Pooled cessation rate | 2.59% per satellite-year |
| Shell technical rates (×1.4) | 1.6% to 7.3% of insured value per year; 5 of 7 intervals above the 1.2% in-orbit rate |

The raw link between crowding and end of maintenance is explained by altitude. Lower shells are both more
crowded and more expensive to keep in orbit. Debris density adds nothing once altitude is known.

![Results](report/figures/fig_forest.png)

## Running it

```bash
pip install -r requirements.txt

python -m pytest tests -q                    # 58 tests
python scripts/run_real_validation.py        # detector on documented satellites
python scripts/envisat_case_study.py         # one satellite in detail
python scripts/run_full_analysis.py          # panel, models, pricing
python scripts/sensitivity_analysis.py       # 16 refits of the adjusted model
python scripts/pipeline_smoke_test.py        # synthetic data with a planted effect
python scripts/make_report_figures.py        # figures used in the report
python scripts/analyse_satellite.py 25994    # any satellite by NORAD ID (needs config.ini)
```

`analyse_satellite.py` needs a free Space-Track account: copy `config.example.ini` to `config.ini` and add
your login. Without one, it runs offline on the committed histories:

```bash
python scripts/analyse_satellite.py 27386 --offline --history data/examples/27386_history.csv
```

## Layout

```
src/        detector, Space-Track and CelesTrak clients, features, panel builders, models
scripts/    runnable analyses (each writes to data/figures, data/processed and outputs/)
tests/      unit and end-to-end tests
data/       processed datasets, example histories, cached CelesTrak responses (see DATA_SOURCES.md)
outputs/    console output of every script, as run for the report
report/     LaTeX source, figures and the compiled PDF
```

## Data

See [`DATA_SOURCES.md`](DATA_SOURCES.md) for every source, link and derived file.

## Limitations

The event is abrupt end of maintenance, not insured loss. Density covers tracked objects only. Each object's
altitude is a single catalogue snapshot. Duration starts at study entry rather than launch. Proportional
hazards fails for solar flux and age. The data are observational, so no causal claim is made.
