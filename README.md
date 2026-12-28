# Marketing A/B Test Analysis (Python Statistics Portfolio Project)

**Business Question:** *Did the new ad campaign actually improve conversions, and should we launch it?*

End-to-end **A/B Testing & Experimentation** analysis in Python (`Pandas`, `NumPy`, `SciPy`, `Matplotlib`, `Seaborn`) covering **data hygiene**, **Sample Ratio Mismatch (SRM) check**, **conversion lift with 95% confidence intervals**, **two-proportion z-test & chi-square significance testing**, **statistical power**, **ad-frequency fatigue analysis**, and a clear **LAUNCH / DO NOT LAUNCH decision**.

> **Skills Shown:** Experimental Design · SRM Verification · Hypothesis Testing · Confidence Intervals & Power · Segmentation · Decision-Making
>
> **Note:** Uses a reproducible **synthetic Kaggle Marketing A/B-schema dataset** (`seed=42`, `20,012` raw rows) generated via `generate_ab_data.py`.

---

## Executive Decision Scorecard
![Marketing A/B Test Executive Scorecard](./outputs/charts/04_ab_executive_summary.png)

> **FINAL RECOMMENDATION: LAUNCH** — The ad campaign delivers a statistically significant **+1.42 pp absolute lift (+63.07% relative lift, p = 3.22 × 10⁻⁹)** with a clean 50/50 split (**SRM PASS**) and **~1,417 incremental conversions per 100,000 users**.

---

## Step 1: Data Hygiene & Group Size Check (SRM)

| Check | Result | Status |
| --- | --- | :---: |
| Raw rows loaded | 20,012 (`12` duplicate `user_id`s removed) | CLEAN |
| Clean unique users | **20,000** | CLEAN |
| Treatment (`ad`) group size | **9,938** (49.69%) | BALANCED |
| Control (`psa`) group size | **10,062** (50.31%) | BALANCED |
| **SRM Chi-Square Check (50/50)** | χ² = **0.7688**, **p = 0.3806** (≥ 0.05) | **PASS** |

---

## Step 2: Conversion Rates & Statistical Significance

![Conversion Rate Comparison with 95% CI](./outputs/charts/01_conversion_lift_ci.png)

| Metric | Value |
| --- | ---: |
| **Control (`psa`) Conversion Rate** | **2.25%** (226 / 10,062) |
| **Treatment (`ad`) Conversion Rate** | **3.66%** (364 / 9,938) |
| **Absolute Lift** | **+1.42 percentage points** |
| **Relative Lift** | **+63.07%** |
| **95% Confidence Interval (Lift)** | **+0.95 pp to +1.89 pp** |
| **Two-Proportion Z-Test** | z = **5.92**, **p = 3.22 × 10⁻⁹** |
| **Chi-Square Independence Test** | χ² = **35.05**, **p = 3.22 × 10⁻⁹** |
| **Effect Size (Cohen's h)** | **0.0843** |
| **Post-Hoc Statistical Power** | **100.0%** (α = 0.05, two-sided) |
| **Projected Incremental Conversions** | **+1,417 per 100,000 users** |

---

## Step 3: Timing & Ad Frequency Insights

### Day of Week & Peak Hour
![Conversion Rate by Day and Hour](./outputs/charts/02_day_hour_conversion.png)
- Strongest incremental lift occurs mid-week: **Wednesday (+3.00 pp)** and **Tuesday (+2.74 pp)**, vs weekends (**Saturday +0.61 pp**, **Sunday +0.56 pp**).

### Ad Exposure Frequency (Detecting Ad Fatigue)
![Ad Exposure Frequency Curve](./outputs/charts/03_ad_frequency_curve.png)

| Total Ads Shown | Treatment (`ad`) Conv. | Control (`psa`) Conv. | Lift (pp) |
| --- | ---: | ---: | ---: |
| 1 – 10 ads | 2.89% | 2.61% | +0.27 pp |
| 11 – 25 ads | 3.25% | 1.91% | +1.34 pp |
| 26 – 60 ads | 4.44% | 2.63% | +1.81 pp |
| **61 – 120 ads** | **4.65%** | 1.74% | **+2.91 pp (Peak)** |
| **121+ ads** | 3.59% | 1.63% | +1.96 pp (Fatigue) |

---

## Step 4: Launch Recommendation & Guardrails
1. **Launch the Ad Campaign (100% Rollout):** Both the SRM check (**p = 0.38**) and significance tests (**p = 3.22 × 10⁻⁹**, 95% CI entirely above zero) strongly support rollout.
2. **Apply a Frequency Cap (~100–120 Ads/User):** Conversions peak at **61–120 ads (4.65%)** and decline beyond **120 ads (3.59%)**. Capping frequency prevents wasted ad spend and user annoyance.
3. **Shift Budget Toward Tue–Wed:** Allocate heavier bid weight to **Tuesday (+2.74 pp)** and **Wednesday (+3.00 pp)** where incremental lift is 4–5× higher than weekends.
4. **Track Post-Launch Guardrails:** Monitor CAC, unsubscribe/ad-block complaints, and 14-day retention during the first 2 weeks after full launch.

---

## Repository Structure
```text
marketing-ab-test-analysis/
├── data/marketing_ab.csv                  # Synthetic Kaggle-schema dataset (20,012 rows)
├── outputs/
│   ├── charts/                            # 4 high-resolution analytical & scorecard PNGs
│   └── summary_metrics.json               # All verified stats, CIs, SRM & segment metrics
├── generate_ab_data.py
├── analysis.py
├── requirements.txt
└── README.md
```

## How to Run Locally
```bash
git clone https://github.com/himanshusikarwar2004-prog/marketing-ab-test-analysis.git
cd marketing-ab-test-analysis
pip install -r requirements.txt
python3 analysis.py
```
