import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from io import BytesIO

# --- Page setup ---
st.set_page_config(page_title="FIRE Estimation (India)", layout="wide")

st.title("🔥 FIRE Estimation Tool (India + US Investments)")
st.caption("Calculate Financial Independence, Retire Early (FIRE) projection in INR with taxes, inflation, and buffer check.")

# --- Parameters ---
start_year = 2025
end_year = 2053
age_start = 52
buffer_min = 5000000

infl_in_india = 0.10
infl_in_us = 0.03
rental_growth = 0.020
usd_to_inr = 88

returns = {
    'bond_india': 0.09,
    'sbi_investment': 0.12,
    'fd_india': 0.07,
    'mf_india': 0.12,
    'stock_india': 0.12,
    'us_stock': 0.08,
    'us_fd': 0.04,
    'us_bond': 0.04
}

# --- Inputs section ---
st.header("🧾 Input Summary")

st.markdown("""
**BASIS**  
Age: 52 (2025)  
Life expectancy: 80 years  
""")

# Initial investments
investments = {
    'bond_india': 4000000,
    'sbi_investment': 3800000,
    'fd_india': 1000000,
    'mf_india': 1000000,
    'stock_india': 2000000,
    'us_stock': 60000 * usd_to_inr,
    'us_fd': 37000 * usd_to_inr,
    'us_bond': 1000 * usd_to_inr
}

# --- Expenditure & one-time events ---
college_fees = {2026: 600000, 2027: 600000, 2028: 600000, 2029: 600000}
us_prep = {2030: 300000}
us_college = {2030: 50000 * usd_to_inr, 2031: 50000 * usd_to_inr}
car_buy = {2035: 4500000}

living_exp_month = 50000
travel_annual = 100000
insurance_annual = 100000
house_repair_annual = 100000
monthly_reinvestment = 15000
annual_reinvestment = monthly_reinvestment * 12

rental_income_2025 = 50000 * 12
rental_income_post2035 = 70000 * 12

# --- FIRE Projection Model ---
years = list(range(start_year, end_year + 1))
df = pd.DataFrame(index=years)
df['Age'] = np.arange(age_start, age_start + len(years))

# Regular annual expenses with inflation
living_annual = living_exp_month * 12
df['Living Expense'] = [living_annual * ((1 + infl_in_india) ** (yr - start_year)) for yr in years]
df['Travel'] = [travel_annual * ((1 + infl_in_india) ** (yr - start_year)) for yr in years]
df['Insurance'] = [insurance_annual * ((1 + infl_in_india) ** (yr - start_year)) for yr in years]
df['House Repair'] = [house_repair_annual * ((1 + infl_in_india) ** (yr - start_year)) for yr in years]
df['One-time Expense'] = 0

for d in [college_fees, us_prep, us_college, car_buy]:
    for yr, amt in d.items():
        if yr in df.index:
            df.loc[yr, 'One-time Expense'] += amt

df['Total Expense'] = df[['Living Expense', 'Travel', 'Insurance', 'House Repair', 'One-time Expense']].sum(axis=1)

# Rental income
df['Rental Income'] = 0
for yr in years:
    if yr <= 2035:
        df.loc[yr, 'Rental Income'] = rental_income_2025 * ((1 + rental_growth) ** (yr - start_year))
    else:
        df.loc[yr, 'Rental Income'] = rental_income_post2035 * ((1 + rental_growth) ** (yr - 2036))

# Projection loop
total_corpus = sum(investments.values())
df['Opening Corpus'] = 0.0
df['Investment Growth'] = 0.0
df['Total Income'] = 0.0
df['Tax'] = 0.0
df['Net Surplus/Deficit'] = 0.0
df['Closing Corpus'] = 0.0

opening_corpus = total_corpus

for yr in years:
    growth = sum(val * returns[key] for key, val in investments.items())

    # Reinvestment
    investments['stock_india'] += annual_reinvestment
    investments['stock_india'] *= (1 + returns['stock_india'])

    rental_income = df.loc[yr, 'Rental Income']
    total_income = rental_income + growth

    # Taxes
    if total_income <= 1200000:
        tax = 0
    elif total_income <= 2000000:
        tax = (total_income - 1200000) * 0.20
    else:
        tax = (800000 * 0.20) + ((total_income - 2000000) * 0.33)

    expenses = df.loc[yr, 'Total Expense']
    closing_corpus = opening_corpus + growth + rental_income - tax - expenses

    df.loc[yr, 'Opening Corpus'] = opening_corpus
    df.loc[yr, 'Investment Growth'] = growth
    df.loc[yr, 'Total Income'] = total_income
    df.loc[yr, 'Tax'] = tax
    df.loc[yr, 'Net Surplus/Deficit'] = total_income - tax - expenses
    df.loc[yr, 'Closing Corpus'] = closing_corpus

    opening_corpus = closing_corpus

df['FIRE Buffer OK?'] = df['Closing Corpus'] >= buffer_min

# --- Display Results ---
st.subheader("📊 FIRE Projection Summary")
st.dataframe(df[['Age', 'Opening Corpus', 'Total Income', 'Tax', 'Total Expense', 'Closing Corpus', 'FIRE Buffer OK?']].style.format("{:,.0f}"))

# --- Charts ---
st.subheader("📈 Corpus vs. Annual Expenses")

fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(df.index, df['Closing Corpus'] / 1e6, marker='o', label='Closing Corpus (₹ Cr)')
ax.plot(df.index, df['Total Expense'] / 1e6, linestyle='--', label='Annual Expense (₹ Cr)')
ax.axhline(y=buffer_min / 1e6, color='red', linestyle=':', label='Min Buffer ₹50L')
ax.set_xlabel("Year")
ax.set_ylabel("Amount (₹ Crore)")
ax.legend()
ax.grid(True)
st.pyplot(fig)

# --- Download Excel ---
buffer = BytesIO()
df.to_excel(buffer, index=True, sheet_name="FIRE Projection")
st.download_button(
    label="⬇️ Download FIRE Projection Excel",
    data=buffer.getvalue(),
    file_name="FIRE_Estimation_India.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

st.success("Projection complete. Scroll above to review or download your data.")

