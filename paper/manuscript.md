---
title: "PID versus Fuzzy Logic Control of Blood Glucose in a Simulated Type 1 Diabetes Patient: A Fair, Reproducible In-Silico Comparison"
subtitle: "University research project — simulation study"
date: "December 2026"
---

> **Research simulation only.** This work uses a mathematical model of virtual patients. It is not a medical device, has not been clinically validated, and must not be used to recommend insulin doses, treat patients or control insulin pumps.

## Abstract

**Background.** Closed-loop insulin delivery ("artificial pancreas") systems adjust insulin automatically from continuous glucose monitor (CGM) readings. Classical PID control and rule-based fuzzy logic control have both been tested clinically, but simulation comparisons between them often use models without subcutaneous insulin absorption or sensor delay, and they rarely report whether both controllers received equal tuning effort.

**Methods.** We implemented the 11-state Hovorka glucoregulatory model with the open-access parameterisation of Wilinska et al. (2010), a CGM and pump model, and a safety layer shared by both controllers (insulin limits, low-glucose suspension at 3.9 mmol/L, missing-data fallback). A PID controller (anti-windup, trend-based derivative) and a Mamdani fuzzy controller (glucose error and trend inputs, 25 rules, centroid defuzzification) were each tuned with differential evolution using an identical objective, training scenario and budget (780 simulations). Six experiments covered baseline correction, unannounced meals, meal variants, CGM noise (30 paired seeds per level), patient variability (insulin-sensitivity scaling and a sampled 30-patient cohort), and unexpected disturbances. Outcomes followed the 2019 international time-in-range consensus.

**Results.** With three unannounced meals, both controllers raised time in range (TIR, 3.9–10.0 mmol/L) from 31.9% (open loop) to 57.3% (PID) and 60.1% (fuzzy). Time below range (TBR, <3.9 mmol/L) was 14.6% with PID and 10.8% with fuzzy control, and time <3.0 mmol/L was 5.9% vs 1.0%. Across 25 experimental conditions, fuzzy control had lower TBR in 16 and PID in 5; PID had lower time above range in 21. In the sampled cohort, median TBR was 12.0% (PID) vs 5.7% (fuzzy) (paired median difference −1.2 pp, Wilcoxon p = 0.009). The fuzzy advantage disappeared for large meals, more insulin-sensitive patients and 10% CGM noise, where PID had slightly higher TIR. Fuzzy control produced smoother insulin delivery in every condition.

**Conclusions.** In this model, under equal tuning effort, the fuzzy controller traded a small increase in hyperglycaemia for less hypoglycaemia and smoother control, with similar TIR. Both controllers exceeded the consensus hypoglycaemia target under unannounced meals, showing that purely reactive control is insufficient without further mechanisms such as meal announcement, insulin-on-board limits or predictive suspension. These are simulation results, not clinical evidence.

**Keywords:** type 1 diabetes; artificial pancreas; PID control; fuzzy logic; Hovorka model; in-silico trial; time in range.

## 1. Introduction

Type 1 diabetes (T1D) destroys the insulin-producing beta cells of the pancreas, so people with T1D depend on external insulin. Too little insulin causes hyperglycaemia and long-term organ damage; too much causes hypoglycaemia, which can be dangerous within minutes. Closed-loop insulin delivery links a CGM to an insulin pump through a control algorithm, and such systems are now in clinical use [Boughton2021].

The control problem is hard for three reasons. First, subcutaneously delivered insulin takes about an hour to be absorbed and act, so insulin given now has its effect long after a meal has been absorbed. Second, the CGM measures interstitial rather than plasma glucose and lags it by several minutes. Third, the risks are asymmetric: low glucose is acutely dangerous, while high glucose is harmful over longer periods.

Two model-free control approaches are attractive for this problem because they do not need an explicit patient model. **PID control** is the classical engineering baseline and was used in early clinical closed-loop studies [Steil2006]. **Fuzzy logic control** encodes clinician-like rules such as "glucose high and rising → more insulin", and has been tested clinically in the MD-Logic system [Atlas2010] and with unannounced meals [Mauseth2013].

This study asks: *within the Hovorka T1D model, with identical safety constraints and equal tuning effort, how does a Mamdani fuzzy controller using glucose level and trend compare with a PID controller in time in range, hypoglycaemia and hyperglycaemia exposure, tracking error and control effort, under meal disturbances, sensor noise, patient variability and unexpected disturbances?*

Our contribution is methodological, not a new controller: a transparent, reproducible and fair comparison on a model built for subcutaneous insulin delivery in T1D, evaluated with consensus clinical metrics. All code, parameters and results are in the accompanying repository.

## 2. Related Work

**Simulation models.** The Bergman minimal model [Bergman1979] was developed to estimate insulin sensitivity from intravenous glucose tolerance tests. It has no subcutaneous insulin absorption or sensor dynamics. The UVA/Padova simulator [DallaMan2007; Kovatchev2009; DallaMan2014] is accepted by the FDA for pre-clinical testing, but its validated virtual-patient population is licensed. The Hovorka model [Hovorka2004] was built for T1D with subcutaneous insulin and meals, and Wilinska et al. [Wilinska2010] published its full equations and a parameterisation that reproduced an overnight closed-loop clinical study at population level.

**PID control.** Steil et al. [Steil2006] ran a fully automated closed loop with a PID-type controller in 10 adults. Time in 70–180 mg/dL was 75% vs 63% in open loop, with no severe hypoglycaemia. Marchetti et al. [Marchetti2008] tested improved PID strategies on the Hovorka model, adding meal-triggered switching, a time-varying setpoint and noise and derivative filters.

**Fuzzy control.** MD-Logic [Atlas2010] applied fuzzy logic to imitate caregiver reasoning in seven adults. Mauseth et al. [Mauseth2013] tested a fuzzy controller with unannounced meals: 7 of 10 enrolled subjects completed, two were withdrawn for hypoglycaemia, and completers spent 76% of 24 h in 70–200 mg/dL. Recent simulation studies optimise more complex designs, for example an interval type-2 fuzzy controller on an extended Bergman model [Elhoushy2024] or a GA-tuned fractional-order PID on a Stolwijk–Hardy model [Shenbagam2024].

**Gap.** In the studies we reviewed, fuzzy-vs-PID comparisons in simulation mostly used models without subcutaneous absorption or sensor delay. The abstracts did not report whether the baseline received the same tuning effort as the proposed method, and results were often reported as tracking error rather than consensus glucose ranges [Battelino2019]. We did not perform a systematic review, so we do not claim that no study has addressed these points.

## 3. Mathematical Model

We implemented the Hovorka model exactly as printed in Wilinska et al. [Wilinska2010, Appendix A], with two documented interpretations (Section 3.3). The states are given per kilogram of body weight.

### 3.1 Equations

*Subcutaneous insulin absorption and plasma insulin* (inputs $u$ in mU kg⁻¹ min⁻¹):
$$\dot S_1 = u - k_a S_1,\qquad \dot S_2 = k_a(S_1 - S_2),\qquad \dot I = \frac{k_a S_2}{V_I} - k_e I. \tag{1}$$

*Insulin action* on glucose transport ($x_1$), disposal ($x_2$) and endogenous production ($x_3$):
$$\dot x_i = -k_{bi}\,x_i + k_{bi}\,S_{I,i}\,I,\qquad (S_{I,1},S_{I,2},S_{I,3}) = (S_{IT},S_{ID},S_{IE}). \tag{2}$$

*Glucose kinetics* with $G = Q_1/V_G$:
$$\dot Q_1 = -\Big[\frac{F^c_{01}}{V_G G} + x_1\Big]Q_1 + k_{12}Q_2 - F_R + \max\!\big(0,\,EGP_0(1 - x_3)\big) + U_G, \tag{3}$$
$$\dot Q_2 = x_1 Q_1 - (k_{12} + x_2)\,Q_2, \tag{4}$$
where $F^c_{01} = \frac{F_{01}}{0.85}\frac{G}{G+1}$ and $F_R = R_{cl}(G - R_{thr})V_G$ if $G \ge R_{thr}$, else 0.

*Gut absorption* of carbohydrate intake $D$ and *interstitial glucose* $C$:
$$\dot G_1 = -\frac{G_1}{t_{max}} + Bio\cdot D,\qquad \dot G_2 = \frac{G_1 - G_2}{t_{max}},\qquad U_G = \frac{G_2}{t_{max}},\qquad \dot C = k_{a,int}(G - C). \tag{5}$$

### 3.2 Parameters and initial conditions

Nominal values (Table 1) are the central values of Wilinska et al.'s Tables 1–2. Every simulation starts at a fasting **steady state**: the basal insulin rate that holds plasma glucose constant is found by solving $\dot Q_1 = 0$ numerically. For the nominal patient at 6.5 mmol/L this gives 0.88 U/h. That falls within the 1.1 ± 0.4 U/h overnight insulin infusion Wilinska et al. reported for their validation simulation, which supports our reading of the equations.

**Table 1.** Nominal parameters (source: Wilinska2010 Tables 1–2).

| Parameter | Value | Units | Parameter | Value | Units |
|---|---|---|---|---|---|
| $F_{01}$ | 0.0111 | mmol kg⁻¹ min⁻¹ | $V_G$ | 0.15 | L kg⁻¹ |
| $EGP_0$ | 0.0169 | mmol kg⁻¹ min⁻¹ | $V_I$ | 0.12 | L kg⁻¹ |
| $k_{12}$ | 0.060 | min⁻¹ | $k_a$ | 0.018 | min⁻¹ |
| $S_{IT}$ | 18.41×10⁻⁴ | min⁻¹ per mU L⁻¹ | $k_e$ | 0.14 | min⁻¹ |
| $S_{ID}$ | 5.05×10⁻⁴ | min⁻¹ per mU L⁻¹ | $Bio$ | 0.95 | – |
| $S_{IE}$ | 0.019 | per mU L⁻¹ | $t_{max}$ | 40 | min |
| $k_{b1},k_{b2},k_{b3}$ | 0.0034, 0.056, 0.024 | min⁻¹ | $k_{a,int}$ | 0.0933 | min⁻¹ |
| $R_{thr}$, $R_{cl}$ | 9, 0.01 | mmol L⁻¹, min⁻¹ | Body weight | 74.9 | kg |

### 3.3 Interpretations of the published equations

(i) The printed insulin-action equations use two rate-constant symbols, but only one set of values is given. We use one rate constant per effect, so that each effect equals sensitivity × insulin at steady state, which is the definition of the sensitivities. (ii) The printed EGP term is $EGP_0(1 + x_3)$. Because $S_{IE}$ is defined as the sensitivity of *suppression* of EGP, we use $1 - x_3$. Both choices are stated as interpretations.

### 3.4 Verification

Automated tests confirm that: derivatives at steady state are zero (to machine precision); states remain non-negative; ingested carbohydrate is conserved; interstitial glucose lags plasma glucose; glucose rises steadily without insulin; and results change by less than 10⁻³ mmol/L between the LSODA solver and RK45 with 1000-fold tighter tolerances.

## 4. Methodology

**Closed loop.** Every 5 min the CGM reads interstitial glucose. The safety layer validates the reading, the controller computes an insulin rate, the safety layer constrains it, and the pump delivers it. Between samples the ODEs are integrated with `scipy.integrate.solve_ivp` (LSODA) with inputs held constant. The setpoint is 6.5 mmol/L, inside the 5.8–7.3 mmol/L target range used in the Wilinska et al. validation study; this is a simulation design choice. Controllers see only CGM-derived values; plasma glucose is used for evaluation only.

**Shared glucose trend.** Both controllers receive the same trend estimate: a least-squares slope over the last 20 min of valid CGM samples. This acts as a derivative filter and guarantees that neither controller has a better rate-of-change signal.

**Safety layer (identical for both).** Insulin is limited to [0, 10 × basal] (an assumption). Insulin is suspended when CGM < 3.9 mmol/L, the level-1 hypoglycaemia threshold of the 2019 consensus [Battelino2019] reused here as a simulation rule, and resumes at ≥ 4.4 mmol/L. A missing reading is replaced by the last value for up to 15 min, after which the pump falls back to basal. The layer is part of the simulated system; it does not make a controller clinically safe.

**Fair tuning.** Both controllers were tuned by differential evolution (SciPy; population 10 per parameter, 25 generations, Latin-hypercube initialisation, fixed seed, no gradient polishing; 780 simulations each). The tuning used the nominal patient on a dedicated **training day** (unannounced 40, 60, 75 and 20 g meals), which is never used for testing. The objective, fixed before tuning, was
$$J = \overline{(G - G_{sp})^2} + 2\cdot \text{TBR}_{<3.9}[\%] + 10\cdot\text{TBR}_{<3.0}[\%]. \tag{6}$$
Each controller had three tuned parameters. The protocol required that no tuned value sit on a search bound; Section 5.3 reports how that rule was applied.

## 5. Controller Design

### 5.1 PID controller

$$u_k = u_b + K_p e_k + K_i\textstyle\sum_{j\le k} e_j\,\Delta t + K_d\,\widehat{\dot G}_k,\qquad e_k = G^{CGM}_k - G_{sp}. \tag{7}$$

The derivative acts on the measured trend, so setpoint changes cause no derivative kick. Anti-windup uses conditional integration: when the safety layer limits the output in the direction the error pushes, that step's integral increment is undone. The integral term is also clamped to $[-u_b, 5\ \text{U/h}]$. Tuned gains: $K_p = 0.024$ U/h per mmol/L, $K_i = 7.1\times10^{-4}$ U/h per (mmol/L·min), $K_d = 34.9$ U/h per (mmol/L/min), $J = 12.69$.

### 5.2 Fuzzy logic controller

**Inputs.** Glucose error and trend, each normalised to [−1, 1]. Below the setpoint the error is scaled so that −1 corresponds exactly to 3.9 mmol/L. This hypoglycaemia anchor is fixed, not tuned. Above the setpoint, $e_n = e/G_e$; the trend is scaled as $r_n = \dot G/G_r$.

**Membership functions.** Five evenly spaced terms per input (NB, NS, ZE, PS, PB; triangles with shoulder trapezoids) and seven output terms (Figure 6).

**Rules.** 25 rules (Table 2). The table is monotone in both inputs. It stops insulin near hypoglycaemia unless glucose is rising fast. It reduces insulin more the faster glucose falls. At target it acts on the trend alone. When glucose is high but already falling fast, it gives less insulin, because subcutaneous insulin already given is still acting.

**Inference.** Mamdani min–max inference with centroid defuzzification, implemented in scikit-fuzzy. The output $y\in[-1,1]$ maps to insulin as $u = u_b(1+y)$ for $y<0$ and $u = u_b + yG_u$ for $y \ge 0$, so ZE is exactly basal. Because the rules and membership functions are fixed in normalised coordinates, the control surface (Figure 6) is precomputed on a 41 × 41 grid and interpolated. The interpolation differs from full inference by at most 0.018 on a range of 2. Centroid defuzzification makes the surface only approximately monotone (largest dip 0.017).

**Table 2.** Fuzzy rule base (output terms; rows: error, columns: trend).

| error \ trend | NB (falling fast) | NS | ZE | PS | PB (rising fast) |
|---|---|---|---|---|---|
| **NB** (≈3.9) | NB (stop) | NB | NB | NB | NM |
| **NS** | NB | NB | NM | NS | ZE (basal) |
| **ZE** (target) | NM | NS | ZE | PS | PM |
| **PS** | NS | ZE | PS | PM | PB |
| **PB** (high) | ZE | PS | PM | PB | PB (max) |

### 5.3 Tuning outcome

With the initial bound $G_e \le 12$ mmol/L, the optimiser drove $G_e$ to the bound. Following the protocol, the bound was widened to 30 mmol/L, where $G_e$ ended at 29.9, effectively at the bound again, and then to 100 mmol/L. Each time $G_e$ rose towards the new bound while $J$ improved slightly (16.77 → 15.37 → 14.93). Final values: $G_e = 98.4$ mmol/L, $G_r = 0.295$ mmol/L/min, $G_u = 14.0$ U/h. In practice the tuned fuzzy controller ignores the *size* of high-glucose errors. This parallels PID's near-zero $K_p$: under this objective and model, **both controllers became trend-driven**, because insulin given in response to high but steady glucose arrives too late and causes later hypoglycaemia. PID's bounds were never binding. Fuzzy control reached a higher training objective than PID (14.93 vs 12.69), so on the training day PID was the better-tuned controller (Figure 7).

## 6. Experimental Setup

All experiments use the same model, initial steady state, CGM model, sampling, safety layer and simulation length (24 h unless stated) for both controllers.

| ID | Description | Runs per controller |
|---|---|---|
| E1 | Start at 10 mmol/L steady state, no meals, 12 h | 1 |
| E2 | Unannounced 50/70/80 g meals at 07:00/12:00/18:00 (main scenario) | 1 |
| E3 | Small (30/40/50 g), large (80/100/110 g), late snack (+40 g 22:00), skipped lunch; meal bolus at the population ratio 1.7 U/10 g [Wilinska2010]; post-hoc 50% bolus | 1 each |
| E4 | E2 + CGM noise, constant CV 2%, 5%, 10%, and 10% with 5% dropouts | 30 paired seeds each |
| E5 | Insulin sensitivity × 0.5, 0.75, 1, 1.25, 1.5; cohort of 30 patients sampled from Wilinska2010 Table 2 priors | 1 each; 30 patients |
| E6 | Unannounced sensitivity −30% / +30% at 10:00; pump at 50% 12:00–16:00; CGM bias ±15% from 08:00; 2 h signal loss; 5%, 3 h intra-patient oscillation [Wilinska2010] | 1 each; oscillation 30 seeds |

**Metrics** (5-min plasma glucose): TIR 3.9–10.0 mmol/L; TBR < 3.9 and < 3.0; TAR > 10.0 and > 13.9 [Battelino2019]; MAE and RMSE from the setpoint; settling time (±0.5 mmol/L band); mean absolute change in insulin rate; total insulin; suspension time. Stochastic and cohort conditions are compared with paired Wilcoxon signed-rank tests (same seed or patient for both controllers). The p-values describe consistency across simulated runs only.

## 7. Results

### 7.1 Baseline correction (E1)

Starting at 10 mmol/L with no meals (Figure 2), PID reduced glucose faster but undershot to 4.35 mmol/L and did not settle within ±0.5 mmol/L in 12 h. The fuzzy controller did not undershoot (minimum 6.98 mmol/L) but settled only after 705 min. RMSE was 2.10 (PID), 1.94 (fuzzy) and 2.40 mmol/L (open loop). Both tuned controllers correct a sustained offset slowly, consistent with their trend-driven tuning.

### 7.2 Unannounced meals (E2)

**Table 3.** E2, nominal patient, three unannounced meals.

| Controller | TIR % | TBR % (<3.0) | TAR % (>13.9) | RMSE | Min / max G (mmol/L) | Insulin (U) | Suspended (min) |
|---|---|---|---|---|---|---|---|
| Open loop | 31.9 | 0.0 (0.0) | 68.1 (41.7) | 8.05 | 6.50 / 22.5 | 21.0 | 0 |
| PID | 57.3 | 14.6 (5.9) | 28.1 (14.9) | 4.37 | 2.57 / 17.4 | 36.6 | 205 |
| Fuzzy | 60.1 | 10.8 (1.0) | 29.2 (14.6) | 4.34 | 2.99 / 17.8 | 36.7 | 145 |

Both controllers cut time above 13.9 mmol/L by about two-thirds relative to open loop (41.7% to about 15%; Figure 1). Both, however, delivered insulin late in each meal response, which drove glucose below 3.9 mmol/L, especially after dinner. The fuzzy controller cut insulin earlier as glucose fell. It had 3.8 percentage points less TBR and almost no time below 3.0 mmol/L, at the cost of 1.0 pp more TAR. TIR differed by 2.8 pp.

### 7.3 Meal scenarios (E3)

Fuzzy control had less TBR with small meals (0% vs 8.0%), a late snack (5.2% vs 7.6%) and a skipped lunch (5.6% vs 6.9%). With large meals the two were similar, and fuzzy was slightly worse (TBR 17.7% vs 16.3%; TIR 51.4% vs 53.5%). With a meal bolus at the population-mean ratio, even open loop spent 37% of the time below 3.9 mmol/L: that ratio overdoses the nominal patient. A **post-hoc** 50% bolus variant was therefore added. In it, open loop plus bolus achieved the best result of all (TIR 75.7%, TBR 0%). Adding either feedback controller *worsened* hypoglycaemia (TBR 17.0% PID, 16.7% fuzzy), because both were tuned for unannounced meals and added insulin on top of the bolus.

### 7.4 Sensor noise (E4)

**Table 4.** E4 paired comparisons (30 seeds; medians; Δ = Fuzzy − PID).

| CGM noise | TIR PID / Fuzzy | TBR PID / Fuzzy | Δ TBR (p) | Mean \|Δu\| PID / Fuzzy (U/h) |
|---|---|---|---|---|
| CV 2% | 57.3 / 60.1 | 14.6 / 11.1 | −3.8 (<0.001) | 0.30 / 0.24 |
| CV 5% | 57.3 / 59.7 | 14.6 / 11.5 | −3.1 (<0.001) | 0.56 / 0.45 |
| CV 10% | 58.5 / 56.6 | 14.8 / 14.9 | +0.5 (0.17) | 0.91 / 0.77 |
| CV 10% + 5% dropouts | 58.7 / 56.4 | 14.9 / 15.1 | +0.3 (0.18) | 0.94 / 0.78 |

At low noise the fuzzy advantage in TBR persisted in every seed. At 10% CV it vanished, and PID had higher TIR (median +2.3 pp) and lower RMSE (4.08 vs 4.28 mmol/L), with no significant TBR difference (Figure 3). Control variability tripled for both controllers between 2% and 10% CV, and was 16–21% lower for fuzzy control at every level.

### 7.5 Patient variability (E5)

With insulin sensitivity scaled (Figure 4), both controllers produced more hypoglycaemia as sensitivity rose, because the same gains act more strongly. Fuzzy control avoided hypoglycaemia entirely at ×0.5 and ×0.75 (TBR 0% vs 3.1% and 7.6% for PID), but was similar or slightly worse at ×1.25 (19.8% vs 18.4%) and ×1.5 (23.6% vs 22.9%). In the 30-patient cohort, mean TIR was 61.5 ± 12.6% (PID) and 62.3 ± 11.7% (fuzzy; paired p = 0.29). Median TBR was 12.0% vs 5.7% (median paired difference −1.2 pp, p = 0.009; fuzzy better in 20 of 30 patients). Median TAR was 1.7 pp higher with fuzzy control (p < 0.001).

### 7.6 Unexpected disturbances (E6)

Fuzzy control had less hypoglycaemia after a 30% drop in insulin sensitivity (0% vs 3.1%), during a pump under-delivery fault (4.9% vs 9.7%), with a CGM reading 15% low (0% vs 7.3%), during a 2 h CGM signal loss (3.5% vs 8.0%), and under intra-patient oscillation (10.8% vs 14.4% median, fuzzy better in all 30 seeds). After a 30% *rise* in sensitivity, and with a CGM reading 15% high, both controllers produced about 19–22% TBR, with no meaningful difference. In each case fuzzy control again had slightly more TAR.

### 7.7 Overall

Across 25 conditions (Figure 5), fuzzy control had lower TBR in 16 (PID in 5, within 0.5 pp in 4), PID had lower TAR in 21 (fuzzy in none), and TIR was higher with fuzzy in 13 vs 11 for PID. Insulin delivery was smoother with fuzzy control in every condition.

## 8. Discussion

**Main finding.** With equal tuning effort and an identical safety layer, the fuzzy controller traded a small, consistent increase in hyperglycaemia for less hypoglycaemia and smoother insulin delivery, with similar TIR. Hypothesis H1 (TIR within 5 pp in E2) was supported. H2 (fuzzy reduces TBR under meals) was supported for typical meals but not for large meals or more insulin-sensitive patients. H3 (PID control variability rises more with noise) was supported for insulin variability but not for glucose outcomes, where PID was slightly better at high noise. H4 (both degrade away from the tuning patient) was supported.

**Why fuzzy reduced hypoglycaemia.** The fuzzy design has two asymmetric features that PID lacks: a fixed anchor at 3.9 mmol/L, and rules that reduce insulin progressively as glucose falls below target. These are exactly the features advocated for rule-based controllers [Atlas2010; Mauseth2013]. The comparison therefore reflects a design philosophy (nonlinear, asymmetric rules vs a linear law) rather than only the inference engine. A PID with an asymmetric gain schedule might close the gap; that would be a different controller.

**Why both controllers became trend-driven.** The tuner suppressed the response to glucose *level* in both controllers ($K_p \to 0$; $G_e \to$ its bound). Insulin given in response to a high glucose level acts roughly an hour later, after the meal has been absorbed, and causes hypoglycaemia that the objective penalises heavily. Marchetti et al. [Marchetti2008] addressed the same issue with meal-triggered switching and setpoint trajectories. Our results suggest that, for reactive controllers in this model, the main limitation is the plant's delay rather than the choice between PID and fuzzy inference.

**Neither controller is adequate alone.** TBR of 10–15% under unannounced meals is far above the consensus target of under 4% [Battelino2019]. Mauseth et al. [Mauseth2013] also withdrew subjects for hypoglycaemia in a fully reactive design. The post-hoc bolus experiment shows that controllers tuned for unannounced meals must be re-tuned (or given insulin-on-board information) before being combined with meal boluses.

**Noise.** At high CGM noise PID performed slightly better on TIR and RMSE, even though fuzzy insulin delivery was smoother. A plausible explanation is that noise near the fixed 3.9 mmol/L anchor triggers the strong insulin-reduction rules more often, which raises later hyperglycaemia. We did not test this explanation directly.

## 9. Ethical and Safety Considerations

This is a simulation study with virtual patients only. No human data were used, so no ethical approval was required. The outputs are simulated control signals and must not be used as insulin dosing advice. Several risks would apply to any real-world translation. Hypoglycaemia can be fatal, and both controllers here produced substantial simulated hypoglycaemia. A model-based ranking can mislead if the model misrepresents a real patient. A safety layer can mask unsafe controller behaviour in simulation without making the controller safe. Clinical use of any closed-loop algorithm requires regulatory approval, extensive validation and clinical trials, none of which this work provides. Reporting both favourable and unfavourable results, including the post-hoc analysis, is intended to prevent over-interpretation.

## 10. Limitations

1. **Single model.** Results rank controllers within the Hovorka model with Wilinska et al.'s parameters. The model has no glucagon or counter-regulation, so simulated hypoglycaemia is less self-limiting than in people; values below about 2 mmol/L are not physiologically credible. Validation by the original authors covered one overnight protocol.
2. **Interpretations** of two published typographical inconsistencies (Section 3.3).
3. **Tuning.** One nominal patient, one training day and one objective with fixed weights. Different weights would give different controllers. Fuzzy $G_e$ remained near its widened bound. PID reached a lower training objective, so the comparison is not perfectly balanced in achieved tuning quality.
4. **Design choices.** The fuzzy rule base and membership functions are ours. The setpoint, sampling interval, safety thresholds, insulin cap, meal sizes and noise levels are assumptions.
5. **Variability.** Wilinska et al. publish only means for the insulin-action parameters, so the cohort varies only the Table 2 parameters. Sensitivity was varied separately by scaling.
6. **Post-hoc analysis.** The 50% bolus variant was added after seeing results and is exploratory.
7. **Statistics.** p-values describe consistency across simulated runs, not clinical significance.
8. **Literature.** Several cited papers were read as abstracts only (paywalls). We did not perform a systematic review.

## 11. Conclusion

On a T1D model with subcutaneous insulin absorption and sensor delay, a Mamdani fuzzy controller and a PID controller, given equal tuning effort and the same safety layer, achieved similar time in range. The fuzzy controller reduced hypoglycaemia in most scenarios and delivered insulin more smoothly, at the cost of slightly more hyperglycaemia. Its advantage disappeared for large meals, more insulin-sensitive patients and noisy sensors. Both controllers had clinically unacceptable hypoglycaemia under unannounced meals. Future work should add insulin-on-board limits and meal announcement to *both* controllers, tune with several objectives and patients, and repeat the comparison on an independent simulator (e.g., an open UVA/Padova re-implementation) before drawing broader conclusions.

## References

- [Atlas2010] Atlas E, Nimri R, Miller S, Grunberg EA, Phillip M. MD-logic artificial pancreas system: a pilot study in adults with type 1 diabetes. *Diabetes Care*. 2010;33(5):1072–1076. doi:10.2337/dc09-1830
- [Battelino2019] Battelino T, Danne T, Bergenstal RM, et al. Clinical targets for continuous glucose monitoring data interpretation: recommendations from the International Consensus on Time in Range. *Diabetes Care*. 2019;42(8):1593–1603. doi:10.2337/dci19-0028
- [Bergman1979] Bergman RN, Ider YZ, Bowden CR, Cobelli C. Quantitative estimation of insulin sensitivity. *Am J Physiol*. 1979;236(6):E667–E677. doi:10.1152/ajpendo.1979.236.6.E667
- [Boughton2021] Boughton CK, Hovorka R. New closed-loop insulin systems. *Diabetologia*. 2021;64(5):1007–1015. doi:10.1007/s00125-021-05391-w
- [DallaMan2007] Dalla Man C, Rizza RA, Cobelli C. Meal simulation model of the glucose-insulin system. *IEEE Trans Biomed Eng*. 2007;54(10):1740–1749. doi:10.1109/TBME.2007.893506
- [DallaMan2014] Dalla Man C, Micheletto F, Lv D, Breton M, Kovatchev B, Cobelli C. The UVA/PADOVA type 1 diabetes simulator: new features. *J Diabetes Sci Technol*. 2014;8(1):26–34. doi:10.1177/1932296813514502
- [Elhoushy2024] Elhoushy M, Zalam BA, Sayed A, Nabil E. Automated blood glucose regulation for nonlinear model of type-1 diabetic patient under uncertainties: GWOCS type-2 fuzzy approach. *Biomed Eng Lett*. 2024;14(1):127–151. doi:10.1007/s13534-023-00318-3
- [Hovorka2004] Hovorka R, Canonico V, Chassin LJ, et al. Nonlinear model predictive control of glucose concentration in subjects with type 1 diabetes. *Physiol Meas*. 2004;25(4):905–920. doi:10.1088/0967-3334/25/4/010
- [Kovatchev2009] Kovatchev BP, Breton M, Dalla Man C, Cobelli C. In silico preclinical trials: a proof of concept in closed-loop control of type 1 diabetes. *J Diabetes Sci Technol*. 2009;3(1):44–55. doi:10.1177/193229680900300106
- [Marchetti2008] Marchetti G, Barolo M, Jovanovic L, Zisser H, Seborg DE. An improved PID switching control strategy for type 1 diabetes. *IEEE Trans Biomed Eng*. 2008;55(3):857–865. doi:10.1109/TBME.2008.915665
- [Mauseth2013] Mauseth R, Hirsch IB, Bollyky J, et al. Use of a "fuzzy logic" controller in a closed-loop artificial pancreas. *Diabetes Technol Ther*. 2013;15(8):628–633. doi:10.1089/dia.2013.0036
- [Shenbagam2024] Shenbagam M, Kanagaraj G, Giri J, Yu VF, Qin H, Mallik S. Optimizing blood glucose regulation in type 1 diabetes: a fractional order controller approach. *AIP Adv*. 2024;14(4):045331. doi:10.1063/5.0199980
- [Steil2006] Steil GM, Rebrin K, Darwin C, Hariri F, Saad MF. Feasibility of automating insulin delivery for the treatment of type 1 diabetes. *Diabetes*. 2006;55(12):3344–3350. doi:10.2337/db06-0419
- [Wilinska2010] Wilinska ME, Chassin LJ, Acerini CL, Allen JM, Dunger DB, Hovorka R. Simulation environment to evaluate closed-loop insulin delivery systems in type 1 diabetes. *J Diabetes Sci Technol*. 2010;4(1):132–144. doi:10.1177/193229681000400117

## Figures

**Figure 1.** E2: plasma glucose and insulin delivery with three unannounced meals.
![Figure 1](figures/E2_meal_trajectories.png)

**Figure 2.** E1: correction from 10 mmol/L without meals.
![Figure 2](figures/E1_baseline_trajectories.png)

**Figure 3.** E4: TIR, TBR and insulin variability under CGM noise (30 paired seeds per level).
![Figure 3](figures/E4_noise_box.png)

**Figure 4.** E5: outcomes vs insulin-sensitivity scaling.
![Figure 4](figures/E5_sensitivity_sweep.png)

**Figure 5.** Time in glucose ranges across key conditions.
![Figure 5](figures/range_distribution.png)

**Figure 6.** Fuzzy membership functions and control surface.
![Figure 6a](figures/fuzzy_membership_functions.png)
![Figure 6b](figures/fuzzy_control_surface.png)

**Figure 7.** Tuning convergence for both controllers (identical budget).
![Figure 7](figures/tuning_convergence.png)

**Supplementary figures:** `figures/E3_bars.png`, `figures/E5_cohort_box.png`, `figures/E6_bars.png`. Full tables: `results/tables/`.
