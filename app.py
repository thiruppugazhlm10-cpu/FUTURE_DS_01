from flask import Flask, jsonify, request
from flask_cors import CORS
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
from forecasting import SalesForecastModel

app = Flask(__name__)
CORS(app)

random.seed(42)
np.random.seed(42)

PRODUCTS = [
    {"id":"P001","name":"Laptop Pro X1",   "category":"Electronics","base_price":1299},
    {"id":"P002","name":"Wireless Headset","category":"Electronics","base_price":249},
    {"id":"P003","name":"Office Chair",    "category":"Furniture",  "base_price":449},
    {"id":"P004","name":"Standing Desk",   "category":"Furniture",  "base_price":799},
    {"id":"P005","name":"Running Shoes",   "category":"Apparel",    "base_price":129},
    {"id":"P006","name":"Winter Jacket",   "category":"Apparel",    "base_price":199},
    {"id":"P007","name":"Coffee Maker",    "category":"Appliances", "base_price":89},
    {"id":"P008","name":"Air Purifier",    "category":"Appliances", "base_price":299},
    {"id":"P009","name":"Yoga Mat",        "category":"Sports",     "base_price":49},
    {"id":"P010","name":"Dumbbell Set",    "category":"Sports",     "base_price":179},
]
REGIONS = ["North","South","East","West","Central"]
CAT_W   = {"Electronics":0.30,"Furniture":0.20,"Apparel":0.18,"Appliances":0.17,"Sports":0.15}

def generate_data(n=2000):
    rows=[]
    base=datetime(2024,1,1)
    for i in range(n):
        p = random.choices(PRODUCTS, weights=[CAT_W[x["category"]] for x in PRODUCTS])[0]
        # 3 years: 2024, 2025, 2026. Leap year 2024 has 366 days, 2025 has 365, 2026 has 365. Total days = 1096.
        d = base+timedelta(days=random.randint(0,1095))
        q = random.randint(1,15)
        disc = random.choice([0,0.05,0.10,0.15,0.20])
        rev  = round(p["base_price"]*(1-disc)*q,2)
        rows.append({"sale_id":f"S{i+1:05d}","date":d.strftime("%Y-%m-%d"),
                     "month":d.strftime("%Y-%m"),"quarter":f"Q{(d.month-1)//3+1} {d.year}",
                     "product_id":p["id"],"product":p["name"],"category":p["category"],
                     "region":random.choice(REGIONS),"quantity":q,
                     "unit_price":round(p["base_price"]*(1-disc),2),"discount":disc,"revenue":rev})
    return pd.DataFrame(rows)

DF = generate_data()
fmt = lambda v: round(float(v),2)

@app.route("/api/health")
def health(): return jsonify({"status":"ok","records":len(DF)})

@app.route("/api/kpis")
def kpis():
    return jsonify({
        "total_revenue":   fmt(DF["revenue"].sum()),
        "total_orders":    len(DF),
        "avg_order_value": fmt(DF["revenue"].mean()),
        "top_category":    DF.groupby("category")["revenue"].sum().idxmax(),
        "top_region":      DF.groupby("region")["revenue"].sum().idxmax(),
        "unique_products": int(DF["product"].nunique()),
    })

@app.route("/api/revenue/monthly")
def rev_monthly():
    g=DF.groupby("month")["revenue"].sum().reset_index().sort_values("month")
    return jsonify([{"label":r["month"],"value":fmt(r["revenue"])} for _,r in g.iterrows()])

@app.route("/api/revenue/quarterly")
def rev_quarterly():
    temp = DF.copy()
    temp["q_sort"] = temp["date"].apply(lambda x: x[:4] + "-" + str((datetime.strptime(x, "%Y-%m-%d").month - 1) // 3 + 1))
    g = temp.groupby(["q_sort", "quarter"])["revenue"].sum().reset_index().sort_values("q_sort")
    return jsonify([{"label":r["quarter"],"value":fmt(r["revenue"])} for _,r in g.iterrows()])

@app.route("/api/products/top")
def top_products():
    n=int(request.args.get("n",10))
    g=(DF.groupby("product").agg(revenue=("revenue","sum"),orders=("sale_id","count"),units=("quantity","sum"))
       .sort_values("revenue",ascending=False).head(n).reset_index())
    g["revenue"]=g["revenue"].apply(fmt)
    return jsonify(g.to_dict(orient="records"))

@app.route("/api/categories")
def categories():
    g=(DF.groupby("category").agg(revenue=("revenue","sum"),orders=("sale_id","count")).reset_index())
    g["revenue"]=g["revenue"].apply(fmt)
    g["share"]=(g["revenue"]/g["revenue"].sum()*100).apply(fmt)
    return jsonify(g.sort_values("revenue",ascending=False).to_dict(orient="records"))

@app.route("/api/regions")
def regions():
    g=(DF.groupby("region").agg(revenue=("revenue","sum"),orders=("sale_id","count")).reset_index())
    g["revenue"]=g["revenue"].apply(fmt)
    return jsonify(g.sort_values("revenue",ascending=False).to_dict(orient="records"))

@app.route("/api/regions/heatmap")
def heatmap():
    p=DF.groupby(["region","category"])["revenue"].sum().reset_index()
    p["revenue"]=p["revenue"].apply(fmt)
    return jsonify(p.to_dict(orient="records"))

@app.route("/api/insights")
def insights():
    monthly=DF.groupby("month")["revenue"].sum().sort_index()
    mom=fmt(((monthly.iloc[-1]-monthly.iloc[-2])/monthly.iloc[-2])*100) if len(monthly)>=2 else 0
    top_p=DF.groupby("product")["revenue"].sum().idxmax()
    top_r=fmt(DF.groupby("product")["revenue"].sum().max())
    low_c=DF.groupby("category")["revenue"].sum().idxmin()
    avg_d=fmt(DF["discount"].mean()*100)
    return jsonify([
        {"type":"trend","title":"Month-over-Month Revenue",
         "detail":f"Revenue changed {mom:+.1f}% vs the previous month.",
         "action":"Review marketing spend allocation for the latest month."},
        {"type":"top","title":f"Star Product: {top_p}",
         "detail":f"Generated ${top_r:,.0f} — your highest-revenue SKU.",
         "action":"Increase inventory and run bundled promotions."},
        {"type":"gap","title":f"Under-performing Category: {low_c}",
         "detail":"Lowest revenue contribution across all categories.",
         "action":"Evaluate pricing, visibility, or product mix."},
        {"type":"discount","title":"Discount Utilisation",
         "detail":f"Average discount rate is {avg_d:.1f}%.",
         "action":"A/B test targeted discounts vs blanket reductions."},
    ])

@app.route("/api/forecast")
def forecast():
    monthly_series = DF.groupby("month")["revenue"].sum().sort_index()
    model = SalesForecastModel()
    model.fit(monthly_series)
    preds = model.predict(steps=3)
    
    last_d = datetime.strptime(monthly_series.index[-1], "%Y-%m")
    hist = [{"month": m, "revenue": fmt(v), "forecast": False} for m, v in monthly_series.tail(9).items()]
    
    fut = []
    for i in range(1, 4):
        m = last_d.month + i
        y = last_d.year + (m - 1) // 12
        m = (m - 1) % 12 + 1
        fut_month = f"{y:04d}-{m:02d}"
        fut.append({
            "month": fut_month,
            "revenue": fmt(preds[i-1]["predicted_revenue"]),
            "forecast": True
        })
    return jsonify(hist + fut)

@app.route("/api/data/raw")
def raw():
    page=int(request.args.get("page",1)); limit=int(request.args.get("limit",50))
    chunk=DF.iloc[(page-1)*limit:(page-1)*limit+limit].to_dict(orient="records")
    return jsonify({"total":len(DF),"page":page,"limit":limit,"data":chunk})

if __name__=="__main__":
    app.run(debug=True,port=5000)
