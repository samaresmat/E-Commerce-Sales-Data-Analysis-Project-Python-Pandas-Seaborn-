import streamlit as st
import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt

st.set_page_config(page_title="Sales Data Cleaning & Revenue Dashboard", layout="wide")

st.title("🛠️ Sales Data Cleaning & Revenue Dashboard")
st.caption("Upload your Customers / Products / Sales Transactions CSV files, clean them, and explore revenue insights.")

# ---------- Helpers ----------
@st.cache_data(show_spinner=False)
def load_csv(uploaded_file) -> pd.DataFrame:
    return pd.read_csv(uploaded_file)

def clean_customers(customers: pd.DataFrame) -> pd.DataFrame:
    df = customers.copy()
    if "Signup_Date" in df.columns:
        df["Signup_Date"] = pd.to_datetime(df["Signup_Date"], errors="coerce")
    if "CustomerID" in df.columns:
        df = df.sort_values("CustomerID")
        df = df.drop_duplicates(subset="CustomerID", keep="first")
    if "Region" in df.columns:
        df["Region"] = df["Region"].astype(str).str.strip().str.lower().str.title()
        df.loc[df["Region"].isin(["Nan", "None"]), "Region"] = pd.NA
    return df

def clean_products(products: pd.DataFrame) -> pd.DataFrame:
    df = products.copy()
    if "ProductID" in df.columns:
        df["ProductID"] = df["ProductID"].astype(str).str.strip()
    return df

def clean_sales_transactions(tx: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Returns: (final_tx, dirty_tx)
    """
    df = tx.copy()

    # Date cleaning
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    dirty_tx = df[df["Date"].isna()].copy() if "Date" in df.columns else df.iloc[0:0].copy()
    clean_tx = df[df["Date"].notna()].copy() if "Date" in df.columns else df.copy()

    # De-dup
    if "Date" in clean_tx.columns:
        clean_tx = clean_tx.sort_values("Date")
    if "TransactionID" in clean_tx.columns:
        final_tx = clean_tx.drop_duplicates(subset="TransactionID", keep="last")
    else:
        final_tx = clean_tx

    # Total Amount parsing
    if "Total_Amount" in final_tx.columns:
        final_tx["Payment_Method"] = final_tx["Total_Amount"].where(final_tx["Total_Amount"] == "Check_Receipt")

        # extract numeric part
        num = final_tx["Total_Amount"].astype(str).str.extract(r"(\d+\.?\d*)")[0]
        final_tx["Total_Amount_num"] = pd.to_numeric(num, errors="coerce")

        # Currency detection
        final_tx["Currency"] = pd.NA
        ta = final_tx["Total_Amount"].astype(str)

        final_tx.loc[ta.str.contains("EUR", na=False), "Currency"] = "EUR"
        final_tx.loc[ta.str.contains(r"\$", na=False, regex=True), "Currency"] = "$"
        final_tx.loc[ta.str.contains("Check_Receipt", na=False), "Currency"] = "na"
        final_tx.loc[final_tx["Total_Amount_num"].notna() & final_tx["Currency"].isna(), "Currency"] = "SAR"

    # Transaction type from Quantity
    if "Quantity" in final_tx.columns:
        cond = [(final_tx["Quantity"] > 0), (final_tx["Quantity"] < 0), (final_tx["Quantity"] == 0)]
        choices = ["sales", "Refused", "Canceled"]
        final_tx["TransactionType"] = np.select(cond, choices, default="Unknown")

    return final_tx, dirty_tx

def build_final_df(customers, products, final_tx) -> pd.DataFrame:
    df = final_tx.copy()
    if "ProductID" in df.columns and "ProductID" in products.columns:
        df = df.merge(products, on="ProductID", how="left")
    if "CustomerID" in df.columns and "CustomerID" in customers.columns:
        df = df.merge(customers, on="CustomerID", how="left")

    # Calculated revenue
    required = {"Quantity", "Price", "Discount"}
    if required.issubset(df.columns):
        df["Calculated_Revenue"] = df["Quantity"] * df["Price"] * (1 - df["Discount"])
    else:
        df["Calculated_Revenue"] = pd.NA

    # Difference vs recorded amount
    if "Total_Amount_num" in df.columns and "Calculated_Revenue" in df.columns:
        df["Difference"] = df["Total_Amount_num"] - df["Calculated_Revenue"]

    # Year-month for time series
    if "Date" in df.columns and pd.api.types.is_datetime64_any_dtype(df["Date"]):
        df["year_month"] = df["Date"].dt.to_period("M").astype(str)

    return df

def download_button_df(df: pd.DataFrame, label: str, filename: str):
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(label, csv, file_name=filename, mime="text/csv")

# ---------- Sidebar: uploads ----------
st.sidebar.header("📤 Upload your CSV files")

customers_file = st.sidebar.file_uploader("Customers CSV", type=["csv"], key="customers")
products_file = st.sidebar.file_uploader("Products CSV", type=["csv"], key="products")
tx_file = st.sidebar.file_uploader("Sales Transactions CSV", type=["csv"], key="tx")

st.sidebar.markdown("---")
show_debug = st.sidebar.checkbox("Show data previews", value=True)

if not (customers_file and products_file and tx_file):
    st.info("Upload the 3 CSV files from the sidebar to build the executive dashboard.")
    st.stop()

# ---------- Load ----------
with st.spinner("Loading files..."):
    customers_raw = load_csv(customers_file)
    products_raw = load_csv(products_file)
    tx_raw = load_csv(tx_file)

# ---------- Clean ----------
with st.spinner("Cleaning data..."):
    customers = clean_customers(customers_raw)
    products = clean_products(products_raw)
    final_tx, dirty_tx = clean_sales_transactions(tx_raw)
    final_df = build_final_df(customers, products, final_tx)

# ---------- Summary ----------
st.subheader("✅ Executive Summary")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Customers", f"{len(customers):,}")
c2.metric("Products", f"{len(products):,}")
c3.metric("Valid transactions", f"{len(final_tx):,}")
c4.metric("Dirty/invalid date rows", f"{len(dirty_tx):,}")

if "Difference" in final_df.columns and final_df["Difference"].notna().any():
    total_checked = final_df["Difference"].notna().sum()
    accurate_count = (final_df["Difference"].abs() <= 1).sum()
    accuracy_rate = (accurate_count / total_checked * 100) if total_checked else 0
    st.caption(f"📌 Revenue consistency (|Difference| ≤ 1): **{accuracy_rate:.2f}%** over {total_checked:,} rows")

st.markdown("---")

# ---------- Downloads ----------
with st.expander("⬇️ Download cleaned datasets"):
    colA, colB, colC = st.columns(3)
    with colA:
        download_button_df(customers, "Download customers_clean.csv", "customers_clean.csv")
    with colB:
        download_button_df(products, "Download products_clean.csv", "products_clean.csv")
    with colC:
        download_button_df(final_tx, "Download sales_transactions_clean.csv", "sales_transactions_clean.csv")

# ---------- Previews ----------
if show_debug:
    st.subheader("🔎 Data preview")
    tabs = st.tabs(["Customers (clean)", "Products (clean)", "Transactions (clean)", "Final merged df", "Dirty rows"])
    with tabs[0]:
        st.dataframe(customers.head(50), use_container_width=True)
    with tabs[1]:
        st.dataframe(products.head(50), use_container_width=True)
    with tabs[2]:
        st.dataframe(final_tx.head(50), use_container_width=True)
    with tabs[3]:
        st.dataframe(final_df.head(50), use_container_width=True)
    with tabs[4]:
        st.dataframe(dirty_tx.head(50), use_container_width=True)

st.markdown("---")

# ---------- Visualizations ----------
st.subheader("📊 Insights")

# Scatter: Calculated vs Recorded
if {"Calculated_Revenue", "Total_Amount_num"}.issubset(final_df.columns):
    fig_sc, ax_sc = plt.subplots(figsize=(8, 6))
    sns.scatterplot(data=final_df, x="Calculated_Revenue", y="Total_Amount_num", alpha=0.6, ax=ax_sc)
    maxv = pd.to_numeric(final_df["Calculated_Revenue"], errors="coerce").max()
    if pd.notna(maxv):
        ax_sc.plot([0, maxv], [0, maxv], color="red", linestyle="--")
    ax_sc.set_xlabel("Calculated Revenue")
    ax_sc.set_ylabel("Recorded Total Amount")
    ax_sc.set_title("Calculated Revenue vs Recorded Total Amount")
    st.pyplot(fig_sc, use_container_width=True)

# Dashboard 2x2 like notebook
if "Calculated_Revenue" in final_df.columns:
    left, right = st.columns([1.2, 1])
    with left:
        # Revenue by region
        if "Region" in final_df.columns:
            Revenue_region = final_df.groupby("Region", dropna=False)["Calculated_Revenue"].sum().reset_index()
            fig1, ax1 = plt.subplots(figsize=(7, 5))
            sns.barplot(data=Revenue_region, x="Region", y="Calculated_Revenue", ax=ax1)
            ax1.set_title("Total Revenue by Region")
            ax1.tick_params(axis='x', rotation=45)
            st.pyplot(fig1, use_container_width=True)

        # Correlation
        cols = [c for c in ["Quantity", "Discount", "Calculated_Revenue"] if c in final_df.columns]
        if len(cols) >= 2:
            fig3, ax3 = plt.subplots(figsize=(7, 5))
            corr = final_df[cols].corr()
            sns.heatmap(corr, annot=True, cmap="coolwarm", ax=ax3)
            ax3.set_title("Correlation Matrix")
            st.pyplot(fig3, use_container_width=True)

    with right:
        # Revenue by category boxplot
        if {"Category", "Calculated_Revenue"}.issubset(final_df.columns):
            fig2, ax2 = plt.subplots(figsize=(7, 5))
            sns.boxplot(data=final_df, x="Category", y="Calculated_Revenue", ax=ax2)
            ax2.set_title("Revenue Distribution by Product Category")
            ax2.tick_params(axis='x', rotation=45)
            st.pyplot(fig2, use_container_width=True)

        # Monthly trend
        if {"year_month", "Calculated_Revenue"}.issubset(final_df.columns):
            monthly_sales = final_df.groupby("year_month")["Calculated_Revenue"].sum().reset_index()
            fig4, ax4 = plt.subplots(figsize=(7, 5))
            sns.lineplot(data=monthly_sales, x="year_month", y="Calculated_Revenue", marker="o", ax=ax4)
            ax4.set_title("Monthly Sales Trend")
            ax4.tick_params(axis='x', rotation=45)
            st.pyplot(fig4, use_container_width=True)

st.success("Done ✅ You can now deploy this Streamlit app and share it on LinkedIn.")
