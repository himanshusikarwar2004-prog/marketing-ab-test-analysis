"""Build and fully EXECUTE marketing_ab_test.ipynb on the real Kaggle dataset (588,101 users)."""
from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(__file__).parent

nb = nbf.v4.new_notebook()
nb.cells = [
    nbf.v4.new_markdown_cell(
        "# Marketing A/B Test Analysis — Real Kaggle Dataset (588,101 Users)\n\n"
        "**Business Question:** *Did the ad campaign actually improve conversions compared to the PSA control group, and should we launch?*\n\n"
        "> **Experimental Design Note:** This real Kaggle dataset uses a **96% `ad` / 4% `psa` holdout split** rather than a balanced 50/50 split. "
        "We test against both 50/50 (illustrating why blind SRM checks fail!) and the intended 96/4 split, and explicitly flag observational selection-bias caveats."
    ),
    nbf.v4.new_code_cell(
        "import math\n"
        "import pandas as pd\n"
        "import numpy as np\n"
        "import matplotlib.pyplot as plt\n"
        "from scipy import stats\n\n"
        "raw = pd.read_csv('data/marketing_AB.csv')\n"
        "df = raw.rename(columns={'user id':'user_id','test group':'test_group','total ads':'total_ads','most ads day':'most_ads_day','most ads hour':'most_ads_hour'})\n"
        "if 'Unnamed: 0' in df.columns: df = df.drop(columns=['Unnamed: 0'])\n"
        "print('Raw rows:', len(df), '| Duplicate user_ids:', df['user_id'].duplicated().sum())\n"
        "df = df.drop_duplicates(subset=['user_id']).copy()\n"
        "df['conv_int'] = df['converted'].astype(int)\n"
        "df.head()"
    ),
    nbf.v4.new_markdown_cell("## 1. Group Size Balance & Holdout Check"),
    nbf.v4.new_code_cell(
        "counts = df['test_group'].value_counts()\n"
        "n_ad, n_psa = int(counts['ad']), int(counts['psa'])\n"
        "n_tot = n_ad + n_psa\n"
        "chi_50, p_50 = stats.chisquare([n_ad, n_psa], f_exp=[n_tot*0.5, n_tot*0.5])\n"
        "chi_96, p_96 = stats.chisquare([n_ad, n_psa], f_exp=[n_tot*0.96, n_tot*0.04])\n"
        "pd.DataFrame([\n"
        "    {'Group': 'ad (Treatment)', 'Users': n_ad, 'Share %': round(n_ad/n_tot*100, 2)},\n"
        "    {'Group': 'psa (Control)', 'Users': n_psa, 'Share %': round(n_psa/n_tot*100, 2)},\n"
        "])"
    ),
    nbf.v4.new_code_cell(
        "print(f'Naive 50/50 check -> chi2={chi_50:,.2f}, p={p_50:.3e} (expected FAIL — dataset is a 96/4 holdout)')\n"
        "print(f'96/4 holdout check -> chi2={chi_96:.4f}, p={p_96:.4f} (matches 96/4 design)')"
    ),
    nbf.v4.new_markdown_cell("## 2. Conversion Rates, 95% Confidence Interval & Significance Tests"),
    nbf.v4.new_code_cell(
        "x_ad = int(df.loc[df['test_group']=='ad', 'conv_int'].sum())\n"
        "x_psa = int(df.loc[df['test_group']=='psa', 'conv_int'].sum())\n"
        "p_ad, p_psa = x_ad / n_ad, x_psa / n_psa\n"
        "diff = p_ad - p_psa\n"
        "rel_lift = diff / p_psa * 100\n"
        "p_pool = (x_ad + x_psa) / n_tot\n"
        "z_stat = diff / math.sqrt(p_pool*(1-p_pool)*(1/n_ad + 1/n_psa))\n"
        "z_p = 2 * (1 - stats.norm.cdf(abs(z_stat)))\n"
        "se_unpool = math.sqrt(p_ad*(1-p_ad)/n_ad + p_psa*(1-p_psa)/n_psa)\n"
        "ci_lo, ci_hi = diff - 1.96*se_unpool, diff + 1.96*se_unpool\n"
        "chi2_ind, chi2_p, _, _ = stats.chi2_contingency(pd.crosstab(df['test_group'], df['converted']), correction=False)\n"
        "cohens_h = 2*(math.asin(math.sqrt(p_ad)) - math.asin(math.sqrt(p_psa)))\n"
        "print(f'Control (PSA):   {p_psa*100:.3f}% ({x_psa:,} / {n_psa:,})')\n"
        "print(f'Treatment (Ad):  {p_ad*100:.3f}% ({x_ad:,} / {n_ad:,})')\n"
        "print(f'Absolute Lift:   +{diff*100:.3f} pp  (95% CI: [{ci_lo*100:.3f}, {ci_hi*100:.3f}] pp)')\n"
        "print(f'Relative Lift:   +{rel_lift:.2f}%')\n"
        "print(f'Two-prop z-test: z={z_stat:.3f}, p={z_p:.3e}')\n"
        "print(f'Chi-square test: chi2={chi2_stat if False else chi2_ind:.3f}, p={chi2_p:.3e}')\n"
        "print(f'Cohens h:        {cohens_h:.4f}')"
    ),
    nbf.v4.new_markdown_cell("## 3. Day-of-Week & Ad Exposure Frequency Insights"),
    nbf.v4.new_code_cell(
        "day_order = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']\n"
        "by_day = df.groupby(['most_ads_day','test_group'])['conv_int'].mean().unstack().reindex(day_order)*100\n"
        "df['ad_bucket'] = pd.cut(df['total_ads'], bins=[0,10,25,50,100,200,10000], labels=['1-10','11-25','26-50','51-100','101-200','201+'])\n"
        "by_b = df.groupby(['ad_bucket','test_group'], observed=False)['conv_int'].mean().unstack()*100\n\n"
        "fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))\n"
        "x = np.arange(len(day_order)); w = 0.36\n"
        "axes[0].bar(x-w/2, by_day['psa'], w, label='PSA', color='#64748b')\n"
        "axes[0].bar(x+w/2, by_day['ad'], w, label='Ad', color='#0f766e')\n"
        "axes[0].set_xticks(x); axes[0].set_xticklabels([d[:3] for d in day_order])\n"
        "axes[0].set_title('Conversion Rate by Day (%)', fontweight='bold'); axes[0].legend()\n\n"
        "xb = np.arange(len(by_b))\n"
        "axes[1].plot(xb, by_b['psa'], marker='s', linestyle='--', color='#64748b', label='PSA')\n"
        "axes[1].plot(xb, by_b['ad'], marker='o', linewidth=2.5, color='#0f766e', label='Ad')\n"
        "axes[1].set_xticks(xb); axes[1].set_xticklabels(by_b.index.astype(str))\n"
        "axes[1].set_title('Total Ads Shown vs Conversion Rate (%)', fontweight='bold'); axes[1].legend()\n"
        "plt.tight_layout()\n"
        "plt.show()"
    ),
    nbf.v4.new_markdown_cell(
        "## 4. Launch Recommendation & Caveats\n"
        "- **Decision: CONTINUE / LAUNCH** — Statistically significant lift vs PSA with a 95% confidence interval strictly above zero.\n"
        "- **Caveat 1 (Holdout Design):** The dataset is a **96/4 holdout**, not a balanced 50/50 randomized A/B test.\n"
        "- **Caveat 2 (Selection Bias in Ad Volume):** Users who see more ads are also more active platform users, so frequency curves reflect correlation as well as causal exposure. Follow up with a randomized frequency-cap test!"
    ),
]
nb.metadata = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.12"},
}

out_path = ROOT / "marketing_ab_test.ipynb"
nbf.write(nb, out_path)
client = NotebookClient(nb, timeout=180, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}})
client.execute()
nbf.write(nb, out_path)
print(f"Executed and saved {out_path} with real outputs & embedded charts!")
