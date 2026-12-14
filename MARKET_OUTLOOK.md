# Ireland telecoms market outlook to 2029: fibre migration nearly done, growth is now about volume, not technology

*Portfolio brief by Madhu Sudhan Srinivas, 14 December 2026. Baseline: ComReg Quarterly Key Data Report, data to Q3 2026. Forecast period: Q4 2026 to Q4 2029, quarterly. Not client work; all figures are from public ComReg data or my own models.*

## Key findings

1. **FTTP is now the default fixed line, and the open question is the last 25-35%.** FTTP lines rose from 6,350 (Q3 2016) to 1.18m (Q3 2026), up 17.5% in the last year. FTTP is 65.5% of 1.80m fixed broadband lines, up 8.4pp year on year. My base case puts it at **91.5% by Q4 2029** (about 1.78m lines). A fitted S-curve says **77%** (low case) and a straight-line trend says **93%** (high case).
2. **The S-curve is the intuitive model but the weaker one on evidence.** In a backtest of 5-8 quarters ahead, the logistic curve under-forecast FTTP share by 8.8pp on average (MAPE 18.6%), against 4.8% for a damped trend. Earlier fits kept placing the ceiling too low while take-up kept going. I use it as the downside case, not the base.
3. **Subscriber volumes grow slowly.** Mobile subscriptions excluding mobile broadband and M2M are 6.19m (+2.2% YoY). The base case is **6.71m by Q4 2029** (about 2.5% a year; scenario range 6.62m-6.79m). Fixed broadband lines go from 1.80m to **1.95m** (about 2.5% a year; range 1.89m-2.01m). Population and household growth drive this, not penetration gains: fixed broadband per household is already 0.79.
4. **Mobile share is converging.** Vodafone's share of mobile subscriptions (ex. MBB/M2M) fell from 37.3% (Q1 2016) to 31.3%. Eir rose from 20.8% to 25.0%. If trends continue, the three MNOs sit at **28.0% / 26.4% / 26.3%** (Vodafone / Three / Eir) by Q4 2029.
5. **In fixed, Virgin Media is the share loser.** Virgin's share of fixed broadband lines fell from 27.9% to 19.2%, and the trend points to **about 15% by 2029**. Its cable base is moving to fibre: Virgin reports 703k FTTP rollout lines but only 132k active. Eir (28.6%), Vodafone (20.7%) and Sky (15.6%) are flat, and a no-change forecast beat every trend model on them.

## What it means (so what)

- **Fibre wholesalers (Eir/open eir, SIRO, NBI):** growth shifts from new homes passed to filling the network. Take-up of the last third (cable, VDSL, FWA and satellite users) decides whether the 77% or the 91% path happens.
- **Retail ISPs:** with total lines growing only about 2.5% a year, share gains come from switching, mostly away from cable and VDSL.
- **Mobile:** low-growth volumes plus share convergence point to price and bundle competition rather than market expansion. M2M (4.54m, +6.2% YoY) is excluded from the headline count and would need its own model.

## Assumptions

- No structural break, i.e. no merger, new entrant or regulatory shock, within the horizon.
- Each series uses the method with the lowest rolling-origin backtest error (8 origins, 1-4 quarters ahead). The exception is FTTP share, where the 5-8 quarter test decided (see the README).
- Low/high bands for subscriptions and shares are statistical (~80% band from 1-step error x sqrt(horizon)). They are not joint scenarios: operator shares are forecast separately, so a "high" case for every operator at once is not internally consistent.

## Risks to the outlook

- **FTTP ceiling:** cable-to-fibre migration speed (Virgin), FWA and satellite users in hard-to-reach areas (satellite lines grew 13k to 39k in two years), and business lines on legacy products could all hold share below the base.
- **Data revisions and definitions:** ComReg revises recent quarters, and categories change. Examples are LLU moving into VDSL from Q2 2025 and Three's 5G fixed product reported from Q3 2025. Eir's mobile share jumps in 2020 in the source, which looks like a reporting change rather than organic growth.
- **Short history for trend models:** 13 quarters ahead from 41-43 points. Errors beyond one year are larger than the headline 1-4 quarter backtest suggests (FTTP: 1.5% MAPE at 1-4q vs 4.8% at 5-8q for the best method).
- **Revenue not forecast:** total retail revenue is EUR 945m a quarter (Q3 2026, +2.4% YoY), and fixed broadband retail revenue is EUR 214m (+4.7%). Volumes alone do not show margin or ARPU pressure.

*Charts: outputs/charts/. Model: outputs/Ireland_Telecoms_Forecast_Model.xlsx (scenario switch on Inputs!C4).*
