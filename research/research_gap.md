# Research Gap, Research Question and Objectives

**Phase:** 1 · **Last updated:** 2026-12-11

## 1. What has already been studied

- **PID-type control works clinically in small studies.** Steil2006: 10 adults, 75% of time in 70–180 mg/dL on closed loop vs 63% open loop.
- **Fuzzy logic control works clinically in small studies.** Mauseth2013 (unannounced meals, 76% in 70–200 mg/dL among completers) and Atlas2010 (MD-Logic).
- **PID has been studied in simulation on the Hovorka model.** Marchetti2008 added switching, setpoint trajectories and filters.
- **Recent simulation work** tunes advanced fuzzy (Elhoushy2024: interval type-2 + metaheuristics) or fractional-order PID (Shenbagam2024) controllers and reports that they beat simpler controllers.
- **Standard evaluation metrics exist** for glucose control: time in range and graded time below/above range (Battelino2019).

## 2. Limitations in previous studies

| Limitation | Where we saw it | Why it matters |
|---|---|---|
| L1. Fuzzy-vs-PID simulation comparisons mostly use the Bergman minimal model or other models without SC insulin absorption or sensor delay | Elhoushy2024 (extended Bergman), Shenbagam2024 (Stolwijk–Hardy), the 2024 LNEE chapter (Bergman, unverified abstract) | Delays limit how aggressive any controller can be. Leaving them out can change which controller looks best |
| L2. Unequal tuning effort: the proposed controller gets a metaheuristic optimiser, the baseline's tuning is not described | P7 and P8 abstracts | A comparison is only fair if both controllers get the same tuning objective and budget |
| L3. Metrics limited to tracking error (RMSE, settling time) | Common in control-engineering papers | Tracking error does not measure hypoglycaemia risk, which is the main safety failure (Mauseth2013 lost 2 of 10 subjects to it) |
| L4. Clinical studies are tiny and never compare PID and fuzzy head to head | Steil2006, Mauseth2013, Atlas2010 | They cannot tell us which approach is better, only that each is feasible |
| L5. Robustness tests (noise, patient variability, faults) are often limited to one or two scenarios | General observation; not verified for every paper | Robustness is the usual argument for fuzzy control, so it needs direct testing |

We have **not** done a systematic review. These limitations describe the papers we read; we do not claim no other study has addressed them.

## 3. Our contribution (scoped and achievable)

A **reproducible, open-source, like-for-like comparison** of a classical PID controller and a Mamdani fuzzy logic controller, both:

1. acting on the **same T1D-specific model** with SC insulin absorption, gut absorption and sensor delay (Hovorka model, Wilinska2010 parameters);
2. **tuned with the same objective function, optimiser and evaluation budget** on a training scenario that is separate from the test scenarios;
3. wrapped in the **same safety layer** (insulin limits, hypoglycaemia suspension, missing-data handling);
4. evaluated with **consensus clinical metrics** (time in range, time below/above range per Battelino2019) as well as control-engineering metrics;
5. stress-tested for meals, sensor noise, patient variability and unexpected disturbances, with multiple seeds where randomness is involved.

**Novelty claim:** none beyond "a transparent, fair, reproducible comparison on a T1D-specific model with consensus metrics". This is an educational and methodological contribution, not a new controller.

## 4. Why comparing PID and fuzzy logic is meaningful

- Both have clinical feasibility evidence, so the comparison is between two credible approaches.
- They represent two design philosophies: PID is model-free and linear with three interpretable gains; fuzzy logic is model-free and nonlinear, encoding clinician-like rules ("glucose high and rising → more insulin"). Mauseth2013 and Atlas2010 present the rule-based approach as a benefit.
- The glucose-insulin system is nonlinear and asymmetric: low glucose is far more dangerous than high glucose. A fuzzy controller can encode that asymmetry directly in its rules; a PID cannot without add-ons. Whether that helps **after** both are fairly tuned and safety-wrapped is the open question.

## 5. Final research question

> **Within the Hovorka type 1 diabetes model, and with identical safety constraints and equal tuning effort, how does a Mamdani fuzzy logic controller using glucose level and rate of change compare with a PID controller in time in range, hypoglycaemia and hyperglycaemia exposure, tracking error, and control effort, under meal disturbances, sensor noise, patient parameter variability and unexpected disturbances?**

This refines the original question by fixing the model, the fuzzy controller type, the fairness conditions and the metrics. It does not change its intent.

### Hypotheses (to be tested, not assumed)

- **H1 (primary):** Time in range (3.9–10.0 mmol/L) does not differ between the controllers by more than 5 percentage points in the nominal meal scenario (E2). *We will report the result whichever way it goes.*
- **H2:** The fuzzy controller has lower time below range (< 3.9 mmol/L) than PID under meal disturbances, because its rules can reduce insulin faster when glucose is falling.
- **H3:** Under sensor noise (E4), PID's derivative term increases control variability more than the fuzzy controller's rate-of-change input, unless the derivative is filtered.
- **H4:** Both controllers degrade as insulin sensitivity moves away from the tuning patient (E5); the size of the degradation is compared.

## 6. Research objectives (mapped to phases)

| # | Objective | Phase | Output |
|---|---|---|---|
| O1 | Understand glucose-insulin dynamics in T1D | 1 | literature_review.md |
| O2 | Select and document a model | 1 | model_selection.md |
| O3 | Implement and verify the model | 2 | models/, notebook 02, tests |
| O4 | Design, tune and test PID | 3 | controllers/pid_controller.py, notebook 03 |
| O5 | Design, tune and test fuzzy controller | 4 | controllers/fuzzy_controller.py, notebook 04 |
| O6 | Run E1–E6 under identical conditions | 5 | experiments/, results/ |
| O7 | Compare with defined metrics | 5 | evaluation/, notebook 05 |
| O8 | Discuss limitations, ethics and risks | 6 | paper/manuscript.md |

See [methodology.md](methodology.md) for the experimental and evaluation design.
