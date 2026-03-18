import pandas as pd
import random
from datetime import datetime, timedelta

countries = ["UAE","KSA","OMN","QAT"]
currencies = {"UAE":"AED","KSA":"SAR","OMN":"OMR","QAT":"QAR"}

start_date = datetime(2024, 6, 3)
rows = []

# Force scenarios per seller (guarantees variety)
SCENARIOS = {
    9001: "FIX",       # bad (low delivery OR high rto OR low margin)
    9002: "SCALE",     # great (rto<15%, dr>=70%, pm>=15%)
    9003: "OPTIMIZE",  # middle
    9004: "MIXED",     # changes week to week
}

def clamp(x, lo, hi):
    return max(lo, min(hi, x))

for seller in range(9001, 9005):
    country = random.choice(countries)
    currency = currencies[country]
    scenario = SCENARIOS[seller]

    for week in range(5):
        week_start = start_date + timedelta(days=7*week)
        week_end = week_start + timedelta(days=6)

        total_orders = random.randint(1200, 2600)
        confirmed_orders = int(total_orders * random.uniform(0.75, 0.90))
        shipped_orders = int(confirmed_orders * random.uniform(0.80, 0.95))

        # --- Pick KPI targets based on scenario ---
        if scenario == "FIX":
            dr_target = random.uniform(0.45, 0.60)       # often < 55%
            rto_target = random.uniform(0.20, 0.45)      # sometimes >= 30%
            pm_target = random.uniform(-0.20, 0.08)      # < 10%
        elif scenario == "SCALE":
            dr_target = random.uniform(0.75, 0.92)       # >= 70%
            rto_target = random.uniform(0.01, 0.12)      # < 15%
            pm_target = random.uniform(0.16, 0.28)       # >= 15%
        elif scenario == "OPTIMIZE":
            dr_target = random.uniform(0.58, 0.72)       # around middle
            rto_target = random.uniform(0.10, 0.25)      # < 30%
            pm_target = random.uniform(0.10, 0.15)       # around threshold
        else:  # MIXED
            # week-to-week movement
            dr_target = clamp(0.55 + 0.08*(week-2) + random.uniform(-0.03, 0.03), 0.40, 0.95)
            rto_target = clamp(0.25 - 0.06*(week-2) + random.uniform(-0.03, 0.03), 0.01, 0.50)
            pm_target = clamp(0.08 + 0.05*(week-2) + random.uniform(-0.02, 0.02), -0.30, 0.35)

        delivered_orders = int(shipped_orders * dr_target)

        # rto_rate = returned / (delivered + returned)
        # => returned = rto_rate * delivered / (1 - rto_rate)
        returned_orders = int((rto_target * delivered_orders) / max(1e-6, (1 - rto_target)))

        canceled_orders = total_orders - confirmed_orders
        intransit_orders = shipped_orders - delivered_orders

        # economics
        aov = random.uniform(80, 300)
        sales = delivered_orders * aov

        # Make income & expenses consistent with profit margin target:
        total_incomes = sales * random.uniform(1.02, 1.12)  # income slightly above sales
        total_expanses = total_incomes * (1 - pm_target)     # ensures margin matches target

        # Split expenses into components (not necessarily summing perfectly → good for QA)
        shipping_expenses = total_expanses * random.uniform(0.18, 0.35)
        cod_operational_expenses = total_expanses * random.uniform(0.08, 0.20)
        product_cost = total_expanses * random.uniform(0.25, 0.45)

        rows.append({
            "seller_id": seller,
            "country": country,
            "week_start_date": week_start.strftime("%Y-%m-%d"),
            "week_end_date": week_end.strftime("%Y-%m-%d"),
            "currency": currency,
            "total_orders": total_orders,
            "confirmed_orders": confirmed_orders,
            "canceled_orders": canceled_orders,
            "intransit_orders": intransit_orders,
            "shipped_orders": shipped_orders,
            "delivered_orders": delivered_orders,
            "returned_orders": returned_orders,
            "sales": round(sales, 2),
            "product_cost": round(product_cost, 2),
            "Total_incomes": round(total_incomes, 2),
            "Total_expanses": round(total_expanses, 2),
            "shipping_expenses": round(shipping_expenses, 2),
            "cod_operational_expenses": round(cod_operational_expenses, 2),
        })

df = pd.DataFrame(rows)
df.to_csv("demo_dataset.csv", index=False)
print("✅ demo_dataset.csv created with FIX / SCALE / OPTIMIZE cases")