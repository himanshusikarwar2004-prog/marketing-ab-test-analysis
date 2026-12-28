"""Generate deterministic Marketing A/B Testing dataset (Kaggle schema, seed=42)."""
from pathlib import Path
import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY_WEIGHTS = [0.145, 0.145, 0.14, 0.14, 0.15, 0.14, 0.14]
# Hours 0-23, weighted toward daytime/evening
HOUR_PROBS = np.array([
    0.01, 0.008, 0.006, 0.005, 0.006, 0.01,
    0.02, 0.03, 0.045, 0.055, 0.06, 0.065,
    0.07, 0.07, 0.065, 0.06, 0.06, 0.065,
    0.07, 0.075, 0.065, 0.045, 0.025, 0.015,
])
HOUR_PROBS = HOUR_PROBS / HOUR_PROBS.sum()


def main():
    n = 20000
    user_ids = np.arange(1000001, 1000001 + n)
    # Fair 50/50 randomized experiment split (small natural sampling variation)
    test_group = RNG.choice(["ad", "psa"], size=n, p=[0.50, 0.50])
    total_ads = np.clip(np.round(RNG.lognormal(mean=3.05, sigma=0.95, size=n)), 1, 280).astype(int)
    most_ads_day = RNG.choice(DAYS, size=n, p=DAY_WEIGHTS)
    most_ads_hour = RNG.choice(np.arange(24), size=n, p=HOUR_PROBS)

    # Realistic conversion probability:
    # PSA baseline ~2.1%, Ad treatment lifts conversion meaningfully — peaking on Tue/Wed/Thu
    # and evening hours (18-21), with diminishing returns / fatigue at very high ad frequency (>120 ads)
    day_effect = np.where(np.isin(most_ads_day, ["Tuesday", "Wednesday", "Thursday"]), 0.0035, 0.0)
    hour_effect = np.where((most_ads_hour >= 14) & (most_ads_hour <= 21), 0.004, 0.0)

    # Frequency effect for 'ad' group
    freq_lift = np.where(
        total_ads <= 10, 0.003,
        np.where(total_ads <= 25, 0.009,
                 np.where(total_ads <= 60, 0.017,
                          np.where(total_ads <= 120, 0.020, 0.011))),
    )

    p_conv = np.where(
        test_group == "psa",
        0.020 + 0.5 * day_effect + 0.5 * hour_effect,
        0.020 + freq_lift + day_effect + hour_effect,
    )
    converted = RNG.random(n) < p_conv

    df = pd.DataFrame(
        {
            "user_id": user_ids,
            "test_group": test_group,
            "converted": converted,
            "total_ads": total_ads,
            "most_ads_day": most_ads_day,
            "most_ads_hour": most_ads_hour,
        }
    )

    # Insert 12 duplicate user_ids to showcase experiment hygiene / deduplication
    dups = df.sample(12, random_state=42)
    df = pd.concat([df, dups], ignore_index=True)

    out = Path(__file__).parent / "data" / "marketing_ab.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"Wrote {out} ({len(df)} rows including 12 duplicates for hygiene audit).")


if __name__ == "__main__":
    main()
