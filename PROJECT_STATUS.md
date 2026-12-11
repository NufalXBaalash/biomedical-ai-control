# Project Status

**Last updated:** 2026-12-11 · **Current phase:** Phase 1 complete → Phase 2 next

## Summary

| Phase | Status |
|---|---|
| 1. Research and project definition | ✅ Complete |
| 2. Biological model | ⬜ Not started (parameters module already done) |
| 3. PID controller | ⬜ |
| 4. Fuzzy logic controller | ⬜ |
| 5. Experiments and comparison | ⬜ |
| 6. Documentation and delivery | ⬜ |

## Phase 1 report

### Completed (verified)
- Literature search; **14 references verified** against Europe PMC / Crossref (8 core, 6 supporting). Wilinska 2010 read in full; others abstract or metadata only, as labelled.
- Model selected: **Hovorka model with Wilinska 2010 parameters**. Equations decoded from the PMC MathML; two printed inconsistencies resolved and documented.
- Research gap, refined research question, four hypotheses, objectives.
- Methodology: closed-loop architecture, fair-tuning protocol, experiments E1–E6, metric definitions with sources, safety-layer principles.
- Python 3.12.10 environment (`.venv`), packaging (`pyproject.toml`, editable install), dependencies.
- `HovorkaParameters` module with units and a source for every value.
- Preliminary plausibility check: basal 0.88 U/h at 6.5 mmol/L, inside the 1.1 ± 0.4 U/h reported by Wilinska 2010.

### Files created
- `README.md`, `PROJECT_PLAN.md`, `PROJECT_STATUS.md`, `CONTRIBUTING.md`, `requirements.txt`, `pyproject.toml`, `.gitignore`
- `research/`: `README.md`, `literature_review.md`, `literature_review.csv`, `research_references.bib`, `research_gap.md`, `model_selection.md`, `methodology.md`, `papers/README.md`, `notes/verification_log.md`
- `src/biomedical_control/`: package `__init__.py` files (documented), `models/physiological_parameters.py`
- `tests/test_parameters.py`
- `notebooks/01_research_exploration.ipynb` (executed, outputs saved)
- `results/README.md`

### Tests and validation
- `pytest`: **28 passed** (parameter values vs source tables, derived medians, validation of invalid inputs, immutability, unit conversions).
- Notebook 01 executed top to bottom with no errors.

### Resolved environment versions (2026-12-11)
Python 3.12.10 · numpy 2.5.5 · scipy 1.18.1 · pandas 3.1.2 · matplotlib 3.11.2 · scikit-fuzzy 0.5.0 · networkx 3.7 · jupyterlab 4.6.7 · ipykernel 7.4.0 · nbconvert 7.18.0 · nbformat 5.11.1 · pytest 9.2.0

### Key technical decisions
1. Hovorka model instead of Bergman (no SC insulin or sensor delay) or UVA/Padova (licensed population).
2. Insulin-action equations use one rate constant per effect, so steady-state effect = sensitivity × insulin.
3. EGP uses $1 - x_3$ (insulin suppresses glucose production), not the printed $1 + x_3$.
4. Setpoint 6.5 mmol/L and 5-min sampling are labelled research assumptions.
5. Equal tuning budget for both controllers; fuzzy rules and MF shapes fixed before tuning.
6. Glucose ranges from the 2019 International Consensus on Time in Range, applied to simulated plasma glucose.

### Unresolved
- Hovorka 2004 parameter table not accessible (paywall); cross-check would strengthen the model section.
- Atlas 2010 page range not verified by API.
- Spread of Wilinska 2010 Table 1 parameters is not published; E5 will use scaled sensitivity plus clearly labelled illustrative variability.
- Folders `paper/` and `presentation/` and notebooks 02–06 are not created yet; each is created in its phase, per the plan.
- No git commit made yet.

### Next
Phase 2: implement `glucose_model.py`, `patient_profiles.py`, sensor, disturbances and environment; tests; notebook 02.
