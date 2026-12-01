# Viva preparation

Personal notes for the presentation and viva. Not part of the submission.

## 60-second summary

> Satellite insurance is priced by mission phase and heritage, not by the orbit a satellite flies in, even
> though tracked-debris density differs more than tenfold between LEO shells. I asked whether density predicts
> when a satellite stops being maintained. There is no clean public failure list, so I derived labels from the
> orbit itself: a maintained satellite raises its orbit against drag, and when that stops, the altitude only
> falls. The detector got 4 of 4 documented satellites right and dated Envisat to within a week. On 264
> satellites and 83 events, density on its own does predict end of maintenance (HR 1.035, p = 0.003), but the
> effect vanishes once altitude is in the model (HR 0.998, p = 0.90). Crowded shells are also low shells, and
> low shells cost more fuel to hold. What actually drives end of maintenance here is altitude and solar
> activity, both acting through drag.

## Numbers to know

| | |
|---|---|
| Satellites sampled / in panel | 535 / 264 |
| Satellite-quarters, events | 12,793, 83 |
| Censored | 68.6% |
| Events per covariate | 20.8 |
| Density alone | HR 1.035, 95% CI 1.012–1.059, p = 0.003 |
| Density + altitude | HR 0.998, p = 0.90 |
| Density, fully adjusted | HR 0.986, p = 0.36 |
| corr(density, altitude) | −0.68 |
| F10.7 | HR 1.49 per 10 sfu, p < 0.001 |
| Altitude | HR 0.89 per 100 km, p = 0.050 |
| Age | HR 0.95 per year, p = 0.015 (survivor selection) |
| C-index | Cox 0.713 train / 0.515 test; logistic 0.696 |
| Sensitivity | 16 configs, 1 significant (p = 0.027, HR 0.946, wrong direction) |
| Weibull | ρ = 2.48; 2.3–7.2× too high, not used for price |
| Pooled cessation rate | 2.59% per satellite-year |
| Shell technical rates | 1.6% to 7.3% (CIs roughly ×0.5 to ×1.6) |
| Detector | 4/4; Envisat −7 days; 0.244 alive vs 0.018 dead |
| Synthetic recovery | planted HR 1.40, p = 0.003 |

## Likely questions

**Why not use a list of failed satellites?**
Public failure records mostly cover large, insured, Western spacecraft. There are too few of them, and they
are biased. They are the validation set, not the training target.

**Why the fraction of days altitude rose, not the size of the jump?**
Real burns are small: about 16 m on Envisat. My first version thresholded at 0.3 km and found zero manoeuvres.
Frequency separates alive (0.24) from dead (0.02) cleanly.

**Why does Terra not count as a failure?**
It still operates. NASA wound its maintenance down and moved it out of the constellation in October 2022.
The decline took eight quarters. A failure is a step, a retirement is a ramp.

**Why survival analysis and not regression?**
68.6% of satellites had not failed by the end of the window. Dropping them biases towards short lives;
calling them successes claims something unknown. Censoring handles "lasted at least this long".

**What does a hazard ratio of 1.035 mean?**
Each extra object per km multiplies the instantaneous risk by 1.035, so +10 objects/km is about ×1.41.

**So does debris matter or not?**
Unadjusted, yes. Adjusted for altitude, no. The two are correlated at −0.68, because the dense 700–900 km
shells sit below the sparse high shells. Lower orbits burn more propellant against drag, so they stop being
maintained sooner. Density was standing in for altitude.

**Why is age protective?**
Survivor selection. A satellite already old when the window opens has proven it lasts. Time is measured
from study entry, not launch, which is a stated limitation.

**Why did the model score 0.515 on test data?**
After 2020 the environment changed: constellation deployment, and the strongest solar maximum in the window.
The model does not transfer across that shift. I report it rather than tuning it away.

**Why not price from the Weibull?**
Its rates came out 2.3–7.2 times the observed ones because duration starts at study entry. I priced from the
empirical rates instead.

**What changed from the presentation?**
The first fit used a ridge penalty of 0.1 on unstandardised covariates. It shrank every coefficient to nearly
zero. The synthetic test, where I planted a density effect, failed under the penalty and passes without it.
The conclusion survived (density does not matter once altitude is in), but the numbers are now the honest ones.

**Is the market over- or under-charging?**
I don't claim mispricing. The right benchmark is in-orbit renewal at about 1.2%, and five of seven shells'
intervals sit above it, but my event is end of maintenance, not insured loss: it includes uninsured satellites
and operator decisions, I treat every event as a total loss, and the 1.4 loading is assumed. So these are
technical rates for a proxy event. What they do show is relative risk: about 4.6× between the lowest and
highest shell, with non-overlapping intervals, ordered by altitude rather than density.

**Have you actually priced anything?**
A claim-frequency rate per shell with an assumed loading: the first step of rate-making. A real price needs
claims-based events, severity, a derived loading and credibility weighting.

**What would you do next?**
Test a debris-specific event (fragmentations, anomalies), measure duration from launch, let the solar-flux
effect vary over time, and compare shell rates with year-by-year market losses.

## Formulas

- Detector statistic: f_q = days altitude rose / days compared, per quarter.
- Cox: h(t | x) = h0(t) · exp(β·x(t)). HR = exp(β).
- Partial likelihood: product over events of exp(β·x_died) / Σ over at-risk exp(β·x_j). h0 cancels.
- Weibull: S(t) = exp(−(t/λ)^ρ). Annual failure probability at age t: 1 − S(t+1)/S(t).
- Premium: (events / satellite-years) × 1.4. 95% CI: [χ²(0.025; 2D), χ²(0.975; 2D+2)] / 2E, × 1.4.
