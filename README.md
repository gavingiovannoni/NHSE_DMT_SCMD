# Analysis code: variation in high-efficacy DMT for MS across NHS trusts in England (DTB paper)

Python 3.10+ with `pandas`, `numpy`, `scipy` and `openpyxl` (`pip install pandas numpy scipy openpyxl`).

## Input data

The scripts need the source workbook, **"MS DMT prescribing by NHS trust SCMD, Apr 2021 to Sep 2026.xlsx"**. It was built from NHSBSA Secondary Care Medicines Data (provisional, indicative price) and has these sheets:

- `Trust x drug x FY`: estimated patients by trust, drug and financial year, already annualised.
- `National monthly`
- `Trusts`
- `Dosing assumptions`

The workbook is not in this folder. The scripts read it from a fixed path: `/tmp/data/dmt.xlsx` in script 01 and `/tmp/data/wb.xlsx` in script 02. Copy the workbook to those paths, or edit the path at the top of each script.

## Scripts, in run order

| Script | What it does | Paper outputs |
|---|---|---|
| `01_variation_build.py` | Maps merged trusts to their successors, classifies centres, and builds national, group and trust-level datasets. Runs the funnel statistics (z, φ), the Mann–Whitney and Spearman tests, the sensitivity analyses and the IRT adjustment. Writes JSON to `/tmp/work/ds/`. | Figures 1–3, Table 2, supplementary S4, headline numbers |
| `02_ratio_analyse.py` | Builds the teriflunomide : anti-CD20 ratio by trust, group and year, and runs the Monte Carlo relapse model (200,000 draws, ICER NMA rate ratios, baseline ARR 0.22). Writes `/tmp/work/results.json` and `trust_year.csv`. | Figures 4–5, relapse estimates |
| `03_ratio_build.py` | Turns `results.json` into the ratio and relapse datasets in `/tmp/work/out/`. It embeds the code of scripts 02 and 03, so it reads them from `/tmp/work/analyse.py` and `/tmp/work/build.py`. Copy them there first. | Figures 4–5 data |
| `04_confidence_intervals.py` | Calculates the 95% CIs shown as shaded bands: Wilson intervals for shares (Figures 1–2) and log-ratio Poisson intervals for the ratio (Figure 4). Also writes the stacked-band helper columns used in the Google Sheet. | Figure 1–2 and 4 CIs and legends |
| `05_supplement_table.py` | Builds supplementary table S4: trust shares with Wilson CIs and z. | Supplementary file S4 |
| `06_make_bib.py` | Writes `references.bib` from PubMed metadata saved as JSON (`/tmp/work/pm1.json`). Grey-literature entries are hard-coded. | `references.bib` |

### Example run

```bash
mkdir -p /tmp/data /tmp/work && cp "<workbook>.xlsx" /tmp/data/dmt.xlsx && cp /tmp/data/dmt.xlsx /tmp/data/wb.xlsx
cp 02_ratio_analyse.py /tmp/work/analyse.py && cp 03_ratio_build.py /tmp/work/build.py
python 01_variation_build.py
python /tmp/work/analyse.py && python /tmp/work/build.py
python 04_confidence_intervals.py /tmp/work/ds /tmp/work/out
python 05_supplement_table.py /tmp/work/ds
```

## Notes

- **Where these scripts came from.** Scripts 01–03 are the scripts as they were run:
  - Script 01 was recovered from the metadata embedded in the report's datasets.
  - Scripts 02 and 03 are copied from `ms-dmt-report/teriflunomide-ratio/`.

  Scripts 04 and 05 were written afterwards. They reproduce the CI values and the supplementary table from those outputs. A test run gave the same Figure 4 CIs as the paper.
- **How the figures were made.** The figures themselves were drawn as Google Sheets charts, linked into the Google Slides deck, with no plotting script. The chart data are in `figure_data.xlsx` and in the "figure data (charts)" Google Sheet.
- **Uncertainty is understated.** All the statistical tests and CIs treat estimated patients as exact counts. Estimated patients are derived from quantities issued, so the intervals are narrower than the real uncertainty.
