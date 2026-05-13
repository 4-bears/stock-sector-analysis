import requests
import pandas as pd
pd.set_option("display.max_rows", None)


def get_table(view_name):

    url = f"https://ewkhbtkceoflfwtmqktg.supabase.co/rest/v1/{view_name}?"

    headers = {
        "apikey": "your_public key_here"
    }

    data = requests.get(url, headers=headers).json()

    return pd.DataFrame(data)




# ===========================================================================================
# Section 1. Fetch data
# ===========================================================================================
stock_df = get_table("stock_api_view")
sector_df = get_table("sector_api_view")




# ===========================================================================================
# Section 2. Data analysis
# ===========================================================================================
# 2.1. Plot sector_performance
import matplotlib.pyplot as plt

perf_cols = ['perf_week%', 'perf_month%', 'perf_quart%', 'perf_half%', 'perf_year%']

df_long = sector_df.melt(
    id_vars='name',
    value_vars=perf_cols,
    var_name='period',
    value_name='performance'
)

df_long['period'] = pd.Categorical(
    df_long['period'],
    categories=perf_cols,
    ordered=True
)

plot_df = df_long.pivot(index='period', columns='name', values='performance')

ax = plot_df.plot(figsize=(16, 10))

for col in plot_df.columns:
    ax.text(
        len(plot_df) - 1,
        plot_df[col].iloc[-1],
        col,
        va='center'
    )

plt.xlabel('Performance Period')
plt.ylabel('Performance (%)')
plt.title('Sector Performance Over Time')
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

# 2.2. Choose the worst sectors to long and best sectors to short
# sector_name choices (Basic Materials, Communication Services, Consumer Cyclical, Consumer Defensive, Energy, Financial, Healthcare, Industrials, Real Estate, Technology, Utilities)
# mode choices (underperform, outperform)
# multiplier (1, 2...)
def get_sector_stocks(
    sector_name = "",
    mode="underperform",
    multiplier=2
):

    # (1) Get sector benchmark performance
    sector_perf = (
        sector_df
        .loc[
            sector_df['name'] == sector_name,
            perf_cols
        ]
        .iloc[0]
    )

    # (2) Get stocks in sector
    sector_stocks = (
        stock_df
        .loc[
            stock_df['sector'] == sector_name
        ]
        .copy()
    )

    # (3) Build condition
    if mode == "underperform":

        condition = (
            sector_stocks[perf_cols]
            < (sector_perf * multiplier)
        )

    elif mode == "outperform":

        condition = (
            sector_stocks[perf_cols]
            > (sector_perf * multiplier)
        )

    # (4) Keep matching stocks
    filtered_stocks = (
        sector_stocks[
            condition.all(axis=1)
        ]
    )

    # (5) Sort by market cap
    filtered_stocks = (
        filtered_stocks
        .sort_values(
            by="market_cap",
            ascending=False
        )
        .reset_index(drop=True)
    )

    return filtered_stocks

get_sector_stocks(
    sector_name="Communication Services",
    mode="outperform",
    multiplier=3
)