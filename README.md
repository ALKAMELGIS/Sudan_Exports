# Sudan's export destinations, 2003–2026

An open dataset and an interactive map of where Sudan's exports went, year by year and quarter by quarter, rebuilt from the Central Bank of Sudan's *Foreign Trade Statistical Digest*.

- **Live map:** https://alkamelgis.github.io/Sudan_Exports/
- **Author:** Mohamed Alkamel, Senior GIS Analyst, Khartoum, Sudan · Alkamelgis@gmail.com
- **Paper:** *From Oil to Gold and Conflict: A Geospatial and Statistical Analysis of Sudan’s Export Destinations and Trade Dynamics (2003–2026)*, in [`paper/`](paper/)
- **Data:** [`data/`](data/), JSON and CSV, US$ thousand as first published

![The interactive map, 2025](paper/figures/sys_overview.png)

**Story:** [Oil, then gold, then war](https://alkamelgis.github.io/Sudan_Exports/story/), the findings in seventeen steps.

## What is here

| Folder | Contents |
|---|---|
| `web/` | The interactive map: one HTML page plus `data.json`, `world.json` and `flags.json`. No server, build step or account. |
| `data/sudan_exports.json` | The reconciled dataset used by the map and the paper. |
| `data/csv/` | The same data as flat tables (by buyer, by good, by buyer and good, by quarter, sources), and every table behind the paper. |
| `data/extraction/` | One file per year as extracted from the digest, with the checks run on it, plus the extraction notes for each group of years. |
| `scripts/` | Everything needed to rebuild the dataset, the analysis, the figures and the paper. |
| `paper/` | The paper (DOCX in which every chart, map and diagram is editable in Word; PDF preview) and its figures (SVG sources for the maps and diagram, screenshots). |

## Run the map

Any static web server works. From the repository root:

```bash
cd web
python3 -m http.server 8000
# open http://localhost:8000
```

To publish it, turn on GitHub Pages for this repository and point it at the `web/` folder, or copy the four files in `web/` to any static host.

### What you can do with it

- Pick a year on the era timeline or press **Play** to watch 2003 to 2026 go by.
- Choose a **report** (full year or a quarter) where the digest gives quarterly country data.
- Tick goods to paint only those on the map. Several can be on at once.
- Colour buyers by their **main good** or by **value**. Point at a legend row to highlight its countries; click to hold it.
- Switch on **Trend over time** to colour buyers by whether their purchases have been rising or falling since 2003.
- Choose a **flow style**: arcs, ribbons, moving shipments, sea routes or straight lines.
- Turn and zoom the globe (wheel, pinch, buttons, `+` `−` `0`) or switch to an Equal Earth map.
- Point at a country to see what it bought in a ring of goods; click to open it and compare its basket with Sudan's.
- Rank buyers along the bottom or group them by region.

## The data

Each year comes from one digest issue: the fourth-quarter (full-year) issue for 2003–2025, the first-quarter issue for 2023 (the only one published that year), and the January–September issue for 2026, with buyers from the January–June issue. Every figure was accepted only if it reconciled with the totals printed in the same issue: goods sum to the total, petroleum plus non-petroleum equals the total, buyers plus "other countries" equal the total, and unit prices are plausible. Nothing is estimated or imputed. See `data/extraction/notes_*.md` for what was checked, corrected or left missing in each year.

Things to know before using the numbers:

- Figures are **as first published**. Later digests revised 2013 (to US$4.79 bn), 2019 (to US$3.73 bn) and 2025 (to US$3.22 bn).
- The digests record **official** exports only. They do not capture smuggled gold.
- The buyer-by-good table could not be read for 2003 and 2009–2011, and covers only the largest buyers in 2006, 2007 and 2021–2023. From 2004 to 2020 it reports crude oil and petroleum products as one column.
- 2023 covers January–March only. 2026 totals cover January–September; 2026 buyers cover January–June.

### `sudan_exports.json` structure

```
years[]: { year, report, period, page, pdf, total, petroleum, non_petroleum,
           commodities: { good_key: value },
           countries:   { ISO3: value },
           cc:          { ISO3: { good_key: value } },
           quarters[]:  { q, total, countries: { ISO3: value } },
           other_countries_value, cperiod, ctotal, notes[] }
commodities: { good_key: { ar, en, color } }
names:       { ISO3: [arabic, english] }
regions:     { ISO3: region }
```

Values are in US$ thousand. `cperiod` and `ctotal` mark years whose buyer figures cover a different period from the total (2026).

## Rebuild everything

Requirements: Node 18+, Python 3.10+ with `numpy pandas scipy matplotlib playwright fonttools openpyxl`, and Chromium for Playwright.

```bash
npm install world-atlas@2 topojson-client@3 topojson-simplify@3 topojson-server@3 i18n-iso-countries@7 d3-geo@3 d3-array@3 docx flag-icons@7
node scripts/build_world.js          # world geometry and country names -> build/
node scripts/halaib.js build/world.json web/world.json   # draw the Halaib Triangle as part of Sudan (1902 administrative line)
python3 scripts/build_dataset.py     # data/extraction/*.json -> web/data.json
python3 scripts/analysis.py          # indices, tests, tables -> data/csv/
python3 scripts/charts.py            # charts -> paper/figures/
node scripts/maps.mjs && python3 scripts/svg2png.py   # static maps -> paper/figures/
node scripts/build.js                # paper -> paper/*.docx
python3 scripts/native_charts.py     # replace chart placeholders with native, editable Word charts
python3 scripts/native_shapes.py     # turn the maps and the pipeline diagram into editable Word shapes
```

## Sources

Central Bank of Sudan, *Foreign Trade Statistical Digest*, quarterly issues 2003–2026: https://cbos.gov.sd/en/publication-type/foreign-trade-statistical-digest. The PDF behind every year is listed in `data/csv/sources.csv` and in the map's About sheet.

Country outlines: Natural Earth via [world-atlas](https://github.com/topojson/world-atlas), with the Halaib Triangle drawn as part of Sudan along the 1902 administrative boundary (the area is disputed with Egypt, which administers it). Flags: [flag-icons](https://github.com/lipis/flag-icons) (MIT). Reading model after *Where We Live, and Where We Don't* by Alexander Bogachev.

## Licence and citation

Code: MIT (see `LICENSE`). Data: CC BY 4.0. Please credit the Central Bank of Sudan as the original source and cite the paper (see `CITATION.cff`).
