# Literature Review

**Project:** AI-Assisted Control of Blood Glucose Regulation — PID vs Fuzzy Logic Control in a Simulated Type 1 Diabetes Patient
**Phase:** 1 (Research and Project Definition)
**Last updated:** 2026-12-11

> This is a research simulation project. Nothing here is a clinically validated insulin dosing method.

## 1. How the search was done

| Item | Detail |
|---|---|
| Search tools | Web search (Google-Scholar-style queries), Europe PMC REST API (mirrors PubMed/PMC), Crossref REST API, publisher landing pages (IOP, Springer, PMC) |
| Queries | Hovorka model / Cambridge simulator; UVA/Padova simulator; Bergman minimal model; PID artificial pancreas; fuzzy logic artificial pancreas; fuzzy vs PID glucose simulation (2021–2026); time-in-range consensus |
| Inclusion | Peer-reviewed; directly about T1D glucose models, closed-loop PID or fuzzy control, or evaluation standards |
| Verification | Every DOI, author list, journal, volume/issue/pages and PMID below was checked against **Europe PMC** or **Crossref** records retrieved on 2026-12-11. Abstract content was read from those records. |
| Access limits | Several full texts are paywalled (IOP, IEEE, Diabetes, Mary Ann Liebert). Those were **not** bypassed. For them, only the abstract and metadata were used, flagged as *abstract-only* below. |

**Verification levels used in this document**

- **FT** — full text read (open access).
- **ABS** — abstract and metadata verified; full text not accessed.
- **META** — metadata only (abstract not available to us).

## 2. Core papers (8)

### P1 — Hovorka et al. (2004): the model we will implement

| Field | Value |
|---|---|
| Title | Nonlinear model predictive control of glucose concentration in subjects with type 1 diabetes |
| Authors | Hovorka R, Canonico V, Chassin LJ, Haueter U, Massi-Benedetti M, Orsini Federici M, Pieber TR, Schaller HC, Schaupp L, Vering T, Wilinska ME |
| Year / venue | 2004, *Physiological Measurement* 25(4):905–920 |
| DOI / PMID | [10.1088/0967-3334/25/4/010](https://doi.org/10.1088/0967-3334/25/4/010) / 15382830 |
| Verification | ABS (full text paywalled at IOP) |
| Objective | Nonlinear MPC to keep glucose normal during fasting (e.g., overnight) in T1D |
| Model | Compartment model of the glucoregulatory system, with submodels for subcutaneous insulin lispro absorption and gut absorption |
| Controller | Adaptive nonlinear MPC with Bayesian estimation of time-varying parameters, moving target trajectory |
| Method | Prediction tested on 15 clinical experiments (IV sampling every 15 min, SC pump adjusted every 15 min) |
| Main results | Prediction error grew with horizon, about 0.2 mmol/L per 15 min. Clarke error grid: 95% zone A, 5% zone B up to 60 min (n = 1674) |
| Limitations | Fasting conditions only. Not a PID or fuzzy study. Parameter table not accessible to us, so we take parameters from P2 instead |
| Relevance | **Defines the model structure** ("Hovorka model") used in our simulator. It was built for T1D with subcutaneous insulin, which the Bergman minimal model was not |

### P2 — Wilinska et al. (2010): simulation environment and parameters

| Field | Value |
|---|---|
| Title | Simulation environment to evaluate closed-loop insulin delivery systems in type 1 diabetes |
| Authors | Wilinska ME, Chassin LJ, Acerini CL, Allen JM, Dunger DB, Hovorka R |
| Year / venue | 2010, *Journal of Diabetes Science and Technology* 4(1):132–144 |
| DOI / PMID / PMCID | [10.1177/193229681000400117](https://doi.org/10.1177/193229681000400117) / 20167177 / PMC2825634 |
| Verification | **FT** (open access; equations decoded from the PMC MathML and Tables 1–2 read directly) |
| Objective | Build and validate an in-silico environment for testing closed-loop insulin delivery in T1D |
| Model | Hovorka model: 5 submodels (insulin absorption and kinetics, insulin action, glucose kinetics, gut absorption, interstitial glucose). Full equations in Appendix A |
| Controller | Cambridge MPC (used only to validate the simulator) |
| Method | 18 virtual subjects. Reproduced an overnight closed-loop clinical study (12 young people with T1D). Includes generic CGM error (constant CV), pump error (constant CV), intra-subject variability (5% sinusoidal oscillation, 3 h period) |
| Main results | No significant difference between simulated and clinical results: overnight glucose 7.6 ± 1.2 vs 7.8 ± 1.4 mmol/L; time in 3.9–8.0 mmol/L 69% vs 63% |
| Limitations | Small virtual population (N = 18). Validated on one overnight protocol only. Table 1 gives only *means* for the insulin-action parameters, not their spread. Some typographical inconsistencies in the printed appendix (see `model_selection.md` §4) |
| Relevance | **Primary source of every equation and nominal parameter** in our model. Gives the sensor, pump and variability models we will copy in simplified form |

### P3 — Dalla Man et al. (2014): UVA/Padova simulator S2013

| Field | Value |
|---|---|
| Title | The UVA/PADOVA Type 1 Diabetes Simulator: New Features |
| Authors | Dalla Man C, Micheletto F, Lv D, Breton M, Kovatchev B, Cobelli C |
| Year / venue | 2014, *Journal of Diabetes Science and Technology* 8(1):26–34 |
| DOI / PMID / PMCID | [10.1177/1932296813514502](https://doi.org/10.1177/1932296813514502) / 24876534 / PMC4454102 |
| Verification | ABS |
| Objective | Update the FDA-accepted UVA/Padova simulator (S2013) |
| Model | Dalla Man meal model, plus nonlinear insulin action in hypoglycaemia and glucagon kinetics, secretion and action |
| Controller | None (simulator paper) |
| Method | Refined virtual-patient generation; new carb-ratio and correction-factor rules; comparison of real vs simulated parameter distributions |
| Main results | Better description of hypoglycaemic events; virtual subjects span the real T1D population |
| Limitations | The full simulator and its patient population are licensed, not open. Many more parameters than the Hovorka model |
| Relevance | The "gold standard" alternative. We document why we do **not** implement it (`model_selection.md`) and that our results are not UVA/Padova results |

### P4 — Marchetti et al. (2008): PID for T1D tested on the Hovorka model

| Field | Value |
|---|---|
| Title | An improved PID switching control strategy for type 1 diabetes |
| Authors | Marchetti G, Barolo M, Jovanovic L, Zisser H, Seborg DE |
| Year / venue | 2008, *IEEE Transactions on Biomedical Engineering* 55(3):857–865 |
| DOI / PMID | [10.1109/TBME.2008.915665](https://doi.org/10.1109/TBME.2008.915665) / 18334377 |
| Verification | ABS (IEEE paywall) |
| Objective | A practical closed-loop PID strategy for an ambulatory artificial pancreas |
| Model | Hovorka et al. physiological model (in silico) |
| Controller | PID with (1) switching after meal and bolus, (2) time-varying setpoint trajectory, (3) noise and derivative filters, (4) practical tuning rule |
| Method | Simulation with meal challenges, wrong carbohydrate estimates, changing insulin sensitivity, measurement noise |
| Main results | The proposed strategy compared favourably with alternatives under realistic conditions |
| Limitations | Simulation only; uses meal announcement and boluses; compares PID variants, not fuzzy logic |
| Relevance | Shows that **PID on the Hovorka model is an established setup**. It justifies derivative filtering and anti-windup in our PID |

### P5 — Steil et al. (2006): clinical PID-type closed loop

| Field | Value |
|---|---|
| Title | Feasibility of automating insulin delivery for the treatment of type 1 diabetes |
| Authors | Steil GM, Rebrin K, Darwin C, Hariri F, Saad MF |
| Year / venue | 2006, *Diabetes* 55(12):3344–3350 |
| DOI / PMID | [10.2337/db06-0419](https://doi.org/10.2337/db06-0419) / 17130478 |
| Verification | ABS |
| Objective | Test fully automated SC-sensing / SC-delivery closed loop in T1D |
| Model | Controller based on a model of the beta-cell's multiphasic insulin response to glucose (PID-type) |
| Controller | PID-type (as described in the abstract: "model of the beta-cell's multiphasic insulin response") |
| Method | 10 adults with T1D; ~30 h closed loop vs 3 days open loop |
| Main results | Time in 70–180 mg/dL: 75% closed loop vs 63% open loop. Mean glucose equal (133 mg/dL). Hypoglycaemia (<60 mg/dL) similar; no severe hypoglycaemia |
| Limitations | Small, short, inpatient study. Abstract does not give the PID gains. Pre-dates the 2019 time-in-range consensus |
| Relevance | Clinical evidence that PID-type control is feasible, so PID is a meaningful real-world baseline, not a straw man |

### P6 — Mauseth et al. (2013): clinical fuzzy logic closed loop

| Field | Value |
|---|---|
| Title | Use of a "fuzzy logic" controller in a closed-loop artificial pancreas |
| Authors | Mauseth R, Hirsch IB, Bollyky J, Kircher R, Matheson D, Sanda S, Greenbaum C |
| Year / venue | 2013, *Diabetes Technology & Therapeutics* 15(8):628–633 |
| DOI / PMID | [10.1089/dia.2013.0036](https://doi.org/10.1089/dia.2013.0036) / 23829285 |
| Verification | ABS |
| Objective | Evaluate a fully automated fuzzy logic insulin controller that needs no glucoregulatory differential equations |
| Model | None (model-free controller); clinical study |
| Controller | Fuzzy logic with a clinician-adjustable "aggressiveness" (personalisation) |
| Method | Pilot study on bed rest; 30 g and 60 g meals **without** announcement or pre-meal bolus |
| Main results | 10 enrolled, 7 completed. Two stopped for hypoglycaemia and one for sensor failure. Completers: mean 165 mg/dL, 76% of 24 h in 70–200 mg/dL |
| Limitations | Very small; bed rest; dropouts for hypoglycaemia show the safety risk. No PID comparison |
| Relevance | Shows fuzzy control can work **with unannounced meals**, and that hypoglycaemia is the main safety risk. Motivates our unannounced-meal scenario and identical safety layer |

### P7 — Elhoushy et al. (2024): optimised interval type-2 fuzzy control

| Field | Value |
|---|---|
| Title | Automated blood glucose regulation for nonlinear model of type-1 diabetic patient under uncertainties: GWOCS type-2 fuzzy approach |
| Authors | Elhoushy M, Zalam BA, Sayed A, Nabil E |
| Year / venue | 2024, *Biomedical Engineering Letters* 14(1):127–151 |
| DOI / PMID / PMCID | [10.1007/s13534-023-00318-3](https://doi.org/10.1007/s13534-023-00318-3) / 38186949 / PMC10769999 |
| Verification | ABS (open access; full text not yet read in detail) |
| Objective | Optimised controller for T1D under parametric and meal uncertainty |
| Model | Nonlinear **extended Bergman minimal model** |
| Controller | Interval type-2 fuzzy logic; footprint of uncertainty tuned by 4 optimisers incl. hybrid grey wolf–cuckoo search (GWOCS); compared with type-1 FLC |
| Method | MATLAB/Simulink; 6 scenarios; 24 h scenario with 100 virtual patients with parametric uncertainty, uncertain meals, random initial conditions |
| Main results | GWOCS-tuned IT2FLC kept all virtual patients within 70–180 mg/dL; stability analysis reported |
| Limitations | Extended Bergman model (not designed for SC insulin delivery). The abstract mentions no PID baseline |
| Relevance | Recent example that fuzzy studies often use the Bergman model and compare fuzzy variants rather than against a fairly tuned PID |

### P8 — Shenbagam et al. (2024): fractional-order PID vs earlier controllers

| Field | Value |
|---|---|
| Title | Optimizing blood glucose regulation in type 1 diabetes: A fractional order controller approach |
| Authors | Shenbagam M, Kanagaraj G, Giri J, Yu VF, Qin H, Mallik S |
| Year / venue | 2024, *AIP Advances* 14(4):045331 |
| DOI | [10.1063/5.0199980](https://doi.org/10.1063/5.0199980) |
| Verification | ABS (via Crossref) |
| Objective | Design a fractional-order PID (FOPID) for T1D |
| Model | Nonlinear Stolwijk–Hardy model |
| Controller | FOPID tuned by a genetic algorithm, compared with "previously established control algorithms" |
| Method | Simulation under several physiological conditions including meals |
| Main results | Authors report better performance than the comparison controllers, especially for meal disturbances |
| Limitations | Different, older model. The abstract does not say how the comparison controllers were tuned |
| Relevance | Recent evidence that PID-vs-AI comparisons depend strongly on model choice and tuning effort, which supports our **equal-tuning-budget** design |

## 3. Supporting references (verified, used for context, not core comparisons)

| Key | Reference | Use in project | Verification |
|---|---|---|---|
| Bergman1979 | Bergman RN, Ider YZ, Bowden CR, Cobelli C. Quantitative estimation of insulin sensitivity. *Am J Physiol* 1979;236(6):E667–77. doi:10.1152/ajpendo.1979.236.6.E667. PMID 443421 | Minimal model; reason we do not use it | META |
| DallaMan2007 | Dalla Man C, Rizza RA, Cobelli C. Meal simulation model of the glucose-insulin system. *IEEE TBME* 2007;54(10):1740–1749. doi:10.1109/TBME.2007.893506. PMID 17926672 | Basis of UVA/Padova | META |
| Kovatchev2009 | Kovatchev BP, Breton M, Dalla Man C, Cobelli C. In silico preclinical trials: a proof of concept in closed-loop control of type 1 diabetes. *J Diabetes Sci Technol* 2009;3(1):44–55. doi:10.1177/193229680900300106. PMID 19444330 | In-silico testing as a prerequisite to trials; 300 virtual subjects; FDA acceptance | ABS |
| Atlas2010 | Atlas E, Nimri R, Miller S, Grunberg EA, Phillip M. MD-logic artificial pancreas system: a pilot study in adults with type 1 diabetes. *Diabetes Care* 2010;33(5):1072–1076. doi:10.2337/dc09-1830. PMID 20150292 | Fuzzy logic imitating caregiver reasoning; clinical | ABS |
| Battelino2019 | Battelino T, et al. Clinical targets for continuous glucose monitoring data interpretation: recommendations from the International Consensus on Time in Range. *Diabetes Care* 2019;42(8):1593–1603. doi:10.2337/dci19-0028. PMID 31177185 | Source for all glucose ranges used in metrics | ABS |
| Boughton2021 | Boughton CK, Hovorka R. New closed-loop insulin systems. *Diabetologia* 2021;64(5):1007–1015. doi:10.1007/s00125-021-05391-w. PMID 33550442 | Current clinical context of closed-loop systems | META |

Atlas2010 pages 1072–1076 come from the journal issue listing and were not returned by the API query; treat the page range as **unverified** until checked.

## 4. Comparison table

| # | Study | Year | Model | Controller(s) | Setting | Fuzzy vs PID directly? | Meals announced? |
|---|---|---|---|---|---|---|---|
| P1 | Hovorka et al. | 2004 | Hovorka | Nonlinear MPC | Clinical data + model | No | n/a (fasting) |
| P2 | Wilinska et al. | 2010 | Hovorka | MPC (to validate simulator) | In silico vs clinical | No | Yes (bolus) |
| P3 | Dalla Man et al. | 2014 | UVA/Padova S2013 | None | Simulator | No | n/a |
| P4 | Marchetti et al. | 2008 | Hovorka | PID variants | In silico | No | Yes |
| P5 | Steil et al. | 2006 | — | PID-type | Clinical (n=10) | No | No (fully closed) |
| P6 | Mauseth et al. | 2013 | — | Fuzzy logic | Clinical (n=10) | No | No |
| P7 | Elhoushy et al. | 2024 | Extended Bergman | IT2 fuzzy vs T1 fuzzy | In silico | No (per abstract) | Uncertain meals |
| P8 | Shenbagam et al. | 2024 | Stolwijk–Hardy | FOPID vs earlier controllers | In silico | Partly | Not stated in abstract |

## 5. Key findings

1. **PID and fuzzy logic have both been tested in people.** PID-type control (P5) and fuzzy logic (P6, Atlas2010) have small clinical feasibility studies. Neither is a straw man.
2. **Hypoglycaemia is the main safety failure for both.** P6 lost 2 of 10 subjects to hypoglycaemia. This supports a shared safety layer and hypoglycaemia-focused metrics.
3. **Simulation comparisons mostly use the Bergman minimal model** (P7, many conference papers). That model was built to estimate insulin sensitivity from IVGTT data (Bergman1979), not to simulate subcutaneous insulin delivery in T1D.
4. **Results depend on tuning effort.** Recent papers tune the new controller with metaheuristics (P7, P8). The abstracts do not say whether the baseline got the same effort.
5. **Evaluation standards now exist.** The 2019 time-in-range consensus (Battelino2019) defines standard ranges. Older simulation papers often report only RMSE or settling time.

## 6. What we could not verify

- Hovorka 2004 parameter table (paywalled). We use Wilinska 2010 Tables 1–2 instead, which were read directly.
- Full texts of P4, P5, P6, P8. Conclusions above are limited to what the abstracts state.
- A 2024 Springer chapter (Ikram T., Salim Z., "Control of Blood Glucose Level in Diabetics: A Simulation and Comparison Study", *Lecture Notes in Electrical Engineering*, doi:10.1007/978-981-97-0045-5_27) appeared in searches as a Bergman-model fuzzy-vs-PID comparison. Crossref gives the title, the series, and two authors (family names Ikram and Salim; the given/family split in the record looks reversed, so the author names are uncertain). The abstract and results could not be read (login wall). It is **excluded** from the core set and listed here only for transparency.

See [research_gap.md](research_gap.md) for the gap analysis and [model_selection.md](model_selection.md) for the model decision.
