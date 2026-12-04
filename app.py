"""Executive BI Dashboard - Superstore Sales 2014-2017
BIDM Section 5 / Assignment 3 (Streamlit + Plotly)
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

TARGET_MARGIN = 15.0   # % profit-margin target
MAX_DISCOUNT = 15.0    # % average-discount ceiling

st.set_page_config(page_title="Superstore BI Dashboard", page_icon="📊", layout="wide")


# ---------- helpers (work on old and new Streamlit versions) ----------
def show_chart(fig):
    try:
        st.plotly_chart(fig, width="stretch")
    except TypeError:
        st.plotly_chart(fig, use_container_width=True)


def show_table(df, **kwargs):
    try:
        st.dataframe(df, width="stretch", hide_index=True, **kwargs)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True, **kwargs)


def pct_delta(current, previous):
    if not previous or pd.isna(previous):
        return None
    return f"{(current - previous) / abs(previous) * 100:+.1f}% vs prev. period"


def money(x):
    sign = "-" if x < 0 else ""
    x = abs(x)
    return f"{sign}${x / 1e6:.2f}M" if x >= 1e6 else f"{sign}${x / 1e3:.1f}K"


# ---------- data (cached; relative path = cloud safe) ----------
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(Path(__file__).parent / "data" / "superstore.csv", parse_dates=["Order Date", "Ship Date"])
    df["YearMonth"] = df["Order Date"].dt.strftime("%Y-%m")
    return df


df = load_data()

st.title("📊 Superstore Executive BI Dashboard")
st.caption("Interactive OLAP-style slicing of the sales cube: Region × Segment × Category × Order Date (2014–2017)")

# ---------- sidebar filters ----------
st.sidebar.header("🎛️ Filters")
regions = sorted(df["Region"].unique())
segments = sorted(df["Segment"].unique())
categories = sorted(df["Category"].unique())

sel_regions = st.sidebar.multiselect("Region", regions, default=regions)
sel_segments = st.sidebar.multiselect("Segment", segments, default=segments)
sel_cats = st.sidebar.multiselect("Category", categories, default=categories)
min_d, max_d = df["Order Date"].min().date(), df["Order Date"].max().date()
date_range = st.sidebar.date_input("Order date range", value=(min_d, max_d), min_value=min_d, max_value=max_d)

if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Pick both a start and an end date in the sidebar.")
    st.stop()

start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
base = df[df["Region"].isin(sel_regions) & df["Segment"].isin(sel_segments) & df["Category"].isin(sel_cats)]
filtered = base[base["Order Date"].between(start, end)]

# empty-state guard: never show a Python traceback
if filtered.empty:
    st.warning("⚠️ No data for the selected filters. Try widening your selection.")
    st.stop()

st.sidebar.download_button(
    "⬇️ Download filtered CSV",
    filtered.drop(columns=["YearMonth"]).to_csv(index=False),
    file_name="superstore_filtered.csv",
    mime="text/csv",
)
st.sidebar.caption(f"{len(filtered):,} order lines selected")

# previous period of equal length (for deltas)
days = (end - start).days + 1
prev = base[base["Order Date"].between(start - pd.Timedelta(days=days), start - pd.Timedelta(days=1))]

# ---------- KPI cards ----------
sales, profit = filtered["Sales"].sum(), filtered["Profit"].sum()
margin = profit / sales * 100
avg_disc = filtered["Discount"].mean() * 100
orders = filtered["Order ID"].nunique()
prev_sales = prev["Sales"].sum() if not prev.empty else None
prev_profit = prev["Profit"].sum() if not prev.empty else None
prev_orders = prev["Order ID"].nunique() if not prev.empty else None

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Sales", money(sales), pct_delta(sales, prev_sales))
k2.metric("Total Profit", money(profit), pct_delta(profit, prev_profit))
k3.metric("Profit Margin", f"{margin:.1f}%", f"{margin - TARGET_MARGIN:+.1f} pts vs {TARGET_MARGIN:.0f}% target")
k4.metric("Avg Discount", f"{avg_disc:.1f}%", f"{avg_disc - MAX_DISCOUNT:+.1f} pts vs {MAX_DISCOUNT:.0f}% cap",
          delta_color="inverse")
k5.metric("Orders", f"{orders:,}", pct_delta(orders, prev_orders))

# ---------- automated insight engine ----------
sub = filtered.groupby("Sub-Category", as_index=False).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"),
                                                            Discount=("Discount", "mean"))
sub["Margin"] = sub["Profit"] / sub["Sales"] * 100
reg = filtered.groupby("Region", as_index=False).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"),
                                                      Discount=("Discount", "mean"))
reg["Margin"] = reg["Profit"] / reg["Sales"] * 100

losers = sub[sub["Profit"] < 0].sort_values("Profit")
heavy = filtered[filtered["Discount"] > 0.20]
best_sub = sub.loc[sub["Profit"].idxmax()]
best_reg = reg.loc[reg["Profit"].idxmax()]

st.subheader("💡 Automated Insights")
if not losers.empty:
    names = ", ".join(losers["Sub-Category"].tolist())
    st.warning(f"⚠️ **{len(losers)} sub-categories are losing money:** {names} "
               f"(total loss {money(abs(losers['Profit'].sum()))}). Review pricing, discounts and supplier cost.")
if not heavy.empty and heavy["Profit"].sum() < 0:
    st.warning(f"⚠️ **Heavy discounting hurts:** {len(heavy):,} order lines with discount above 20% "
               f"({len(heavy) / len(filtered) * 100:.0f}% of lines) lost {money(abs(heavy['Profit'].sum()))} combined.")
if margin >= TARGET_MARGIN and losers.empty:
    st.success(f"✅ Margin {margin:.1f}% meets the {TARGET_MARGIN:.0f}% target and no sub-category is losing money.")
elif margin < TARGET_MARGIN:
    st.error(f"📉 Profit margin is {margin:.1f}%, below the {TARGET_MARGIN:.0f}% target.")
st.info(f"🏆 **Top performers:** {best_reg['Region']} region leads profit ({money(best_reg['Profit'])}, "
        f"{best_reg['Margin']:.1f}% margin) and {best_sub['Sub-Category']} is the best sub-category "
        f"({money(best_sub['Profit'])}, {best_sub['Margin']:.1f}% margin).")

# ---------- tabs ----------
tab1, tab2, tab3, tab4 = st.tabs(["📈 Overview", "🔎 Drill-Down", "🏆 Scorecard", "🗂️ Data"])

with tab1:
    # Visual 1: dual-axis trend (sales bars + margin line)
    monthly = filtered.groupby("YearMonth", as_index=False).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    monthly["Margin_Pct"] = monthly["Profit"] / monthly["Sales"] * 100
    fig1 = make_subplots(specs=[[{"secondary_y": True}]])
    fig1.add_trace(go.Bar(x=monthly["YearMonth"], y=monthly["Sales"], name="Sales ($)",
                          marker_color="#3B82F6"), secondary_y=False)
    fig1.add_trace(go.Scatter(x=monthly["YearMonth"], y=monthly["Margin_Pct"], name="Margin %",
                              mode="lines+markers", line=dict(color="#10B981", width=3)), secondary_y=True)
    fig1.update_layout(title="Monthly Sales vs. Profit Margin %", hovermode="x unified", template="plotly_dark")
    fig1.update_yaxes(title_text="Sales ($)", secondary_y=False)
    fig1.update_yaxes(title_text="Margin %", secondary_y=True)
    show_chart(fig1)

    c_left, c_right = st.columns(2)
    with c_left:
        # Visual 2: ranked comparison, colored by margin (red = losing money)
        ranked = sub.sort_values("Sales")
        fig2 = px.bar(ranked, x="Sales", y="Sub-Category", orientation="h", color="Margin",
                      color_continuous_scale="RdYlGn", color_continuous_midpoint=0, text_auto=".3s",
                      template="plotly_dark", title="Sales by Sub-Category (color = Margin %)")
        fig2.update_layout(height=520)
        show_chart(fig2)
    with c_right:
        # Visual 3: relationship - discount vs margin, bubble = sales, OLS trendline
        extra = dict(trendline="ols", trendline_scope="overall") if len(sub) >= 3 else {}
        sub_plot = sub.assign(Discount_Pct=sub["Discount"] * 100)
        fig3 = px.scatter(sub_plot, x="Discount_Pct", y="Margin", size="Sales", color=sub_plot["Sub-Category"],
                          hover_name="Sub-Category", template="plotly_dark",
                          labels={"Discount_Pct": "Avg Discount %", "Margin": "Profit Margin %"},
                          title="Discount vs Margin by Sub-Category (bubble = Sales)", **extra)
        fig3.update_layout(height=520, showlegend=False)
        show_chart(fig3)

    # Visual 4: profit by discount band - the key business story
    bands = filtered.assign(Band=pd.cut(filtered["Discount"], [-0.001, 0, 0.2, 0.4, 1.0],
                                        labels=["0%", "1–20%", "21–40%", ">40%"]))
    band = bands.groupby("Band", observed=True, as_index=False).agg(Profit=("Profit", "sum"), Lines=("Sales", "size"))
    fig4 = px.bar(band, x="Band", y="Profit", color="Profit", text_auto=".3s", hover_data=["Lines"],
                  color_continuous_scale="RdYlGn", color_continuous_midpoint=0, template="plotly_dark",
                  title="Total Profit by Discount Band")
    show_chart(fig4)

with tab2:
    # Visual 5: sunburst drill-down
    fig5 = px.sunburst(filtered, path=["Region", "Category", "Sub-Category"], values="Sales", color="Profit",
                       color_continuous_scale="RdYlGn", color_continuous_midpoint=0, template="plotly_dark",
                       title="Click to drill: Region → Category → Sub-Category (color = Profit)")
    fig5.update_layout(height=680)
    show_chart(fig5)

    # Visual 6: spread & risk
    lines = filtered.assign(Margin_Pct=filtered["Profit"] / filtered["Sales"] * 100)
    fig6 = px.box(lines, x="Category", y="Margin_Pct", color="Category", template="plotly_dark",
                  title="Order-line Margin % Spread per Category (volatility & outliers)")
    show_chart(fig6)

with tab3:
    st.markdown("#### Region Scorecard")
    trend = filtered.pivot_table(values="Sales", index="Region", columns="YearMonth", aggfunc="sum").fillna(0)
    trend_lists = trend.apply(lambda r: (r.tail(6) / 1e3).round(1).tolist(), axis=1)
    score = reg.copy()
    score["Sales_K"] = score["Sales"] / 1e3
    score["Discount"] = score["Discount"] * 100
    score["Trend"] = score["Region"].map(trend_lists)
    score = score.sort_values("Sales_K", ascending=False)[["Region", "Sales_K", "Margin", "Discount", "Trend"]]
    show_table(
        score,
        column_config={
            "Sales_K": st.column_config.ProgressColumn("Sales ($K)", format="%.0f", min_value=0,
                                                       max_value=float(score["Sales_K"].max())),
            "Margin": st.column_config.NumberColumn("Margin %", format="%.1f%%"),
            "Discount": st.column_config.NumberColumn("Avg Discount %", format="%.1f%%"),
            "Trend": st.column_config.LineChartColumn("Sales, last 6 months ($K)"),
        },
    )

    st.markdown("#### Sub-Category Scorecard")
    sc2 = sub.assign(Discount=sub["Discount"] * 100).sort_values("Profit")[["Sub-Category", "Sales", "Profit", "Margin", "Discount"]]
    show_table(sc2, column_config={
        "Sales": st.column_config.NumberColumn("Sales ($)", format="$%.0f"),
        "Profit": st.column_config.NumberColumn("Profit ($)", format="$%.0f"),
        "Margin": st.column_config.NumberColumn("Margin %", format="%.1f%%"),
        "Discount": st.column_config.NumberColumn("Avg Discount %", format="%.1f%%"),
    })

with tab4:
    st.markdown(f"#### Filtered data (first 500 of {len(filtered):,} rows)")
    show_table(filtered.drop(columns=["YearMonth"]).head(500))
