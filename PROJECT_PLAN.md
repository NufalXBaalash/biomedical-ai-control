# Project Plan

**Last updated:** 2026-12-11 (end of Phase 1)

Legend: ✅ done and verified · 🔶 partly done · ⬜ not started

## Phase 1 — Research and project definition ✅

| Task | Status | Output |
|---|---|---|
| Literature search and source verification | ✅ | research/literature_review.md, .csv, research_references.bib, notes/verification_log.md |
| Model investigation and selection | ✅ | research/model_selection.md |
| Research gap, refined question, hypotheses, objectives | ✅ | research/research_gap.md |
| Methodology (architecture, fair tuning, E1–E6, metrics, safety) | ✅ | research/methodology.md |
| Project structure, environment, packaging | ✅ | pyproject.toml, requirements.txt, .venv, src/ |
| Parameter module + tests | ✅ | models/physiological_parameters.py, tests/test_parameters.py |
| Exploration notebook | ✅ | notebooks/01_research_exploration.ipynb (executed) |

## Phase 2 — Biological model ⬜

1. `models/glucose_model.py`: 11-state RHS; steady-state solver for basal insulin; input conversions (U/h, grams CHO).
2. `models/patient_profiles.py`: nominal; insulin-sensitivity scaled (×0.5–×1.5); cohort sampled from Wilinska2010 Table 2 priors (with $R_{cl}$ truncated at 0). Table 1 spread is not published, so any sampling of it uses a labelled illustrative CV.
3. `simulation/disturbances.py`: meals as CHO over an eating period; optional $U_{G,ceil}$.
4. `simulation/sensor.py`: CGM = interstitial glucose + constant-CV noise (Wilinska2010 generic model), dropouts, bias.
5. `simulation/environment.py`: 5-min zero-order-hold loop with `solve_ivp` (stiff-capable solver, tolerances reported).
6. Tests (`tests/test_model.py`): steady state has zero derivatives; non-negative states; zero insulin → rising glucose; mass balance; tolerance sensitivity; reproducibility.
7. Notebook 02: equations, parameters, initial conditions, baseline, unannounced meal under basal insulin, limitations.

**Exit criteria:** tests pass; open-loop meal responses are qualitatively plausible; steady-state basal matches the Phase 1 check.

## Phase 3 — PID controller ⬜

1. `controllers/base_controller.py` shared interface.
2. `simulation/safety.py` safety layer (identical for both controllers); justify $u_{max}$ and suspension rules.
3. `controllers/pid_controller.py`: anti-windup, filtered derivative, limits, reset.
4. Fair tuning harness (shared with Phase 4): fixed objective, optimiser, budget, seed, training scenario.
5. Tests: `test_pid.py`, `test_safety.py` (windup, saturation, NaN handling, suspension/resume).
6. Notebook 03.

## Phase 4 — Fuzzy logic controller ⬜

1. Investigate inputs (glucose, rate of change; consider insulin-on-board, see methodology §2).
2. Membership functions, linguistic terms, rule base with written justification for each rule.
3. Mamdani inference, centroid defuzzification (justify).
4. Tune scaling factors with the **same** harness and budget as PID.
5. Plots: MFs, rule table, control surface, responses.
6. Tests: `test_fuzzy.py` (monotonicity where intended, bounded output, symmetry checks).
7. Notebook 04.

## Phase 5 — Experiments and comparison ⬜

1. `evaluation/metrics.py` implementing methodology §5 exactly; `tests/test_metrics.py` with hand-computed cases.
2. Experiments E1–E6; stochastic ones with a fixed list of 30 seeds; paired comparisons.
3. Results to results/raw, processed, figures, tables.
4. Notebook 05; interpretation that reports whatever the results show.

## Phase 6 — Documentation and delivery ⬜

1. paper/manuscript.md (6–8 pages), paper/references.bib.
2. presentation/presentation_outline.md, presentation/poster_outline.md.
3. Notebook 06 (final results).
4. Full test run; re-execute all notebooks top to bottom.
5. FINAL_PROJECT_SUMMARY.md including 15–20 defence questions.

## Optional extensions (only after Phase 6 core is complete)

- Re-run the comparison on an independent open UVA/Padova 2008 re-implementation (simglucose) to check whether the ranking holds on a second model.
- Neural network or reinforcement learning controller.

## Risks

| Risk | Mitigation |
|---|---|
| Interpretations of Wilinska2010 typos are wrong | Phase 1 steady-state check matched published infusion rates; re-check dynamics in Phase 2; ask for Hovorka2004 full text via institutional access |
| Stiff ODE / slow simulation during tuning | Use BDF/LSODA, vectorise, cache; limit tuning budget equally for both controllers |
| Fuzzy design choices bias the comparison | Fix rule base and MF shapes before tuning; document every rule; tune only scaling factors |
| Over-interpreting simulated results | Every result labelled as Hovorka-model simulation; limitations section in paper |
