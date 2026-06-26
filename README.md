# SalesLens — Business Sales Performance Analytics

A full-stack web application that transforms raw sales data into interactive, client-ready analytics dashboards.

---

## 🗂 Project Structure

```
sales-analytics/
├── backend/
│   ├── app.py              # Flask REST API (data engine)
│   └── requirements.txt    # Python dependencies
├── frontend/
│   └── index.html          # Single-page dashboard (vanilla JS + Chart.js)
├── ml_model/
│   └── forecasting.py      # Standalone forecasting model (trend + seasonal)
└── README.md
```

---

## 🚀 Quick Start

### 1. Backend (Flask API)

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
# → Running on http://localhost:5000
```

### 2. Frontend

Open `frontend/index.html` directly in any browser, **or** serve it:

```bash
cd frontend
python -m http.server 8080
# → Open http://localhost:8080
```

> **Note:** The frontend expects the API at `http://localhost:5000`. Update the `API` constant in `index.html` if you deploy elsewhere.

---

## 📡 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check + record count |
| GET | `/api/kpis` | Top-level KPI summary |
| GET | `/api/revenue/monthly` | Monthly revenue series |
| GET | `/api/revenue/quarterly` | Quarterly revenue series |
| GET | `/api/products/top?n=10` | Top N products by revenue |
| GET | `/api/categories` | Revenue & orders by category |
| GET | `/api/regions` | Revenue & orders by region |
| GET | `/api/regions/heatmap` | Region × Category revenue matrix |
| GET | `/api/insights` | Auto-generated business insights |
| GET | `/api/forecast` | Historical + 3-month forecast |
| GET | `/api/data/raw?page=1&limit=50` | Paginated raw transactions |

---

## 📊 Dashboard Features

| Section | Charts / Views |
|---------|---------------|
| **Dashboard** | 6 KPI cards, Monthly/Quarterly line chart, Category donut, Region bars |
| **Revenue Trends** | Full-year bar chart, Quarterly comparison, Region × Category heatmap |
| **Products** | Top-10 table with revenue share bars |
| **Categories** | Donut, orders bar chart, detailed breakdown table |
| **Regions** | Revenue bar, Orders bar |
| **Forecast** | 9-month actual + 3-month predicted line chart |
| **Insights** | 4 AI-generated actionable business insights |
| **Raw Data** | Paginated, searchable transaction table |

---

## 🤖 ML / Forecasting Model (`ml_model/forecasting.py`)

The `SalesForecastModel` class implements a **trend + seasonal decomposition** approach:

1. **Trend**: Ordinary least-squares linear regression over monthly revenue.  
2. **Seasonal indices**: Per-month average ratio of actual vs. trend — captures recurring patterns (e.g., holiday peaks).  
3. **Confidence interval**: ±10% naive margin around each point prediction.

### Usage

```python
from ml_model.forecasting import SalesForecastModel
import pandas as pd

series = pd.Series([50000, 53000, 61000, ...], index=["2024-01","2024-02","2024-03",...])
model  = SalesForecastModel()
model.fit(series)
preds  = model.predict(steps=3)
# → [{"step":1,"predicted_revenue":64500.0,"lower":58050.0,"upper":70950.0}, ...]
```

No heavy ML framework needed — `numpy` + `pandas` only.

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|------------|
| Backend API | Python 3.11 + Flask 3.0 + Flask-CORS |
| Data | Pandas 2.2 + NumPy |
| Forecasting | Custom OLS model (no scikit-learn required for core) |
| Frontend | Vanilla HTML/CSS/JS (zero build step) |
| Charts | Chart.js 4.4 (CDN) |
| Fonts | Google Fonts — DM Sans + DM Mono |
| Production server | Gunicorn |

---

## 🏭 Production Deployment

### Docker (recommended)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY backend/ .
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

```bash
docker build -t saleslens-api .
docker run -p 5000:5000 saleslens-api
```

Serve `frontend/index.html` via Nginx or any static host (Netlify, Vercel, S3).

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `FLASK_ENV` | `production` | Flask environment |
| `PORT` | `5000` | API port |

---

## 📱 APK / Mobile

This project is a **web application**. For a native Android APK:

1. **Recommended:** Wrap with [Capacitor](https://capacitorjs.com/)  
   ```bash
   npm install @capacitor/core @capacitor/android
   npx cap init SalesLens com.saleslens.app
   npx cap add android
   npx cap copy && npx cap open android
   ```
2. Build APK in Android Studio → `Build → Generate Signed APK`

The responsive CSS ensures the dashboard works on mobile screens ≥ 360px wide.

---

## 🔑 Key KPIs Tracked

- **Total Revenue** — FY cumulative  
- **Total Orders** — transaction count  
- **Average Order Value** — mean revenue per sale  
- **Top Category / Top Region** — leaders by revenue  
- **Month-over-Month % change** — velocity indicator  
- **Discount utilisation** — average discount rate across SKUs  

---

## 📝 License

MIT — free to use, modify, and distribute.
