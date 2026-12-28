# Marketing A/B Test Analysis (Real Kaggle Dataset · 588,101 Users)

**Business Question:** *Did the new ad campaign actually improve conversions compared to the PSA control group, and should we launch?*

End-to-end **Marketing Experimentation & Statistical Analysis** in Python (`Pandas`, `NumPy`, `SciPy`, `Matplotlib`, `Seaborn`) featuring an **executed Jupyter Notebook**, honest **96/4 holdout diagnostics**, **two-proportion z-test & chi-square testing**, **95% Wilson/Wald confidence intervals**, **Cohen's h**, **observational selection-bias critique**, and an **interactive dark-mode web scorecard**.

[![Live Scorecard](https://img.shields.io/badge/Interactive%20Scorecard-GitHub%20Pages-0F766E?style=for-the-badge)](https://himanshusikarwar2004-prog.github.io/marketing-ab-test-analysis/)
[![Dataset](https://img.shields.io/badge/Dataset-Kaggle%20Marketing%20A%2FB%20(588k)-2563EB?style=for-the-badge)](./data/marketing_AB.csv)
[![License: MIT](https://img.shields.io/badge/License-MIT-slate?style=for-the-badge)](./LICENSE)

---

## Executive Decision Scorecard
![Marketing A/B Test Executive Scorecard](./outputs/charts/04_ab_executive_summary.png)

> **FINAL RECOMMENDATION: CONTINUE / LAUNCH (with Guardrails)** — The ad campaign delivers a statistically significant **+0.77 pp absolute lift (+43.09% relative lift, z = 7.37, p = 1.71 × 10⁻¹³)**, translating to **~769 incremental conversions per 100,000 users**.
>
> **Interactive Version:** Toggle between Conversion Rates and Incremental Lift at [`docs/index.html` → GitHub Pages](https://himanshusikarwar2004-prog.github.io/marketing-ab-test-analysis/).

---

## Step 1: Hygiene & Group Balance (Honest 96/4 Holdout Audit)
| Check | Result | Interpretation |
| --- | --- | --- |
| Clean unique users | **588,101** (`0` duplicate `user_id`s) | Clean |
| Treatment (`ad`) | **564,577** (**96.0%**) | Large exposure group |
| Control (`psa`) | **23,524** (**4.0%**) | Small holdout |
| Naive 50/50 SRM test | χ² = **497,768.83**, `p ≈ 0` | **Expected FAIL** (not a 50/50 split) |
| Intended 96/4 holdout check | χ² = **0.0000**, **`p = 0.9998`** | **Matches 96/4 design** |
| Avg total ads shown (`ad` vs `psa`) | `24.82` vs `24.76` (median `13` vs `12`) | Exposure balanced |

---

## Step 2: Conversion Rates & Significance Testing
![Conversion Rate Comparison with 95% CI](./outputs/charts/01_conversion_lift_ci.png)

| Metric | Verified Result |
| --- | ---: |
| **Control (`psa`) Conversion Rate** | **1.785%** (`420 / 23,524`) |
| **Treatment (`ad`) Conversion Rate** | **2.555%** (`14,423 / 564,577`) |
| **Absolute Lift** | **+0.769 percentage points** |
| **Relative Lift** | **+43.09%** |
| **95% Confidence Interval (Lift)** | **[+0.595 pp, +0.943 pp]** |
| **Two-Proportion Z-Test** | z = **7.37**, **`p = 1.71 × 10⁻¹³`** |
| **Chi-Square Independence Test** | χ² = **54.32**, **`p = 1.71 × 10⁻¹³`** |
| **Effect Size (Cohen's h)** | **0.053** |
| **Post-Hoc Statistical Power** | **100.0%** (`α = 0.05`) |
| **Projected Incremental Conversions** | **+769 per 100,000 users** |

---

## Step 3: Timing & Ad Exposure Diagnostics

### Day of Week & Peak Hours
![Conversion Rate by Day and Hour](./outputs/charts/02_day_hour_conversion.png)
- Strongest ad conversion rates: **Monday (`3.32%`, `+1.07 pp`)** and **Tuesday (`3.04%`, `+1.60 pp`)**.
- Peak hours: **14:00–21:00 (`2.68%–3.09%`)** vs dead zones **02:00–04:00 (`0.76%–1.59%`)**.

### Ad Exposure Volume & Selection-Bias Caveat
![Ad Exposure Frequency Curve](./outputs/charts/03_ad_frequency_curve.png)

| Total Ads Shown | `ad` Conv. % | `psa` Conv. % | Lift (pp) |
| --- | ---: | ---: | ---: |
| 1 – 10 | 0.33% | 0.40% | -0.07 pp |
| 11 – 25 | 1.02% | 1.00% | +0.02 pp |
| 26 – 50 | 3.54% | 2.66% | +0.88 pp |
| **51 – 100** | **11.63%** | 5.77% | **+5.86 pp** |
| **101 – 200** | **17.68%** | 10.64% | **+7.04 pp** |
| 201+ | 15.58% | 15.50% | +0.07 pp |

> **Critical Analytical Caveat:** Notice that even the **PSA control group** climbs from **0.40%** (1–10 ads) to **15.50%** (201+ ads). That proves **selection bias** — users seeing more ads are inherently more active, higher-intent users. Never assume higher ad volume *alone* caused the jump without running a randomized frequency-cap experiment.

---

## Recommendations
1. **Continue / Launch the Ad Campaign** — Statistically strong, practically meaningful uplift (**+43.1% relative**, **+769 conversions per 100k users**).
2. **Shift Budget to Mon–Tue & 2 PM–9 PM** — Reduce spend during 12 AM–4 AM low-converting hours.
3. **Run a Follow-Up Randomized Frequency-Cap Test** — Isolate true causal lift across `25–50`, `51–100`, and `101–200` ad caps (removing selection bias).

---

## Repository Contents
- [`marketing_ab_test.ipynb`](./marketing_ab_test.ipynb) — **Fully executed Jupyter Notebook** with tables & embedded charts
- [`docs/index.html`](./docs/index.html) — Interactive dark-mode Experiment Scorecard (Chart.js)
- [`data/marketing_AB.csv`](./data/marketing_AB.csv) — Real Kaggle dataset (`588,101` rows)
- [`analysis.py`](./analysis.py) — Full reproducible Python statistics pipeline
- [`outputs/summary_metrics.json`](./outputs/summary_metrics.json) — Verified metrics JSON
