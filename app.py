import os
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
st.set_page_config(page_title="AI-Powered Financial Statement Analysis & Investment Insight Tool", layout="wide")

st.title("Financial Statement Analyzer")
st.caption("Analyze company growth, profitability, leverage, liquidity, and efficiency from uploaded financial data.")

uploaded_file = st.file_uploader("Upload your financial CSV file", type=["csv"])


def calculate_metrics(df):
    df = df.copy()

    df["Revenue Growth"] = df["Revenue"].pct_change()
    df["Gross Margin"] = df["Gross Profit"] / df["Revenue"]
    df["EBITDA Margin"] = df["EBITDA"] / df["Revenue"]
    df["Net Margin"] = df["Net Income"] / df["Revenue"]
    df["Debt-to-Equity"] = df["Debt"] / df["Equity"]
    df["Current Ratio"] = df["Current Assets"] / df["Current Liabilities"]
    df["ROE"] = df["Net Income"] / df["Equity"]
    df["Asset Turnover"] = df["Revenue"] / df["Total Assets"]

    return df


def generate_insights(df):
    insights = []
    latest = df.iloc[-1]
    previous = df.iloc[-2] if len(df) > 1 else None

    if pd.notna(latest["Revenue Growth"]):
        if latest["Revenue Growth"] > 0.15:
            insights.append("The company demonstrates strong year-over-year revenue growth.")
        elif latest["Revenue Growth"] > 0.05:
            insights.append("The company is growing at a moderate but healthy pace.")
        else:
            insights.append("Revenue growth appears limited, which may indicate slower business momentum.")

    if latest["Net Margin"] > 0.15:
        insights.append("Bottom-line profitability is strong, indicating good earnings conversion.")
    elif latest["Net Margin"] > 0.05:
        insights.append("The business remains profitable, although net margins are moderate.")
    else:
        insights.append("Profitability is relatively weak and may warrant closer cost review.")

    if latest["Debt-to-Equity"] > 1.5:
        insights.append("Leverage is elevated, which may increase balance sheet risk.")
    elif latest["Debt-to-Equity"] > 0.8:
        insights.append("Leverage is manageable but should continue to be monitored.")
    else:
        insights.append("The balance sheet appears conservatively leveraged.")

    if latest["Current Ratio"] < 1:
        insights.append("Short-term liquidity may be under pressure.")
    elif latest["Current Ratio"] < 1.5:
        insights.append("Liquidity is adequate, though not especially strong.")
    else:
        insights.append("Liquidity appears healthy, supporting short-term financial flexibility.")

    if previous is not None:
        if latest["Net Margin"] > previous["Net Margin"]:
            insights.append("Net margin improved relative to the previous period.")
        elif latest["Net Margin"] < previous["Net Margin"]:
            insights.append("Net margin declined relative to the previous period.")

    return insights


def get_risk_rating(latest):
    risk_score = 0

    if pd.notna(latest["Revenue Growth"]) and latest["Revenue Growth"] < 0.05:
        risk_score += 1
    if latest["Net Margin"] < 0.05:
        risk_score += 1
    if latest["Debt-to-Equity"] > 1.5:
        risk_score += 1
    if latest["Current Ratio"] < 1:
        risk_score += 1

    if risk_score >= 3:
        return "High"
    elif risk_score == 2:
        return "Moderate"
    else:
        return "Low"
    
def generate_ai_summary(latest):
    prompt = f"""
You are a financial analyst.

Write a short, professional investment summary based on:

Revenue Growth: {latest['Revenue Growth']:.2%}
Net Margin: {latest['Net Margin']:.2%}
Debt-to-Equity: {latest['Debt-to-Equity']:.2f}
Current Ratio: {latest['Current Ratio']:.2f}
ROE: {latest['ROE']:.2%}

Mention:
- strengths
- risks
- overall view
Also provide a final recommendation:
- Strong Buy / Buy / Hold / Pass

Explain briefly why.
"""

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content


if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
else:
    st.info("No file uploaded yet. Using sample data.")
    df = pd.read_csv("sample_financials.csv")

st.subheader("Raw Financial Data")
st.dataframe(df)

required_columns = [
    "Year", "Revenue", "Gross Profit", "EBITDA", "Net Income",
    "Total Assets", "Total Liabilities", "Equity", "Cash", "Debt",
    "Current Assets", "Current Liabilities"
]

missing_columns = [col for col in required_columns if col not in df.columns]

if missing_columns:
    st.error(f"Missing columns: {missing_columns}")
else:
    analyzed_df = calculate_metrics(df)
    latest = analyzed_df.iloc[-1]

    st.subheader("Trend Analysis")

    col1, col2, col3 = st.columns(3)

    def style_chart(ax, title, ylabel):
        ax.set_title(title, pad=10, fontweight="bold")
        ax.set_xlabel("Year")
        ax.set_ylabel(ylabel)
        ax.grid(True, linestyle="--", alpha=0.3)
        ax.set_xticks(analyzed_df["Year"])
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    with col1:
        fig, ax = plt.subplots(figsize=(5, 3.5))
        ax.plot(analyzed_df["Year"], analyzed_df["Revenue"], marker="o", linewidth=2)
        style_chart(ax, "Revenue Trend", "Revenue")
        st.pyplot(fig)

    with col2:
        fig, ax = plt.subplots(figsize=(5, 3.5))
        ax.plot(analyzed_df["Year"], analyzed_df["Net Margin"], marker="o", linewidth=2)
        style_chart(ax, "Net Margin Trend", "Net Margin")
        st.pyplot(fig)

    with col3:
        fig, ax = plt.subplots(figsize=(5, 3.5))
        ax.plot(analyzed_df["Year"], analyzed_df["Debt-to-Equity"], marker="o", linewidth=2)
        style_chart(ax, "Debt-to-Equity Trend", "Debt-to-Equity")
        st.pyplot(fig)

    st.subheader("Automated Financial Insights")
    insights = generate_insights(analyzed_df)

    for insight in insights:
        st.write(f"- {insight}")

    st.subheader("Risk Assessment")
    risk_rating = get_risk_rating(latest)
    st.write(f"Overall financial risk rating: **{risk_rating}**")

    st.subheader("AI Investment Summary")

if st.button("Generate AI Analysis"):
    try:
        summary = generate_ai_summary(latest)
        st.write(summary)

        if "Strong Buy" in summary:
            st.success("Recommendation: STRONG BUY")
        elif "Buy" in summary:
            st.success("Recommendation: BUY")
        elif "Hold" in summary:
            st.warning("Recommendation: HOLD")
        else:
            st.error("Recommendation: PASS")

    except Exception as e:
        st.warning("AI analysis is unavailable right now. Please check your API key or quota.")
        st.code(str(e))