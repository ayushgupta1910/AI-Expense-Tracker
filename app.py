import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

st.set_page_config(
    page_title="AI Expense Tracker Pro",
    page_icon="💳",
    layout="wide"
)

# --------------------------
# SMART CATEGORIES
# --------------------------
RULES = {
    "salary":"Income","bonus":"Income",
    "starbucks":"Food","swiggy":"Food","zomato":"Food","mcdonald":"Food",
    "uber":"Transport","ola":"Transport","metro":"Transport",
    "amazon":"Shopping","flipkart":"Shopping","myntra":"Shopping",
    "netflix":"Entertainment","spotify":"Entertainment",
    "electricity":"Bills","water":"Bills","internet":"Bills","rent":"Housing"
}

def categorize(text):
    text = str(text).lower()
    for k,v in RULES.items():
        if k in text:
            return v
    return "Other"

# --------------------------
# SIDEBAR
# --------------------------
st.sidebar.title("💳 AI Expense Tracker Pro")

username = st.sidebar.text_input("Your Name","Alex")

budget = st.sidebar.slider(
    "Monthly Budget (₹)",
    5000,200000,30000,1000
)

st.sidebar.markdown("---")
st.sidebar.caption("Built with Streamlit + Pandas + Plotly")

# --------------------------
# TITLE
# --------------------------
st.title("💰 AI Expense Tracker Pro")
st.write("Upload your bank statement or add transactions manually.")

# --------------------------
# SESSION DATA
# --------------------------
if "manual" not in st.session_state:
    st.session_state.manual = pd.DataFrame(
        columns=["Date","Description","Amount"]
    )

# --------------------------
# MANUAL ENTRY
# --------------------------
with st.expander("➕ Add Transaction"):

    c1,c2,c3 = st.columns([1,2,1])

    date = c1.date_input("Date")
    desc = c2.text_input("Description")
    amount = c3.number_input("Amount (+ income / - expense)", step=100)

    if st.button("Add"):
        new = pd.DataFrame([{
            "Date":date,
            "Description":desc,
            "Amount":amount
        }])

        st.session_state.manual = pd.concat(
            [st.session_state.manual,new],
            ignore_index=True
        )

        st.success("Transaction Added!")

# --------------------------
# FILE UPLOAD
# --------------------------
file = st.file_uploader("Upload CSV",type="csv")

if file:
    df = pd.read_csv(file)
else:
    df = pd.DataFrame(columns=["Date","Description","Amount"])

# Merge manual data
df = pd.concat([df,st.session_state.manual],ignore_index=True)

if len(df)==0:
    st.info("Upload a CSV or add transactions manually.")
    st.stop()

# --------------------------
# CLEAN DATA
# --------------------------
df["Date"] = pd.to_datetime(df["Date"])
df["Amount"] = pd.to_numeric(df["Amount"])
df["Category"] = df["Description"].apply(categorize)

# --------------------------
# FILTERS
# --------------------------
st.markdown("## 🔍 Filters")

left,right = st.columns(2)

start = left.date_input(
    "From",
    df["Date"].min().date()
)

end = right.date_input(
    "To",
    df["Date"].max().date()
)

search = st.text_input("Search description")

filtered = df[
    (df["Date"].dt.date>=start) &
    (df["Date"].dt.date<=end)
]

if search:
    filtered = filtered[
        filtered["Description"].str.contains(search,case=False)
    ]

# --------------------------
# KPIs
# --------------------------
income = filtered[filtered.Amount>0]["Amount"].sum()
expenses = abs(filtered[filtered.Amount<0]["Amount"].sum())
savings = income-expenses

rate = 0
if income>0:
    rate = savings/income*100

expense_df = filtered[filtered.Amount<0].copy()
expense_df["Spend"] = expense_df["Amount"].abs()

st.markdown("## 📊 Dashboard")

a,b,c,d = st.columns(4)

a.metric("Income",f"₹{income:,.0f}")
b.metric("Expenses",f"₹{expenses:,.0f}")
c.metric("Savings",f"₹{savings:,.0f}")
d.metric("Saving Rate",f"{rate:.1f}%")

# --------------------------
# BUDGET
# --------------------------
st.markdown("## 🎯 Budget Tracker")

progress = min(expenses/budget,1.0)
st.progress(progress)

remain = budget-expenses

if remain>=0:
    st.success(f"₹{remain:,.0f} remaining from your budget.")
else:
    st.error(f"Budget exceeded by ₹{abs(remain):,.0f}")

# --------------------------
# CHARTS
# --------------------------
st.markdown("## 📈 Analytics")

left,right = st.columns(2)

with left:
    if len(expense_df):
        cat = expense_df.groupby("Category")["Spend"].sum().reset_index()

        fig = px.pie(
            cat,
            names="Category",
            values="Spend",
            hole=0.55,
            title="Expenses by Category"
        )

        st.plotly_chart(fig,use_container_width=True)

with right:
    daily = expense_df.groupby("Date")["Spend"].sum().reset_index()

    fig2 = px.line(
        daily,
        x="Date",
        y="Spend",
        markers=True,
        title="Daily Spending Trend"
    )

    st.plotly_chart(fig2,use_container_width=True)

# --------------------------
# TOP CATEGORIES
# --------------------------
st.markdown("## 🏆 Top Spending Categories")

if len(expense_df):
    top = expense_df.groupby("Category")["Spend"].sum().sort_values(
        ascending=False
    )

    st.bar_chart(top)

# --------------------------
# AI INSIGHTS
# --------------------------
st.markdown("## 🤖 AI Financial Coach")

if len(expense_df)==0:
    st.info("No expenses available.")
else:

    cat = expense_df.groupby("Category")["Spend"].sum()

    top_cat = cat.idxmax()
    top_value = cat.max()

    share = top_value/expenses*100

    st.write(f"**Highest spending:** {top_cat} ({share:.1f}% of expenses)")

    if share>40:
        st.warning(
            f"More than 40% of your expenses come from **{top_cat}**. Consider setting a category limit."
        )

    if top_cat=="Shopping":
        st.info(
            f"Reducing shopping by 15% could save approximately **₹{top_value*0.15:.0f}** next month."
        )

    if top_cat=="Food":
        st.info("Cooking 2–3 extra meals per week could significantly reduce food spending.")

    if rate<20:
        st.error("Your saving rate is below 20%. Aim for 25–30% for healthier finances.")

    elif rate>=30:
        st.success("Excellent saving habit! Keep investing consistently.")

    avg = expense_df["Spend"].mean()
    st.write(f"Average expense per transaction: **₹{avg:.0f}**")

# --------------------------
# TRANSACTION TABLE
# --------------------------
st.markdown("## 📋 Transactions")

show = filtered.sort_values("Date",ascending=False)

st.dataframe(show,use_container_width=True)

# --------------------------
# DOWNLOAD
# --------------------------
csv = show.to_csv(index=False).encode("utf-8")

st.download_button(
    "⬇ Download Filtered Report",
    csv,
    file_name=f"{username}_expense_report.csv",
    mime="text/csv"
)

st.caption("AI Expense Tracker Pro • Portfolio Project")
    