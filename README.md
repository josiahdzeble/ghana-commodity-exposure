# How exposed are Ghana's exports to gold, cocoa and oil prices?

Gold, cocoa and oil make up about nine-tenths of what Ghana sells abroad. This project measures how concentrated those exports are, splits changes in export earnings into world-price and volume effects, and estimates what a price fall in each commodity would cost. It uses World Bank export data and the World Bank's monthly commodity prices (the "Pink Sheet").

![Export mix](outputs/figures/export_mix.png)

## Key findings

**1. Ghana has become more dependent on gold.** Gold rose from 37% of merchandise exports in 2019 to 63% in 2025, and gold, cocoa and oil together reached 92%. The concentration index (Herfindahl, 0 to 1) rose from 0.29 to 0.45, its highest since 2010.

**2. Ghana missed most of the 2024 cocoa boom.** World cocoa prices rose 123% in 2024, yet Ghana's food export earnings, which are mostly cocoa, fell 0.3%. Everything other than the world price, mainly lower shipments and cocoa sold forward at earlier, lower prices, cut earnings by 55%. Earnings then doubled in 2025 (+103%) while the world price rose only 6%, as the higher prices came through. In 2023 prices rose 37% while earnings fell 17%.

![Cocoa](outputs/figures/cocoa_price_vs_earnings.png)

**3. The 2025 export jump was gold: about 60% price, 40% volume.** Merchandise exports rose 62% to $31.1 billion. Gold earnings rose 86% to $19.6 billion: the gold price rose 44% and the implied volume 29%.

**4. Oil is fading.** Fuel earnings halved from $5.4 billion in 2022 to $2.7 billion in 2025. Brent fell 31% over that time, and implied volumes fell about 10% a year from 2023 to 2025.

**5. World prices explain only part of the swings.** A Ghana export price index (last year's export shares × this year's price changes) explains 42% of the year-to-year variation in export earnings. The biggest misses are years of new supply: 2011, when oil came on stream, and 2025, when gold volumes jumped.

![Price index vs exports](outputs/figures/price_index_vs_exports.png)

## What a 10% price fall would cost (2025 export mix)

| Commodity | Share of exports | Exports ($bn) | Loss from a 10% price fall ($bn) | Loss (% of GDP) |
|---|---|---|---|---|
| Gold | 63% | 19.6 | 2.0 | 1.7% |
| Food (mostly cocoa) | 20% | 6.1 | 0.6 | 0.5% |
| Fuel (crude oil) | 9% | 2.7 | 0.3 | 0.2% |

A 10% fall in the gold price would cost Ghana about as much foreign exchange as a 30% fall in the cocoa price. That matters for the cedi: about half of Ghana's public debt is in foreign currency (see the debt project in this portfolio), so a gold price fall would hit both the trade balance and the cost of debt.

## Checks

| Check | Result | Status |
|---|---|---|
| Years with the export mix missing | 2020 (skipped, not filled in) | PASS |
| Remainder (gold) share never negative | minimum 26.7% | PASS |
| Remainder tracks the gold price | correlation 0.55, 18 years | PASS |
| Price index vs World Bank terms-of-trade index | correlation 0.78, 18 years | PASS |
| Price index vs actual change in exports | correlation 0.65, R² 0.42, 19 years | PASS |
| Pink Sheet prices run to | December 2025 | PASS |

## Method and limits

- **Gold is a remainder.** The World Bank groups exports into food, fuel, ores and metals, agricultural raw materials and manufactures. Non-monetary gold (SITC 971) belongs to none of them, so gold is measured as 100% minus the five groups. The remainder also picks up anything else unclassified, so it is an upper bound on gold. The check that it moves with the gold price supports reading it as gold, but the 2010 to 2011 swing (64% to 27%) looks too large and should be read with care.
- **Food is not all cocoa.** Food exports also include fish, cashew and other products; cocoa beans and cocoa products are the bulk.
- **"Volume" means everything that isn't the world price.** For cocoa that includes forward sales: Ghana sells much of each crop ahead of time, so realised prices lag the world price.
- **Shares come from UN trade data via the World Bank**, which can differ from Bank of Ghana figures.
- Annual prices are calendar-year averages of the monthly Pink Sheet series (gold: London, $/troy oz; cocoa: ICCO, $/kg; Brent, $/barrel).

## Run it

```
pip install -r requirements.txt
python src/pipeline.py            # uses the data saved in data/
python src/pipeline.py --refresh  # downloads the data again
```

If the Pink Sheet download is refused, download `CMO-Historical-Data-Monthly.xlsx` from the World Bank Commodity Markets page in a browser and save it in `data/`.

Outputs: `outputs/export_mix.csv`, `outputs/price_vs_volume.csv`, `outputs/export_price_index.csv`, `outputs/exposure_2025.csv`, `outputs/annual_prices.csv`, `outputs/checks.csv`, and the charts in `outputs/figures/`.

## Data

- World Bank World Development Indicators: merchandise exports and export shares by product group, net barter terms of trade
- World Bank Commodity Price Data (Pink Sheet), monthly, to December 2025
- IMF World Economic Outlook, October 2026: GDP in dollars

## Next steps

- Use Bank of Ghana or UN Comtrade product data to measure gold and cocoa directly instead of as a remainder.
- Add cocoa production data from COCOBOD to separate lower output from forward pricing.
- Link export earnings to the cedi and the Bank of Ghana's reserves.

---
Author: Josiah Dzeble. Built with Python (pandas, matplotlib), with help from an AI coding assistant; all results were checked against the World Bank sources.
