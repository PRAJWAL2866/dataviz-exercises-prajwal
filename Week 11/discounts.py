# pages/products.py — Diagnose: "Which products make and lose money?"
# Squiggle level 2: one level DOWN from the overview — from the whole company
# to product categories and sub-categories

# Diagnose: "How do discounts affect profit?"

import streamlit as st
from utils import load_data

# Load data
df = load_data()

st.title('How do discounts affect profit?')

# Separate discounted and full-price sales
discounted = df[df['discount'] > 0]
full_price = df[df['discount'] == 0]

# KPI 1: Share of sales sold at a discount
discount_share = discounted['sales'].sum() / df['sales'].sum()

# KPI 2: Profit margin
discount_margin = (
    discounted['profit'].sum() / discounted['sales'].sum()
)

full_price_margin = (
    full_price['profit'].sum() / full_price['sales'].sum()
)

# Difference between discounted and full-price margins
margin_gap = discount_margin - full_price_margin

# KPI 3: Loss-making order lines
loss_lines = (df['profit'] < 0).sum()

# Display three KPIs
c1, c2, c3 = st.columns(3, border=True)

c1.metric(
    'Share of sales discounted',
    f'{discount_share:.1%}'
)

c2.metric(
    'Margin on discounted lines',
    f'{discount_margin:.1%}',
    delta=f'{margin_gap:+.1%} vs full-price',
    delta_color='normal'
)

c3.metric(
    'Loss-making order lines',
    f'{loss_lines:,}'
)
