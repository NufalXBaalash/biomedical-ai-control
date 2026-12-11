# Poster Outline (A0 portrait, 3 columns)

*Placed in `presentation/` alongside the slide outline. Figure paths refer to `results/figures/`.*

## Header
**PID vs Fuzzy Logic Control of Blood Glucose in a Simulated Type 1 Diabetes Patient**
Author · course · institution · "Research simulation — not a medical device"

## Column 1
**Background (60 words)**
Type 1 diabetes requires external insulin. Artificial-pancreas algorithms adjust insulin from CGM readings every 5 min. PID and fuzzy logic are two model-free options with clinical feasibility evidence. Simulation comparisons often use simplified models and unequal tuning.

**Research question**
With identical model, safety layer and tuning effort, how does fuzzy logic compare with PID?

**Model** — small schematic of the 5 Hovorka submodels; one line: "11 ODEs, parameters from Wilinska et al. 2010".

**Architecture** — loop diagram: model → CGM → safety → controller → safety → pump.

## Column 2
**Controllers**
- PID: equation (7) from the paper; tuned gains.
- Fuzzy: `fuzzy_control_surface.png` + 5×5 rule table.

**Fair tuning** — bullet list (same objective, optimiser, 780 simulations, training day) + `tuning_convergence.png`.

**Experiments** — table E1–E6 (one line each).

## Column 3
**Results**
- `E2_meal_trajectories.png` (large).
- `range_distribution.png`.
- Three key numbers in large type: TIR 57% vs 60% · time <3.9 mmol/L 14.6% vs 10.8% · smoother insulin in 25/25 conditions.
- `E4_noise_box.png` (small): advantage disappears at 10% noise.

**Conclusions (3 bullets)**
1. Similar time in range; fuzzy had fewer lows and slightly more highs.
2. Fuzzy advantage is condition-dependent (large meals, high sensitivity, noisy sensors).
3. Neither is safe alone with unannounced meals: insulin delay dominates.

**Limitations and ethics (small box)** — single model with no counter-regulation; our rule design; objective weights; virtual patients only; not dosing advice.

**References** — 6 key references (Hovorka 2004, Wilinska 2010, Battelino 2019, Steil 2006, Mauseth 2013, Marchetti 2008) + QR code to the repository.
