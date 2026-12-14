"""Turn ComReg QKDR 'All Data' workbook into tidy CSVs.

Each sheet is a stack of blocks. A block starts with a header row whose cells
are quarter labels ('2016 Q1'); the rows below it (until a blank row) are series.
We parse every block into long format: sheet, block, series, quarter, value.
"""
import re
import pathlib
import warnings
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "comreg_qkdr_all_data.xlsx"
OUT = ROOT / "data" / "clean"
QRE = re.compile(r"^\s*(\d{4})\s+Q([1-4])\s*$")
SHEETS = ["2 - Revenues", "4 - Mobile", "5 - Broadband"]


def parse_sheet(name):
    d = pd.read_excel(RAW, sheet_name=name, header=None)
    rows, cols, block = [], None, None
    for i in range(len(d)):
        row = d.iloc[i]
        qcols = {j: f"{m.group(1)}Q{m.group(2)}" for j, v in row.items()
                 if isinstance(v, str) and (m := QRE.match(v))}
        if len(qcols) >= 3:              # new block header row
            cols, block = qcols, str(row[0]).strip()
            continue
        label = row[0]
        if not isinstance(label, str) or cols is None:
            continue
        for j, q in cols.items():
            v = pd.to_numeric(row[j], errors="coerce")
            if pd.notna(v):
                rows.append((name, block, label.strip(), q, float(v)))
    return pd.DataFrame(rows, columns=["sheet", "block", "series", "quarter", "value"])


def pick(long, block, series):
    s = long[(long.block == block) & (long.series == series)]
    if s.empty:
        raise KeyError(f"missing: {block} / {series}")
    return s.drop_duplicates("quarter").set_index("quarter").value


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    long = pd.concat([parse_sheet(s) for s in SHEETS], ignore_index=True)
    long.to_csv(OUT / "comreg_long.csv", index=False)

    BB = "Internet Technology Breakdown (Total Broadband Lines)"
    MOB = "Mobile Subscriptions including MBB and M2M"
    REV = "Total Retail Market Revenues"
    wide = pd.DataFrame({
        "mobile_subs_total_inc_m2m": pick(long, MOB, "Mobile Subscriptions inc. MBB and M2M - Total"),
        "mobile_subs_ex_mbb_m2m": pick(long, MOB, "Mobile Subscriptions exc. MBB and M2M - Total"),
        "mobile_m2m": pick(long, MOB, "Machine to Machine (M2M) Subscriptions"),
        "mobile_mbb": pick(long, MOB, "Mobile Broadband (MBB) Subscriptions"),
        "bb_fttp": pick(long, BB, "FTTP Broadband Subscriber Lines"),
        "bb_vdsl": pick(long, BB, "VDSL Broadband Subscriber Lines"),
        "bb_dsl": pick(long, BB, "DSL Broadband Subscriber Lines"),
        "bb_cable": pick(long, BB, "Cable Broadband Subscriber Lines"),
        "bb_fwa": pick(long, BB, "FWA Broadband Subscriber Lines"),
        "bb_satellite": pick(long, BB, "Satellite Broadband Subscriber Lines"),
        "bb_fixed_total": pick(long, BB, "Total Fixed Broadband Subscriber Lines"),
        "households_000": pick(long, "Fixed Broadband Penetration per Household by Platform", "Households ('000)"),
        "rev_total_retail_000": pick(long, REV, "Total Retail Market Revenues (000s)"),
        "rev_mobile_retail_000": pick(long, REV, "Total Mobile Retail Revenues (000s)"),
        "rev_fixed_bb_retail_000": pick(long, REV, "Fixed Broadband Retail Revenues (000s)"),
    })
    ms = long[long.block == "Market Share by Subscription (exc. MBB and M2M)"]
    for op in ["Vodafone", "Three Group", "Eir"]:
        wide[f"mob_share_{op.split()[0].lower()}"] = ms[ms.series == op].drop_duplicates("quarter").set_index("quarter").value
    fs = long[long.block == "Market Share by Fixed Broadband Subscriber Line"]
    for op in ["Eir", "Vodafone", "Virgin Media", "Sky"]:
        wide[f"bb_share_{op.split()[0].lower()}"] = fs[fs.series == op].drop_duplicates("quarter").set_index("quarter").value
    wide = wide.sort_index()
    wide = wide[wide.index >= "2016Q1"].copy()
    wide["fttp_share"] = wide.bb_fttp / wide.bb_fixed_total
    wide.index.name = "quarter"
    wide.to_csv(OUT / "comreg_quarterly_wide.csv")
    return wide


if __name__ == "__main__":
    w = build()
    print(w.shape, w.index.min(), w.index.max())
    na = w.isna().sum()
    print("missing values per column:\n", na[na > 0])
    print(w.iloc[[0, -9, -1]].T)
