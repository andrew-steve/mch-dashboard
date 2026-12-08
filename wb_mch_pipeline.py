"""
Maternal & Child Mortality data pipeline for Tableau.

Pulls maternal and child mortality indicators (plus key drivers) from the
World Bank API, joins country metadata (region, income group, ISO3 code for
Tableau maps) and writes ONE tidy table, one row per country per year.

Output:
  * data/mch_data.csv (always)
  * a Google Sheet tab named "data" (when GOOGLE_SHEET_ID is set), which
    Tableau Public re-reads automatically every 24 hours.

Run:   python wb_mch_pipeline.py   (inside the activated .venv)
Needs: pip install -r requirements.txt
"""
import os, sys, time, json
import requests
import pandas as pd

API = "https://api.worldbank.org/v2"
START_YEAR = 2000

# code -> short column name used in Tableau
INDICATORS = {
    "SH.STA.MMRT":       "Maternal mortality ratio (per 100k live births)",
    "SH.MMR.DTHS":       "Maternal deaths",
    "SH.MMR.RISK":       "Lifetime risk of maternal death (1 in N)",
    "SH.DYN.MORT":       "Under-5 mortality rate (per 1k live births)",
    "SH.DTH.MORT":       "Under-5 deaths",
    "SP.DYN.IMRT.IN":    "Infant mortality rate (per 1k live births)",
    "SH.DYN.NMRT":       "Neonatal mortality rate (per 1k live births)",
    "SH.DTH.NMRT":       "Neonatal deaths",
    "SH.STA.BRTC.ZS":    "Births attended by skilled staff (%)",
    "SH.STA.ANVC.ZS":    "Pregnant women receiving prenatal care (%)",
    "SH.IMM.MEAS":       "Measles immunisation (% children 12-23m)",
    "SH.IMM.IDPT":       "DPT immunisation (% children 12-23m)",
    "SH.XPD.CHEX.PC.CD": "Health expenditure per capita (US$)",
    "SP.POP.TOTL":       "Population",
}

# SDG 2030 targets, used for reference lines / "on track" flags in Tableau
SDG_MMR, SDG_U5MR, SDG_NMR = 70, 25, 12


def get_json(url, params, tries=4):
    for i in range(tries):
        try:
            r = requests.get(url, params=params, timeout=60)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"  retry {i+1} after error: {e}")
            time.sleep(3 * (i + 1))


def fetch_paged(path, **params):
    """Fetch every page of a World Bank API endpoint."""
    params = {"format": "json", "per_page": 20000, **params}
    out, page = [], 1
    while True:
        meta, *rest = get_json(f"{API}/{path}", {**params, "page": page})
        rows = rest[0] if rest and rest[0] else []
        out.extend(rows)
        if page >= int(meta.get("pages", 1)):
            return out
        page += 1


def countries():
    rows = fetch_paged("country")
    df = pd.DataFrame([{
        "ISO3": c["id"],
        "Country": c["name"],
        "Region": c["region"]["value"],
        "Income group": c["incomeLevel"]["value"],
        "Latitude": pd.to_numeric(c.get("latitude") or None, errors="coerce"),
        "Longitude": pd.to_numeric(c.get("longitude") or None, errors="coerce"),
    } for c in rows])
    # drop regional/income aggregates such as "World" or "Sub-Saharan Africa"
    return df[df["Region"] != "Aggregates"].reset_index(drop=True)


def indicator(code):
    rows = fetch_paged(f"country/all/indicator/{code}", date=f"{START_YEAR}:2100")
    return pd.DataFrame([{
        "ISO3": r["countryiso3code"],
        "Year": int(r["date"]),
        "value": r["value"],
    } for r in rows if r.get("countryiso3code")])


def build():
    print("Fetching country list ...")
    meta = countries()
    frames = []
    for code, name in INDICATORS.items():
        print(f"Fetching {code} - {name}")
        df = indicator(code).rename(columns={"value": name})
        frames.append(df.set_index(["ISO3", "Year"]))
    wide = pd.concat(frames, axis=1).reset_index()
    data = meta.merge(wide, on="ISO3", how="inner")

    # keep only country-years that have at least one mortality value
    mort_cols = [INDICATORS[c] for c in ("SH.STA.MMRT", "SH.DYN.MORT", "SH.DYN.NMRT", "SP.DYN.IMRT.IN")]
    data = data.dropna(subset=mort_cols, how="all")

    # helper columns for Tableau
    data["SDG target MMR"] = SDG_MMR
    data["SDG target U5MR"] = SDG_U5MR
    data["SDG target NMR"] = SDG_NMR
    data["MMR on track (<=70)"] = data[INDICATORS["SH.STA.MMRT"]].le(SDG_MMR).where(data[INDICATORS["SH.STA.MMRT"]].notna())
    data["U5MR on track (<=25)"] = data[INDICATORS["SH.DYN.MORT"]].le(SDG_U5MR).where(data[INDICATORS["SH.DYN.MORT"]].notna())
    data["Last refreshed (UTC)"] = pd.Timestamp.utcnow().strftime("%Y-%m-%d %H:%M")
    return data.sort_values(["Country", "Year"]).reset_index(drop=True)


def push_to_sheet(df, sheet_id, creds_json):
    import gspread
    from google.oauth2.service_account import Credentials
    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    info = json.loads(creds_json) if creds_json.strip().startswith("{") else json.load(open(creds_json))
    gc = gspread.authorize(Credentials.from_service_account_info(info, scopes=scopes))
    sh = gc.open_by_key(sheet_id)
    try:
        ws = sh.worksheet("data")
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet("data", rows=1, cols=1)
    out = df.astype(object).where(df.notna(), "")
    ws.clear()
    ws.resize(rows=len(out) + 1, cols=len(out.columns))
    ws.update([list(out.columns)] + out.values.tolist(), value_input_option="RAW")
    print(f"Google Sheet updated: {len(out)} rows")


if __name__ == "__main__":
    df = build()
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(here, "data"); os.makedirs(out_dir, exist_ok=True)
    df.to_csv(os.path.join(out_dir, "mch_data.csv"), index=False)
    print(f"Wrote data/mch_data.csv: {len(df)} rows, {df['ISO3'].nunique()} countries, "
          f"{df['Year'].min()}-{df['Year'].max()}")
    sheet_id = os.environ.get("GOOGLE_SHEET_ID")
    creds = os.environ.get("GOOGLE_CREDENTIALS")   # JSON text or path to key file
    if sheet_id and creds:
        push_to_sheet(df, sheet_id, creds)
    else:
        print("GOOGLE_SHEET_ID / GOOGLE_CREDENTIALS not set: skipped Google Sheet upload.")
