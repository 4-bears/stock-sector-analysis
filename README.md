# Stock Sector Analysis

## What this project does
This project scrapes U.S. stock and sector data from Finviz, uploads it to Supabase, and performs sector-relative analysis to identify potential mean-reversion trading opportunities.

---

## Workflow

1. Scrape stock data and sector performance data from Finviz  
2. Clean and process the data  
3. Upload structured data to Supabase  
4. Fetch data using Supabase API  
5. Analyze sector performance trends  
6. Compare stock performance against sector benchmarks  

---

## Analysis Logic (Core Idea)

This project is based on a **sector-relative mean reversion strategy**.

---

### 1. Sector Analysis
- Sector performance is analyzed across multiple timeframes (weekly → yearly)
- This identifies:
  - **Strong / overheated sectors**
  - **Weak / lagging sectors**

---

### 2. Stock vs Sector Comparison
- Each stock is compared to its sector benchmark across multiple timeframes
- A multiplier is used to measure how extreme a stock’s performance is relative to its sector

---

### 3. Trading Logic

#### 🟥 Strong sector → short overextended stocks
- If a sector shows strong sustained outperformance:
  - It is considered an **overheated sector**
- Inside that sector:
  - Stocks that significantly outperform the sector benchmark are selected
- These stocks may be:
  - overbought
  - overcrowded
  - overextended relative to the sector
- → These are potential **short candidates**

---

#### 🟩 Weak sector → long oversold stocks
- If a sector shows sustained underperformance:
  - It is considered a **weak / lagging sector**
- Inside that sector:
  - Stocks that significantly underperform the sector benchmark are selected
- These stocks may be:
  - oversold
  - excessively weak
  - potential rebound candidates during sector rotation
- → These are potential **long candidates**

---

### Summary
- Strong sector + extremely strong stocks → potential shorts
- Weak sector + extremely weak stocks → potential longs

---

## Project Files

### scraper_data_upload.py
- Scrapes stock and sector data from Finviz
- Cleans and processes raw data
- Uploads structured data into Supabase tables

### api_supabase_data_analysis.py
- Fetches data from Supabase via API
- Performs sector-relative analysis
- Detects overextended and oversold stocks