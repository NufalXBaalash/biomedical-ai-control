# Final Project Summary

**Date:** 2026-12-11 · **Branch:** `research-simulation`

> Research simulation only. Nothing in this project is a clinically validated insulin dosing method.

## A. Project Overview

| Item | Value |
|---|---|
| Title | AI-Assisted Control of Blood Glucose Regulation: A Comparative Study Between Classical PID Control and Fuzzy Logic Control |
| Objective | Compare a PID controller and a Mamdani fuzzy logic controller fairly, on a credible type 1 diabetes model, using consensus clinical metrics |
| Biological application | Closed-loop subcutaneous insulin delivery in type 1 diabetes (artificial pancreas), simulated |
| Final research question | Within the Hovorka T1D model, with identical safety constraints and equal tuning effort, how does a Mamdani fuzzy controller using glucose level and trend compare with a PID controller in time in range, hypo- and hyperglycaemia exposure, tracking error and control effort, under meal disturbances, sensor noise, patient variability and unexpected disturbances? |

## B. Literature Review

- **14 references verified** (Europe PMC / Crossref): 8 core papers plus 6 supporting. Verification level is recorded for each in `research/literature_review.md`; only Wilinska 2010 was read in full, the others as abstract or metadata.
- Core papers: Hovorka 2004 (model), Wilinska 2010 (equations and parameters), Dalla Man 2014 (UVA/Padova), Marchetti 2008 (PID on the Hovorka model), Steil 2006 (clinical PID-type), Mauseth 2013 (clinical fuzzy), Elhoushy 2024 (type-2 fuzzy), Shenbagam 2024 (FOPID).
- Important findings: both PID and fuzzy have clinical feasibility evidence; hypoglycaemia is the main failure mode; simulation comparisons mostly use Bergman-type models; equal tuning effort is rarely reported.
- **Gap addressed:** a fair, reproducible comparison on a T1D-specific model (subcutaneous absorption, sensor lag), with equal tuning budgets and consensus metrics. No broader novelty claim.

## C. Technical Architecture

- **Model:** Hovorka, 11 ODEs (equations in `research/model_selection.md` §3 and `paper/manuscript.md` §3). Two printed inconsistencies were resolved by interpretation and documented.
- **Software:**
  - `models/` (parameters, ODEs, steady state, patients)
  - `simulation/` (environment, CGM and pump, disturbances, safety)
  - `controllers/` (base interface with shared trend estimator, PID, fuzzy)
  - `experiments/` (tuning, scenarios E1–E6, runners)
  - `evaluation/` (metrics, paired comparisons)
  - `visualization/` (figures)
- **Controllers:** PID with conditional-integration anti-windup and trend-based derivative. Mamdani fuzzy (2 inputs × 5 terms, 7 output terms, 25 rules, min–max, centroid), using a precomputed 41×41 surface.
- **Simulation:** 5-min zero-order hold; `solve_ivp` (LSODA) between samples; steady-state initial conditions; identical safety layer for both controllers.

## D. Implementation

| What | Where |
|---|---|
| Parameters with sources | `src/biomedical_control/models/physiological_parameters.py` |
| ODE model, steady state | `src/biomedical_control/models/glucose_model.py` |
| Virtual patients | `src/biomedical_control/models/patient_profiles.py` |
| Closed loop, sensor, pump, meals, safety | `src/biomedical_control/simulation/` |
| PID / fuzzy controllers | `src/biomedical_control/controllers/` |
| Fair tuning | `src/biomedical_control/experiments/tuning.py` |
| Experiments E1–E6 | `src/biomedical_control/experiments/scenarios.py`, `run_all.py` |
| Metrics / comparison | `src/biomedical_control/evaluation/` |
| Figures | `src/biomedical_control/visualization/plots.py` |

Libraries: NumPy, SciPy, pandas, Matplotlib, scikit-fuzzy, networkx, tabulate, Jupyter, pytest.

Notebooks (all executed top to bottom, no errors):
- 01 research exploration (literature, parameters, basal check)
- 02 biological model
- 03 PID
- 04 fuzzy
- 05 experimental comparison
- 06 final results

Reproduce everything:

```powershell
.\.venv\Scripts\python.exe -m biomedical_control.experiments.run_all --retune
```

## E. Experimental Results

**Tuning (equal budget, 780 simulations each).**
- PID: Kp = 0.024, Ki = 7.1e-4, Kd = 34.9; training J = 12.69.
- Fuzzy: Ge = 98.4, Gr = 0.295, Gu = 14.0; training J = 14.93.
- The fuzzy Ge bound was widened twice (12 → 30 → 100) under the no-binding-bound rule.
- Both controllers became trend-driven.

**Main scenario (E2, unannounced 50/70/80 g):**

| | TIR % | TBR % (<3.0) | TAR % | RMSE |
|---|---|---|---|---|
| Open loop | 31.9 | 0 (0) | 68.1 | 8.05 |
| PID | 57.3 | 14.6 (5.9) | 28.1 | 4.37 |
| Fuzzy | 60.1 | 10.8 (1.0) | 29.2 | 4.34 |

**Across 25 conditions:**
- Fuzzy had lower TBR in 16, PID in 5.
- PID had lower TAR in 21, fuzzy in none.
- TIR was similar: fuzzy higher in 13 conditions, PID in 11.
- Fuzzy delivered insulin more smoothly in all 25.

**Cohort of 30 patients:** median TBR 12.0% (PID) vs 5.7% (fuzzy), paired p = 0.009; TIR not different (p = 0.29).

**Where the fuzzy advantage disappears:**
- large meals;
- insulin sensitivity ×1.25 and ×1.5;
- CGM reading 15% high;
- CGM noise CV 10%, where PID had TIR +2.3 pp and lower RMSE.

**Post-hoc E3:** with a 50% meal bolus, open loop was best (TIR 75.7%, TBR 0%). Adding either controller on top of a bolus caused hypoglycaemia.

**Interpretation:** fuzzy traded slightly more highs for fewer lows and smoother insulin. Both controllers exceed the consensus hypoglycaemia target (<4%) under unannounced meals. Insulin-absorption delay, not the inference method, is the dominant limitation.

**Figures:** `results/figures/` (19 PNGs). **Tables:** `results/tables/`. **Raw data:** `results/raw/`.

## F. Testing and Validation

- `pytest`: **96 tests passed** across 7 files.
  - `test_parameters`, `test_model`: model, steady state, mass balance, solver tolerance, sensor and pump.
  - `test_pid`, `test_fuzzy`, `test_safety`: windup, clamping, rule monotonicity, lookup vs direct inference, suspension and fallback.
  - `test_metrics`: hand-computed values.
  - `test_experiments`: same tuning protocol for both, stored objectives reproduce, paired seeds, training scenario never used for testing.
- Notebook 05 re-runs E2 and matches stored results to 6 significant digits.

**Known issues:**
- The fuzzy surface is only approximately monotone (dips ≤ 0.017), a property of centroid defuzzification.
- scikit-fuzzy 0.5.0 emits a NumPy deprecation warning, which is filtered in the pytest configuration.

**Validation limits:** model correctness is checked by consistency with the published basal infusion and by qualitative behaviour. We did **not** validate against patient data.

## G. Scientific Limitations

- **Model:** a single model; no glucagon or counter-regulation, so very low simulated glucose is not credible; validated by its authors on one overnight protocol; two typographical inconsistencies resolved by interpretation.
- **Controllers:** the rule base is our design; tuning used one patient, one training day and one weighted objective; the fuzzy Ge sits near its widened bound; PID reached a better training objective.
- **Simulation assumptions:** setpoint 6.5 mmol/L; 5-min sampling; insulin cap of 10× basal; suspend threshold 3.9 mmol/L; meal sizes; noise levels; the population-mean ICR mismatches the nominal patient; cohort varies only the Wilinska Table 2 parameters.
- **Clinical applicability:** none. These are virtual patients and simulated control signals; p-values describe consistency across simulations only.

## H. Final Deliverables

| Deliverable | Location |
|---|---|
| Literature review (md, csv, bib), gap, model selection, methodology, verification log | `research/` |
| Python package | `src/biomedical_control/` |
| Tests (96) | `tests/` |
| Notebooks 01–06 (executed) | `notebooks/` |
| Raw time series + configs | `results/raw/` |
| Metrics, tuning results, summary, paired tests | `results/processed/` |
| Tables (md/csv) | `results/tables/` |
| Figures (19) | `results/figures/` |
| Manuscript (~8 pages) + references + figures | `paper/` |
| Presentation and poster outlines | `presentation/` |
| Status / plan | `PROJECT_STATUS.md`, `PROJECT_PLAN.md` |

## I. Remaining Work

1. The manuscript is in Markdown; no PDF export yet.
2. Slides and poster are outlines, not designed files.
3. Hovorka 2004 parameter table and the full texts of Marchetti 2008, Steil 2006, Mauseth 2013 and Shenbagam 2024 not read (paywalls).
4. Atlas 2010 page range not verified via API.
5. No licence chosen for the repository.
6. Optional extensions not started: simglucose cross-check, insulin-on-board, NN/RL controller.

## J. Recommended Next Steps

1. Read the paywalled papers through institutional access; cross-check parameters and the PID design.
2. Add an insulin-on-board limit to **both** controllers, re-tune and re-run (expected to reduce TBR substantially).
3. Tune with several objective weightings and a multi-patient training set; report how the ranking changes.
4. Repeat E1–E6 on an independent simulator (e.g., simglucose) to test whether the ranking holds.
5. Export the manuscript to PDF (e.g., pandoc) and build slides and poster from the outlines.
6. Choose a licence and decide whether to publish the repository.

## K. Research Defence Preparation

1. **Why the Hovorka model and not the Bergman minimal model?** Bergman's model was built to estimate insulin sensitivity from IV glucose tests and has no subcutaneous insulin absorption, meal absorption or sensor lag. Those delays decide how aggressive a controller can be. The Hovorka model includes all three and has published T1D parameters (Wilinska 2010).

2. **Why not UVA/Padova, the FDA-accepted simulator?** Its validated virtual population is licensed. We document this and recommend an open re-implementation as a robustness check; we never claim UVA/Padova results.

3. **How do you know your model implementation is right?** Steady-state derivatives are zero to machine precision, and carbohydrate mass balance holds. Results are solver-independent. Basal insulin at 6.5 mmol/L (0.88 U/h) is within the 1.1 ± 0.4 U/h reported by Wilinska et al. Qualitative behaviours (lag, monotone rise without insulin) match physiology. This is verification and consistency, not clinical validation.

4. **You changed two published equations. Isn't that risky?** They are typographical inconsistencies. One gives no values for half its rate constants; the other would make insulin *increase* liver glucose output, contradicting the parameter's own definition. Both interpretations are stated, and the basal check supports them.

5. **How did you ensure a fair comparison?** Same model, patient, safety layer, sensor and trend signal. Same objective, optimiser, seed and 780-simulation budget, on a training day never used for testing. Three tuned parameters each. Paired seeds in stochastic experiments. Protocol changes were reported, including the bound widening and the post-hoc bolus variant.

6. **But PID achieved a better training objective. Is the comparison biased toward PID?** Possibly slightly; that is reported. Even so, fuzzy had less hypoglycaemia on most test conditions, which suggests the difference comes from its structure (asymmetric rules), not from tuning.

7. **Why did the fuzzy error scaling (Ge) go to the bound?** Responding to how *high* glucose is causes insulin that acts after the meal is absorbed, causing later lows that the objective penalises. PID showed the same (Kp ≈ 0). Both became trend-driven controllers; that is a finding about this plant, not a bug.

8. **Isn't the fuzzy hypoglycaemia anchor an unfair advantage?** It is part of what a fuzzy design can do and a linear PID cannot. The comparison is between design philosophies. A PID with gain scheduling would be a different controller and a sensible follow-up.

9. **Why are hypoglycaemia levels so high (10–15%)?** Meals are unannounced, insulin takes about an hour to act, and there is no insulin-on-board limit, so insulin stacks. Mauseth et al. also withdrew subjects for hypoglycaemia with a reactive fuzzy design. The model's lack of counter-regulation exaggerates the depth of lows.

10. **Can you say fuzzy logic is better?** No. Within this model it had fewer lows, slightly more highs and similar time in range. Its advantage vanished in several conditions, and both controllers are unsafe on their own.

11. **What do the p-values mean?** They test whether the paired difference is consistent across simulated seeds or patients. They say nothing about real patients and are descriptive only.

12. **Why use the 3.9/10.0 mmol/L thresholds?** They come from the 2019 International Consensus on Time in Range (Battelino et al.), defined for CGM data. We apply them to simulated plasma glucose and say so.

13. **How did you handle sensor failure?** The safety layer holds the last valid reading for up to 15 min, then falls back to basal. A low-glucose suspension stays active through dropouts. This is tested.

14. **Why does the controller see CGM but metrics use plasma glucose?** Real controllers only have the CGM; clinical outcomes concern blood glucose. Using plasma glucose for evaluation measures the true effect, including the error caused by sensor lag and noise.

15. **What was the post-hoc experiment and why include it?** A bolus at the population-mean insulin-to-carb ratio overdosed the nominal patient even without a controller, so we added a 50% variant after seeing results. It is labelled exploratory. Its message is that controllers tuned for unannounced meals must be re-tuned before being combined with boluses.

16. **Why did PID do better at high sensor noise?** At CV 10%, noise near the fixed 3.9 mmol/L anchor likely triggers the fuzzy controller's strong insulin-reduction rules more often, raising later hyperglycaemia. This is a plausible explanation that we did not test directly.

17. **How reproducible are the results?** Deterministic seeds, stored configurations and package versions. One command re-runs tuning and all experiments. Tests check that stored tuning objectives reproduce exactly.

18. **What would you do with more time?** Add insulin-on-board to both controllers, tune across multiple patients and objectives, validate on a second simulator, and explore PID gain scheduling as a fairer nonlinear baseline.

19. **What are the ethical implications?** Virtual patients only and no human data. The outputs are not dosing advice. A model-based ranking could mislead if over-interpreted, so limitations and unfavourable results are reported prominently. Clinical use would require regulatory approval and trials.

20. **What is the single most important lesson?** In this model, the insulin-absorption delay dominates performance more than the choice between PID and fuzzy inference. Safety mechanisms that account for active insulin matter more than the inference method.
