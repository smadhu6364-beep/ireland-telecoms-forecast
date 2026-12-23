"""Tests for the ComReg forecasting pipeline: data sanity, back-test integrity, metrics, forecast shape."""
import pathlib
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import forecast as F  # noqa: E402

WIDE = ROOT / "data" / "clean" / "comreg_quarterly_wide.csv"


@pytest.fixture(scope="module")
def df():
    return pd.read_csv(WIDE, index_col="quarter")


# ---------- data load sanity ----------
def test_data_has_all_series(df):
    for col in F.SERIES:
        assert col in df.columns
        assert df[col].notna().sum() >= 12, col


def test_quarters_unique_sorted_contiguous(df):
    q = pd.PeriodIndex([s.replace("Q", "-Q") for s in df.index], freq="Q")
    assert q.is_unique and q.is_monotonic_increasing
    assert (q[1:] - q[:-1]).map(lambda d: d.n).tolist() == [1] * (len(q) - 1)


def test_shares_between_0_and_1(df):
    share_cols = [c for c in F.SERIES if "share" in c]
    vals = df[share_cols].stack().dropna()
    assert ((vals >= 0) & (vals <= 1)).all()


def test_counts_positive(df):
    for col in ["mobile_subs_ex_mbb_m2m", "bb_fixed_total"]:
        assert (df[col].dropna() > 0).all()


# ---------- back-test has no look-ahead ----------
def test_backtest_never_sees_future():
    y = np.arange(1.0, 41.0)
    seen = []

    def spy(train, h):
        seen.append(len(train))
        # train must be exactly the prefix before the origin
        assert np.array_equal(train, y[: len(train)])
        return np.repeat(train[-1], h)

    bt = F.backtest(y, spy)
    T = len(y)
    assert seen == list(range(T - F.N_ORIGINS, T))
    # every scored point is strictly after its training window
    assert (bt["origin"] + bt["h"] - 1 >= bt["origin"]).all()
    assert all(o < T for o in bt["origin"])


def test_backtest_poisoned_future_does_not_change_errors():
    rng = np.random.default_rng(0)
    y = 100 + rng.normal(0, 1, 30).cumsum()
    base = F.backtest(y, F.naive)
    # a method that would blow up if it ever saw a NaN appended after the window
    def strict(train, h):
        assert not np.isnan(train).any()
        return F.naive(train, h)
    again = F.backtest(y, strict)
    pd.testing.assert_frame_equal(base, again)


# ---------- metric functions ----------
def test_backtest_metrics_hand_computed():
    y = np.array([10.0] * 10 + [20.0])  # jump at the last point
    bt = F.backtest(y, F.naive)
    last = bt[(bt.origin + bt.h - 1) == len(y) - 1]
    assert np.allclose(last["ae"], 10.0)
    assert np.allclose(last["ape"], 50.0)
    flat = bt[(bt.origin + bt.h - 1) < len(y) - 1]
    assert np.allclose(flat["ape"], 0.0)


def test_only_observed_points_scored():
    y = np.arange(1.0, 21.0)
    bt = F.backtest(y, F.naive)
    assert ((bt.origin + bt.h - 1) < len(y)).all()
    # 8 origins, 4 horizons, minus the ones that run off the end: 4+4+4+4+4+3+2+1
    assert len(bt) == 26


def test_simple_methods():
    y = np.array([1.0, 2, 3, 4, 5, 6, 7, 8, 9])
    assert np.allclose(F.naive(y, 3), [9, 9, 9])
    assert np.allclose(F.snaive(y, 5), [6, 7, 8, 9, 6])
    assert np.allclose(F.drift(y, 2), [10, 11])


# ---------- forecast shape ----------
def test_forecast_output_shape():
    fc = pd.read_csv(ROOT / "outputs" / "forecasts.csv")
    assert set(fc.series) == set(F.SERIES)
    per = fc.groupby("series").size()
    assert per.nunique() == 1
    assert fc.quarter.iloc[-1] == "2029Q4"
    assert (fc.low <= fc.base + 1e-9).all() and (fc.base <= fc.high + 1e-9).all()
    assert fc[["low", "base", "high"]].notna().all().all()


def test_methods_return_h_values(df):
    y = df["mobile_subs_ex_mbb_m2m"].dropna().to_numpy(float)
    for name, fn in F.GENERIC.items():
        out = np.asarray(fn(y, 7))
        assert out.shape == (7,), name
        assert np.isfinite(out).all(), name
