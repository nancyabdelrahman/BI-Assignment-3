# 📊 Superstore Executive BI Dashboard

🔗 **Live app:** `(https://bi-assignment-3-c9uqgak2dvkjrayhuzzfbt.streamlit.app/)`

![Dashboard screenshot](screenshot.png)

An interactive Business Intelligence dashboard built with **Streamlit + Plotly** on the *Sample Superstore* dataset
(9,994 order lines, 2014–2017). BIDM Section 5 – Assignment 3.
It acts like a small OLAP front-end: every filter click slices / dices the sales cube
(Region × Segment × Category × Order Date) and recomputes KPIs, charts and alerts instantly.

## Features
- 4 sidebar filters (Region, Segment, Category, Order date range) with empty-state protection
- 5 KPI cards with deltas (vs previous period, target margin and discount cap)
- 6 interactive Plotly visuals: dual-axis sales/margin trend, ranked sub-category bar, discount-vs-margin bubble scatter with OLS trendline, profit-by-discount-band bar, sunburst drill-down, margin box plot
- Region and Sub-Category scorecards (progress bars + 6-month sparklines)
- Automated insight engine (loss-making sub-categories, heavy-discount alert, top performers) and filtered CSV download
- `@st.cache_data`, relative paths only, dark theme via `.streamlit/config.toml`

## Run locally
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows PowerShell
pip install -r requirements.txt
streamlit run app.py
```

## Project structure
```
app.py                  main dashboard
data/superstore.csv     Sample Superstore (UTF-8 converted)
.streamlit/config.toml  theme
requirements.txt        dependencies
```

## Key findings & recommendations
Overall (2014–2017): **$2.30M sales, $286K profit, 12.5% margin**. Sales grew from $484K (2014) to $733K (2017),
but margin stalled around 13% (13.4% in 2016, 12.7% in 2017).

1. **Cap discounts at 20%.** Order lines with discounts above 20% (1,393 lines, 14% of the total) lost about **$135K** combined,
   while undiscounted lines earned $321K at a 29.5% margin. The Central region discounts most (24% on average) and has the lowest margin (7.9%),
   compared with West at 10.9% average discount and 14.9% margin.
2. **Fix or reprice Tables, Bookcases and Supplies.** These three sub-categories lose money (Tables alone: –$17.7K at a 26% average discount),
   which drags Furniture down to a 2.5% margin versus ~17% for Office Supplies and Technology.
3. **Push the high-margin products.** Copiers ($55.6K profit, 37% margin), Paper (43%), Accessories (25%) and Envelopes/Labels (42–44%)
   are the most profitable; give them priority in promotions and bundles instead of discounting low-margin furniture.
