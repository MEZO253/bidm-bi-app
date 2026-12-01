# Superstore BI Dashboard

An interactive business intelligence dashboard built with **Streamlit** and **Plotly** on the Superstore retail dataset (Kaggle). Filter the data, track KPIs against the previous year, and let the app flag problem areas automatically.

**Live app:** https://mezo-superstore-bi.streamlit.app/

## Screenshots

| Desktop | Mobile |
|---|---|
| ![Desktop dashboard](screenshots/desktop.png) | ![Mobile dashboard](screenshots/mobile.png) |

## Features

- **4 sidebar filters:** order date range, Region, Category and Segment, with a warning when no data matches.
- **5 KPI cards with year-over-year deltas:** Sales, Profit, Margin, Orders and Average discount.
- **3 interactive Plotly charts:**
  - Monthly sales (bars) with margin % (line) on a dual axis.
  - Sub-category ranking by sales, colored by margin %.
  - Average discount vs profit by state, with an OLS trendline.
- **Automated insights:** flags loss-making sub-categories and the cost of discounts of 30% or more.
- **Download:** export the filtered data as CSV.
- **Custom theme** set in `.streamlit/config.toml`, and cached data loading with `@st.cache_data`.

## Dataset

Superstore sales data: 9,994 order lines (2014 to 2017) with sales, profit, discount, region, category, segment and state. Source: Kaggle, "Superstore Dataset" (vivek468). Stored in `data/superstore.csv`.

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Project structure

```
bidm-bi-app/
├── app.py
├── requirements.txt
├── .gitignore
├── README.md
├── screenshots/
├── .streamlit/
│   └── config.toml
└── data/
    └── superstore.csv
```

## Business recommendations

1. **Cap discounts at about 30%.** Order lines discounted 30% or more are about 14% of all lines but lose around $135K in total. Set an approval rule for deep discounts.
2. **Fix or rethink the loss-making sub-categories.** Tables (about -$17.7K), Bookcases (about -$3.5K) and Supplies (about -$1.2K) lose money overall. Review their pricing, supplier costs and discount levels.
3. **Grow the high-margin lines.** Sales are led by Phones and Chairs, but sub-categories such as Copiers and Paper earn the strongest margins. Shift marketing and sales effort toward them.

## Tech stack

Python, Streamlit, Plotly, pandas, statsmodels. Deployed on Streamlit Community Cloud.
