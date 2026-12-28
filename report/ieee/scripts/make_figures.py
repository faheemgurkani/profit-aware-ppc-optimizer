"""Figures for the IEEE version of the report, drawn from the frozen result tables."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[3]
T = ROOT / "reports" / "tables"
OUT = Path(__file__).resolve().parents[1] / "figures"
OUT.mkdir(exist_ok=True)
OI = {"black": "#000000", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73",
      "yellow": "#F0E442", "blue": "#0072B2", "vermil": "#D55E00", "purple": "#CC79A7"}
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.labelsize": 7.5,
                     "legend.fontsize": 6.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "axes.linewidth": 0.6, "pdf.fonttype": 42})

# Fig. 1: interval coverage of the true conversion rate by history bucket
cov = pd.read_csv(T / "forecast_interval_coverage.csv").set_index("history_bucket")
order = ["h<5", "h5-19", "h20-49", "h50+", "all"]
labels = ["<5", "5-19", "20-49", "50+", "All"]
cov = cov.loc[order]
fig, ax = plt.subplots(figsize=(3.4, 2.3))
x = np.arange(len(order))
ax.axhline(80, color="0.45", lw=0.8, ls=(0, (4, 2)), zorder=1)
ax.text(1.01, 80, "nominal\n80%", transform=matplotlib.transforms.blended_transform_factory(ax.transAxes, ax.transData),
        ha="left", va="center", fontsize=6.3, color="0.3", clip_on=False)
series = [("engine_cov_theta", "Engine interval (re-centred)", OI["blue"], "o", "-", True),
          ("beta_cov_theta", "EB posterior interval", OI["vermil"], "s", "--", False),
          ("conformal_cov_observed", "Split conformal (observed rate)", OI["green"], "^", ":", True)]
for col, lab, c, m, ls, filled in series:
    v = cov[col].to_numpy() * 100
    kw = dict(color=c, marker=m, ms=4.5, mfc=c if filled else "white", mec=c, mew=1.0, zorder=3)
    ax.plot(x[:-1], v[:-1], ls=ls, lw=1.1, label=lab, **kw)
    ax.plot(x[-1:], v[-1:], ls="none", **kw)
ax.axvline(3.5, color="0.8", lw=0.6)
ax.set_xticks(x, labels)
ax.set_xlabel("Clicks in the 8-week history")
ax.set_ylabel("Coverage (%)")
ax.set_ylim(60, 92)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), frameon=False, ncol=2, handlelength=2.6, columnspacing=1.0)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(pad=0.3)
fig.savefig(OUT / "coverage.pdf", bbox_inches="tight", pad_inches=0.02)

# Fig. 2: confirmation runs, true profit against wrong actions
rep = pd.read_csv(T / "engine_v2_confirm_base_by_rep.csv")
rng = np.random.default_rng(0)
def boot(v, n=10000):
    v = np.asarray(v, float)
    m = rng.choice(v, size=(n, v.size), replace=True).mean(1)
    return np.percentile(m, [2.5, 97.5])
show = [("full", "Original engine", OI["sky"], "o", True),
        ("full_asym", "Asymmetric gate (post hoc)", OI["orange"], "D", False),
        ("v2", "v2 (early raises)", OI["purple"], "v", True),
        ("v2_safe", "v2_safe (proposed)", OI["blue"], "o", True),
        ("v2_safe_norel", "v2_safe without relevance", OI["blue"], "o", False),
        ("no_uncertainty", "No uncertainty gates", OI["vermil"], "s", False),
        ("acos_only", "ACOS-only rule", OI["black"], "x", True),
        ("fixed_rule", "Fixed click rule", OI["black"], "p", False),
        ("oracle", "Oracle (true rate)", OI["green"], "*", True)]
fig, ax = plt.subplots(figsize=(3.4, 2.75))
for key, lab, c, m, filled in show:
    g = rep[rep.policy == key]
    y, w = g.true_profit.mean(), g.wrong_actions.mean()
    lo, hi = boot(g.true_profit)
    ax.errorbar(w, y, yerr=[[y - lo], [hi - y]], fmt="none", ecolor=c, elinewidth=0.9, capsize=2, zorder=2)
    ms = 7 if m == "*" else 5
    ax.plot(w, y, ls="none", marker=m, ms=ms, color=c, mfc=c if filled else "white", mec=c, mew=1.1,
            label=lab, zorder=3)
ax.set_xscale("log")
ax.set_xlabel("Wrong actions per run (log scale)")
ax.set_ylabel("True profit per run (\\$)")
ax.set_xlim(55, 2200)
ax.set_ylim(400, 2600)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.27), frameon=False, ncol=2, handlelength=1.4,
          columnspacing=1.0)
fig.tight_layout(pad=0.3)
fig.savefig(OUT / "confirm_profit_wrong.pdf", bbox_inches="tight", pad_inches=0.02)

# derived numbers quoted in the text
a = rep[rep.policy == "v2_safe"].set_index("replication")
b = rep[rep.policy == "full_asym"].set_index("replication")
print("v2_safe fewer wrong actions than full_asym in", int((a.wrong_actions < b.wrong_actions).sum()), "of", len(a))
print("v2_safe violations total", a.constraint_violations.sum())
for key, *_ in show:
    g = rep[rep.policy == key]; print(key, round(g.true_profit.mean(), 1), boot(g.true_profit).round(0), round(g.wrong_actions.mean(), 2))
