# Project Status

**Last updated:** 2026-12-11 · **Current phase:** All six phases complete

## Summary

| Phase | Status | Commit |
|---|---|---|
| 1. Research and project definition | ✅ Complete | 1cb84de |
| 2. Biological model | ✅ Complete | 855c8d3 |
| 3. PID controller | ✅ Complete | 855c8d3 |
| 4. Fuzzy logic controller | ✅ Complete | 855c8d3 |
| 5. Experiments and comparison | ✅ Complete | 855c8d3 |
| 6. Documentation and delivery | ✅ Complete | this commit |

Full overview, results and defence questions: [FINAL_PROJECT_SUMMARY.md](FINAL_PROJECT_SUMMARY.md).

## Tests and validation (final)
- `pytest`: **96 passed** (7 test files).
- Notebooks 01–06 executed top to bottom with no errors.
- Notebook 05 re-runs E2 and reproduces the stored metrics (differences ≤ 5e-5, which is CSV rounding).
- Steady-state derivatives ≤ 1e-12. Results differ by < 1e-3 mmol/L between solvers. Fuzzy lookup vs direct inference: max error 0.018.

## Phase 2 — Biological model
**Completed:**
- 11-state Hovorka model and a steady-state solver (Brent's method for the basal plasma insulin).
- Patient profiles: nominal, sensitivity-scaled, and a cohort sampled from the Wilinska Table 2 priors.
- Meals (including the optional maximum gut absorption rate $U_{G,ceil}$).
- CGM (noise, bias, dropouts, signal loss) and pump (error, faults).
- Closed-loop environment: 5-min zero-order hold, LSODA.

**Files:** `models/glucose_model.py`, `models/patient_profiles.py`, `simulation/{disturbances,sensor,environment}.py`, `tests/test_model.py`, `notebooks/02_biological_model.ipynb`.

**Decision:** Wilinska Table 1 parameters (insulin action) have no published spread, so the cohort varies only the Table 2 parameters (`table1_cv=0`). Sensitivity is varied separately by scaling.

## Phase 3 — PID
**Completed:**
- Shared `Controller` interface and `TrendEstimator` (20-min least-squares slope), used by both controllers.
- Safety layer: 0 to 10× basal; suspend below 3.9 mmol/L and resume at ≥ 4.4; hold the last CGM value for 15 min, then basal; non-finite request → basal.
- PID with conditional-integration anti-windup and integral clamp.
- Fair tuning harness: differential evolution, 780 simulations, seed 20261211.

**Files:** `controllers/{base_controller,pid_controller}.py`, `simulation/safety.py`, `experiments/tuning.py`, `tests/test_pid.py`, `tests/test_safety.py`, `notebooks/03_pid_controller.ipynb`.

**Result:** Kp 0.0243, Ki 7.07e-4, Kd 34.9, J = 12.69. No bound binding.

## Phase 4 — Fuzzy
**Completed:**
- Mamdani controller: 5×5 rules; min–max inference; centroid defuzzification.
- Fixed hypoglycaemia anchor (error −1 at 3.9 mmol/L); asymmetric output mapping.
- Precomputed 41×41 surface (reduced from 101×101, which took 54 s to build, to about 9 s).

**Files:** `controllers/fuzzy_controller.py`, `tests/test_fuzzy.py`, `notebooks/04_fuzzy_controller.ipynb`.

**Tuning-bound history (reported in the paper §5.3):**

| Ge bound (mmol/L) | Ge found | J |
|---|---|---|
| ≤ 12 | 12.0 (on bound) | 16.77 |
| ≤ 30 | 29.9 (effectively at the bound) | 15.37 |
| ≤ 100 (final) | 98.4 | 14.93 |

Ge stayed near the bound: the tuned controller is trend-driven, like PID (Kp ≈ 0).

**Known issue:** the surface is only approximately monotone (largest dip 0.017; test tolerance −0.02, documented).

## Phase 5 — Experiments
**Completed:**
- Metrics module; paired Wilcoxon comparisons.
- E1–E6 (25 conditions), with 30 paired seeds for the stochastic ones and a 30-patient cohort.
- 19 figures and tables.
- `run_all` command-line interface (about 40 s without re-tuning).

**Files:** `evaluation/{metrics,comparison}.py`, `experiments/{common,scenarios,run_all,…}.py`, `visualization/plots.py`, `tests/test_metrics.py`, `tests/test_experiments.py`, `results/**`, `notebooks/05_experimental_comparison.ipynb`.

**Protocol deviation (reported):** E3 `announced_bolus_50pct_posthoc` was added after the population-mean bolus ratio overdosed the nominal patient even in open loop. It is labelled exploratory.

**Hypotheses:**
- H1: supported (E2 TIR difference 2.8 pp).
- H2: partly supported (fuzzy has lower TBR in 16 of 25 conditions, but not for large meals or higher insulin sensitivity).
- H3: partly supported (PID has more insulin variability at every noise level, but slightly better TIR and RMSE at CV 10%).
- H4: supported.

## Phase 6 — Documentation
**Completed:**
- `paper/manuscript.md` (about 4,800 words with tables and references, ≈ 8 pages).
- `paper/references.bib`, plus 11 figures in `paper/figures/`.
- `presentation/presentation_outline.md` (16 slides + backup) and `presentation/poster_outline.md`.
- `notebooks/06_final_results.ipynb`.
- `FINAL_PROJECT_SUMMARY.md` (sections A–K, 20 defence Q&As).

**Small change:** `plots.py` no longer forces the Agg backend at import, so notebooks show figures inline. `run_all` sets Agg itself.

## Unresolved
- Paywalled full texts not read: Hovorka 2004 parameter table; Marchetti 2008, Steil 2006, Mauseth 2013 and Shenbagam 2024.
- Atlas 2010 page range not verified by API.
- No PDF export of the manuscript; slides and poster are outlines only.
- No licence chosen.
- Optional extensions not started (simglucose cross-check, insulin-on-board, NN/RL).

## Environment
Python 3.12.10 · numpy 2.5.5 · scipy 1.18.1 · pandas 3.1.2 · matplotlib 3.11.2 · scikit-fuzzy 0.5.0 · networkx 3.7 · jupyterlab 4.6.7 · pytest 9.2.0 · tabulate 0.10.0
