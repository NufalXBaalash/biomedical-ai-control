# Presentation Outline — PID vs Fuzzy Logic Control of Blood Glucose (Simulation Study)

**Length:** ~15 min + questions · **Audience:** academic, not necessarily control or AI specialists · **Slides:** 16

Figure paths refer to `results/figures/`. Speaker notes are in *italics*.

---

**1. Title**
- PID versus Fuzzy Logic Control of Blood Glucose in a Simulated Type 1 Diabetes Patient
- Name, course, date · "Research simulation — not a medical device"

**2. The problem**
- In type 1 diabetes the body makes no insulin, so it must be given from outside, all day, every day.
- Too little → high glucose (long-term damage). Too much → low glucose (dangerous within minutes).
- *Analogy: steering a ship whose rudder responds an hour late.*

**3. Why it matters: the artificial pancreas**
- CGM sensor → algorithm → insulin pump, adjusting every 5 min.
- Closed-loop systems are in clinical use (Boughton & Hovorka 2021).
- The algorithm is the "brain": which kind of brain works best?

**4. Research question and objectives**
- With the same model, the same safety rules and equal tuning effort, how does a fuzzy logic controller compare with a PID controller?
- Objectives: choose a credible model → build both controllers → test fairly → judge with clinical metrics.

**5. Previous research**
- PID tested in people (Steil 2006: 75% vs 63% in range); PID on the Hovorka model (Marchetti 2008).
- Fuzzy tested in people (MD-Logic, Atlas 2010; Mauseth 2013, with unannounced meals).
- Gap: simulation comparisons often use simplified models and don't report equal tuning for both controllers.
- *Say clearly: not a systematic review; 8 core papers, all verified.*

**6. The biological model**
- Hovorka model (11 equations): insulin absorption under the skin → plasma insulin → 3 insulin effects → glucose; meal absorption; sensor lag.
- Parameters from Wilinska et al. 2010 (open access); basal insulin check matches published values.
- Figure: `E2_meal_trajectories.png` open-loop curve, or the notebook 02 meal plot.
- *Why not the Bergman model: no subcutaneous insulin, no sensor delay.*

**7. System architecture**
- Diagram: Patient model → CGM (noise, dropouts) → safety check → controller → safety limits → pump → patient.
- Same safety layer for both: insulin cap, suspend below 3.9 mmol/L, fallback to basal if the sensor fails.

**8. PID controller**
- Insulin = basal + P·(how high) + I·(how long high) + D·(how fast rising).
- Anti-windup, filtered trend (shared with fuzzy).
- Tuned gains: almost no P, large D → it reacts to the *rise*, not the level.

**9. Fuzzy logic controller**
- Inputs: glucose error and trend; 5 terms each; 25 rules like "low and falling → stop insulin".
- Figures: `fuzzy_membership_functions.png`, `fuzzy_control_surface.png`.
- Built-in caution: fixed anchor at 3.9 mmol/L.

**10. Fair comparison**
- Same objective (error + heavy hypoglycaemia penalty), same optimiser, same 780 simulations, same training day (not used for testing).
- Figure: `tuning_convergence.png`. *Honest note: fuzzy needed its bound widened twice, and PID reached a better training score.*

**11. Experimental design**
- E1 baseline · E2 three unannounced meals · E3 meal variants · E4 sensor noise (30 seeds) · E5 patient variability (30-patient cohort) · E6 faults and surprises.
- Metric: time in range 3.9–10 mmol/L (international consensus).

**12. Results: main scenario**
- Figure: `E2_meal_trajectories.png`.
- Open loop 32% in range → PID 57%, fuzzy 60%.
- Time below 3.9: PID 14.6%, fuzzy 10.8%; below 3.0: 5.9% vs 1.0%.

**13. Results: robustness**
- Figures: `range_distribution.png`, `E4_noise_box.png`, `E5_sensitivity_sweep.png`.
- Fuzzy less hypoglycaemia in 16/25 conditions, PID in 5; PID less hyperglycaemia in 21/25.
- Fuzzy advantage disappears with large meals, more insulin-sensitive patients and noisy sensors.

**14. Comparison summary**
| | PID | Fuzzy |
|---|---|---|
| Time in range | similar | similar |
| Hypoglycaemia | more | less (most scenarios) |
| Hyperglycaemia | slightly less | slightly more |
| Insulin smoothness | less smooth | smoother |
| High sensor noise | slightly better | slightly worse |

**15. Ethics and limitations**
- Virtual patients only; outputs are not dosing advice.
- Both controllers have too much hypoglycaemia (consensus target <4%): neither is safe alone.
- One model with no counter-regulation; tuning depends on objective weights; rules are our design; one post-hoc analysis.

**16. Conclusion and future work**
- Fuzzy traded slightly more highs for fewer lows and smoother insulin, with similar time in range.
- The bigger issue is the insulin delay, not PID vs fuzzy.
- Next: insulin-on-board limits and meal announcement for both; multi-patient tuning; a second simulator.

---

### Backup slides
- Model equations (from `paper/manuscript.md` §3).
- Rule table (Table 2).
- E3 bolus experiment (post hoc): open loop + bolus beat both controllers.
- E6 fault results (`E6_bars.png`).
