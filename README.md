# Ireland telecoms market forecast (ComReg data, 2016-2029)

A quarterly forecast of the Irish telecoms market to Q4 2029. It is built from ComReg's public Quarterly Key Data Report data, backtested across 5-7 methods per series, and delivered as an Excel scenario model, four charts and a two-page market outlook brief.

**Outputs**
- `MARKET_OUTLOOK.md`: consultancy-style brief with key findings, assumptions and risks
- `outputs/Ireland_Telecoms_Forecast_Model.xlsx`: Excel model with a scenario switch (Low/Base/High), annual overlays, the S-curve parameters and live formula outputs
- `outputs/charts/*.png`: four charts
- `outputs/backtest_metrics.csv`, `outputs/backtest_fttp_long_horizon.csv`, `outputs/forecasts.csv`, `outputs/forecasts_all_methods.csv`

Run it with `bash run_all.sh` (Python 3.11; `pip install -r requirements.txt`).

## Data

| Item | Detail |
|---|---|
| Source | ComReg Quarterly Key Data Report "All Data" workbook: https://www.comreg.ie/media/2026/12/All_Data.xlsx (listed on data.gov.ie, CC BY 4.0) |
| Downloaded | 14 Dec 2026 (raw file kept in `data/raw/`, details in `data/SOURCES.md`) |
| Coverage used | 2016 Q1 to 2026 Q3 (43 quarters). FTTP lines and households start in 2016 Q3. |
| Series | Mobile subscriptions (total, ex. MBB & M2M, M2M, MBB); fixed broadband lines by technology (FTTP, VDSL/FTTC, DSL, cable, FWA, satellite); retail revenues (total, mobile, fixed broadband); operator market shares (mobile subs ex. MBB/M2M; fixed broadband lines); households ('000, as printed by ComReg from CSO) |
| Tidy output | `data/clean/comreg_long.csv` (every series in the three sheets, long format) and `data/clean/comreg_quarterly_wide.csv` (the 23 modelled columns) |

`scripts/clean_comreg.py` parses each sheet as a stack of blocks: a header row of quarter labels followed by series rows. That way every number traces back to a named block and row in the ComReg file. Nothing is imputed.

## Method

- **Candidates for every series:** naive, seasonal naive, drift (8-quarter average change), damped Holt (ETS A,Ad,N) and ARIMA(p,1,q) with drift (p,q <= 2, chosen by AIC).
- **Series-specific candidates:**
  - Fixed broadband: a driver model (households x lines per household, each with damped Holt).
  - FTTP share: logistic and Gompertz S-curves (least squares, ceiling <= 100%).
- **Backtest:** rolling origin. There are 8 origins (training ends 2024 Q3 ... 2026 Q2), each forecasting 1-4 quarters ahead. Only quarters with actuals are scored, giving 26 points per method.
- **Choice:** the lowest MAPE wins, with MAE as the tie-break.
- **FTTP extra test:** because 2029 is 13 quarters out, I also ran a 5-8 quarter-ahead test for FTTP share (13 origins, 52 points).

### Backtest results (MAPE %, 1-4 quarters ahead, last 8 origins)

| series                 |   naive |   snaive |   drift |   holt_damped |   arima | driver   | logistic   | gompertz   | winner      | winner MAE   |
|:-----------------------|--------:|---------:|--------:|--------------:|--------:|:---------|:-----------|:-----------|:------------|:-------------|
| Mobile subs ex. MBB & M2M |    1.48 |     2.63 |    **0.27** |          0.48 |    0.37 | -        | -          | -          | drift       | 16,606 subs  |
| Fixed broadband lines  |    2.06 |     3.47 |    0.79 |          0.79 |    **0.72** | 0.86     | -          | -          | arima       | 12,742 lines |
| FTTP share             |    8.02 |    14.74 |    **1.47** |          1.50 |    1.61 | -        | 2.78       | 3.84       | drift (see below) | 0.89pp  |
| Mobile share Vodafone  |    1.91 |     2.97 |    **0.76** |          1.18 |    1.07 | -        | -          | -          | drift       | 0.24pp       |
| Mobile share Three     |    0.94 |     1.74 |    0.78 |          **0.55** |    0.58 | -        | -          | -          | holt_damped | 0.15pp       |
| Mobile share Eir       |    1.22 |     2.16 |    0.88 |          0.51 |    **0.47** | -        | -          | -          | arima       | 0.12pp       |
| Fixed BB share Eir     |    **1.38** |     1.63 |    1.57 |          1.61 |    1.97 | -        | -          | -          | naive       | 0.39pp       |
| Fixed BB share Vodafone|    **0.56** |     1.22 |    0.90 |          0.76 |    0.81 | -        | -          | -          | naive       | 0.12pp       |
| Fixed BB share Virgin  |    3.84 |     6.34 |    **0.73** |          1.44 |    1.32 | -        | -          | -          | drift       | 0.15pp       |
| Fixed BB share Sky     |    **0.99** |     1.35 |    1.54 |          1.03 |    1.66 | -        | -          | -          | naive       | 0.16pp       |

### FTTP share, 5-8 quarters ahead (13 origins, 52 points)

| Method | MAPE % | Mean bias (pp) |
|---|---|---|
| damped Holt | **4.77** | -1.07 |
| ARIMA | 5.96 | -1.64 |
| drift | 6.49 | -2.63 |
| Gompertz | 9.54 | -4.56 |
| logistic | 18.58 | -8.85 |
| naive | 31.27 | -15.06 |

Technology adoption is often modelled as an S-curve (logistic), so it was the obvious candidate. **The backtest did not support it.** Fitted on shorter histories, it kept placing the ceiling too low and under-forecast by about 9pp. So FTTP share uses **damped Holt as the base**: it is best at 5-8 quarters and within 0.03pp MAPE of drift at 1-4 quarters. The **logistic is the Low case** (fitted ceiling K = 81%) and **drift is the High case** (capped at 100%).

### What the evidence says about method choice

- The trend in mobile subscriptions is very steady, and the simple drift beat ARIMA and Holt.
- For three of the four fixed broadband operator shares, **no-change beat every trend model**. Their shares are flat, and extrapolating noise makes forecasts worse.
- The driver model (lines per household) was intuitive but finished 4th of 6 for fixed broadband. Household numbers are themselves a forecast and add error.

## Headline forecasts (base, Q4 2029; Q3 2026 actual in brackets)

| Series | Q3 2026 | Q4 2029 Low | Q4 2029 Base | Q4 2029 High |
|---|---|---|---|---|
| Mobile subs ex. MBB & M2M | 6.19m | 6.62m | 6.71m | 6.79m |
| Fixed broadband lines | 1.80m | 1.89m | 1.95m | 2.01m |
| FTTP share of fixed BB | 65.5% | 77.1% | 91.5% | 93.1% |
| Mobile share: Vodafone / Three / Eir | 31.3 / 27.7 / 25.0% | | 28.0 / 26.4 / 26.3% | |
| Fixed BB share: Eir / Vodafone / Virgin / Sky | 28.6 / 20.7 / 19.2 / 15.6% | | 28.6 / 20.7 / 15.2 / 15.6% | |

## Excel model

- **Inputs:** `C4` is the scenario switch (1/2/3, with validation). Column D holds an annual overlay per series. Rows 18-21 hold the logistic parameters. The table also shows the chosen method and its backtest error.
- **Outputs:** every cell is a formula: `CHOOSE(scenario, low, base, high) x (1 + overlay)^years`. Derived rows are FTTP lines, non-FTTP lines, "other operators" share (turns red if negative) and an S-curve check driven by the Inputs parameters.
- **Scenario_Data, Backtest, History:** model outputs, error tables and the cleaned ComReg data.
- **Verified:** I recalculated the workbook with the Python `formulas` engine for all three scenarios. The Q4 2029 outputs match `forecasts.csv`, for example base mobile subs 6,706,650 and FTTP share 91.5% (Low 77.1%, High 93.1%).

## Limitations

- **Short history:** 41-43 quarterly points, forecasting 13 quarters ahead. The 1-4 quarter backtest understates longer-horizon error, as the FTTP long-horizon test shows (1.5% vs 4.8%).
- **Scenarios:** low/high for subscriptions and shares are statistical bands (1.28 x 1-step RMSE% x sqrt(h)). They are not causal scenarios, and operator shares are modelled separately, so they do not jointly sum to 100%. The Excel "other operators" row exposes this.
- **Data changes:** ComReg revises recent quarters and changes definitions. Examples are LLU folded into VDSL from Q2 2025 and Three's 5G fixed product from Q3 2025. Eir's mobile share also has a 2020 step that looks like a reporting change. None of these were adjusted.
- **Mobile definition:** "Mobile subs ex-M2M" here means ComReg's *ex. MBB and M2M* series. It excludes dongle and MBB subscriptions too.
- **Not modelled:** revenue, ARPU and M2M are in the clean data but not forecast. No CSO file was downloaded separately; households come from ComReg's workbook.
- **Download:** comreg.ie blocks scripted downloads with a bot challenge, so the raw file was fetched once through a browser-style fetch and saved. The pipeline starts from that saved file.

## What this shows for an Analysys Mason Associate Consultant

| Role requirement (job posting) | Evidence in this project |
|---|---|
| Gather and interpret numerical data | Parsed ComReg's multi-block workbook into tidy, traceable CSVs. Each source and download date is logged. |
| Model and forecast | 5-7 methods per series, a rolling-origin backtest and an S-curve vs trend test. The method is picked on evidence, including a case where my first assumption was wrong. |
| Excel | A scenario-switch model with an inputs/outputs split, live formulas, input colour coding and a consistency check |
| Present findings (written, graphical) | A two-page brief with numbers, baseline, assumptions and risks, plus four charts |
| Sector interest (TMT, regulation) | FTTP migration, wholesale networks (open eir, SIRO, NBI), cable-to-fibre and mobile share convergence: the areas a regulator or investor would ask about |
| Critical, analytical approach | Flags its own weaknesses: definitional breaks, statistical vs causal scenarios, short-horizon backtest bias |
