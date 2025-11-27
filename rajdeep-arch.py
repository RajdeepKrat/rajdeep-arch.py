import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, date
import plotly.express as px
import io

# ------------------ PAGE CONFIG ------------------ #
st.set_page_config(
    page_title="Expense Tracker",
    page_icon="💸",
    layout="wide",
)

# ------------------ CUSTOM CSS ------------------ #
CUSTOM_CSS = """
<style>
/* Overall background */
.main {
    background: radial-gradient(circle at top left, #0f172a 0, #020617 45%, #020617 100%);
    color: #e5e7eb;
}

/* Sidebar styling */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #020617 0%, #111827 50%, #020617 100%);
    border-right: 1px solid #1f2937;
}

/* Title */
h1, h2, h3, h4 {
    color: #e5e7eb !important;
}

/* Metric cards container */
.metric-card {
    background: linear-gradient(135deg, #111827 0%, #020617 60%);
    padding: 16px 20px;
    border-radius: 18px;
    border: 1px solid #1f2937;
    box-shadow: 0 18px 35px rgba(15, 23, 42, 0.7);
}

/* Metric label */
.metric-label {
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #9ca3af;
}

/* Metric value */
.metric-value {
    font-size: 1.6rem;
    font-weight: 600;
    margin-top: 4px;
}

/* Positive / negative */
.metric-positive {
    color: #4ade80;
}
.metric-negative {
    color: #f97373;
}

/* Dataframe */
.stDataFrame {
    border-radius: 16px;
    overflow: hidden;
    border: 1px solid #1f2937;
}

/* Buttons */
.stButton>button {
    border-radius: 999px;
    padding: 0.5rem 1.4rem;
    border: 1px solid #4b5563;
    background: linear-gradient(135deg, #1e293b 0%, #020617 100%);
}
.stButton>button:hover {
    border-color: #60a5fa;
    box-shadow: 0 0 0 1px rgba(96, 165, 250, 0.4);
}

/* Input fields */
.stTextInput>div>div>input,
.stNumberInput>div>div>input,
.stDateInput>div>div>input,
.stSelectbox>div>div>div {
    background-color: #020617 !important;
    border-radius: 999px !important;
    border: 1px solid #1f2937 !important;
    color: #e5e7eb !important;
}

/* Section card */
.section-card {
    background: rgba(15, 23, 42, 0.85);
    border-radius: 22px;
    padding: 18px 20px;
    border: 1px solid #1f2937;
    box-shadow: 0 10px 30px rgba(15, 23, 42, 0.85);
}

/* Small label above charts */
.section-label {
    text-transform: uppercase;
    letter-spacing: 0.16em;
    font-size: 0.7rem;
    color: #6b7280;
}

/* Footer */
.footer-text {
    font-size: 0.78rem;
    color: #6b7280;
    text-align: center;
    margin-top: 15px;
}
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ------------------ INIT SESSION STATE ------------------ #
if "transactions" not in st.session_state:
    # Empty dataframe structure
    st.session_state.transactions = pd.DataFrame(
        columns=["date", "type", "category", "description", "amount"]
    )

# ------------------ SIDEBAR ------------------ #
with st.sidebar:
    st.title("💸 Expense Tracker")

    st.markdown("Track your **income & expenses** with simple visual insights.")

    # Upload existing data
    uploaded = st.file_uploader("Upload CSV (optional)", type=["csv"])
    if uploaded is not None:
        try:
            df_up = pd.read_csv(uploaded)
            # Basic normalization
            df_up.columns = [c.strip().lower() for c in df_up.columns]
            rename_map = {}
            if "transaction_type" in df_up.columns:
                rename_map["transaction_type"] = "type"
            if "amount" in df_up.columns:
                rename_map["amount"] = "amount"
            if "details" in df_up.columns and "description" not in df_up.columns:
                rename_map["details"] = "description"

            df_up = df_up.rename(columns=rename_map)

            # Ensure required columns
            for c in ["date", "type", "category", "description", "amount"]:
                if c not in df_up.columns:
                    df_up[c] = np.nan

            df_up["date"] = pd.to_datetime(df_up["date"], errors="coerce").dt.date
            df_up["type"] = df_up["type"].fillna("Expense").str.title()
            df_up["category"] = df_up["category"].fillna("Uncategorized")
            df_up["description"] = df_up["description"].fillna("")
            df_up["amount"] = pd.to_numeric(df_up["amount"], errors="coerce").fillna(0.0)

            st.session_state.transactions = df_up[["date", "type", "category", "description", "amount"]]
            st.success("CSV loaded into tracker ✅")
        except Exception as e:
            st.error(f"Error reading CSV: {e}")

    st.markdown("---")

    # Filters
    st.subheader("Filters")

    df = st.session_state.transactions.copy()
    if not df.empty:
        min_d = df["date"].min()
        max_d = df["date"].max()
    else:
        today = date.today()
        min_d = max_d = today

    date_range = st.date_input("Date range", value=(min_d, max_d))
    if isinstance(date_range, tuple):
        start_date, end_date = date_range
    else:
        start_date, end_date = min_d, max_d

    type_filter = st.multiselect("Type", ["Income", "Expense"], default=["Income", "Expense"])

    if not df.empty:
        categories = sorted(df["category"].dropna().unique().tolist())
    else:
        categories = []
    category_filter = st.multiselect("Category", options=categories, default=categories)

    st.markdown("---")
    st.caption("Tip: You can download your data as CSV from the main section.")

# ------------------ FILTERED DATA ------------------ #
df = st.session_state.transactions.copy()

if not df.empty:
    # Apply filters
    df = df[
        (df["date"] >= start_date)
        & (df["date"] <= end_date)
        & (df["type"].isin(type_filter))
    ]

    if len(category_filter) > 0:
        df = df[df["category"].isin(category_filter)]

# ------------------ HEADER ------------------ #
st.markdown("### 🌙 Minimal Expense Dashboard")
st.markdown(
    "A clean, dark-themed tracker to monitor your **income**, **expenses**, and overall **cash flow**."
)

# ------------------ METRICS SECTION ------------------ #
col1, col2, col3 = st.columns([1, 1, 1])

total_income = df.loc[df["type"] == "Income", "amount"].sum() if not df.empty else 0.0
total_expense = df.loc[df["type"] == "Expense", "amount"].sum() if not df.empty else 0.0
net_balance = total_income - total_expense

with col1:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    st.markdown('<div class="metric-label">Total Income</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="metric-value metric-positive">₹ {total_income:,.2f}</div>',
        unsafe_allow_html=True,
    )
    st.markdown('</div>', unsafe_allow_html=True)

with col2:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    st.markdown('<div class="metric-label">Total Expenses</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="metric-value metric-negative">₹ {total_expense:,.2f}</div>',
        unsafe_allow_html=True,
    )
    st.markdown('</div>', unsafe_allow_html=True)

with col3:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    st.markdown('<div class="metric-label">Net Balance</div>', unsafe_allow_html=True)
    css_class = "metric-positive" if net_balance >= 0 else "metric-negative"
    st.markdown(
        f'<div class="metric-value {css_class}">₹ {net_balance:,.2f}</div>',
        unsafe_allow_html=True,
    )
    st.markdown('</div>', unsafe_allow_html=True)

st.markdown("")

# ------------------ CHARTS SECTION ------------------ #
chart_col1, chart_col2 = st.columns([1.2, 1])

with chart_col1:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-label">Trend</div>', unsafe_allow_html=True)
    st.markdown("#### Cash Flow Over Time")

    if not df.empty:
        df_time = df.copy()
        df_time = df_time.groupby(["date", "type"])["amount"].sum().reset_index()
        fig_time = px.line(
            df_time,
            x="date",
            y="amount",
            color="type",
            markers=True,
            template="plotly_dark",
            labels={"amount": "Amount (₹)", "date": "Date", "type": "Type"},
        )
        fig_time.update_layout(height=320, margin=dict(l=10, r=10, t=35, b=5))
        st.plotly_chart(fig_time, use_container_width=True)
    else:
        st.info("Add transactions to see time-series trend.")
    st.markdown('</div>', unsafe_allow_html=True)

with chart_col2:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-label">Breakdown</div>', unsafe_allow_html=True)
    st.markdown("#### Expense by Category")

    df_exp = df[df["type"] == "Expense"]
    if not df_exp.empty:
        cat_group = df_exp.groupby("category")["amount"].sum().reset_index()
        fig_cat = px.bar(
            cat_group,
            x="category",
            y="amount",
            template="plotly_dark",
            labels={"amount": "Amount (₹)", "category": "Category"},
        )
        fig_cat.update_layout(height=320, margin=dict(l=10, r=10, t=35, b=5))
        st.plotly_chart(fig_cat, use_container_width=True)
    else:
        st.info("No expenses yet for selected filters.")
    st.markdown('</div>', unsafe_allow_html=True)

# ------------------ TRANSACTION ENTRY FORM ------------------ #
st.markdown("---")
st.markdown("### ➕ Add Transaction")

with st.form("add_transaction_form", clear_on_submit=True):
    form_col1, form_col2, form_col3 = st.columns([1, 1, 1.2])

    with form_col1:
        t_date = st.date_input("Date", value=date.today())
        t_type = st.selectbox("Type", options=["Expense", "Income"])

    with form_col2:
        category_default = "Food" if t_type == "Expense" else "Salary"
        t_category = st.text_input("Category", value=category_default)

    with form_col3:
        t_description = st.text_input("Description", value="")
        t_amount = st.number_input("Amount (₹)", min_value=0.0, step=100.0)

    submitted = st.form_submit_button("Add")
    if submitted:
        if t_amount <= 0:
            st.warning("Amount must be greater than 0.")
        else:
            new_row = pd.DataFrame(
                {
                    "date": [t_date],
                    "type": [t_type],
                    "category": [t_category if t_category else "Uncategorized"],
                    "description": [t_description],
                    "amount": [t_amount],
                }
            )
            st.session_state.transactions = pd.concat(
                [st.session_state.transactions, new_row], ignore_index=True
            )
            st.success("Transaction added ✅")

# ------------------ RAW DATA & DOWNLOAD ------------------ #
st.markdown("---")
st.markdown("### 📄 Transactions Table")

if st.session_state.transactions.empty:
    st.info("No transactions yet. Start by adding a few above.")
else:
    st.dataframe(st.session_state.transactions.sort_values("date", ascending=False))

    # Download button
    buffer = io.StringIO()
    st.session_state.transactions.to_csv(buffer, index=False)
    csv_bytes = buffer.getvalue().encode()
    st.download_button(
        "Download as CSV",
        data=csv_bytes,
        file_name="expense_tracker_data.csv",
        mime="text/csv",
    )

# ------------------ FOOTER ------------------ #
st.markdown(
    '<div class="footer-text">Built with ❤️ in Streamlit · Customize categories as you like.</div>',
    unsafe_allow_html=True,
)
