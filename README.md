# Sales Data Cleaning & Revenue Dashboard (Streamlit)

This project turns a data-cleaning + revenue analysis notebook into an interactive Streamlit app.

## What the app does
- Upload 3 CSV files: **customers**, **products**, **sales_transactions**
- Cleans common issues (dates, duplicates, region formatting, parsing Total_Amount + currency)
- Merges datasets and calculates **Calculated_Revenue**
- Shows key charts (region revenue, category revenue distribution, correlations, monthly trend)
- Lets you download cleaned CSVs

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy (free)
Use **Streamlit Community Cloud**:
1. Push this folder to GitHub
2. On Streamlit Cloud choose the repo and set `app.py` as the entry point
3. Deploy, then share the live link on LinkedIn

## Expected columns
- customers: `CustomerID`, `Signup_Date`, `Region` (and any other columns)
- products: `ProductID`, `Price`, `Category` (and any other columns)
- sales_transactions: `TransactionID`, `CustomerID`, `ProductID`, `Date`, `Quantity`, `Discount`, `Total_Amount` 
