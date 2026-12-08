# IE 421 - Data Science for Engineers Term Project (Please keep this main title in Readme as it is)

## When Oil Markets Shake, Do Burgers Tell a Different Story? A Big Mac Index Analysis
This project investigates the relationship between oil price movements and purchasing power differences measured through The Economist's Big Mac Index. Using 2000-2026 data, we examine whether changes in Brent crude oil prices are associated with changes in Big Mac currency valuation gaps.
The analysis combines three sources: The Economist's Big Mac Index, Brent crude oil prices from the U.S. Energy Information Administration, and oil production and consumption statistics from the Energy Institute. Their different time resolutions are integrated into one country-edition panel.
We ask three questions. First, does the relationship between oil price changes and valuation gaps differ during calm and high-movement oil market periods? Second, has this relationship remained stable across historical periods? Third, do oil exporters and importers show different valuation patterns, as oil gets more expensive and in today's market (2023 onwards, Brent $62-84)?
We use exploratory analysis, correlation analysis, bootstrap confidence intervals, and static, interactive, and animated visualizations to investigate these questions. Findings are interpreted as associations rather than causal effects, with attention to data coverage, measurement limitations, exchange-rate regimes (such as Venezuela's 2015 move from 52 to 197 bolívares per dollar at an unchanged menu price), and the assumptions behind oil-export classifications.
## Student Names
Members: Emir Karaçayır (123203010) · Emirhan Ahmet Yılmaz (122203035) · Berke Naim Özer (123203098) · Ahmet Halit Yalangün (123203034)

## Files (Explain each of them with a sentence)
- `data/`: Contains the cleaned Big Mac Index, Brent crude oil prices, Energy Institute oil production and consumption data, and the merged analytical dataset. Full dataset descriptions, sources, and cleaning decisions are documented in data/README.md. Raw downloads are stored in data/raw/ and are not committed.
- `scripts/`: Contains the scripts for downloading, cleaning, analyzing, and visualizing the data. download_data.py downloads the original Big Mac and EIA Brent data; preprocess.py cleans, validates, and merges the datasets, including Energy Institute PDF extraction; eda.ipynb performs exploratory analysis; and figures.py generates all static, interactive, and animated figures in visuals/. `scripts/fonts/` holds the DM Sans and Instrument Serif fonts (SIL Open Font License) used by index.html, oil_bubbles.html and the static figures; without it, figures.py falls back to DejaVu Sans.
- `visuals/`: Includes the generated figures. `figure1.png` shows the relationship between Brent oil-price changes and Big Mac valuation-gap changes during calm and high-movement periods, with 95% confidence bands; `figure2.png` tracks how this relationship changes over time with a rolling ten-edition slope (2000-2026); `figure3.png` compares the distribution of valuation gaps for oil exporters and importers on a log scale; `figure4.png` compares exporter and importer valuation gaps across three Brent price bands fixed in advance (below $60, $60-90, above $90) plus a shaded "today's market" group with every edition from 2023 on, marking Venezuela and Argentina and reporting each lead with and without them; `interactive_explorer.html` is an interactive chart of every economy's valuation gap over time with exporter and importer medians, oil-role and region filters, hover and click selection of any economy, zoom and reset; `oil_bubbles.html` is an animated bubble chart of oil balance against valuation gap, year by year, with a dashed trend line that gives every economy equal weight so the reader follows the direction rather than the largest bubbles. Each figure also writes a CSV with the numbers it shows.
- `index.html`: Main webpage for GitHub Pages hosting. It tells the data story as one scrolling sequence: the Venezuela exchange-rate hook, a Brent backdrop strip showing the oil price at every edition (2011-14 above $90, 2023-26 at $62-84), four numbered findings linked by bridge questions, the two interactive figures tied to their research questions, and a conclusion (styles are included in the file).
- `scripts/theme/`: Readable source of the website theme (3D burger and oil barrel animation with Three.js and GSAP, Anton font under the SIL Open Font License). The built version is embedded in `index.html`. It does not change any figure or number.
- `PROPOSAL.md`, `AI_USAGE.md`: Contain the project proposal and documentation of AI-assisted work.
- `requirements.txt`:  Lists the Python libraries required to run the project.
- `.github/`: Contains the automated repository checks provided by the course.

## How to run (from the repository root)
```
pip install -r requirements.txt
python scripts/download_data.py
python scripts/preprocess.py --allow-ei-snapshot
jupyter nbconvert --to notebook --execute --inplace scripts/eda.ipynb
python scripts/figures.py
```
For the PDF-based alternative, replace the preprocessing command with:
```
python scripts/preprocess.py --ei-source pdf
```
`figures.py` uses a fixed random seed (421) for its bootstrap intervals, so repeated runs produce the same figures. To regenerate only the four static PNGs, run `python scripts/figures.py --static-only`.

Reproducibility of the sources: the Brent series is the EIA daily Europe Brent spot price, which is also published on FRED as `DCOILBRENTEU`. Oil production and consumption come from the Energy Institute's Statistical Review of World Energy consolidated dataset, a free download after registration. `interactive_explorer.html` loads the Plotly library from a CDN, so viewing it needs an internet connection.
## Key findings
- Oil-price movements (RQ1): Big Mac valuation gaps tend to move with Brent in both calm and high-movement intervals. A +10% Brent move goes with about +2.6 percentage points in calm intervals (95% CI 1.0 to 4.7) and +1.0 in high-movement intervals (95% CI 0.2 to 1.7). The two intervals overlap, so the data do not separate the two regimes. Brent and the index are both quoted in US dollars, so part of this co-movement may reflect a common dollar cycle.

- Historical variation (RQ2): Oil swings move the index less than they used to. A +10% Brent move went with +1.3 to +3.3 percentage points in ten-edition windows ending by 2015, and with −0.5 to 0 in windows starting in 2017 or later.

- Exporter/importer comparison (RQ3): Over 2000-2026 the two groups largely overlap. Oil role accounts for about 2% of the variance in valuation gaps, and exporters' median gap is 7 percentage points closer to parity than importers' (95% CI −8 to +23). Above $90 Brent the exporters' lead is 16 points, but without Venezuela and Argentina, whose official exchange rates were controlled, it is 5 points. In today's market (the eight editions since 2023, Brent $62-84) exporters sit about 15 points closer to parity (95% CI 12 to 17), and about 14 without Venezuela and Argentina (95% CI 12 to 17). The year-by-year rank correlation between oil balance and valuation gap is weak for most of the period (about 0.10 on average up to 2022) and highest from 2023 on (about 0.32).

- Reading Figures 2 and 6 together: Figure 2 asks whether gaps move when oil moves, and that link has faded. Figure 6 asks where economies sit in a given year, and there exporters have moved closer to parity. Both patterns are descriptive and do not establish causation; the recent one rests on a short window and is best read as a pattern worth watching.

## Hosting
The project website is prepared for hosting using GitHub Pages.

Repository: https://github.com/BILGI-IE-421/ie421-2026-2027-1-termproject-data-pilgrims

Website: https://bilgi-ie-421.github.io/ie421-2026-2027-1-termproject-data-pilgrims/
