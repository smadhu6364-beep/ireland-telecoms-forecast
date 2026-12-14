"""Backtest candidate methods per series and forecast 2026 Q4 - 2029 Q4.

Methods (every series):
  naive        last value carried forward
  snaive       value from the same quarter last year
  drift        random walk with drift (average quarterly change over the last 8 quarters)
  holt_damped  ETS(A,Ad,N): additive damped trend (statsmodels)
  arima        ARIMA(p,1,q) with drift, p,q in {0,1,2}, chosen by AIC on the training window
Extra, series-specific:
  fixed broadband  driver: subs = households x (subs per household); households and
                   subs-per-household each projected with a damped Holt model
  FTTP share       logistic S-curve and Gompertz S-curve (least squares, ceiling <= 100%)

Backtest: rolling origin. Origins are the last 8 quarters' starting points
(train ends at T-8, T-7, ..., T-1), each forecasting up to 4 quarters ahead;
only forecasts that land on an actual observed quarter are scored.
Metrics: MAPE (%) and MAE (in the series' units) over all scored points, plus 1-step MAPE.
Winner per series = lowest MAPE (ties broken by MAE).
"""
import itertools
import json
import pathlib
import warnings

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import ExponentialSmoothing

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
H_BACKTEST, N_ORIGINS = 4, 8

SERIES = {
    "mobile_subs_ex_mbb_m2m": "Mobile subscriptions (ex. MBB & M2M)",
    "bb_fixed_total": "Fixed broadband subscriber lines",
    "fttp_share": "FTTP share of fixed broadband lines",
    "mob_share_vodafone": "Mobile share - Vodafone",
    "mob_share_three": "Mobile share - Three",
    "mob_share_eir": "Mobile share - Eir",
    "bb_share_eir": "Fixed BB share - Eir",
    "bb_share_vodafone": "Fixed BB share - Vodafone",
    "bb_share_virgin": "Fixed BB share - Virgin Media",
    "bb_share_sky": "Fixed BB share - Sky",
}


# ---------- generic methods: f(y: np.array, h) -> np.array of h forecasts ----------
def naive(y, h):
    return np.repeat(y[-1], h)


def snaive(y, h):
    return np.array([y[-4 + (i % 4)] for i in range(h)])


def drift(y, h, window=8):
    slope = (y[-1] - y[-1 - window]) / window
    return y[-1] + slope * np.arange(1, h + 1)


def holt_damped(y, h):
    m = ExponentialSmoothing(y, trend="add", damped_trend=True, initialization_method="estimated").fit()
    return m.forecast(h)


def arima(y, h):
    best = None
    for p, q in itertools.product(range(3), range(3)):
        try:
            m = ARIMA(y, order=(p, 1, q), trend="t").fit()
            if best is None or m.aic < best.aic:
                best = m
        except Exception:
            pass
    return best.forecast(h)


# ---------- S-curves for FTTP share (t = quarter index) ----------
def logistic(t, K, r, t0):
    return K / (1 + np.exp(-r * (t - t0)))


def gompertz(t, K, b, c):
    return K * np.exp(-b * np.exp(-c * t))


def _fit_curve(fn, y, p0, bounds):
    t = np.arange(len(y))
    params, _ = curve_fit(fn, t, y, p0=p0, bounds=bounds, maxfev=20000)
    return params


def logistic_fc(y, h, return_params=False):
    p = _fit_curve(logistic, y, [0.85, 0.15, len(y) * 0.7], ([y.max(), 0.01, -50], [1.0, 1.0, 200]))
    fc = logistic(np.arange(len(y), len(y) + h), *p)
    return (fc, p) if return_params else fc


def gompertz_fc(y, h):
    p = _fit_curve(gompertz, y, [0.85, 3.0, 0.08], ([y.max(), 0.01, 0.001], [1.0, 50, 1.0]))
    return gompertz(np.arange(len(y), len(y) + h), *p)


# ---------- driver model for fixed broadband ----------
def make_driver(households):
    def driver(y, h):
        n = len(y)
        hh = households[:n]
        ok = ~np.isnan(hh)
        hh_fc = holt_damped(hh[ok], h)
        pen = y[ok] / hh[ok]
        pen_fc = holt_damped(pen, h)
        return hh_fc * pen_fc
    return driver


GENERIC = {"naive": naive, "snaive": snaive, "drift": drift, "holt_damped": holt_damped, "arima": arima}


def methods_for(col, df):
    m = dict(GENERIC)
    if col == "fttp_share":
        m["logistic"] = logistic_fc
        m["gompertz"] = gompertz_fc
    if col == "bb_fixed_total":
        m["driver_per_household"] = make_driver(df["households_000"].to_numpy() * 1000)
    return m


def backtest(y, fn):
    T = len(y)
    rows = []
    for origin in range(T - N_ORIGINS, T):
        fc = fn(y[:origin], H_BACKTEST)
        for k in range(H_BACKTEST):
            if origin + k < T:
                a = y[origin + k]
                rows.append((origin, k + 1, a, fc[k]))
    r = pd.DataFrame(rows, columns=["origin", "h", "actual", "fc"])
    r["ae"] = (r.actual - r.fc).abs()
    r["ape"] = r.ae / r.actual.abs() * 100
    return r


def main():
    OUT.mkdir(exist_ok=True)
    df = pd.read_csv(ROOT / "data" / "clean" / "comreg_quarterly_wide.csv", index_col="quarter")
    last_q = pd.Period(df.index[-1].replace("Q", "-Q"), freq="Q")
    fq = pd.period_range(last_q + 1, "2029Q4", freq="Q")
    H = len(fq)

    metrics, fcs, errs = [], {}, {}
    for col, label in SERIES.items():
        s = df[col].dropna()
        y = s.to_numpy(dtype=float)
        if col == "bb_fixed_total":      # driver needs aligned households: use common window
            s = df[[col, "households_000"]].dropna()[col]
            y = s.to_numpy(dtype=float)
            sub = df.loc[s.index]
        else:
            sub = df.loc[s.index]
        for mname, fn in methods_for(col, sub).items():
            bt = backtest(y, fn)
            metrics.append(dict(series=col, label=label, method=mname,
                                MAPE=bt.ape.mean(), MAE=bt.ae.mean(),
                                MAPE_h1=bt[bt.h == 1].ape.mean(), n_points=len(bt),
                                train_start=s.index[0], last_actual=s.index[-1]))
            errs[(col, mname)] = bt
            fcs[(col, mname)] = np.asarray(fn(y, H), dtype=float)

    m = pd.DataFrame(metrics)
    m["rank"] = m.sort_values(["MAPE", "MAE"]).groupby("series").cumcount() + 1
    m = m.sort_values(["series", "rank"])
    m.to_csv(OUT / "backtest_metrics.csv", index=False)
    best = m[m["rank"] == 1].set_index("series")

    # Scenario bands: low/high = base -/+ k-step error band. Band at horizon h
    # = 1-step RMSE (in % of level) of the chosen method x sqrt(h), x1.28 (~80% normal interval).
    # FTTP share uses explicit S-curve ceiling scenarios instead (see below).
    out = []
    params = {}
    for col in SERIES:
        meth = best.loc[col, "method"]
        base = fcs[(col, meth)]
        bt = errs[(col, meth)]
        h1 = bt[bt.h == 1]
        rmse_pct = float(np.sqrt(((h1.actual - h1.fc) / h1.actual).pow(2).mean()))
        band = 1.28 * rmse_pct * np.sqrt(np.arange(1, H + 1))
        params[col] = dict(method=meth, rmse_pct_h1=rmse_pct)
        for i, q in enumerate(fq):
            out.append(dict(series=col, quarter=str(q), method=meth,
                            low=base[i] * (1 - band[i]), base=base[i], high=base[i] * (1 + band[i])))
    fc = pd.DataFrame(out)

    # FTTP: always also keep the fitted logistic, with ceiling scenarios, for the Excel model
    y = df["fttp_share"].dropna().to_numpy()
    _, (K, r, t0) = logistic_fc(y, H, return_params=True)
    params["fttp_logistic"] = dict(K=K, r=r, t0=t0, t_last=len(y) - 1,
                                   first_quarter=str(df["fttp_share"].dropna().index[0]))
    # Long-horizon check for FTTP share: the 2029 forecast is 13 quarters out, so a
    # 4-quarter backtest can favour straight-line methods that overshoot later.
    # Origins T-20..T-9, each forecasting 8 quarters ahead, scored on h=5..8 only.
    long_rows = []
    T = len(y)
    for mname, fn in methods_for("fttp_share", df).items():
        for origin in range(T - 20, T - 8 + 1):
            f = fn(y[:origin], 8)
            for k in range(4, 8):
                long_rows.append((mname, origin, k + 1, y[origin + k], f[k]))
    lr = pd.DataFrame(long_rows, columns=["method", "origin", "h", "actual", "fc"])
    lr["ape"] = (lr.actual - lr.fc).abs() / lr.actual * 100
    lr["signed_err_pp"] = (lr.fc - lr.actual) * 100
    long_tbl = lr.groupby("method").agg(MAPE_h5_8=("ape", "mean"),
                                         bias_pp=("signed_err_pp", "mean"),
                                         n_points=("ape", "size")).sort_values("MAPE_h5_8")
    long_tbl.to_csv(OUT / "backtest_fttp_long_horizon.csv")
    print("\nFTTP share, 5-8 quarter-ahead backtest:\n", long_tbl.round(3))

    # FTTP share scenarios come from model disagreement, not a symmetric band:
    #   base = damped Holt (best 5-8q MAPE; within 0.03pp MAPE of drift at 1-4q)
    #   low  = logistic S-curve (fitted ceiling K; saturation view)
    #   high = drift (straight line of the last 8 quarters), capped at 100%
    mask = fc.series == "fttp_share"
    fc.loc[mask, "method"] = "holt_damped (low=logistic, high=drift)"
    fc.loc[mask, "base"] = fcs[("fttp_share", "holt_damped")]
    fc.loc[mask, "low"] = logistic(np.arange(T, T + H), K, r, t0)
    fc.loc[mask, "high"] = np.minimum(fcs[("fttp_share", "drift")], 1.0)
    params["fttp_share"]["method_used"] = "holt_damped"
    fc.to_csv(OUT / "forecasts.csv", index=False)

    # all-method forecasts too (for transparency / charts)
    allf = pd.DataFrame([dict(series=c, method=mm, quarter=str(q), value=v[i])
                         for (c, mm), v in fcs.items() for i, q in enumerate(fq)])
    allf.to_csv(OUT / "forecasts_all_methods.csv", index=False)
    (OUT / "model_params.json").write_text(json.dumps(params, indent=2, default=float))

    pd.set_option("display.width", 200)
    print(m[["series", "method", "MAPE", "MAE", "MAPE_h1", "n_points", "rank"]].round(4).to_string(index=False))
    print(json.dumps(params, indent=1, default=float))
    print(fc[fc.quarter.isin(["2026Q4", "2027Q4", "2029Q4"])].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
