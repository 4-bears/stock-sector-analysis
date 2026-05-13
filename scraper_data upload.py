import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import numpy as np

# Pagination reader
def get_total_pages():
    url = "https://finviz.com/screener?v=111&f=geo_usa"
    headers = {"User-Agent": "Mozilla/5.0"}
    res = requests.get(url, headers=headers)
    soup = BeautifulSoup(res.text, "html.parser")

    page_links = soup.select("a[href*='screener?v=111&f=geo_usa&r=']")
    page_numbers = []
    for link in page_links:
        try:
            num = int(link.get_text(strip=True))
            page_numbers.append(num)
        except ValueError:
            continue
    if page_numbers:
        return max(page_numbers)
    return 0

# Table scraper
def scrape_table(
    base_url,
    table_class,
    pages=1,
    paginated=True
):

    headers = {"User-Agent": "Mozilla/5.0"}

    all_data = []
    columns = []

    # Pagination or not
    if not paginated:
        page_starts = [None]
    else:
        page_starts = range(1, pages * 20 + 1, 20)

    for start in page_starts:

        if paginated:
            url = base_url.format(start)
        else:
            url = base_url

        print(f"Scraping: {url}")
        res = requests.get(url, headers=headers)
        soup = BeautifulSoup(res.text, "html.parser")

        table = soup.find("table", class_=table_class)
        if not table:
            print("❌ Table not found")
            continue

        rows = table.find_all("tr")
        if not columns:
            header_cells = rows[0].find_all("th")
            columns = [cell.get_text(strip=True) for cell in header_cells]

        for row in rows[1:]:
            cells = row.find_all("td")
            row_data = [cell.get_text(strip=True) for cell in cells]
            if len(row_data) == len(columns):
                all_data.append(row_data)

        time.sleep(1)

    return pd.DataFrame(all_data, columns=columns)




# ===========================================================================================
# Section 1. Scapre all stocks with sector and performance data + all sector performance data
# ===========================================================================================
# Stock Overview
overview_df = scrape_table(
    base_url="https://finviz.com/screener?v=111&f=geo_usa&r={}",
    table_class="screener_table",
    pages=get_total_pages(),
    paginated=True
)

# Stock Performance
performance_df = scrape_table(
    base_url="https://finviz.com/screener?v=141&f=geo_usa&r={}",
    table_class="screener_table",
    pages=get_total_pages(),
    paginated=True
)

# Sector performance
sector_df = scrape_table(
    base_url="https://finviz.com/groups.ashx?g=sector&v=141&o=name",
    table_class="groups_table",
    paginated=False
)




# ===========================================================================================
# Section 2. Data cleaning for StockSector_Performance (merged) + Sector_Performance (cut)
# ===========================================================================================
# 1. StockSector_Performance (merge both DataFrames on Ticker/Symbol) + Sector_Performance (cut out target columns for step 2.5)
merged_df = pd.merge(overview_df, performance_df, on="Ticker", suffixes=("_overview", "_performance"))
cut_df = sector_df[["Name", "Perf Week", "Perf Month", "Perf Quart", "Perf Half", "Perf Year"]]

# 2. Clean data
# 2.1. Choose the target columns related to performance, and format column names
df = merged_df[['Ticker', 'Company', 'Sector', 'Industry', 'Market Cap', 'Price_overview', 'Change_overview', 'Volume_overview', 'Perf Week', 'Perf Month', 'Perf Quart', 'Perf Half', 'Perf Year', 'Perf 3Y', 'Perf 5Y', 'Perf 10Y']]
df.columns = [col.lower().replace(" ", "_") for col in df.columns]
# 2.2. To ensure there is at least one year of performance data, by removing every row with only '-' in any of these columns
columns_to_check = ['perf_week', 'perf_month', 'perf_quart', 'perf_half', 'perf_year']
df = df[(df[columns_to_check].apply(lambda x: x.str.strip() != "-")).all(axis=1)]
# 2.3. Replace '-' to '0' in the numeric rows
cols = ["market_cap","price_overview","change_overview","volume_overview",
        "perf_week","perf_month","perf_quart","perf_half","perf_year",
        "perf_3y","perf_5y","perf_10y"]
df.loc[:, cols] = df[cols].apply(lambda x: x.str.strip().replace("-", "0"))
# 2.4. Change ['B', 'M'] to data in the column of market_cap
def convert_market_cap(x):
    if x.endswith("B"):
        return float(x[:-1]) * 1e9
    elif x.endswith("M"):
        return float(x[:-1]) * 1e6
    else:
        return float(x)
df["market_cap"] = df["market_cap"].apply(convert_market_cap)
# 2.5. Move "%" from table cells to column names, and format dtypes
# StockSector_Performance Table (df)
perc_cols = ['change_overview','perf_week','perf_month','perf_quart',
             'perf_half','perf_year','perf_3y','perf_5y','perf_10y']
df.rename(columns={c: c+'%' for c in perc_cols}, inplace=True)
df[[c+'%' for c in perc_cols]] = df[[c+'%' for c in perc_cols]].replace('%','',regex=True)

n_cols = ['price_overview','volume_overview'] + [c+'%' for c in perc_cols]
df[n_cols] = df[n_cols].replace(",", "", regex=True).astype(float)
# Sector_Performance Table (cut_df)
cut_df.columns = [col.lower().replace(" ", "_") for col in cut_df.columns]
perc_cols_cut = ['perf_week','perf_month','perf_quart','perf_half','perf_year']
cut_df.rename(columns={c: c+'%' for c in perc_cols_cut}, inplace=True)
cut_df[[c+'%' for c in perc_cols_cut]] = cut_df[[c+'%' for c in perc_cols_cut]].replace('%','',regex=True).astype(float)




# ===========================================================================================
# Section 3. UPLOAD TO SUPABASE
# ===========================================================================================
from supabase import create_client

# 🔑 Replace with your real values
SUPABASE_URL = "your_url_here"
SUPABASE_KEY = "your_secret key_here"

# Create client
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def upload_table(df, table_name):

    records = df.to_dict(orient="records")

    for i in range(0, len(records), 500):
        batch = records[i:i+500]
        supabase.table(table_name).insert(batch).execute()

    print(f"✅ {table_name} upload complete")
# %%
upload_table(df, "StockSector_Performance")
upload_table(cut_df, "Sector_Performance")