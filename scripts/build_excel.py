"""Build the Excel model: Inputs (scenario switch + overlays + S-curve params),
Scenario_Data (low/base/high from Python), Outputs (live formulas), Backtest, History.

Everything on Outputs is a formula, so changing the scenario switch or an
overlay on Inputs recalculates the forecast in Excel.
"""
import json
import pathlib

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUTX = ROOT / "outputs" / "Ireland_Telecoms_Forecast_Model.xlsx"

HDR = PatternFill("solid", fgColor="1F2933")
INPUT = PatternFill("solid", fgColor="FFF4CC")     # yellow = user input
CALC = PatternFill("solid", fgColor="EEF2FF")
WHITE = Font(color="FFFFFF", bold=True)
BOLD = Font(bold=True)
BLUE = Font(color="1D4ED8")                          # blue font = hard-coded input
THIN = Border(bottom=Side(style="thin", color="D1D5DB"))

SERIES = [  # key, label, number format
    ("mobile_subs_ex_mbb_m2m", "Mobile subscriptions ex. MBB & M2M", "#,##0"),
    ("bb_fixed_total", "Fixed broadband subscriber lines", "#,##0"),
    ("fttp_share", "FTTP share of fixed broadband lines", "0.0%"),
    ("mob_share_vodafone", "Mobile share - Vodafone", "0.0%"),
    ("mob_share_three", "Mobile share - Three", "0.0%"),
    ("mob_share_eir", "Mobile share - Eir", "0.0%"),
    ("bb_share_eir", "Fixed BB share - Eir", "0.0%"),
    ("bb_share_vodafone", "Fixed BB share - Vodafone", "0.0%"),
    ("bb_share_virgin", "Fixed BB share - Virgin Media", "0.0%"),
    ("bb_share_sky", "Fixed BB share - Sky", "0.0%"),
]


def header(ws, row, values, start_col=1):
    for j, v in enumerate(values):
        c = ws.cell(row=row, column=start_col + j, value=v)
        c.fill, c.font = HDR, WHITE
        c.alignment = Alignment(horizontal="center", wrap_text=True)


def main():
    hist = pd.read_csv(ROOT / "data" / "clean" / "comreg_quarterly_wide.csv")
    fc = pd.read_csv(ROOT / "outputs" / "forecasts.csv")
    bt = pd.read_csv(ROOT / "outputs" / "backtest_metrics.csv")
    params = json.loads((ROOT / "outputs" / "model_params.json").read_text())
    quarters = list(fc.quarter.unique())
    nq = len(quarters)

    wb = Workbook()

    # ---------------- Cover ----------------
    ws = wb.active; ws.title = "Cover"
    lines = [
        ("Ireland telecoms market forecast model, 2026 Q4 - 2029 Q4", True),
        ("Author: Madhu Sudhan Srinivas (portfolio project, not client work)", False),
        ("Data: ComReg Quarterly Key Data Report 'All Data' workbook, data to Q3 2026, downloaded 14 Dec 2026", False),
        ("https://www.comreg.ie/media/2026/12/All_Data.xlsx  (licence CC BY 4.0 via data.gov.ie)", False),
        ("", False),
        ("How to use", True),
        ("1. Inputs!C4 selects the scenario: 1 = Low, 2 = Base, 3 = High.", False),
        ("2. Inputs column D holds an optional annual overlay per series (e.g. +1% = 1% p.a. above the model).", False),
        ("3. Outputs recalculates from Scenario_Data x overlay. Yellow cells are inputs; blue font = hard-coded.", False),
        ("4. Inputs rows 18-20 hold the logistic S-curve parameters; Outputs row 'FTTP share - S-curve check' uses them.", False),
        ("", False),
        ("Scenario logic", True),
        ("Subscriptions and operator shares: low/high = base -/+ 1.28 x 1-step backtest RMSE% x sqrt(h) (~80% band, statistical, not structural).", False),
        ("FTTP share: base = damped Holt, low = logistic S-curve (fitted), high = 8-quarter linear drift capped at 100%.", False),
    ]
    for i, (t, b) in enumerate(lines, 1):
        ws.cell(row=i, column=1, value=t).font = Font(bold=b, size=14 if i == 1 else 11)
    ws.column_dimensions["A"].width = 130

    # ---------------- Inputs ----------------
    wi = wb.create_sheet("Inputs")
    wi["A1"] = "Inputs and assumptions"; wi["A1"].font = Font(bold=True, size=14)
    wi["B4"] = "Scenario (1 = Low, 2 = Base, 3 = High)"; wi["B4"].font = BOLD
    wi["C4"] = 2; wi["C4"].fill = INPUT; wi["C4"].font = Font(color="1D4ED8", bold=True, size=12)
    wi["D4"] = '=CHOOSE(C4,"Low","Base","High")'; wi["D4"].font = BOLD
    dv = DataValidation(type="whole", operator="between", formula1="1", formula2="3", showErrorMessage=True,
                        error="Enter 1, 2 or 3")
    wi.add_data_validation(dv); dv.add("C4")

    header(wi, 6, ["Series", "Key", "Annual overlay (p.a.)", "Chosen method (backtest)", "Backtest MAPE %", "1-step RMSE %"], 2)
    best = bt[bt["rank"] == 1].set_index("series")
    for i, (key, label, _) in enumerate(SERIES):
        r = 7 + i
        wi.cell(row=r, column=2, value=label)
        wi.cell(row=r, column=3, value=key).font = Font(color="6B7280")
        c = wi.cell(row=r, column=4, value=0.0); c.fill = INPUT; c.font = BLUE; c.number_format = "0.0%"
        meth = params[key].get("method_used", params[key]["method"])
        wi.cell(row=r, column=5, value=meth)
        wi.cell(row=r, column=6, value=round(float(bt[(bt.series == key) & (bt.method == meth)].MAPE.iloc[0]), 3))
        wi.cell(row=r, column=7, value=round(params[key]["rmse_pct_h1"] * 100, 3))
    lp = params["fttp_logistic"]
    wi["B17"] = "Logistic S-curve for FTTP share: share(t) = K / (1 + EXP(-r (t - t0))), t = quarters since " + lp["first_quarter"]
    wi["B17"].font = BOLD
    for r, (n, v, fmt) in enumerate([("K (ceiling)", lp["K"], "0.0%"), ("r (speed per quarter)", lp["r"], "0.000"),
                                     ("t0 (inflection quarter index)", lp["t0"], "0.0"),
                                     ("t of last actual (Q3 2026)", lp["t_last"], "0")], start=18):
        wi.cell(row=r, column=2, value=n)
        c = wi.cell(row=r, column=3, value=float(v)); c.fill = INPUT; c.font = BLUE; c.number_format = fmt
    wi["B23"] = "Fitted K = 81% means the S-curve sees take-up flattening below the damped-Holt base. The 5-8 quarter backtest favoured Holt (MAPE 4.8% vs 18.6% for logistic), so the S-curve is the Low case."
    for col, w in zip("ABCDEFG", [2, 42, 24, 22, 40, 16, 14]):
        wi.column_dimensions[col].width = w

    # ---------------- Scenario_Data ----------------
    wd = wb.create_sheet("Scenario_Data")
    header(wd, 1, ["Series key", "Scenario"] + quarters)
    r = 2
    rowmap = {}
    for key, label, fmt in SERIES:
        f = fc[fc.series == key].set_index("quarter")
        for scen in ["low", "base", "high"]:
            wd.cell(row=r, column=1, value=key)
            wd.cell(row=r, column=2, value=scen)
            for j, q in enumerate(quarters):
                c = wd.cell(row=r, column=3 + j, value=float(f.loc[q, scen])); c.number_format = fmt; c.font = BLUE
            rowmap[(key, scen)] = r
            r += 1
    wd.column_dimensions["A"].width = 26

    # ---------------- Outputs ----------------
    wo = wb.create_sheet("Outputs", 1)
    wo["A1"] = "Forecast outputs"; wo["A1"].font = Font(bold=True, size=14)
    wo["A2"] = '="Scenario: "&Inputs!D4'; wo["A2"].font = Font(bold=True, color="B45309")
    header(wo, 4, ["Series", "Q3 2026 actual"] + quarters)
    wo.cell(row=5, column=1, value="Years after Q3 2026")
    for j in range(nq):
        c = wo.cell(row=5, column=3 + j, value=(j + 1) / 4); c.number_format = "0.00"; c.font = Font(color="6B7280")
    last = hist.iloc[-1]
    out_row = {}
    for i, (key, label, fmt) in enumerate(SERIES):
        r = 6 + i
        out_row[key] = r
        wo.cell(row=r, column=1, value=label)
        c = wo.cell(row=r, column=2, value=float(last[key])); c.number_format = fmt; c.font = BLUE
        for j in range(nq):
            col = get_column_letter(3 + j)
            lo, ba, hi = (f"Scenario_Data!{col}{rowmap[(key, s)]}" for s in ("low", "base", "high"))
            formula = f"=CHOOSE(Inputs!$C$4,{lo},{ba},{hi})*(1+Inputs!$D${7 + i})^{col}$5"
            if key == "fttp_share":
                formula = f"=MIN(1,{formula[1:]})"
            c = wo.cell(row=r, column=3 + j, value=formula); c.number_format = fmt; c.fill = CALC
    r = 6 + len(SERIES) + 1
    wo.cell(row=r, column=1, value="Derived").font = BOLD
    derived = [
        ("FTTP subscriber lines (share x fixed BB lines)", "#,##0",
         lambda col: f"={col}{out_row['fttp_share']}*{col}{out_row['bb_fixed_total']}",
         float(last.bb_fttp)),
        ("Non-FTTP fixed BB lines", "#,##0",
         lambda col: f"={col}{out_row['bb_fixed_total']}-{col}{r + 1}", float(last.bb_fixed_total - last.bb_fttp)),
        ("Mobile share - all other operators", "0.0%",
         lambda col: f"=1-{col}{out_row['mob_share_vodafone']}-{col}{out_row['mob_share_three']}-{col}{out_row['mob_share_eir']}",
         float(1 - last.mob_share_vodafone - last.mob_share_three - last.mob_share_eir)),
        ("Fixed BB share - all other operators", "0.0%",
         lambda col: f"=1-{col}{out_row['bb_share_eir']}-{col}{out_row['bb_share_vodafone']}-{col}{out_row['bb_share_virgin']}-{col}{out_row['bb_share_sky']}",
         float(1 - last.bb_share_eir - last.bb_share_vodafone - last.bb_share_virgin - last.bb_share_sky)),
        ("FTTP share - S-curve check (from Inputs K, r, t0)", "0.0%",
         lambda col: f"=Inputs!$C$18/(1+EXP(-Inputs!$C$19*(Inputs!$C$21+{col}$5*4-Inputs!$C$20)))",
         float(last.fttp_share)),
    ]
    for k, (lab, fmt, fn, actual) in enumerate(derived):
        rr = r + 1 + k
        wo.cell(row=rr, column=1, value=lab)
        c = wo.cell(row=rr, column=2, value=actual); c.number_format = fmt; c.font = BLUE
        for j in range(nq):
            col = get_column_letter(3 + j)
            c = wo.cell(row=rr, column=3 + j, value=fn(col)); c.number_format = fmt; c.fill = CALC
    # flag: 'other operators' share going negative = scenario inconsistent
    neg = f"C{r + 3}:{get_column_letter(2 + nq)}{r + 4}"
    wo.conditional_formatting.add(neg, CellIsRule(operator="lessThan", formula=["0"], fill=PatternFill("solid", fgColor="FCA5A5")))
    wo.column_dimensions["A"].width = 48
    wo.column_dimensions["B"].width = 14
    for j in range(nq):
        wo.column_dimensions[get_column_letter(3 + j)].width = 12
    wo.freeze_panes = "C6"

    # ---------------- Backtest ----------------
    wb_ = wb.create_sheet("Backtest")
    wb_["A1"] = "Rolling-origin backtest: 8 origins (train to 2024 Q3 ... 2026 Q2), 1-4 quarters ahead, 26 scored points per method"
    wb_["A1"].font = BOLD
    cols = ["series", "method", "MAPE", "MAE", "MAPE_h1", "n_points", "rank"]
    header(wb_, 3, ["Series", "Method", "MAPE %", "MAE (units)", "1-step MAPE %", "Points", "Rank"])
    for i, row in enumerate(bt[cols].itertuples(index=False), start=4):
        for j, v in enumerate(row, start=1):
            c = wb_.cell(row=i, column=j, value=v)
            if j in (3, 5): c.number_format = "0.00"
            if j == 4: c.number_format = "#,##0.0000" if row[3] < 1 else "#,##0"
            if row[6] == 1: c.font = BOLD
    lt = pd.read_csv(ROOT / "outputs" / "backtest_fttp_long_horizon.csv")
    r0 = len(bt) + 6
    wb_.cell(row=r0, column=1, value="FTTP share, 5-8 quarters ahead (13 origins, 52 points per method)").font = BOLD
    header(wb_, r0 + 1, ["Method", "MAPE %", "Mean bias (pp)", "Points"])
    for i, row in enumerate(lt.itertuples(index=False), start=r0 + 2):
        for j, v in enumerate(row, start=1):
            c = wb_.cell(row=i, column=j, value=round(v, 3) if isinstance(v, float) else v)
    for col, w in zip("ABCDEFG", [26, 22, 10, 14, 14, 8, 6]):
        wb_.column_dimensions[col].width = w

    # ---------------- History ----------------
    wh = wb.create_sheet("History")
    header(wh, 1, list(hist.columns))
    for i, row in enumerate(hist.itertuples(index=False), start=2):
        for j, v in enumerate(row, start=1):
            wh.cell(row=i, column=j, value=None if pd.isna(v) else v)
    wh.freeze_panes = "B2"
    wh.column_dimensions["A"].width = 10

    wb.save(OUTX)
    print("saved", OUTX)


if __name__ == "__main__":
    main()
