# CV bullets and LinkedIn draft

## CV bullets (pick one or both)

- Built a quarterly forecast of the Irish telecoms market to 2029 from ComReg data (43 quarters, 2016-2026). I backtested 5-7 methods per series on 8 rolling origins. Best-method error was 0.3% MAPE for mobile subscriptions and 0.7% for fixed broadband lines.
- Modelled fibre (FTTP) migration from 65.5% of fixed broadband lines (Q3 2026) to a 91.5% base case for 2029, with a 77-93% scenario range. A longer-horizon backtest showed the S-curve under-forecast by 9pp (MAPE 18.6% vs 4.8%), so I used it as the low case. I delivered the work as an Excel scenario model and a client-style market brief.

## LinkedIn post (draft; Madhu to edit and post)

I expected fibre adoption in Ireland to follow a textbook S-curve. The data said otherwise.

Using ComReg's public quarterly data, I built a forecast of the Irish telecoms market to 2029:

- FTTP is now 65.5% of 1.80m fixed broadband lines, up 8.4 points in a year.
- My base case is about 91% by end-2029. An S-curve fit says 77%.
- I backtested both 5-8 quarters ahead. The S-curve under-forecast by about 9 points every time it was fitted on shorter history, so it became my downside case, not my base.
- Simple methods often won. For three of the four big broadband providers, "no change" forecast market share better than any trend model.

The project is a Python pipeline, an Excel model with Low/Base/High scenarios, and a two-page market brief.

What would you add for the last 25-35% of lines: cable-to-fibre migration, FWA, or satellite?

#Telecoms #Forecasting #Ireland #Analytics #FTTP

(Add a link only once the repo is public. Every number comes from README.md / MARKET_OUTLOOK.md.)
