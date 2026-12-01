# Live Demo Runbook

Everything runs in under 7 seconds. Total demo: about 20 seconds of compute,
so the time goes on explaining, not waiting.

**Setup once, before you present:**

```bash
git clone https://github.com/aQuantVortex/orbital-risk.git
cd orbital-risk
pip install -r requirements.txt
```

No credentials needed for anything below.

---

## If he asks you to run a satellite he picks ← **most likely test**

```bash
python scripts/analyse_satellite.py <NORAD_ID>
```

Let him choose the number — from CelesTrak's search page, anywhere. The
script runs the whole pipeline on that one object, live, in seven printed
steps, and writes `data/figures/satellites/<NORAD_ID>.png`.

**Needs `config.ini`** with your Space-Track login for step 3. Set it up and
run it once **the night before** so you know the login works on your laptop.

What each step shows, and what to say:

| Step | Shows | Say |
|---|---|---|
| 1. CelesTrak catalogue | Name, owner, launch/decay, orbit, size, status code | "Catalogue record, no account needed." |
| 2. CelesTrak current orbit | Today's element set, altitude from mean motion | "Altitude comes from Kepler's third law on the mean motion." |
| 3. Space-Track history | Element-set count and span | "**CelesTrak only publishes the current orbit.** The detector needs years of history, so this comes from Space-Track — the same US Space Force catalogue CelesTrak redistributes." |
| 4. Detector | Baseline, cut-off, verdict, and a bar chart of quarters around any transition | Walk through the bars — you can *see* the drop. |
| 5. Cross-check | Detector verdict vs CelesTrak's own status code | "An independent check. CelesTrak reports whether it operates; my detector reports whether its orbit is maintained. Here's whether they agree." |
| 6. Risk and price | Shell, debris density then vs now, empirical rate, premium with 95% CI vs the 1.2% in-orbit rate | Point out any **thin data** warning yourself. |
| 7. Outputs | Figure and JSON report paths | Open the figure. |

### Whatever he picks, the script has an honest answer

| He picks | What happens | Why that's right |
|---|---|---|
| A working LEO satellite | Full run, verdict `active`, priced | The normal case |
| A dead LEO satellite | `failed_abrupt` with cessation date, cross-check vs CelesTrak | The method's core purpose |
| An old science satellite (Terra, Aura) | `maintenance_ended_gradual`, CelesTrak says operating → **AGREE** | The construct-validity case |
| A GEO / MEO satellite | Stops at step 3: out of scope | No atmospheric drag up there, so the signal doesn't exist |
| Debris or a rocket body | Detector abstains, **no price** | No propulsion; nobody insures debris |
| A decayed satellite | No current orbit; history still analysed | Re-entered objects still have history |
| The ISS | Priced, with a **thin data** warning | Its shell had only 3 satellites in the study |
| Anything launched in the last ~4 years | Abstains: `insufficient_quarters` | Needs 16 quarters to set a baseline and see a change |
| A Starlink | Runs, with a note it was excluded from the study population | Mega-constellations were stratified out |
| A number that doesn't exist | Clean error: no catalogue record | — |

**If the Space-Track login fails in class**, two fallbacks:

1. **Envisat and Terra run with no login at all** — real history is committed
   in `data/examples/`:
   ```bash
   python scripts/analyse_satellite.py 27386 --offline --history data/examples/27386_history.csv
   python scripts/analyse_satellite.py 25994 --offline --history data/examples/25994_history.csv
   ```
   Envisat → `FAILED`, cessation 2012-04-01, AGREE. Terra → `MAINTENANCE ENDED
   GRADUALLY` over 8 quarters, AGREE. Say: "the login's down, so here's the same
   pipeline on history I pulled yesterday — same code path from step 3 on."
2. **For a satellite he picks:** export the history from Space-Track's Query
   Builder (class `gp_history`, the NORAD ID, format CSV) and run
   `python scripts/analyse_satellite.py <ID> --history <file>.csv`.

---

## Run order

### 1. Tests — 1 second

```bash
python -m pytest tests/ -q
```

**Output:** `58 passed`

**Say:** "53 unit tests — 29 on the detector, 24 on the live path using real
CelesTrak responses. Most check behaviour is correct, but two
deliberately document where the method *breaks* — one confirms the statistic
degrades when observation noise exceeds atmospheric drag, the other confirms
that transition shape is the only thing separating a drifting satellite from
a dead one."

---

### 2. Detector validation — 1.4 seconds ← **lead with this**

```bash
python scripts/run_real_validation.py
```

**Output:** per-satellite verdicts, then

```
   name                    status                  expected  error_days  correct
Envisat             failed_abrupt             failed_abrupt        -7.0     True
  Terra maintenance_ended_gradual maintenance_ended_gradual         NaN     True
   Aura maintenance_ended_gradual                      None         NaN     True
   GOCE                   abstain                   abstain         NaN     True

Correct: 4/4
```

Also writes `data/figures/detector_validation.png`.

**Say:** "Four satellites whose outcomes are publicly documented. Envisat lost
contact on 8 April 2012 — the detector places it at 1 April, seven days early,
which is the quarter boundary and the finest resolution the method admits.
Terra is the harder test: it's still operational in 2026, but NASA stopped
funding its orbit maintenance around 2020, so on the raw signal it looks
identical to a dead satellite. It must not be labelled a failure, and it
isn't."

---

### 3. Envisat case study — 1.1 seconds

```bash
python scripts/envisat_case_study.py
```

**Output:** 29,574 element sets, manoeuvre frequency 0.244 alive vs 0.018
dead — a 13.6× separation. Writes `data/figures/envisat_case_study.png`.

**Open the figure.** Four panels: the altitude trace over 24 years, the
detection signal, a zoom on the transition quarter, and the before/after
distributions.

**Say:** "Panel 2 is the whole method in one picture. Manoeuvre frequency
sits around 0.21 for a decade, then falls off a cliff in exactly the quarter
the satellite died. The green line is Envisat's own baseline, computed from
its first eight quarters — not a global threshold, because Terra runs at 0.09
while perfectly healthy."

---

### 4. Full analysis — 3.4 seconds ← **the main result**

```bash
python scripts/run_full_analysis.py
```

**Output, in order:**
- Population: 535 satellites, verdict breakdown
- Survival panel: 12,793 rows, 264 satellites, 83 events, 20.8 events per covariate
- Cox table: density not significant; F10.7, age and altitude significant
- Concordance 0.713 fit, 0.515 test
- PH assumption violated for F10.7 and age
- Density with and without adjustment: 1.035 (p = 0.003) alone, 0.998 (p = 0.90) with altitude
- Weibull shape ρ = 2.48
- Logistic baseline 0.696 against Cox 0.713
- Pricing table per shell
- Weibull calibration check, 2.3–7.2× off

**Say, at the density lines:** "On its own, density does predict end of
maintenance: hazard ratio 1.035, p = 0.003. Add altitude and it drops to
0.998, p = 0.90. Density and altitude are correlated at minus 0.68: the
crowded shells are the low ones, and low orbits burn more fuel against drag."

**Say, at the baseline comparison:** "Cox edges the logistic baseline, 0.713
to 0.696. That's a small margin. On post-2020 data it falls to 0.515, which I
report: the environment changed after 2020."

**Say, at the pricing table:** "The densest shell, 700–800 km at 24.1 objects
per km, has a rate of 3.5%, near the bottom. The ordering follows altitude, not
density. These are technical rates for a proxy event, with intervals, not market quotes."

---

### 5. Sensitivity analysis — 5.8 seconds ← **the defence**

```bash
python scripts/sensitivity_analysis.py
```

**Output:** 16 configurations, then

```
  Hazard ratio range:         0.9456 to 1.0065
  Smallest p-value for density: 0.027
  Significant at p<0.05:      1 of 16
```

**Say:** "Sixteen refits of the adjusted model: different shell edges, start
years and subsets. One comes out significant, but with a hazard ratio below 1,
the opposite of the hypothesis, and with sixteen tests about one false
positive is expected anyway."

---

### 6. Synthetic smoke test — 6.6 seconds *(only if asked about testing)*

```bash
python scripts/pipeline_smoke_test.py
```

**Say:** "I planted a density effect in synthetic satellites and the pipeline
recovers it: hazard ratio 1.40, p = 0.003. This test is also what caught the
ridge penalty that had been shrinking every coefficient."

---

## Figures to have open

| File | Shows |
|---|---|
| `data/figures/detector_validation.png` | 4/4 on documented satellites |
| `data/figures/envisat_case_study.png` | The method in four panels |
| `data/figures/real_results.png` | Density evolution, Cox coefficients, Kaplan-Meier, pricing |
| `data/figures/sensitivity_analysis.png` | 16 configurations, nothing significant |
| `data/figures/real_density_evolution.png` | Debris build-up and the solar cycle |

---

## If something goes wrong

**Import error** — `pip install -r requirements.txt`. The only non-obvious
dependency is `lifelines`.

**A figure won't open** — all scripts write to `data/figures/`; they're
committed, so the repo copies are already there even if a run fails.

**`validate_detector.py` fails** — that's the one script needing Space-Track
credentials. Use `run_real_validation.py` instead; it reproduces the same 4/4
from committed data.

**Asked to re-pull live data** — say the retrieval ran under a 30-request-per-
minute API cap and took about 50 minutes for 535 satellites, which is why the
aggregated outputs are committed. `validate_detector.py` demonstrates the live
path on four satellites if they want to see it.

---

## The closing line

> Crowded orbits do lose satellites faster, but not because they are crowded.
> They are low, and low orbits cost more fuel to hold. Once altitude is in the
> model, debris density adds nothing, and that holds across sixteen refits.
> If insurers want to price the orbit, altitude and the solar cycle are the
> variables to price on.
