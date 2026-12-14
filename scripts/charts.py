"""Four charts for the market outlook note (matplotlib, PNG in outputs/charts)."""
import pathlib
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "charts"
INK, MUTED, GRID = "#1f2933", "#6b7280", "#e5e7eb"
C = ["#2563eb", "#d97706", "#059669", "#7c3aed", "#dc2626", "#0891b2", "#9ca3af"]
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
                     "figure.dpi": 150, "savefig.bbox": "tight"})
SRC = "Source: ComReg Quarterly Key Data Report (data to Q3 2026); forecasts: author's models."


def qx(idx):
    return [pd.Period(q.replace("Q", "-Q"), freq="Q").to_timestamp(how="end") for q in idx]


def fan(ax, hist, f, scale, color, label):
    ax.plot(qx(hist.index), hist.values * scale, color=color, lw=2, label=f"{label} (actual)")
    ax.plot(qx(f.quarter), f.base * scale, color=color, lw=2, ls="--", label=f"{label} (base)")
    ax.fill_between(qx(f.quarter), f.low * scale, f.high * scale, color=color, alpha=0.15,
                    label="low-high scenario")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(ROOT / "data" / "clean" / "comreg_quarterly_wide.csv", index_col="quarter")
    fc = pd.read_csv(ROOT / "outputs" / "forecasts.csv")
    get = lambda s: fc[fc.series == s]

    # 1. Fixed broadband by technology (stacked, actuals)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    tech = ["bb_fttp", "bb_cable", "bb_vdsl", "bb_dsl", "bb_fwa", "bb_satellite"]
    names = ["FTTP", "Cable", "VDSL/FTTC", "DSL", "FWA", "Satellite"]
    d = df[tech].fillna(0) / 1e6
    ax.stackplot(qx(d.index), d.T.values, labels=names, colors=C[:6], alpha=0.9)
    ax.set_title("Fibre has replaced copper: fixed broadband lines by technology", loc="left", color=INK)
    ax.set_ylabel("Subscriber lines (m)")
    ax.legend(loc="upper left", ncol=3, frameon=False, fontsize=8)
    fig.text(0, -0.02, SRC + " FTTP not reported before 2016 Q3.", fontsize=7, color=MUTED)
    fig.savefig(OUT / "1_broadband_by_technology.png"); plt.close(fig)

    # 2. FTTP share: actual + base/low/high
    fig, ax = plt.subplots(figsize=(8, 4.2))
    fan(ax, df.fttp_share.dropna(), get("fttp_share"), 100, C[0], "FTTP share")
    ax.set_title("FTTP share of fixed broadband: base 91% by Q4 2029, S-curve view 77%", loc="left", color=INK)
    ax.set_ylabel("% of fixed broadband lines"); ax.set_ylim(0, 100)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.text(0, -0.02, SRC + " Base = damped Holt; low = logistic S-curve; high = 8-quarter drift.",
             fontsize=7, color=MUTED)
    fig.savefig(OUT / "2_fttp_share_forecast.png"); plt.close(fig)

    # 3. Subscriptions: mobile (ex MBB/M2M) and fixed broadband
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    fan(axes[0], df.mobile_subs_ex_mbb_m2m, get("mobile_subs_ex_mbb_m2m"), 1e-6, C[1], "Mobile")
    axes[0].set_title("Mobile subs ex. MBB & M2M (m)", loc="left", color=INK)
    fan(axes[1], df.bb_fixed_total, get("bb_fixed_total"), 1e-6, C[2], "Fixed BB")
    axes[1].set_title("Fixed broadband lines (m)", loc="left", color=INK)
    for a in axes:
        a.legend(frameon=False, fontsize=7, loc="upper left")
    fig.text(0, -0.02, SRC + " Mobile = drift; fixed BB = ARIMA (lowest backtest MAPE).",
             fontsize=7, color=MUTED)
    fig.savefig(OUT / "3_subscriptions_forecast.png"); plt.close(fig)

    # 4. Operator shares (mobile and fixed BB)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, ops, title in [
        (axes[0], [("mob_share_vodafone", "Vodafone"), ("mob_share_three", "Three"), ("mob_share_eir", "Eir")],
         "Mobile share (subs ex. MBB & M2M, %)"),
        (axes[1], [("bb_share_eir", "Eir"), ("bb_share_vodafone", "Vodafone"),
                   ("bb_share_virgin", "Virgin Media"), ("bb_share_sky", "Sky")],
         "Fixed broadband share (lines, %)")]:
        for i, (s, n) in enumerate(ops):
            h = df[s].dropna(); f = get(s)
            ax.plot(qx(h.index), h * 100, color=C[i], lw=1.8, label=n)
            ax.plot(qx(f.quarter), f.base * 100, color=C[i], lw=1.8, ls="--")
        ax.set_title(title, loc="left", color=INK)
        ax.legend(frameon=False, fontsize=8)
    fig.text(0, -0.02, SRC + " Dashed = base forecast to Q4 2029.", fontsize=7, color=MUTED)
    fig.savefig(OUT / "4_operator_shares.png"); plt.close(fig)
    print("charts written to", OUT)


if __name__ == "__main__":
    main()
