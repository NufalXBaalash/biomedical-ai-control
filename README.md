# AI-Assisted Control of Blood Glucose Regulation

**A comparative simulation study of classical PID control and fuzzy logic control in a simulated type 1 diabetes patient.**

> ⚠️ **Research simulation only.** This project is not a medical device and has not been clinically validated. It must never be used to recommend insulin doses, treat patients, or control real insulin pumps. All patients are virtual.

## Research question

Within the Hovorka type 1 diabetes model, and with identical safety constraints and equal tuning effort, how does a Mamdani fuzzy logic controller using glucose level and rate of change compare with a PID controller in time in range, hypoglycaemia and hyperglycaemia exposure, tracking error, and control effort, under meal disturbances, sensor noise, patient parameter variability and unexpected disturbances?

## Approach

- **Model:** Hovorka (Cambridge) glucoregulatory model, 11 states, with subcutaneous insulin absorption, gut glucose absorption and interstitial (CGM) glucose. Equations and parameters from Wilinska et al. 2010. See [research/model_selection.md](research/model_selection.md).
- **Controllers:** PID (anti-windup, filtered derivative) vs Mamdani fuzzy logic (scikit-fuzzy). Both are tuned with the same objective, optimiser and budget, and both sit behind the same safety layer.
- **Experiments:** E1 baseline, E2 meals, E3 meal scenarios, E4 sensor noise, E5 patient variability, E6 unexpected disturbances.
- **Metrics:** time in range / below / above range (International Consensus 2019 thresholds), MAE, RMSE, peak and minimum glucose, settling time, control variability. See [research/methodology.md](research/methodology.md).

## Project status

All six phases are complete. Start with [FINAL_PROJECT_SUMMARY.md](FINAL_PROJECT_SUMMARY.md); the paper is [paper/manuscript.md](paper/manuscript.md). Details: [PROJECT_STATUS.md](PROJECT_STATUS.md), [PROJECT_PLAN.md](PROJECT_PLAN.md).

**Main finding (simulation only):** with equal tuning effort and the same safety layer, time in range was similar. The fuzzy controller had less hypoglycaemia in 16 of 25 conditions and smoother insulin delivery, at the cost of slightly more hyperglycaemia. Its advantage disappeared for large meals, more insulin-sensitive patients and noisy sensors. Both controllers had too much hypoglycaemia with unannounced meals.

## Reproduce

```powershell
.\.venv\Scripts\python.exe -m biomedical_control.experiments.run_all
```

Add `--retune` to repeat the controller tuning (about 2 minutes) before the experiments.

## Setup (Windows PowerShell)

Requires Python 3.11 or newer.

```powershell
py -3.12 -m venv .venv
```

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
```

```powershell
.\.venv\Scripts\python.exe -m pytest
```

On macOS/Linux use `python3 -m venv .venv` and `.venv/bin/python` instead.

## Repository layout

```
research/      Literature review, references, research gap, model selection, methodology
src/biomedical_control/
  models/        Hovorka parameters, ODE model, steady state, virtual patients
  controllers/   Shared interface, PID, Mamdani fuzzy
  simulation/    Closed loop, CGM sensor, disturbances, safety layer
  experiments/   Fair tuning, E1–E6, run_all
  evaluation/    Metrics and comparison
  visualization/ Plotting
notebooks/     Scientific notebooks 01–06 (executed)
tests/         pytest suite
results/       Generated outputs (raw, processed, figures, tables)
paper/         Manuscript, references, figures
presentation/  Presentation and poster outlines
```

## Key references

- Hovorka R, et al. Nonlinear model predictive control of glucose concentration in subjects with type 1 diabetes. *Physiol Meas* 2004;25(4):905–920. doi:10.1088/0967-3334/25/4/010
- Wilinska ME, et al. Simulation environment to evaluate closed-loop insulin delivery systems in type 1 diabetes. *J Diabetes Sci Technol* 2010;4(1):132–144. doi:10.1177/193229681000400117
- Battelino T, et al. Clinical targets for CGM data interpretation: recommendations from the International Consensus on Time in Range. *Diabetes Care* 2019;42(8):1593–1603. doi:10.2337/dci19-0028

Full list: [research/research_references.bib](research/research_references.bib).
