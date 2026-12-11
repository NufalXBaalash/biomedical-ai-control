# Biological Model Selection

**Decision:** implement the **Hovorka (Cambridge) glucoregulatory model** for type 1 diabetes, using the equations and parameter values published in Wilinska et al. 2010 (open access, read in full).
**Status:** decided in Phase 1 (2026-12-11). Implementation is Phase 2.

> This model is a research simulator. It is not the UVA/Padova simulator, it has not been validated by us, and its outputs are not clinical predictions.

## 1. Candidates

| Criterion | Bergman minimal model | Extended Bergman (with exogenous insulin, meals) | **Hovorka model** | UVA/Padova (S2008/S2013) |
|---|---|---|---|---|
| Built for | Estimating insulin sensitivity from IVGTT data ([Bergman1979]) | Ad-hoc extensions; many variants | **T1D with subcutaneous insulin and meals** ([Hovorka2004]) | T1D in-silico trials ([DallaMan2014], [Kovatchev2009]) |
| Subcutaneous insulin absorption | No | Varies by paper | **Yes** (2-compartment chain) | Yes |
| Meal absorption | No | Varies | **Yes** (2-compartment gut model) | Yes (detailed) |
| CGM / interstitial delay | No | Rarely | **Yes** (1 compartment) | Yes |
| Equations fully available to us | Yes | Yes, but inconsistent between papers | **Yes** (Wilinska2010 Appendix A, open access) | Yes for the model; the validated patient population is licensed |
| Published parameters for T1D | No (healthy / IVGTT) | Varies | **Yes** (Wilinska2010 Tables 1–2) | Licensed; an open approximation exists in third-party software |
| Validated against clinical closed-loop data | No | No | **Yes**, population-level, overnight ([Wilinska2010]) | Yes; FDA-accepted for pre-clinical testing ([Kovatchev2009]) |
| Number of states | 3 | 3–6 | **11** | ~13+ (more with glucagon) |
| Implementation effort | Low | Low | **Moderate** | High |

## 2. Why the Hovorka model

1. **It was designed for our problem.** It models subcutaneous insulin, meals and the glucose sensor delay, the three things a closed-loop insulin controller must handle. The Bergman minimal model was built to estimate insulin sensitivity in an IVGTT and has none of these.
2. **Every equation and parameter is traceable to one open-access paper** (Wilinska2010), which we read in full. Hovorka2004 is the original source but is paywalled; its abstract confirms the structure.
3. **It has clinical validation at population level.** Wilinska2010 reproduced an overnight closed-loop study with no significant difference in mean glucose, time in target, or insulin delivered.
4. **It is an accepted PID test bed.** Marchetti2008 tested PID strategies on this model, so our PID baseline sits in an established setting.
5. **It is feasible** to implement and test in Python with SciPy in the time available.

### Why not UVA/Padova

It is the stronger simulator, but the validated virtual patient population is licensed. An open Python re-implementation of the 2008 version exists (the *simglucose* package), but it is a third-party re-implementation, not the FDA-accepted simulator. **Optional extension:** after the core comparison is complete, re-run the experiments on simglucose as an independent second model. If both models give the same ranking, the conclusion is more robust. This is not part of the core scope.

### Why not the Bergman minimal model

It is the most common model in fuzzy-vs-PID papers (e.g., Elhoushy2024 uses an extended version), which is part of the research gap. Using it would make our results easier to compare with those papers, but harder to defend physiologically, because it has no subcutaneous insulin absorption and no sensor delay. Both strongly affect how aggressive a controller can be.

## 3. Model equations

All equations below are from Wilinska2010 Appendix A, decoded from the PMC MathML. Two corrections are explained in §4. States are **per kg body weight** unless stated.

### 3.1 Subcutaneous insulin absorption and plasma insulin

$$\frac{dS_1}{dt} = u(t) - k_a S_1(t)$$
$$\frac{dS_2}{dt} = k_a S_1(t) - k_a S_2(t)$$
$$\frac{dI}{dt} = \frac{k_a S_2(t)}{V_I} - k_e I(t)$$

### 3.2 Insulin action (three remote effects)

$$\frac{dx_1}{dt} = -k_{b1}\,x_1(t) + k_{b1} S_{IT}\, I(t)$$
$$\frac{dx_2}{dt} = -k_{b2}\,x_2(t) + k_{b2} S_{ID}\, I(t)$$
$$\frac{dx_3}{dt} = -k_{b3}\,x_3(t) + k_{b3} S_{IE}\, I(t)$$

At steady state $x_1 = S_{IT} I$, $x_2 = S_{ID} I$, $x_3 = S_{IE} I$: each effect equals sensitivity × insulin. (See §4 item 1 for why one rate constant appears twice.)

### 3.3 Glucose kinetics (two compartments)

$$\frac{dQ_1}{dt} = -\left[\frac{F_{01}^{c}}{V_G\,G(t)} + x_1(t)\right] Q_1(t) + k_{12} Q_2(t) - F_R + EGP + U_G(t)$$
$$\frac{dQ_2}{dt} = x_1(t)\,Q_1(t) - \left[k_{12} + x_2(t)\right] Q_2(t)$$
$$G(t) = Q_1(t)/V_G$$

Non-insulin-dependent glucose flux (saturating):
$$F_{01}^{c} = \frac{F_{01}^{s}\,G}{G + 1.0}, \qquad F_{01}^{s} = \frac{F_{01}}{0.85}$$

Endogenous glucose production (suppressed by insulin, never negative):
$$EGP = \max\left(0,\; EGP_0\,[1 - x_3(t)]\right)$$

Renal clearance:
$$F_R = \begin{cases} R_{cl}\,(G - R_{thr})\,V_G & G \ge R_{thr} \\ 0 & \text{otherwise}\end{cases}$$

### 3.4 Gut glucose absorption

$$\frac{dG_1}{dt} = -\frac{G_1(t)}{t_{max}} + Bio\cdot D(t)$$
$$\frac{dG_2}{dt} = \frac{G_1(t)}{t_{max}} - \frac{G_2(t)}{t_{max}}$$
$$U_G = \frac{G_2(t)}{t_{max}}$$

$D(t)$ is the ingested carbohydrate as a rate (meal mass spread over a short eating period, or an impulse). Wilinska2010 also caps $U_G$ at $U_{G,ceil}$ by lengthening $t_{max}$; we implement the cap as an option (see §5).

### 3.5 Interstitial (sensor-site) glucose

$$\frac{dC}{dt} = k_{a,int}\,[G(t) - C(t)]$$

The CGM reads $C$, plus sensor noise added by the sensor module (Phase 2/4).

## 4. Discrepancies found in the published appendix and how we resolve them

| # | Issue in Wilinska2010 as printed | Our resolution | Justification |
|---|---|---|---|
| 1 | Insulin action printed as $dx_1/dt = -k_{a1}x_1 + S_{IT}k_{b1}I$ with text "$S_{IT}=k_{a1}/k_{b1}$", but Table 1 gives only $k_{b1}, k_{b2}, k_{b3}$ (0.0034, 0.056, 0.024 min⁻¹). The $k_{ai}$ values are never given. | Use one rate constant per effect: $dx_i/dt = -k_{bi}x_i + k_{bi}S_i I$. | Gives steady state $x_i = S_i I$, matching the definition of insulin sensitivity in Table 1 ("min⁻¹ per mU L⁻¹") and the original Hovorka structure where activation = sensitivity × deactivation. Any other reading needs a value the paper does not supply. |
| 2 | EGP printed as $EGP_0[1 + x_3]$. | Use $EGP_0[1 - x_3]$, floored at 0. | Table 1 calls $S_{IE}$ "insulin sensitivity of **suppression** of endogenous glucose production". With $+x_3$, more insulin would *raise* glucose production, which contradicts both the parameter definition and physiology. The printed condition "if EGP ≥ 0, else 0" only makes sense if the term can become negative, i.e. with a minus sign. |
| 3 | Table 2 writes distributions as $N(\mu, \sigma^2)$, e.g. $N(0.12, 0.012^2)$. | Read the second argument as variance; SD = the number before the square. | Standard notation. |
| 4 | $R_{cl} \sim N(0.01, 0.025^2)$ allows negative clearance. | Truncate sampled $R_{cl}$ at 0. | Negative renal clearance is non-physical. |
| 5 | $Bio \sim U(70, 120)\%$ allows >100%. | Keep as published for sampling; nominal patient uses 0.95 (mean). Documented as a model-fit artefact. | We do not alter published priors without evidence. |

These resolutions are **our interpretation** and are stated as such in the paper.

## 5. Parameters, units and sources

### 5.1 Nominal ("population mean") patient

| Symbol | Meaning | Nominal value | Units | Source |
|---|---|---|---|---|
| $F_{01}$ | Non-insulin-dependent glucose flux | 11.1 µmol kg⁻¹ min⁻¹ = **0.0111** | mmol kg⁻¹ min⁻¹ | Wilinska2010 Table 1 |
| $EGP_0$ | EGP at zero insulin | 16.9 µmol kg⁻¹ min⁻¹ = **0.0169** | mmol kg⁻¹ min⁻¹ | Wilinska2010 Table 1 |
| $k_{12}$ | Transfer Q2 → Q1 | **0.060** | min⁻¹ | Wilinska2010 Table 1 |
| $S_{ID}$ | Insulin sensitivity of disposal | **5.05 × 10⁻⁴** | min⁻¹ per mU L⁻¹ | Wilinska2010 Table 1 |
| $S_{IE}$ | Insulin sensitivity of EGP suppression | **0.019** | per mU L⁻¹ | Wilinska2010 Table 1 |
| $S_{IT}$ | Insulin sensitivity of transport/distribution | **18.41 × 10⁻⁴** | min⁻¹ per mU L⁻¹ | Wilinska2010 Table 1 |
| $k_{b1}$ | Rate of remote effect x1 | **0.0034** | min⁻¹ | Wilinska2010 Table 1 |
| $k_{b2}$ | Rate of remote effect x2 | **0.056** | min⁻¹ | Wilinska2010 Table 1 |
| $k_{b3}$ | Rate of remote effect x3 | **0.024** | min⁻¹ | Wilinska2010 Table 1 |
| $V_G$ | Glucose distribution volume | **0.15** (median of lognormal) | L kg⁻¹ | Wilinska2010 Table 2 |
| $R_{thr}$ | Renal threshold | **9** | mmol L⁻¹ | Wilinska2010 Table 2 |
| $R_{cl}$ | Renal clearance rate | **0.01** | min⁻¹ | Wilinska2010 Table 2 |
| $V_I$ | Insulin distribution volume | **0.12** | L kg⁻¹ | Wilinska2010 Table 2 |
| $k_a$ | SC insulin absorption rate | **0.018** | min⁻¹ | Wilinska2010 Table 2 |
| $k_e$ | Plasma insulin elimination | **0.14** | min⁻¹ | Wilinska2010 Table 2 |
| $Bio$ | CHO bioavailability | **0.95** (mean of U(0.70, 1.20)) | – | Wilinska2010 Table 2 |
| $t_{max}$ | Time to max CHO absorption | **40.0** = 1/exp(−3.689) | min | Wilinska2010 Table 2 |
| $k_{a,int}$ | Plasma → interstitial transfer | **0.0933** = exp(−2.372) | min⁻¹ | Wilinska2010 Table 2 |
| $U_{G,ceil}$ | Max gut glucose flux | 0.0275 (midpoint of U[0.02, 0.035]); **off by default** | mmol kg⁻¹ min⁻¹ | Wilinska2010 Appendix |
| BW | Body weight | **74.9** | kg | Wilinska2010 virtual population mean |

**Unit conversions (fixed constants):** glucose molar mass 180.16 g/mol, so 1 g CHO = 5.551 mmol glucose; 1 mmol/L glucose = 18.016 mg/dL; 1 U insulin = 1000 mU.

### 5.2 Inputs and outputs

| Quantity | Symbol | Units in model | Notes |
|---|---|---|---|
| Insulin infusion (control input) | $u$ | mU kg⁻¹ min⁻¹ | Controllers output U/h; converted as $u = 1000\,U_h / (60\,BW)$ |
| Carbohydrate intake (disturbance) | $D$ | mmol kg⁻¹ min⁻¹ | From grams: $D = 5.551 \cdot g / (BW \cdot \Delta t_{meal})$ |
| Plasma glucose (true output) | $G$ | mmol L⁻¹ | Used only for evaluation, never seen by the controller |
| Interstitial glucose (measured) | $C$ | mmol L⁻¹ | Basis of CGM reading |

### 5.3 State vector and initial conditions

$\mathbf{x} = [S_1, S_2, I, x_1, x_2, x_3, Q_1, Q_2, G_1, G_2, C]$ — 11 states.

Initial conditions are the **steady state** at a chosen fasting glucose $G_0$ with constant basal insulin $u_b$ and no meal ($G_1 = G_2 = 0$). Given $G_0$, the basal insulin $u_b$ that holds glucose constant is found by solving $dQ_1/dt = 0$ numerically (it has no closed form because $x_1, x_2, x_3$ all depend on $I$). This removes arbitrary initial conditions and makes every experiment start from a physiologically consistent state.

### 5.4 Planned sanity checks (Phase 2)

- At steady state, all derivatives ≈ 0.
- Basal insulin for $G_0$ in 6–8 mmol/L should be of the order of the basal share of the population's daily insulin (Wilinska2010 population: 0.35 ± 0.14 U kg⁻¹ day⁻¹ total). We will report the value obtained rather than tune parameters to hit it.
- Zero insulin → glucose rises without bound (no endogenous insulin in T1D).
- An unannounced 50–80 g meal under basal insulin only → peak and return times compared qualitatively with published Hovorka-model simulations.
- Mass balance and non-negativity of all states.

**Preliminary check already done (Phase 1, 2026-12-11).** Solving the steady-state equations (§3 with the §4 resolutions) for the nominal patient gives:

| Fasting glucose (mmol/L) | Plasma insulin (mU/L) | Basal insulin (U/h, BW 74.9 kg) | Basal (U kg⁻¹ day⁻¹) |
|---|---|---|---|
| 5.0 | 13.1 | 0.99 | 0.32 |
| 6.5 | 11.6 | 0.88 | 0.28 |
| 8.0 | 10.6 | 0.80 | 0.26 |
| 10.0 | 7.3 | 0.55 | 0.18 |

The 0.88 U/h at 6.5 mmol/L is consistent with the overnight insulin infusion Wilinska2010 reported for its validation study (1.1 ± 0.4 U/h simulated, 1.3 ± 0.8 U/h clinical). It is on the high side of the basal share of the population's total daily dose (0.35 ± 0.14 U kg⁻¹ day⁻¹, basal + bolus). This supports the §4 interpretations but is **not** a validation. It will be repeated with the full model code in Phase 2.

## 6. Assumptions and simplifications

1. **Single parameter set per virtual patient**, held constant during a run unless an experiment explicitly adds intra-patient variability (Wilinska2010 uses 5% sinusoidal oscillation with a 3 h period; we may reuse this in E6).
2. **Inter-patient variability.** Table 2 parameters are sampled from their published priors. Table 1 gives only means for $F_{01}, EGP_0, k_{12}, S_{IT}, S_{ID}, S_{IE}, k_{b1..3}$, so their spread is **not published there**. For E5 we will use a transparent sensitivity analysis: scale insulin sensitivities by fixed factors (e.g. ×0.5 to ×1.5). Any random sampling of Table 1 parameters will use an explicitly labelled *illustrative* CV.
3. **No glucagon, exercise, stress, or illness dynamics.** The model does not include them; E6 "unexpected disturbances" will use only disturbances the model can represent (unannounced meals, missed meals, sudden insulin-sensitivity change, sensor faults).
4. **No hypoglycaemia-specific nonlinearity** (the 2013 UVA/Padova update adds this). Results in the hypoglycaemic range are less reliable; we will say so.
5. **Insulin is rapid-acting analogue via pump**, as in Hovorka2004.

## 7. Limitations (to be repeated in the paper)

- Population-level validation in Wilinska2010 covered one overnight protocol in 18 virtual vs 12 real young people. It does not validate daytime, multi-day, or adult-specific behaviour.
- Two published typographical issues were resolved by interpretation (§4).
- Hovorka2004's own parameter table was not accessible; we rely on Wilinska2010's values.
- No model is a substitute for clinical testing. Results rank controllers **within this model** only.

## References

See `research_references.bib`: Hovorka2004, Wilinska2010, DallaMan2014, Kovatchev2009, Bergman1979, Marchetti2008, Elhoushy2024.
