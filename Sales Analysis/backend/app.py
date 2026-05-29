from flask import Flask, jsonify
import pandas as pd
from flask_cors import CORS
from forecast import generate_forecast

app = Flask(__name__)
CORS(app)

df = pd.read_csv("/Users/pratyushhazra/Documents/Projects/Sales Analysis/data/Sample - Superstore.csv", encoding="latin1")
df['Order Date'] = pd.to_datetime(df['Order Date'])

@app.route("/sales")
def sales():
    monthly = df.groupby(df['Order Date'].dt.to_period('M'))['Sales'].sum()
    monthly = monthly.reset_index()
    monthly['Order Date'] = monthly['Order Date'].astype(str)

    return jsonify(monthly.to_dict(orient="records"))


@app.route("/forecast")
def forecast():
    future = generate_forecast(df)
    return jsonify(future)


# Category-wise sales sum
@app.route("/category")
def category():
    cat = df.groupby("Category")["Sales"].sum().reset_index()
    return jsonify(cat.to_dict(orient="records"))

# Segment-wise sales sum
@app.route("/segment")
def segment():
    seg = df.groupby("Segment")["Sales"].sum().reset_index()
    return jsonify(seg.to_dict(orient="records"))


# Region-wise sales sum
@app.route("/region")
def region():
    reg = df.groupby("Region")["Sales"].sum().reset_index()
    return jsonify(reg.to_dict(orient="records"))


# Profit by month
@app.route("/profit")
def profit():
    prof = df.groupby(df['Order Date'].dt.to_period('M'))['Profit'].sum()
    prof = prof.reset_index()
    prof['Order Date'] = prof['Order Date'].astype(str)
    return jsonify(prof.to_dict(orient="records"))


# Sales by city
@app.route("/city")
def city():
    city_sales = df.groupby("City")["Sales"].sum().sort_values(ascending=False).head(10).reset_index()
    return jsonify(city_sales.to_dict(orient="records"))


# Sales by state
@app.route("/state")
def state():
    state_sales = df.groupby("State")["Sales"].sum().sort_values(ascending=False).reset_index()
    return jsonify(state_sales.to_dict(orient="records"))


# Top customers
@app.route("/top-customers")
def top_customers():
    customers = df.groupby(["Customer Name", "Segment"])["Sales"].sum() \
                  .sort_values(ascending=False).head(10).reset_index()
    return jsonify(customers.to_dict(orient="records"))



# Most sold products by quantity
@app.route("/top-products")
def top_products():
    products = df.groupby(["Product Name", "Category"])["Quantity"].sum() \
                 .sort_values(ascending=False).head(10).reset_index()
    return jsonify(products.to_dict(orient="records"))


# Monthly growth rate
@app.route("/growth")
def growth():
    monthly = df.groupby(df['Order Date'].dt.to_period('M'))['Sales'].sum()
    monthly = monthly.pct_change().fillna(0) * 100
    monthly = monthly.reset_index()
    monthly.columns = ["Month", "Growth %"]
    monthly["Month"] = monthly["Month"].astype(str)
    return jsonify(monthly.to_dict(orient="records"))


# Underperforming regions (declining profit)
@app.route("/region-health")
def region_health():
    region_profit = df.groupby("Region")["Profit"].sum().reset_index()
    region_profit["Health"] = region_profit["Profit"].apply(
        lambda x: "Risk" if x < 0 else "Healthy"
    )
    return jsonify(region_profit.to_dict(orient="records"))


# KPI health score
@app.route("/kpi-health")
def kpi_health():
    total_sales = df["Sales"].sum()
    total_profit = df["Profit"].sum()

    score = "Good"
    if total_profit < 0:
        score = "Bad"
    elif total_profit < total_sales * 0.1:
        score = "Moderate"

    return jsonify({
        "Total Sales": total_sales,
        "Total Profit": total_profit,
        "Health Score": score
    })


# Automated insight summary
@app.route("/insights")
def insights():
    top_region = df.groupby("Region")["Sales"].sum().idxmax()
    top_segment = df.groupby("Segment")["Sales"].sum().idxmax()

    text = f"Top performing region is {top_region}. Strongest customer segment is {top_segment}."

    return jsonify({"insight": text})


# Full dataset viewer
@app.route("/data/all")
def data_all():
    return jsonify(df.to_dict(orient="records"))



# Dataset filtered by month
@app.route("/data/month/<month>")
def data_month(month):
    filtered = df[df['Order Date'].dt.to_period('M').astype(str) == month]
    return jsonify(filtered.to_dict(orient="records"))


# Smart anomaly detection (sales spikes / drops)
@app.route("/anomalies")
def anomalies():
    monthly = df.groupby(df['Order Date'].dt.to_period('M'))['Sales'].sum()

    mean = monthly.mean()
    std = monthly.std()

    results = []

    for period, value in monthly.items():
        z = (value - mean) / std if std != 0 else 0

        if abs(z) >= 1.5:  # threshold for anomaly
            kind = "Spike" if z > 0 else "Drop"
            results.append({
                "Month": str(period),
                "Sales": value,
                "Type": kind,
                "ZScore": round(float(z), 2)
            })

    return jsonify(results)


if __name__ == "__main__":
    app.run(debug=True)
