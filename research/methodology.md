# Methodology (Phase 1 design; to be confirmed during implementation)

**Last updated:** 2026-12-11. Choices marked **[assumption]** are research-simulation decisions, not clinical recommendations.

## 1. Closed-loop architecture

```
 meals / disturbances
          │
          ▼
 ┌──────────────────┐  plasma G (evaluation only)
 │  Hovorka model   │──────────────────────────────► metrics
 │  (SciPy ODE)     │
 └──────────────────┘
          │ interstitial C
          ▼
 ┌──────────────────┐   CGM reading (noise, 5-min sampling, dropouts)
 │   CGM sensor     │──────────────┐
 └──────────────────┘              ▼
          ▲               ┌──────────────────┐ requested rate ┌──────────────────┐
          │ actual rate   │ Controller       │───────────────►│ Safety layer     │
 ┌──────────────────┐     │ (PID or Fuzzy)   │                │ (identical)      │
 │ Insulin pump     │◄────┴──────────────────┘◄── saturation ─┴──────────────────┘
 └──────────────────┘          feedback (anti-windup)
```

- **Sampling interval: 5 min [assumption].** Typical of CGM devices; Wilinska2010's MPC used 15 min. The same interval is used for both controllers. Sensitivity to this choice may be checked later.
- **Zero-order hold:** the insulin rate is held constant between samples; the ODE is integrated between samples with `scipy.integrate.solve_ivp` (LSODA or BDF, tolerances set and reported).
- **Controller output:** insulin infusion rate in U/h. It is a **simulated control signal**, not a dose recommendation.

## 2. Controllers

### PID
$u_k = u_b + K_p e_k + K_i \sum e_k \Delta t + K_d \,\dot{\hat e}_k$, with $e = G_{CGM} - G_{sp}$ (positive error → more insulin). Basal $u_b$ from the model's steady state. Features: anti-windup (conditional integration / back-calculation), first-order filter on the derivative (justified by Marchetti2008 under sensor noise), output limits from the safety layer.

### Fuzzy logic (Mamdani)
Inputs: CGM glucose (mmol/L) and its rate of change (mmol/L/min, estimated from recent samples with the same filter used by PID's derivative, for fairness). Output: insulin rate adjustment relative to basal. Linguistic terms, rules and membership functions will be designed and justified in Phase 4. Inference: Mamdani min–max; defuzzification: centroid (both standard in scikit-fuzzy; the final choice will be justified).

**Investigation item (Phase 4):** whether glucose + rate of change are suitable inputs given the ~10 min plasma–interstitial lag ($1/k_{a,int}$) and the ~55 min SC insulin absorption time constant ($1/k_a$). An insulin-on-board input may be considered and documented, but if added it must be given to PID as well (or the asymmetry reported).

## 3. Fair tuning protocol

| Item | Rule |
|---|---|
| Tuning patient | Nominal patient (model_selection.md §5.1) |
| Tuning scenario | 24 h with three unannounced meals (training scenario; **not** reused as a test scenario) |
| Objective | $J = \text{mean}\big((G - G_{sp})^2\big) + \lambda \cdot \text{TBR}_{<3.9}$, with $\lambda$ fixed before tuning **[assumption]** |
| Optimiser | Same for both (e.g., `scipy.optimize.differential_evolution`), same bounds style, same number of objective evaluations, same seed |
| Tuned parameters | PID: $K_p, K_i, K_d$ (filter constant fixed). Fuzzy: input and output scaling factors (rules and MF shapes fixed by design) |
| Reporting | Final parameters, objective values and tuning curves for both |

Neither controller's settings may be changed after test results are seen. Any change requires re-tuning both and re-running all experiments.

## 4. Experiments

All experiments use the same model, patients, initial conditions (steady state), sensor, sampling, duration and safety layer for both controllers.

| ID | Name | Type | Description |
|---|---|---|---|
| E1 | Baseline | Deterministic | Start at elevated glucose (e.g., 10 mmol/L steady state under open loop), no meals; controller brings glucose to setpoint |
| E2 | Meal disturbance | Deterministic | 24 h, three unannounced meals of standard size [assumption: e.g., 50/70/80 g] |
| E3 | Meal scenarios | Deterministic | Small/large meals, late meal, skipped meal, and one variant with an identical meal bolus given to both controllers |
| E4 | Sensor noise | Stochastic | E2 plus CGM noise (constant-CV generic model as in Wilinska2010; levels e.g. 2%, 5%, 10% CV) and dropouts; N seeds (e.g. 30) |
| E5 | Patient variability | Deterministic + stochastic | Insulin sensitivity scaled ×0.5…×1.5; plus a sampled cohort using Table 2 priors |
| E6 | Unexpected disturbances | Deterministic + stochastic | Sudden 30% insulin-sensitivity change mid-day, pump under-delivery, sensor bias/failure, intra-patient oscillation (5%, 3 h period, Wilinska2010) |

## 5. Metrics

Glucose ranges come from the International Consensus on Time in Range (Battelino2019), which defines them for **CGM data in clinical care**. Here they are applied to **simulated plasma glucose**, which is a research use of those thresholds.

Let $G_k$ be simulated plasma glucose at sample $k = 1..N$ (5-min grid) over the evaluation window $[t_0, t_1]$, $G_{sp}$ the setpoint, $u_k$ the delivered insulin rate.

| Metric | Definition | Units | Source of thresholds |
|---|---|---|---|
| MAE | $\frac{1}{N}\sum \lvert G_k - G_{sp}\rvert$ | mmol/L | – |
| RMSE | $\sqrt{\frac{1}{N}\sum (G_k - G_{sp})^2}$ | mmol/L | – |
| TIR | $\frac{100}{N}\#\{3.9 \le G_k \le 10.0\}$ | % | Battelino2019 (70–180 mg/dL) |
| TBR level 1 / level 2 | % of samples with $3.0 \le G < 3.9$ / $G < 3.0$ | % | Battelino2019 (54–69 / <54 mg/dL) |
| TAR level 1 / level 2 | % with $10.0 < G \le 13.9$ / $G > 13.9$ | % | Battelino2019 (181–250 / >250 mg/dL) |
| Minimum / maximum glucose | $\min G_k$, $\max G_k$ | mmol/L | – |
| Post-meal peak overshoot | $\max G - G_{pre}$ within 4 h of meal | mmol/L | – |
| Settling time (E1) | First time after which $\lvert G - G_{sp}\rvert \le 0.5$ mmol/L for the rest of the window | min | Band **[assumption]** |
| Control variability | $\frac{1}{N-1}\sum \lvert u_k - u_{k-1}\rvert$ and SD of $u_k$ | U/h | – |
| Total insulin | $\sum u_k \Delta t$ | U | – |
| Safety-layer interventions | Count and duration of suspension / clipping | count, min | – |
| Robustness | Change in each metric vs nominal, across E4–E6 | – | – |

Battelino2019 conversion: 3.9 mmol/L ≈ 70 mg/dL, 3.0 ≈ 54, 10.0 ≈ 180, 13.9 ≈ 250.

**Setpoint [assumption]:** $G_{sp} = 6.5$ mmol/L (≈117 mg/dL), inside the 5.8–7.3 mmol/L target range used by the MPC in Wilinska2010's validation study. It is a simulation design choice.

Low RMSE is not evidence of safety; TBR is reported alongside every error metric.

## 6. Statistics

- Deterministic experiments: single run per condition; report values directly.
- Stochastic experiments: N seeds (default 30, fixed list); report mean ± SD and median (IQR). Paired comparison (same seed for both controllers) with Wilcoxon signed-rank test; effect sizes reported. With small simulated N, p-values are descriptive only.

## 7. Safety layer (identical for both)

To be designed in Phase 3 from these principles:

- Insulin rate bounded to $[0, u_{max}]$; $u_{max}$ set as a multiple of basal **[assumption, justified in Phase 3]**.
- Suspend insulin when CGM < 3.9 mmol/L (Battelino2019 level-1 hypoglycaemia threshold, used here as a simulation rule) and resume with hysteresis.
- Missing/invalid CGM (NaN, out of sensor range): hold last valid value for a limited time, then fall back to basal; never extrapolate indefinitely.
- Rate-of-change limit on insulin commands (optional; must be the same for both).
- The safety layer does **not** make a controller clinically safe; it is part of the simulated system.

## 8. Reproducibility

- All random draws through `numpy.random.Generator` seeded from experiment config.
- Every experiment writes its config, seed, package versions and raw time series to `results/raw/`.
- Processed metrics go to `results/processed/`, figures to `results/figures/`.
