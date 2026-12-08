# Maternal & Child Mortality Tracker

An automated Tableau Public dashboard that tracks maternal, under-5 and neonatal
mortality for every country since 2000, measured against the 2030 SDG targets.

```
World Bank API ──► wb_mch_pipeline.py ──► Google Sheet ──► Tableau Public ──► stakeholders
                   (GitHub Actions,        ("data" tab)     (re-reads the
                    every Monday 06:00 SAST)                 sheet every 24 h)
```

## Project layout

| Path | What it is |
| --- | --- |
| `wb_mch_pipeline.py` | Pulls 14 World Bank indicators and builds one row per country per year |
| `requirements.txt` | Python packages, installed into a virtual environment |
| `.github/workflows/refresh-data.yml` | Weekly schedule that runs the pipeline on GitHub |
| `data/` | Local CSV output (git-ignored) |
| `credentials/` | Put the Google service-account key here (git-ignored, never committed) |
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

To also update the Google Sheet locally, set two environment variables first:

| Variable | Value |
| --- | --- |
| `GOOGLE_SHEET_ID` | The ID from the sheet URL (between `/d/` and `/edit`) |
| `GOOGLE_CREDENTIALS` | `credentials/service-account.json` |

## Automated refresh

The workflow runs every Monday at 04:00 UTC and can be started by hand from the
**Actions** tab (**Run workflow**). It needs two repository secrets
(**Settings → Secrets and variables → Actions**):

- `GOOGLE_SHEET_ID`
- `GOOGLE_CREDENTIALS`: the full contents of the service-account JSON key

## Data source

World Bank World Development Indicators (UN MMEIG maternal mortality and UN IGME
child mortality estimates), licensed CC BY 4.0.
