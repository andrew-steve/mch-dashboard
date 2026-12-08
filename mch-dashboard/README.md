# Maternal & Child Mortality Tracker

An automated Tableau Public dashboard that tracks maternal, under-5 and neonatal
mortality for every country since 2000, measured against the 2030 SDG targets.

```
World Bank API ──► wb_mch_pipeline.py ──► data/mch_data.csv ──► Google Sheet ──► Tableau Public
                   (GitHub Actions,        (committed to this    (IMPORTDATA     (re-reads the
                    Mondays 06:00 SAST)     public repo)          formula)        sheet daily)
```

No Google Cloud account, API key or password is needed: the repository is
public and the Google Sheet reads the CSV straight from it.

## Project layout

| Path | What it is |
| --- | --- |
| `wb_mch_pipeline.py` | Pulls 14 World Bank indicators and builds one row per country per year |
| `requirements.txt` | Python packages, installed into a virtual environment |
| `.github/workflows/refresh-data.yml` | Weekly schedule: runs the pipeline and commits the CSV |
| `data/mch_data.csv` | The dataset the Google Sheet imports |
| `tableau/` | Exported `.twbx` copies of the workbook, for backup |

## Run it locally

Windows (Command Prompt):

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python wb_mch_pipeline.py
```

macOS / Linux:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python wb_mch_pipeline.py
```

## Google Sheet formula

Put this in cell A1 of the sheet's first tab (replace YOUR-USERNAME):

```
=IMPORTDATA("https://raw.githubusercontent.com/YOUR-USERNAME/mch-dashboard/main/data/mch_data.csv", ",", "en_US")
```

## Data source

World Bank World Development Indicators (UN MMEIG maternal mortality and UN IGME
child mortality estimates), licensed CC BY 4.0.
