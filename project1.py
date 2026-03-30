#!/usr/bin/env python
# coding: utf-8

# In[174]:


import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns


# In[ ]:


# from raw  to read the files
dcustomers = pd.read_csv('D:/Data Analytics/Project1/venv/raw/dirtydata/customers.csv')
dproducts = pd.read_csv('D:/Data Analytics/Project1/venv/raw/dirtydata/products.csv')
dsales_transactions = pd.read_csv('D:/Data Analytics/Project1/venv/raw/dirtydata/sales_transactions.csv')


# In[ ]:


# from vs code to show the output before handing
customers = pd.read_csv('customers.csv')
products = pd.read_csv('products.csv')
sales_transactions = pd.read_csv('sales_transactions.csv')


# In[ ]:


print(dcustomers.shape)
print(dcustomers.head())   # show the the first 5 of rows
print(dcustomers.info())   # show name of col, non-null count and datatype 
 # problems : Signup_Date ==> dtype (str) ==> datetime
   # region ==> strips and lower
print(dcustomers.describe())  #give  mean, std, min, max, quartiles
print(dcustomers.describe(include="O")) # give unique , top, distict and frequency(num of repeat)
# problem : duplicate


# In[179]:


print(dproducts.shape)
print(dproducts.head()) 
print(dproducts.info()) # no problems
print(dproducts.describe())
print(dproducts.describe(include="O"))


# In[180]:


print(dsales_transactions.shape)
print(dsales_transactions.head())
# Problems: total_amount ==> (EUR / $ / check_recipt / not symbol / space ==> nums + str )
print(dsales_transactions.info()) 
# problems : date has 5 null(nan) and dtype (str) not datatime 
# total_amount 28 is nan
print(dsales_transactions.describe()) 
# invalid_date / dublicate data
# Quantity ==> negative (-)
print(dsales_transactions.describe(include="O")) 
# TransactionID ==> unique   101 


# In[181]:


customers["Signup_Date"] = pd.to_datetime(customers["Signup_Date"],errors='coerce')  # datetime
print(customers.info())


# In[182]:


customers= customers.sort_values("CustomerID") #sort date from older to newer
customers = customers.drop_duplicates(subset="CustomerID", keep = "first")
print(customers.info())
print(customers.describe(include="O"))


# In[240]:


customers["Region"] = (customers["Region"]
    .str.strip()
    .str.lower()
    .str.title()
)


# In[241]:


products["ProductID"] = (products["ProductID"].str.strip())


# In[183]:


sales_transactions["Date"] = pd.to_datetime(sales_transactions["Date"],errors='coerce') 
#clean only the date and convert to datatime
#errors='coerce'  if values is not valid convert to nan
print(sales_transactions.info())  
print(sales_transactions["Date"].isna().sum()) 
# 15 missing value in date after convert to datetime() (delay invalid_date ==> nan (missing))
print(sales_transactions.describe(include="O"))


# In[ ]:


# sepratin data
dirty_tx = sales_transactions[sales_transactions["Date"].isna()]  # show the nat value # 15
clean_tx = sales_transactions[sales_transactions["Date"].notna()] # show the valid value # 985

print(dirty_tx) 
print(clean_tx) 


# In[185]:


final_tx = clean_tx.sort_values("Date") #sort date from older to newer
final_tx = clean_tx.drop_duplicates(subset="TransactionID", keep = "last") # drop_duplicates remove duplicates
#subset:looks at each group of rows that have the same TransactionID
#keep : the last row in every group
print(final_tx) # 924 after remove duplicates


# In[186]:


#sales_transactions["Total_Amount"].value_counts().head(20) # value_count Return a Series (rows) containing counts of unique values.
final_tx["Total_Amount"].value_counts().head(20)


# In[ ]:


final_tx["Payment_Method"] = final_tx["Total_Amount"].where(final_tx["Total_Amount"]=="Check_Receipt") # create new column an put check_receipt in it otherwise nan
#final_tx["Total_Amount_num"] = pd.to_numeric(final_tx["Total_Amount"], errors='coerce')
# create new column Total_Amount_num and convert to float
final_tx["Total_Amount_num"] = (final_tx["Total_Amount"].astype(str).str.extract(r"(\d+\.?\d*)")[0].astype(float))
# create new column Total_Amount_num and convert all values into str then using regex and extract return datafram and [0] choose the first col then convert to float
mask = final_tx["Total_Amount"].astype(str).str.strip().eq("")

final_tx.loc[mask, "Total_Amount_num"] = 0

final_tx[["Total_Amount","Payment_Method","Total_Amount_num"]].head(10)


# In[188]:


final_tx["Currency"] = pd.NA
final_tx.loc[final_tx["Total_Amount"].astype(str).str.contains("EUR"),"Currency"] = "EUR"

final_tx.loc[final_tx["Total_Amount"].astype(str).str.contains(r"\$"),"Currency"] = "$"
final_tx.loc[final_tx["Total_Amount"].astype(str).str.contains("Check_Receipt"),"Currency"] = "na"

final_tx.loc[ final_tx["Total_Amount_num"].notna() & final_tx["Currency"].isna(), "Currency"] = "SAR"

final_tx[["Total_Amount","Payment_Method","Total_Amount_num","Currency"]].head(10)


# In[189]:


print(final_tx[final_tx["Quantity"] < 0].shape) # num of neg

print(final_tx.head(10))


# In[190]:


condition = [

            (final_tx["Quantity"] > 0),
            (final_tx["Quantity"] < 0),
            (final_tx["Quantity"] == 0 ),

]

choices = ["sales","Refused","Canceled"]

final_tx["TransactionType"] = np.select(condition,choices,default="Unknown")
print(final_tx.head(10))


# In[191]:


products.to_csv("D:/Data Analytics/Project1/venv/raw/cleandata/products_clean.csv", index=False)


# In[192]:


customers.to_csv("D:/Data Analytics/Project1/venv/raw/cleandata/customers_clean.csv", index=False)


# In[193]:


final_tx.to_csv("D:/Data Analytics/Project1/venv/raw/cleandata/sales_transactions_clean.csv", index=False)


# In[194]:


final_df = final_tx.merge(products, on="ProductID", how="left")
final_df = final_df.merge(customers, on="CustomerID", how="left")
final_tx.shape[0] == final_df.shape[0]  # return num of rows


# In[195]:


final_df["TransactionID"].duplicated().sum()


# In[196]:


final_df.isna().mean().sort_values(ascending=False)


# In[197]:


final_df["Calculated_Revenue"] = (
    final_df["Quantity"]
    * final_df["Price"]
    * (1 - final_df["Discount"])
)

final_df.head()

#final_df["Revenue"] = final_df["Quantity"] * final_df["UnitPrice"]



# In[198]:


final_df["Difference"] =( final_df["Total_Amount_num"] - final_df["Calculated_Revenue"])
final_df.head()


# In[199]:


final_df["Difference"].describe()


# In[200]:


sms = final_df["Difference"].abs() > 1
print(sms)


# In[201]:


# Vislization / compare  Calculated_Revenue", "Total_Amount_num"
import seaborn as sns
import matplotlib.pyplot as plt

plt.figure(figsize=(8,7))

sns.scatterplot(
    data=final_df,
    x="Calculated_Revenue",
    y="Total_Amount_num",
    alpha=0.6
)

plt.plot(
    [0, final_df["Calculated_Revenue"].max()],
    [0, final_df["Calculated_Revenue"].max()],
    color="red",
    linestyle="--"
)

plt.xlabel("Calculated Revenue")
plt.ylabel("Recorded Total Amount")
plt.title("Calculated Revenue vs Recorded Total Amount")

plt.show()


# In[202]:


total_checked = final_df["Difference"].notna().sum()
accurate_count = (final_df["Difference"].abs() <= 1).sum()

accuracy_rate = accurate_count / total_checked * 100
accuracy_rate


# In[229]:


final_df["year_month"] = final_df["Date"].dt.to_period("M")


# In[237]:


monthly_sales = (
    final_df
    .groupby("year_month")["Calculated_Revenue"]
    .sum()
    .reset_index()
)
monthly_sales["year_month"] = monthly_sales["year_month"].astype(str)


# In[238]:


monthly_sales_2023_12 = monthly_sales[
    (monthly_sales["year_month"].str.startswith("2023")) &
    (monthly_sales["year_month"].str.endswith(("-01", "-02")))
]
print(monthly_sales_2023_12)


# In[206]:


Revenue_region = (
    final_df
    .groupby("Region")["Calculated_Revenue"]
    .sum()
    .reset_index()
)


# In[239]:


sns.set_style("whitegrid")

fig, axes = plt.subplots(2, 2, figsize=(18, 12))


#  Bar Chart – Revenue by Region

sns.barplot(
    data=Revenue_region,
    x="Region",
    y="Calculated_Revenue",
    ax=axes[0, 0]
)

axes[0, 0].set_title("Total Revenue by Region")
axes[0, 0].tick_params(axis='x', rotation=45)



# 2 Box Plot – Revenue by Category

sns.boxplot(
    data=final_df
,
    x="Category",
    y="Calculated_Revenue",
    ax=axes[0, 1]
)

axes[0, 1].set_title("Revenue Distribution by Product Category")
axes[0, 1].tick_params(axis='x', rotation=45)



# 3 Heatmap – Correlation

corr = final_df[["Quantity", "Discount", "Calculated_Revenue"]].corr()

sns.heatmap(
    corr,
    annot=True,
    cmap="coolwarm",
    ax=axes[1, 0]
)

axes[1, 0].set_title("Correlation Matrix")



# 4 Time Series – Monthly Trend

sns.lineplot(
    data=monthly_sales_2023_12,
    x="year_month",
    y="Calculated_Revenue",
    marker="o",
    ax=axes[1, 1]
)

axes[1, 1].set_title("Monthly Sales Trend")
axes[1, 1].tick_params(axis='x', rotation=45)


plt.tight_layout()
plt.show()

