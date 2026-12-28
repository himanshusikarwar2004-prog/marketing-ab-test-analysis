"""End-to-end Marketing A/B Test Analysis on the REAL Kaggle dataset (588,101 users).

Honesty & rigor highlight:
- Documents the real 96% ad / 4% psa holdout split (observational holdout, not 50/50!).
- Checks balance against the intended 96/4 split AND explains selection-bias caveats.
- Runs two-proportion z-test, chi-square test, 95% Wald/Wilson CIs, Cohen's h, and statistical power.
- Analyzes day-of-week, hour-of-day, and ad exposure frequency buckets.
- Exports verified JSON for GitHub Pages interactive dashboard (docs/index.html) & 4 PNG charts.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

ROOT = Path(__file__).parent
DATA_PATH = ROOT / "data" / "marketing_AB.csv"
CHARTS_DIR = ROOT / "outputs" / "charts"
METRICS_PATH = ROOT / "outputs" / "summary_metrics.json"

sns.set_theme(style="whitegrid", context="notebook")
DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    p = k / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    half = z * math.sqrt((p * (1 - p) + z**2 / (4 * n)) / n) / denom
    return center - half, center + half


def main():
    raw = pd.read_csv(DATA_PATH)
    # Standardize column names
    df = raw.rename(columns={
        "user id": "user_id",
        "test group": "test_group",
        "total ads": "total_ads",
        "most ads day": "most_ads_day",
        "most ads hour": "most_ads_hour",
    }).copy()
    if "Unnamed: 0" in df.columns:
        df = df.drop(columns=["Unnamed: 0"])

    raw_rows = int(len(df))
    dups = int(df.duplicated(subset=["user_id"]).sum())
    df = df.drop_duplicates(subset=["user_id"], keep="first").copy()
    df["conv_int"] = df["converted"].astype(int)

    n_ad = int((df["test_group"] == "ad").sum())
    n_psa = int((df["test_group"] == "psa").sum())
    n_total = n_ad + n_psa

    # Holdout ratio checks:
    # 1) vs naive 50/50 split (demonstrates why you shouldn't blindly assume 50/50!)
    srm_50_stat, srm_50_p = stats.chisquare([n_ad, n_psa], f_exp=[n_total * 0.5, n_total * 0.5])
    # 2) vs documented 96/4 holdout design
    srm_96_stat, srm_96_p = stats.chisquare([n_ad, n_psa], f_exp=[n_total * 0.96, n_total * 0.04])

    x_ad = int(df.loc[df["test_group"] == "ad", "conv_int"].sum())
    x_psa = int(df.loc[df["test_group"] == "psa", "conv_int"].sum())
    p_ad = x_ad / n_ad
    p_psa = x_psa / n_psa
    abs_lift = p_ad - p_psa
    rel_lift_pct = (abs_lift / p_psa) * 100.0

    # Two-proportion Z-test (pooled)
    p_pool = (x_ad + x_psa) / n_total
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n_ad + 1 / n_psa))
    z_stat = abs_lift / se_pool
    z_p = 2 * (1 - stats.norm.cdf(abs(z_stat)))

    # 95% CI for difference (unpooled)
    se_unpool = math.sqrt(p_ad * (1 - p_ad) / n_ad + p_psa * (1 - p_psa) / n_psa)
    ci_lo = abs_lift - 1.959964 * se_unpool
    ci_hi = abs_lift + 1.959964 * se_unpool

    # Chi-square test
    chi2_stat, chi2_p, _, _ = stats.chi2_contingency(pd.crosstab(df["test_group"], df["converted"]), correction=False)

    # Cohen's h & statistical power
    cohens_h = 2 * (math.asin(math.sqrt(p_ad)) - math.asin(math.sqrt(p_psa)))
    z_alpha = stats.norm.ppf(0.975)
    power = 1 - stats.norm.cdf(z_alpha - abs(abs_lift) / se_unpool) + stats.norm.cdf(-z_alpha - abs(abs_lift) / se_unpool)

    ad_lo, ad_hi = wilson_ci(x_ad, n_ad)
    psa_lo, psa_hi = wilson_ci(x_psa, n_psa)

    by_day = (df.groupby(["most_ads_day", "test_group"])["conv_int"].mean().unstack().reindex(DAY_ORDER) * 100)
    by_day["lift_pp"] = by_day["ad"] - by_day["psa"]

    by_hour = (df.groupby(["most_ads_hour", "test_group"])["conv_int"].mean().unstack() * 100)

    df["ad_bucket"] = pd.cut(
        df["total_ads"],
        bins=[0, 10, 25, 50, 100, 200, 10000],
        labels=["1-10", "11-25", "26-50", "51-100", "101-200", "201+"],
    )
    by_bucket = (df.groupby(["ad_bucket", "test_group"], observed=False)["conv_int"].mean().unstack() * 100)
    by_bucket["lift_pp"] = by_bucket["ad"] - by_bucket["psa"]
    bucket_counts = df.groupby(["ad_bucket", "test_group"], observed=False)["user_id"].count().unstack().fillna(0).astype(int)

    # Note: median/mean total ads comparison (diagnostic for engagement/selection bias!)
    ads_stats = df.groupby("test_group")["total_ads"].agg(["mean", "median", "std"]).round(2).to_dict(orient="index")

    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    # Chart 1: Conversion Rate + 95% Wilson CI
    fig, ax = plt.subplots(figsize=(8.4, 5.2))
    groups = ["Control (PSA)\n4.0% Holdout", "Treatment (Ad)\n96.0% Group"]
    rates = [p_psa * 100, p_ad * 100]
    yerr = [[(p_psa - psa_lo) * 100, (p_ad - ad_lo) * 100], [(psa_hi - p_psa) * 100, (ad_hi - p_ad) * 100]]
    bars = ax.bar(groups, rates, color=["#64748b", "#0f766e"], width=0.5, yerr=yerr, capsize=8, error_kw={"elinewidth": 2})
    for b, r, n_g, x_g in zip(bars, rates, [n_psa, n_ad], [x_psa, x_ad]):
        ax.text(b.get_x() + b.get_width() / 2, r + 0.24, f"{r:.2f}%\n({x_g:,} / {n_g:,})",
                ha="center", va="bottom", fontweight="bold", fontsize=10)
    ax.set_title(
        f"Real Kaggle Marketing A/B Test (n = {n_total:,})  |  Lift: +{abs_lift*100:.2f} pp (+{rel_lift_pct:.1f}%)",
        fontsize=11.5, fontweight="bold", pad=12,
    )
    ax.set_ylabel("Conversion Rate (%)")
    ax.set_ylim(0, max(rates) * 1.42)
    ax.grid(axis="y", alpha=0.35)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "01_conversion_lift_ci.png", dpi=150)
    plt.close(fig)

    # Chart 2: Day of Week & Hour of Day
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.0))
    x = np.arange(len(DAY_ORDER)); w = 0.36
    axes[0].bar(x - w/2, by_day["psa"].values, width=w, color="#64748b", label="Control (PSA)")
    axes[0].bar(x + w/2, by_day["ad"].values, width=w, color="#0f766e", label="Treatment (Ad)")
    axes[0].set_xticks(x); axes[0].set_xticklabels([d[:3] for d in DAY_ORDER])
    axes[0].set_title("Conversion Rate by Most-Ads Day of Week", fontweight="bold")
    axes[0].set_ylabel("Conversion Rate (%)"); axes[0].legend()

    axes[1].plot(by_hour.index, by_hour["psa"].values, color="#64748b", linewidth=2.0, linestyle="--", label="Control (PSA)")
    axes[1].plot(by_hour.index, by_hour["ad"].values, color="#0f766e", linewidth=2.4, marker="o", markersize=4, label="Treatment (Ad)")
    axes[1].set_title("Conversion Rate by Peak Hour of Day", fontweight="bold")
    axes[1].set_xlabel("Hour of Day (0–23)"); axes[1].set_ylabel("Conversion Rate (%)")
    axes[1].set_xticks(range(0, 24, 3)); axes[1].legend()

    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "02_day_hour_conversion.png", dpi=150)
    plt.close(fig)

    # Chart 3: Ad Frequency Bucket vs Conversion Rate
    fig, ax = plt.subplots(figsize=(9.2, 5.1))
    xb = np.arange(len(by_bucket.index))
    ax.plot(xb, by_bucket["psa"].values, marker="s", linewidth=2.2, linestyle="--", color="#64748b", label="Control (PSA)")
    ax.plot(xb, by_bucket["ad"].values, marker="o", linewidth=2.8, markersize=8, color="#0f766e", label="Treatment (Ad)")
    for i, val in enumerate(by_bucket["ad"].values):
        ax.text(i, val + 0.55, f"{val:.2f}%", ha="center", fontweight="bold", color="#0f766e", fontsize=9)
    ax.set_xticks(xb); ax.set_xticklabels(by_bucket.index.astype(str))
    ax.set_title("Total Ads Shown vs Conversion Rate (Caution: Selection Bias at High Volume)", fontweight="bold")
    ax.set_xlabel("Total Ads Shown to User"); ax.set_ylabel("Conversion Rate (%)")
    ax.set_ylim(0, max(by_bucket["ad"].max(), by_bucket["psa"].max()) * 1.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "03_ad_frequency_curve.png", dpi=150)
    plt.close(fig)

    # Chart 4: Executive Scorecard PNG
    fig = plt.figure(figsize=(14.4, 7.8), facecolor="#0f172a")
    fig.suptitle("MARKETING A/B TEST — EXECUTIVE DECISION SCORECARD", color="#f8fafc", fontsize=17, fontweight="bold", y=0.955)
    fig.text(
        0.5, 0.912,
        f"Real Kaggle Dataset (n = {n_total:,})  |  96/4 Holdout  |  Recommendation: CONTINUE / LAUNCH WITH GUARDRAILS",
        color="#34d399", fontsize=11, fontweight="bold", ha="center",
    )

    kpis = [
        ("CONTROL (PSA) CONV.", f"{p_psa*100:.2f}%", "#94a3b8"),
        ("TREATMENT (AD) CONV.", f"{p_ad*100:.2f}%", "#38bdf8"),
        ("ABS / RELATIVE LIFT", f"+{abs_lift*100:.2f} pp (+{rel_lift_pct:.1f}%)", "#34d399"),
        ("P-VALUE (2-PROP Z)", f"{z_p:.2e}", "#a78bfa"),
    ]
    for i, (lbl, val, col) in enumerate(kpis):
        ax_k = fig.add_axes([0.04 + i * 0.235, 0.75, 0.215, 0.12], facecolor="#1e293b")
        ax_k.set_xticks([]); ax_k.set_yticks([])
        for sp in ax_k.spines.values(): sp.set_color("#334155")
        ax_k.plot([0, 1], [0.98, 0.98], color=col, linewidth=3, transform=ax_k.transAxes)
        ax_k.text(0.08, 0.68, lbl, color="#94a3b8", fontsize=8.5, fontweight="bold", transform=ax_k.transAxes)
        ax_k.text(0.08, 0.24, val, color=col, fontsize=13.5 if i == 2 else 16.5, fontweight="bold", transform=ax_k.transAxes)

    ax_a = fig.add_axes([0.06, 0.12, 0.40, 0.54], facecolor="#1e293b")
    ba = ax_a.bar(["Control (PSA)\n23,524 users", "Treatment (Ad)\n564,577 users"], rates,
                  color=["#64748b", "#14b8a6"], width=0.5, yerr=yerr, capsize=8, error_kw={"ecolor": "#f8fafc", "elinewidth": 2})
    for b, r in zip(ba, rates):
        ax_a.text(b.get_x() + b.get_width()/2, r + 0.25, f"{r:.2f}%", ha="center", color="#f8fafc", fontsize=12, fontweight="bold")
    ax_a.set_title("Conversion Rate + 95% Wilson CI", color="#f8fafc", fontsize=11.5, fontweight="bold", loc="left", pad=8)
    ax_a.set_ylim(0, max(rates) * 1.42)
    ax_a.tick_params(colors="#cbd5e1"); ax_a.grid(axis="y", color="#334155", alpha=0.5)
    for sp in ax_a.spines.values(): sp.set_color("#334155")

    ax_b = fig.add_axes([0.53, 0.12, 0.42, 0.54], facecolor="#1e293b")
    ax_b.bar(x - w/2, by_day["psa"].values, width=w, color="#64748b", label="Control (PSA)")
    ax_b.bar(x + w/2, by_day["ad"].values, width=w, color="#38bdf8", label="Treatment (Ad)")
    ax_b.set_xticks(x); ax_b.set_xticklabels([d[:3] for d in DAY_ORDER])
    ax_b.set_title("Conversion Rate by Day of Week (%)", color="#f8fafc", fontsize=11.5, fontweight="bold", loc="left", pad=8)
    ax_b.tick_params(colors="#cbd5e1"); ax_b.grid(axis="y", color="#334155", alpha=0.5)
    ax_b.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#f8fafc")
    for sp in ax_b.spines.values(): sp.set_color("#334155")

    fig.savefig(CHARTS_DIR / "04_ab_executive_summary.png", dpi=150, facecolor="#0f172a")
    plt.close(fig)

    metrics = {
        "source": "Real Kaggle Marketing A/B Testing dataset (588,101 users)",
        "hygiene": {"raw_rows": raw_rows, "duplicate_users_removed": dups, "clean_users": n_total},
        "group_balance": {
            "n_ad": n_ad,
            "n_psa": n_psa,
            "ad_share_pct": round(n_ad / n_total * 100, 2),
            "psa_share_pct": round(n_psa / n_total * 100, 2),
            "vs_50_50_chi2": round(float(srm_50_stat), 2),
            "vs_50_50_p": float(f"{srm_50_p:.3e}"),
            "vs_96_4_chi2": round(float(srm_96_stat), 4),
            "vs_96_4_p": round(float(srm_96_p), 4),
            "vs_96_4_passed": bool(srm_96_p >= 0.05),
        },
        "conversion": {
            "x_ad": x_ad,
            "x_psa": x_psa,
            "rate_ad_pct": round(p_ad * 100, 3),
            "rate_psa_pct": round(p_psa * 100, 3),
            "abs_lift_pp": round(abs_lift * 100, 3),
            "rel_lift_pct": round(rel_lift_pct, 2),
            "ci_95_low_pp": round(ci_lo * 100, 3),
            "ci_95_high_pp": round(ci_hi * 100, 3),
            "incremental_per_100k": int(round(abs_lift * 100000)),
        },
        "tests": {
            "z_stat": round(float(z_stat), 3),
            "z_p_value": float(f"{z_p:.3e}"),
            "chi2_stat": round(float(chi2_stat), 3),
            "chi2_p_value": float(f"{chi2_p:.3e}"),
            "cohens_h": round(float(cohens_h), 4),
            "statistical_power_pct": round(float(power * 100), 2),
        },
        "total_ads_distribution": ads_stats,
        "by_day": by_day.round(3).to_dict(orient="index"),
        "by_hour": by_hour.round(3).to_dict(orient="index"),
        "by_ad_bucket": by_bucket.round(3).to_dict(orient="index"),
        "bucket_counts": bucket_counts.to_dict(orient="index"),
        "decision": "LAUNCH (WITH 96/4 HOLDOUT & SELECTION-BIAS CAVEAT)",
    }
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Save compact dashboard_data.json for GitHub Pages docs/index.html
    (ROOT / "outputs" / "dashboard_data.json").write_text(
        json.dumps({
            "metrics": metrics,
            "days": DAY_ORDER,
            "day_ad": [round(float(by_day.loc[d, "ad"]), 3) for d in DAY_ORDER],
            "day_psa": [round(float(by_day.loc[d, "psa"]), 3) for d in DAY_ORDER],
            "hours": [int(h) for h in by_hour.index],
            "hour_ad": [round(float(v), 3) for v in by_hour["ad"].values],
            "hour_psa": [round(float(v), 3) for v in by_hour["psa"].values],
            "buckets": [str(b) for b in by_bucket.index],
            "bucket_ad": [round(float(v), 3) for v in by_bucket["ad"].values],
            "bucket_psa": [round(float(v), 3) for v in by_bucket["psa"].values],
        }),
        encoding="utf-8",
    )
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
