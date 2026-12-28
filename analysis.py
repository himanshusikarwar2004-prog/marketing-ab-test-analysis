"""End-to-end Marketing A/B Test Statistical Analysis & Executive Charts.

Covers:
1. Data hygiene & deduplication check
2. Group size balance & Sample Ratio Mismatch (SRM) chi-square test
3. Conversion rates, absolute & relative lift, incremental conversions per 100k users
4. Two-proportion z-test, Chi-square test, 95% CI, Cohen's h, post-hoc Statistical Power
5. Day-of-week, hour-of-day, and ad-exposure frequency segmentation
6. Publication-quality visuals + executive decision scorecard PNG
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
DATA_PATH = ROOT / "data" / "marketing_ab.csv"
CHARTS_DIR = ROOT / "outputs" / "charts"
METRICS_PATH = ROOT / "outputs" / "summary_metrics.json"

sns.set_theme(style="whitegrid", context="notebook")
DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def proportion_ci_wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    p = k / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    half = z * math.sqrt((p * (1 - p) + z**2 / (4 * n)) / n) / denom
    return center - half, center + half


def main():
    raw = pd.read_csv(DATA_PATH)
    dup_count = int(raw.duplicated(subset=["user_id"]).sum())
    df = raw.drop_duplicates(subset=["user_id"], keep="first").copy()
    df["conv_int"] = df["converted"].astype(int)

    # 1. Group Sizes & SRM Check (50/50 expected split)
    n_ad = int((df["test_group"] == "ad").sum())
    n_psa = int((df["test_group"] == "psa").sum())
    n_total = n_ad + n_psa
    srm_stat, srm_p = stats.chisquare([n_ad, n_psa], f_exp=[n_total / 2, n_total / 2])
    srm_passed = bool(srm_p >= 0.05)

    # 2. Conversion Rates & Lift
    x_ad = int(df.loc[df["test_group"] == "ad", "conv_int"].sum())
    x_psa = int(df.loc[df["test_group"] == "psa", "conv_int"].sum())
    p_ad = x_ad / n_ad
    p_psa = x_psa / n_psa
    abs_lift = p_ad - p_psa
    rel_lift_pct = (abs_lift / p_psa) * 100.0

    # 3. Two-Proportion Z-Test (pooled)
    p_pool = (x_ad + x_psa) / n_total
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n_ad + 1 / n_psa))
    z_stat = abs_lift / se_pool
    z_p_two = 2 * (1 - stats.norm.cdf(abs(z_stat)))

    # 95% CI for difference in proportions (unpooled / Wald)
    se_unpool = math.sqrt(p_ad * (1 - p_ad) / n_ad + p_psa * (1 - p_psa) / n_psa)
    ci_low = abs_lift - 1.959964 * se_unpool
    ci_high = abs_lift + 1.959964 * se_unpool

    # Chi-Square Independence Test
    ct = pd.crosstab(df["test_group"], df["converted"])
    chi2_stat, chi2_p, _, _ = stats.chi2_contingency(ct, correction=False)

    # Cohen's h effect size & Post-hoc Power (alpha=0.05, two-sided)
    cohens_h = 2 * (math.asin(math.sqrt(p_ad)) - math.asin(math.sqrt(p_psa)))
    z_alpha = stats.norm.ppf(0.975)
    power = 1 - stats.norm.cdf(z_alpha - abs(abs_lift) / se_unpool) + stats.norm.cdf(-z_alpha - abs(abs_lift) / se_unpool)

    # Wilson 95% CIs for each group
    ad_lo, ad_hi = proportion_ci_wilson(x_ad, n_ad)
    psa_lo, psa_hi = proportion_ci_wilson(x_psa, n_psa)

    # 4. Segmentation
    by_day = (
        df.groupby(["most_ads_day", "test_group"])["conv_int"]
        .mean().unstack().reindex(DAY_ORDER) * 100
    )
    by_day["lift_pp"] = by_day["ad"] - by_day["psa"]

    by_hour = (
        df.groupby(["most_ads_hour", "test_group"])["conv_int"]
        .mean().unstack() * 100
    )

    df["ad_bucket"] = pd.cut(
        df["total_ads"],
        bins=[0, 10, 25, 60, 120, 300],
        labels=["1-10", "11-25", "26-60", "61-120", "121+"],
    )
    by_bucket = (
        df.groupby(["ad_bucket", "test_group"], observed=False)["conv_int"]
        .mean().unstack() * 100
    )
    by_bucket["lift_pp"] = by_bucket["ad"] - by_bucket["psa"]

    # Recommendation logic
    decision = "LAUNCH" if (srm_passed and z_p_two < 0.05 and abs_lift > 0) else "DO NOT LAUNCH"

    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    # Chart 1: Conversion Rate Comparison + 95% CI
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    groups = ["Control (PSA)", "Treatment (Ad)"]
    rates = [p_psa * 100, p_ad * 100]
    yerr = [
        [(p_psa - psa_lo) * 100, (p_ad - ad_lo) * 100],
        [(psa_hi - p_psa) * 100, (ad_hi - p_ad) * 100],
    ]
    bars = ax.bar(groups, rates, color=["#64748b", "#0f766e"], width=0.52, yerr=yerr, capsize=8, error_kw={"elinewidth": 2})
    for b, r, n_g, x_g in zip(bars, rates, [n_psa, n_ad], [x_psa, x_ad]):
        ax.text(
            b.get_x() + b.get_width() / 2,
            r + 0.35,
            f"{r:.2f}%\n({x_g:,} / {n_g:,})",
            ha="center", va="bottom", fontweight="bold", fontsize=10.5,
        )
    ax.set_title(
        f"Campaign Conversion Rate with 95% CI  |  Lift: +{abs_lift*100:.2f} pp (+{rel_lift_pct:.1f}%)",
        fontsize=12, fontweight="bold", pad=12,
    )
    ax.set_ylabel("Conversion Rate (%)")
    ax.set_ylim(0, max(rates) * 1.38)
    ax.grid(axis="y", alpha=0.4)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "01_conversion_lift_ci.png", dpi=150)
    plt.close(fig)

    # Chart 2: Day of Week & Hour of Day
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0))
    x = np.arange(len(DAY_ORDER))
    w = 0.36
    axes[0].bar(x - w/2, by_day["psa"].values, width=w, color="#64748b", label="Control (PSA)")
    axes[0].bar(x + w/2, by_day["ad"].values, width=w, color="#0f766e", label="Treatment (Ad)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([d[:3] for d in DAY_ORDER])
    axes[0].set_title("Conversion Rate by Day of Week", fontweight="bold")
    axes[0].set_ylabel("Conversion Rate (%)")
    axes[0].legend()

    axes[1].plot(by_hour.index, by_hour["psa"].values, color="#64748b", linewidth=2.0, linestyle="--", label="Control (PSA)")
    axes[1].plot(by_hour.index, by_hour["ad"].values, color="#0f766e", linewidth=2.4, marker="o", markersize=4, label="Treatment (Ad)")
    axes[1].set_title("Conversion Rate by Peak Hour of Day", fontweight="bold")
    axes[1].set_xlabel("Hour of Day (0–23)")
    axes[1].set_ylabel("Conversion Rate (%)")
    axes[1].legend()
    axes[1].set_xticks(range(0, 24, 3))

    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "02_day_hour_conversion.png", dpi=150)
    plt.close(fig)

    # Chart 3: Ad Exposure Frequency vs Conversion Rate (Ad Fatigue Curve!)
    fig, ax = plt.subplots(figsize=(9, 5))
    xb = np.arange(len(by_bucket.index))
    ax.plot(xb, by_bucket["psa"].values, marker="s", linewidth=2.2, linestyle="--", color="#64748b", label="Control (PSA)")
    ax.plot(xb, by_bucket["ad"].values, marker="o", linewidth=2.8, markersize=8, color="#0f766e", label="Treatment (Ad)")
    for i, val in enumerate(by_bucket["ad"].values):
        ax.text(i, val + 0.16, f"{val:.2f}%", ha="center", fontweight="bold", color="#0f766e", fontsize=9.5)
    ax.set_xticks(xb)
    ax.set_xticklabels(by_bucket.index.astype(str))
    ax.set_title("Ad Exposure Frequency vs Conversion Rate (Optimal Cap: 26–120 Ads)", fontweight="bold")
    ax.set_xlabel("Total Ads Shown to User")
    ax.set_ylabel("Conversion Rate (%)")
    ax.set_ylim(0, by_bucket["ad"].max() * 1.28)
    ax.legend()
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "03_ad_frequency_curve.png", dpi=150)
    plt.close(fig)

    # Chart 4: Executive Decision Scorecard PNG
    fig = plt.figure(figsize=(14, 7.6), facecolor="#0f172a")
    fig.suptitle("MARKETING A/B TEST — EXECUTIVE DECISION SCORECARD", color="#f8fafc", fontsize=17, fontweight="bold", y=0.955)
    fig.text(
        0.5, 0.912,
        f"Recommendation: {decision} CAMPAIGN  |  SRM Check: {'PASS' if srm_passed else 'FAIL'}  |  Clean Users: {n_total:,}",
        color="#34d399" if decision == "LAUNCH" else "#f87171", fontsize=11.5, fontweight="bold", ha="center",
    )

    kpis = [
        ("CONTROL (PSA) CONV.", f"{p_psa*100:.2f}%", "#94a3b8"),
        ("TREATMENT (AD) CONV.", f"{p_ad*100:.2f}%", "#38bdf8"),
        ("ABSOLUTE / REL LIFT", f"+{abs_lift*100:.2f} pp (+{rel_lift_pct:.1f}%)", "#34d399"),
        ("P-VALUE (2-PROP Z)", f"{z_p_two:.2e}", "#a78bfa"),
    ]
    for i, (lbl, val, col) in enumerate(kpis):
        ax_k = fig.add_axes([0.04 + i * 0.235, 0.75, 0.215, 0.12], facecolor="#1e293b")
        ax_k.set_xticks([]); ax_k.set_yticks([])
        for sp in ax_k.spines.values(): sp.set_color("#334155")
        ax_k.plot([0, 1], [0.98, 0.98], color=col, linewidth=3, transform=ax_k.transAxes)
        ax_k.text(0.08, 0.68, lbl, color="#94a3b8", fontsize=8.5, fontweight="bold", transform=ax_k.transAxes)
        ax_k.text(0.08, 0.24, val, color=col, fontsize=13.5 if i == 2 else 16.5, fontweight="bold", transform=ax_k.transAxes)

    # Panel A: Group Bar with CI
    ax_a = fig.add_axes([0.06, 0.12, 0.40, 0.54], facecolor="#1e293b")
    ba = ax_a.bar(["Control\n(PSA)", "Treatment\n(Ad)"], rates, color=["#64748b", "#14b8a6"], width=0.5,
                  yerr=yerr, capsize=8, error_kw={"ecolor": "#f8fafc", "elinewidth": 2})
    for b, r in zip(ba, rates):
        ax_a.text(b.get_x() + b.get_width()/2, r + 0.35, f"{r:.2f}%", ha="center", color="#f8fafc", fontsize=12, fontweight="bold")
    ax_a.set_title("Conversion Rate + 95% Wilson CI", color="#f8fafc", fontsize=11.5, fontweight="bold", loc="left", pad=8)
    ax_a.set_ylim(0, max(rates) * 1.38)
    ax_a.tick_params(colors="#cbd5e1")
    ax_a.grid(axis="y", color="#334155", alpha=0.5)
    for sp in ax_a.spines.values(): sp.set_color("#334155")

    # Panel B: Ad Frequency Lift Curve
    ax_b = fig.add_axes([0.53, 0.12, 0.42, 0.54], facecolor="#1e293b")
    ax_b.plot(xb, by_bucket["psa"].values, marker="s", linestyle="--", color="#94a3b8", linewidth=2, label="Control (PSA)")
    ax_b.plot(xb, by_bucket["ad"].values, marker="o", color="#38bdf8", linewidth=2.8, markersize=8, label="Treatment (Ad)")
    for i, val in enumerate(by_bucket["ad"].values):
        ax_b.text(i, val + 0.2, f"{val:.2f}%", ha="center", color="#f8fafc", fontsize=9, fontweight="bold")
    ax_b.set_xticks(xb)
    ax_b.set_xticklabels(by_bucket.index.astype(str))
    ax_b.set_title("Ad Frequency Bucket vs Conversion Rate (%)", color="#f8fafc", fontsize=11.5, fontweight="bold", loc="left", pad=8)
    ax_b.set_xlabel("Total Ads Shown", color="#cbd5e1")
    ax_b.set_ylim(0, by_bucket["ad"].max() * 1.28)
    ax_b.tick_params(colors="#cbd5e1")
    ax_b.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#f8fafc")
    ax_b.grid(axis="y", color="#334155", alpha=0.5)
    for sp in ax_b.spines.values(): sp.set_color("#334155")

    fig.savefig(CHARTS_DIR / "04_ab_executive_summary.png", dpi=150, facecolor="#0f172a")
    plt.close(fig)

    metrics = {
        "hygiene": {
            "raw_rows": int(len(raw)),
            "duplicate_users_removed": dup_count,
            "clean_users": n_total,
        },
        "srm_check": {
            "n_ad": n_ad,
            "n_psa": n_psa,
            "ad_share_pct": round(n_ad / n_total * 100, 2),
            "psa_share_pct": round(n_psa / n_total * 100, 2),
            "chi2": round(float(srm_stat), 4),
            "p_value": round(float(srm_p), 4),
            "passed": srm_passed,
        },
        "conversion": {
            "x_ad": x_ad,
            "x_psa": x_psa,
            "rate_ad_pct": round(p_ad * 100, 3),
            "rate_psa_pct": round(p_psa * 100, 3),
            "abs_lift_pp": round(abs_lift * 100, 3),
            "rel_lift_pct": round(rel_lift_pct, 2),
            "ci_95_low_pp": round(ci_low * 100, 3),
            "ci_95_high_pp": round(ci_high * 100, 3),
            "incremental_per_100k": int(round(abs_lift * 100000)),
        },
        "tests": {
            "z_stat": round(float(z_stat), 3),
            "z_p_value": float(f"{z_p_two:.3e}"),
            "chi2_stat": round(float(chi2_stat), 3),
            "chi2_p_value": float(f"{chi2_p:.3e}"),
            "cohens_h": round(float(cohens_h), 4),
            "statistical_power_pct": round(float(power * 100), 2),
        },
        "by_ad_bucket": by_bucket.round(2).to_dict(orient="index"),
        "by_day": by_day.round(2).to_dict(orient="index"),
        "decision": decision,
    }
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
