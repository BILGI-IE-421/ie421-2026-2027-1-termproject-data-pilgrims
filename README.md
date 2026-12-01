# IE 421 - Data Science for Engineers Term Project (Please keep this main title in Readme as it is)

## When Oil Markets Shake, Do Burgers Tell a Different Story? A Big Mac Index Analysis
This project investigates the relationship between global oil price movements and purchasing power differences measured through The Economist's Big Mac Index. Using historical data covering 2000-2026, we examine whether changes in Brent crude oil prices are associated with changes in Big Mac currency valuation gaps across economies.
The analysis combines three data sources: The Economist's Big Mac Index, Brent crude oil prices from the U.S. Energy Information Administration (EIA), and oil production and consumption statistics from the Energy Institute. These datasets have different temporal resolutions and are integrated into one country-edition analytical panel.
Our research focuses on three questions. First, does the relationship between oil price changes and Big Mac valuation gaps differ during calm and high-movement oil market periods? Second, has this relationship remained stable across historical periods? Third, do economies classified as oil exporters and importers exhibit different valuation patterns?
We use exploratory data analysis, descriptive statistics, correlation analysis, bootstrap confidence intervals, and static, interactive, and animated visualizations to investigate these questions. The findings are interpreted as statistical associations rather than causal effects, with particular attention to historical data coverage, measurement limitations, and assumptions underlying oil-export classifications.
## Student Names
Members: Emir Karaçayır (123203010) · Emirhan Ahmet Yılmaz (122203035) · Berke Naim Özer (123203098) · Ahmet Halit Yalangün (123203034)

## Files (Explain each of them with a sentence)
- `data/`: Contains the cleaned Big Mac Index, Brent crude oil prices, Energy Institute oil production and consumption data, and the merged analytical dataset. Full dataset descriptions, sources, and cleaning decisions are documented in data/README.md. Raw downloads are stored in data/raw/ and are not committed.
- `scripts/`: Contains the scripts for downloading, cleaning, analyzing, and visualizing the data. download_data.py downloads the original Big Mac and EIA Brent data; preprocess.py cleans, validates, and merges the datasets, including Energy Institute PDF extraction; eda.ipynb performs exploratory analysis; and figures.py generates all static, interactive, and animated figures in visuals/.
- `visuals/`: Includes the generated figures. `figure1.png` shows the relationship between Brent oil-price changes and Big Mac valuation-gap changes during calm and high-movement periods, with 95% confidence bands; `figure2.png` tracks how this relationship changes over time with a rolling ten-edition slope (2000-2026); `figure3.png` compares the distribution of valuation gaps for oil exporters and importers on a log scale; `figure4.png` compares exporter and importer valuation gaps across three Brent price bands (below $60, $60-90, above $90) with box plots; `interactive_explorer.html` is an interactive chart of every economy's valuation gap over time with exporter and importer medians; `oil_bubbles.html` is an animated bubble chart of oil balance against valuation gap, year by year. Each figure also writes a CSV with the numbers it shows.
- `index.html`: Main webpage for GitHub Pages hosting; it tells the data story and embeds all six figures (styles are included in the file).
- `PROPOSAL.md`, `AI_USAGE.md`: Contain the project proposal and documentation of AI-assisted work.
- `requirements.txt`:  Lists the Python libraries required to run the project.
- `.github/`: Contains the automated repository checks provided by the course.

## How to run (from the repository root)
List the commands that reproduce your results, in the order they must be run.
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
`figures.py` uses a fixed random seed for its bootstrap intervals, so repeated runs produce the same figures. The two HTML figures load the Plotly library from a CDN, so viewing them needs an internet connection.
## Key findings
- Oil-price movements (RQ1): Big Mac valuation gaps tend to rise with Brent in both calm and high-movement intervals. A +10% Brent move goes with about +2.6 percentage points in calm intervals (95% CI 1.0 to 4.7) and +1.0 in high-movement intervals (95% CI 0.2 to 1.7); the two intervals overlap, so the regimes cannot be clearly told apart.

- Historical variation (RQ2): The relationship is not stable. A +10% Brent move went with +1.3 to +3.3 percentage points in ten-edition windows ending by 2015, but with −0.5 to 0 in windows starting in 2017 or later.

- Exporter/importer comparison (RQ3): Oil role explains only about 2% of the variance in valuation gaps; exporters' median gap is 7 percentage points closer to parity than importers' (95% CI −8 to +23). Above $90 Brent the exporter–importer difference rises to 16 points, but without Venezuela and Argentina, whose exchange rates were controlled, it is 5 points. Measured as a continuous oil balance, the link is weak but tighter in years of expensive oil (rank correlation 0.20 when Brent is at $90 or more versus 0.11 otherwise). These patterns are descriptive and do not establish causation.

## Hosting
The project website is prepared for hosting using GitHub Pages.

Repository: https://github.com/BILGI-IE-421/ie421-2026-2027-1-termproject-data-pilgrims

Website: https://bilgi-ie-421.github.io/ie421-2026-2027-1-termproject-data-pilgrims/
