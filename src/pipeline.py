"""How exposed are Ghana's exports to gold, cocoa and oil prices?

1. Export mix: World Bank shares of merchandise exports by product group. Ghana's
   gold is non-monetary gold (SITC 971), which falls outside the World Bank's
   food / fuel / ores-and-metals / agricultural raw materials / manufactures
   groups, so it is measured as the remainder.
2. Price vs volume: each group's export value is split into the change in the
   world price (World Bank Pink Sheet: gold, cocoa, Brent crude) and the
   implied change in volume.
3. A Ghana export price index (last year's export weights x this year's price
   changes) and how well it explains the change in total exports.
4. Exposure: what a 10% price move in each commodity does to exports and GDP.

Data are cached in data/ on first run; use --refresh to download again.
Run:  python src/pipeline.py [--refresh]
"""
import json
import sys
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "outputs"
FIG_DIR = OUT_DIR / "figures"

COUNTRY = "GHA"
START = 2005
PINK_SHEET_URL = ("https://thedocs.worldbank.org/en/doc/18675f1d1639c7a34d463f59263ba0a2-0050012025/"
                  "related/CMO-Historical-Data-Monthly.xlsx")
WB_SHARES = {
    "food": "TX.VAL.FOOD.ZS.UN",
    "fuel": "TX.VAL.FUEL.ZS.UN",
    "ores_metals": "TX.VAL.MMTL.ZS.UN",
    "agri_raw": "TX.VAL.AGRI.ZS.UN",
    "manufactures": "TX.VAL.MANF.ZS.UN",
}
WB_OTHER = {
    "exports_usd": "TX.VAL.MRCH.CD.WT",     # merchandise exports, current USD
    "terms_of_trade": "TT.PRI.MRCH.XD.WD",  # net barter terms of trade, 2015=100
}
# Each commodity group and the world price used for it
GROUPS = {
    "gold": {"label": "Gold (remainder)", "price": "Gold", "color": "#d4a017"},
    "food": {"label": "Food (mostly cocoa)", "price": "Cocoa", "color": "#7b4a2a"},
    "fuel": {"label": "Fuel (crude oil)", "price": "Crude oil, Brent", "color": "#333333"},
}
OTHER_COLOR = "#b0b0b0"


def fetch_bytes(url, path, refresh):
    if refresh or not path.exists():
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                path.write_bytes(r.read())
        except Exception as err:
            raise SystemExit(f"Could not download {url} ({err}).\n"
                             f"Download it in a browser and save it as {path}, then run again.")
    return path


def load_wb(refresh):
    cols = {}
    for name, code in {**WB_SHARES, **WB_OTHER}.items():
        p = fetch_bytes(f"https://api.worldbank.org/v2/country/{COUNTRY}/indicator/{code}?format=json&per_page=100",
                        DATA_DIR / f"wb_{code}.json", refresh)
        d = json.loads(p.read_text())
        cols[name] = pd.Series({int(x["date"]): x["value"] for x in d[1] if x["value"] is not None})
    df = pd.DataFrame(cols).sort_index()
    have_shares = df[list(WB_SHARES)].notna().all(axis=1)
    df["gold"] = (100 - df[list(WB_SHARES)].sum(axis=1)).where(have_shares)
    df["other"] = df[["ores_metals", "agri_raw", "manufactures"]].sum(axis=1).where(have_shares)
    return df


def load_prices(refresh):
    p = fetch_bytes(PINK_SHEET_URL, DATA_DIR / "CMO-Historical-Data-Monthly.xlsx", refresh)
    raw = pd.read_excel(p, sheet_name="Monthly Prices", header=None)
    header = raw.iloc[4]
    body = raw.iloc[6:].copy()
    body.columns = header.fillna("month")
    body = body[body["month"].astype(str).str.match(r"^\d{4}M\d{2}$")]
    want = [g["price"] for g in GROUPS.values()]
    m = body[["month"] + want].copy()
    m[want] = m[want].apply(pd.to_numeric, errors="coerce")
    m["year"] = m["month"].str[:4].astype(int)
    counts = m.groupby("year")["month"].count()
    annual = m.groupby("year")[want].mean()
    annual = annual[counts.reindex(annual.index) == 12]       # complete years only
    return annual, m["month"].iloc[-1]


def price_volume(df, prices):
    """Split the change in each group's export value into price and volume."""
    rows = []
    for g, meta in GROUPS.items():
        value = df[g] / 100 * df["exports_usd"]
        price = prices[meta["price"]]
        for y in df.index:
            if y - 1 not in df.index or y < START + 1:
                continue
            v0, v1 = value.get(y - 1), value.get(y)
            p0, p1 = price.get(y - 1), price.get(y)
            if any(pd.isna(x) for x in (v0, v1, p0, p1)) or v0 <= 0:
                continue
            value_chg = v1 / v0 - 1
            price_chg = p1 / p0 - 1
            volume_chg = (1 + value_chg) / (1 + price_chg) - 1
            rows.append({"year": y, "group": g, "value_usd_bn": v1 / 1e9,
                         "value_change_pct": value_chg * 100, "price_change_pct": price_chg * 100,
                         "implied_volume_change_pct": volume_chg * 100})
    return pd.DataFrame(rows)


def export_price_index(df, prices):
    """Change in Ghana's export prices = sum of last year's shares x this year's price changes.
    Groups without a world price (ores, agricultural raw materials, manufactures) are held flat."""
    out = []
    for y in df.index:
        if y - 1 not in df.index or y < START + 1:
            continue
        w = df.loc[y - 1, list(GROUPS)] / 100
        if w.isna().any() or pd.isna(df.loc[y, "exports_usd"]):
            continue
        pc = pd.Series({g: prices[m["price"]].get(y) / prices[m["price"]].get(y - 1) - 1
                        for g, m in GROUPS.items()})
        if pc.isna().any():
            continue
        out.append({"year": y,
                    "price_index_change_pct": float((w * pc).sum() * 100),
                    "actual_export_change_pct": (df.loc[y, "exports_usd"] / df.loc[y - 1, "exports_usd"] - 1) * 100,
                    "tot_change_pct": (df.loc[y, "terms_of_trade"] / df.loc[y - 1, "terms_of_trade"] - 1) * 100
                    if y - 1 in df.index else np.nan,
                    **{f"contrib_{g}_pp": w[g] * pc[g] * 100 for g in GROUPS}})
    return pd.DataFrame(out).set_index("year")


def exposure(df, year, gdp_usd_bn):
    rows = []
    for g, meta in GROUPS.items():
        value = df.loc[year, g] / 100 * df.loc[year, "exports_usd"] / 1e9
        rows.append({"commodity": meta["label"], "share_of_exports_pct": df.loc[year, g],
                     "exports_usd_bn": value, "loss_from_10pct_price_fall_usd_bn": value * 0.10,
                     "loss_pct_of_gdp": value * 0.10 / gdp_usd_bn * 100 if gdp_usd_bn else np.nan})
    return pd.DataFrame(rows)


def hhi(df):
    cols = ["gold", "food", "fuel", "ores_metals", "agri_raw", "manufactures"]
    return ((df[cols] / 100) ** 2).sum(axis=1).where(df[cols].notna().all(axis=1))


def checks(df, pv, idx, last_month):
    rows = []
    shares = df.loc[START:, list(WB_SHARES)]
    complete = shares.notna().all(axis=1)
    missing = [int(y) for y in shares.index[~complete]]
    rows.append(("Years with the export mix missing (skipped, not filled in)",
                 ", ".join(map(str, missing)) or "none", True))
    rem = df.loc[START:, "gold"].dropna()
    rows.append(("Remainder (gold) share is never negative", f"min {rem.min():.1f}%", rem.min() >= 0))
    fit = idx.dropna(subset=["actual_export_change_pct"])
    r = np.corrcoef(fit["price_index_change_pct"], fit["actual_export_change_pct"])[0, 1]
    rows.append(("Price index vs actual change in total exports",
                 f"correlation {r:.2f}, R-squared {r * r:.2f}, {len(fit)} years", r > 0.5))
    tt = idx.dropna(subset=["tot_change_pct"])
    r2 = np.corrcoef(tt["price_index_change_pct"], tt["tot_change_pct"])[0, 1]
    rows.append(("Price index vs World Bank terms of trade (export side only, so partial)",
                 f"correlation {r2:.2f}, {len(tt)} years", r2 > 0.3))
    gold = pv[pv.group == "gold"]
    rg = np.corrcoef(gold["price_change_pct"], gold["value_change_pct"])[0, 1]
    rows.append(("Remainder behaves like gold: its value tracks the gold price",
                 f"correlation {rg:.2f}, {len(gold)} years", rg > 0.4))
    rows.append(("Pink Sheet prices run to", str(last_month), True))
    out = pd.DataFrame(rows, columns=["check", "result", "pass"])
    out["status"] = out.pop("pass").map({True: "PASS", False: "FLAG"})
    return out


def chart_mix(df):
    d = df.loc[START:].dropna(subset=["gold"])
    fig, ax = plt.subplots(figsize=(10, 5))
    bottom = np.zeros(len(d))
    for g in ["gold", "food", "fuel"]:
        ax.bar(d.index, d[g], bottom=bottom, color=GROUPS[g]["color"], label=GROUPS[g]["label"])
        bottom += d[g].values
    ax.bar(d.index, d["other"], bottom=bottom, color=OTHER_COLOR, label="Everything else")
    ax.set_ylim(0, 100)
    ax.set_ylabel("% of merchandise exports")
    ax.set_title("Ghana's exports: gold, cocoa and oil make up most of the total")
    ax.legend(ncol=4, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.08), frameon=False)
    ax.text(0.99, -0.2, "Source: World Bank WDI. Gold = 100% minus the other groups. 2020 missing in the source.",
            transform=ax.transAxes, ha="right", fontsize=7, color="grey")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "export_mix.png", dpi=150)
    plt.close(fig)


def chart_cocoa(pv, prices):
    c = pv[pv.group == "food"].set_index("year").loc[2015:]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    x = np.arange(len(c))
    ax.bar(x - 0.2, c["price_change_pct"], 0.4, color="#c9a27e", label="World cocoa price")
    ax.bar(x + 0.2, c["value_change_pct"], 0.4, color="#7b4a2a", label="Ghana's food (mostly cocoa) export earnings")
    for i, v in enumerate(c["value_change_pct"]):
        ax.annotate(f"{v:+.0f}%", (i + 0.2, v), xytext=(0, 3 if v >= 0 else -11),
                    textcoords="offset points", ha="center", fontsize=7)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(c.index)
    ax.text(0.99, 0.02, "Source: World Bank WDI and Pink Sheet. 2020 export mix missing, so 2020-21 are not shown.",
            transform=ax.transAxes, ha="right", fontsize=7, color="grey")
    ax.set_ylabel("% change on previous year")
    ax.set_title("The cocoa boom Ghana missed: prices more than doubled in 2024, earnings didn't move")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "cocoa_price_vs_earnings.png", dpi=150)
    plt.close(fig)


def chart_index(idx):
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    d = idx.dropna(subset=["actual_export_change_pct"])
    ax.scatter(d["price_index_change_pct"], d["actual_export_change_pct"], color="#4f81bd")
    for y, r in d.iterrows():
        ax.annotate(str(y), (r["price_index_change_pct"], r["actual_export_change_pct"]),
                    fontsize=7, xytext=(3, 3), textcoords="offset points")
    lim = [min(d.min()[["price_index_change_pct", "actual_export_change_pct"]].min(), -30),
           max(d.max()[["price_index_change_pct", "actual_export_change_pct"]].max(), 70)]
    ax.plot(lim, lim, ls="--", color="grey", lw=0.8, label="Prices explain everything")
    ax.axhline(0, color="black", lw=0.5)
    ax.axvline(0, color="black", lw=0.5)
    ax.set_xlabel("Change in Ghana's export price index (%)")
    ax.set_ylabel("Actual change in merchandise exports (%)")
    ax.set_title("World prices vs. Ghana's export earnings")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "price_index_vs_exports.png", dpi=150)
    plt.close(fig)


def main():
    refresh = "--refresh" in sys.argv
    DATA_DIR.mkdir(exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    df = load_wb(refresh)
    prices, last_month = load_prices(refresh)
    pv = price_volume(df, prices)
    idx = export_price_index(df, prices)
    last = int(df.dropna(subset=["gold", "exports_usd"]).index.max())
    gdp = json.loads(fetch_bytes(f"https://www.imf.org/external/datamapper/api/v1/NGDPD/{COUNTRY}",
                                 DATA_DIR / "imf_NGDPD.json", refresh).read_text())
    gdp_last = float(gdp["values"]["NGDPD"][COUNTRY][str(last)])
    exp = exposure(df, last, gdp_last)
    chk = checks(df, pv, idx, last_month)

    mix = df.loc[START:, ["exports_usd", "gold", "food", "fuel", "ores_metals", "agri_raw", "manufactures", "other"]]
    mix = mix.assign(hhi=hhi(df).loc[START:])
    mix.round(3).to_csv(OUT_DIR / "export_mix.csv", index_label="year")
    pv.round(2).to_csv(OUT_DIR / "price_vs_volume.csv", index=False)
    idx.round(2).to_csv(OUT_DIR / "export_price_index.csv", index_label="year")
    exp.round(3).to_csv(OUT_DIR / f"exposure_{last}.csv", index=False)
    prices.round(3).to_csv(OUT_DIR / "annual_prices.csv", index_label="year")
    chk.to_csv(OUT_DIR / "checks.csv", index=False)
    chart_mix(df)
    chart_cocoa(pv, prices)
    chart_index(idx)

    pd.set_option("display.width", 200)
    print(chk.to_string(index=False), "\n")
    print(mix.round(1).to_string(), "\n")
    print(pv[pv.year >= 2019].round(1).to_string(index=False), "\n")
    print(idx.round(1).to_string(), "\n")
    print(f"Exposure, {last} (GDP ${gdp_last:.1f}bn):")
    print(exp.round(2).to_string(index=False))
    print(f"\nOutputs written to {OUT_DIR}")


if __name__ == "__main__":
    main()
