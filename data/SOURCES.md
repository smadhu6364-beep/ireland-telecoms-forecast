# Data sources

| File | Source | URL | Downloaded |
|---|---|---|---|
| data/raw/comreg_qkdr_all_data.xlsx | ComReg Quarterly Key Data Report, "All Data" workbook (data to Q3 2026; 2005 Q1 onward) | https://www.comreg.ie/media/2026/12/All_Data.xlsx (linked from the data.gov.ie ComReg dataset, licence CC BY 4.0: https://data.gov.ie/dataset/commission-for-communications-regulation-comreg) | 2026-12-14 |

Notes
- comreg.ie pages sit behind a bot-protection challenge, so the file was downloaded manually/through a browser fetch, not by script. `scripts/clean_comreg.py` starts from the saved raw file.
- Households ('000) and population are the figures ComReg prints in the workbook (ComReg cites CSO). No separate CSO download was used.
- FTTP subscriber lines and households are blank for 2016 Q1-Q2 in the source, so FTTP share starts 2016 Q3.
- "Mobile subscriptions ex-M2M" in this project = ComReg's "Mobile Subscriptions exc. MBB and M2M" (i.e. also excludes dongle mobile broadband).
