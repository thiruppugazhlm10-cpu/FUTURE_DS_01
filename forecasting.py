"""
Sales Forecasting Model  
Uses a simple linear regression + seasonal decomposition to predict next-quarter revenue.
This module is imported by the Flask backend when advanced forecasting is needed.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta


class SalesForecastModel:
    """
    Lightweight trend + seasonal forecasting model.
    No heavy ML dependencies — suitable for embedded use in the Flask API.
    """

    def __init__(self):
        self.fitted = False
        self.trend_slope = 0.0
        self.trend_intercept = 0.0
        self.seasonal_indices = {}

    def fit(self, monthly_series: pd.Series):
        """
        Fit trend and monthly seasonal indices.
        
        Parameters
        ----------
        monthly_series : pd.Series
            Index = 'YYYY-MM' strings, values = revenue floats.
        """
        series = monthly_series.sort_index().copy()
        n = len(series)
        x = np.arange(n, dtype=float)
        y = series.values.astype(float)

        # Ordinary least squares for trend
        self.trend_slope     = np.polyfit(x, y, 1)[0]
        self.trend_intercept = np.polyfit(x, y, 1)[1]

        # Seasonal indices (average ratio of actual to trend)
        trend_vals = self.trend_slope * x + self.trend_intercept
        ratios     = y / np.where(trend_vals == 0, 1, trend_vals)

        months = [datetime.strptime(m, "%Y-%m").month for m in series.index]
        for mo in range(1, 13):
            idxs = [i for i, m in enumerate(months) if m == mo]
            self.seasonal_indices[mo] = float(np.mean([ratios[i] for i in idxs])) if idxs else 1.0

        self.n_fitted = n
        self.fitted   = True

    def predict(self, steps: int = 3):
        """
        Predict `steps` months ahead.

        Returns
        -------
        list of dict: [{"month": "YYYY-MM", "predicted_revenue": float, "lower": float, "upper": float}]
        """
        if not self.fitted:
            raise RuntimeError("Call fit() before predict().")

        results = []
        for i in range(1, steps + 1):
            t   = self.n_fitted + i - 1
            trn = self.trend_slope * t + self.trend_intercept
            # Approximate future month number
            mo  = ((self.n_fitted + i - 1) % 12) + 1
            si  = self.seasonal_indices.get(mo, 1.0)
            pred = trn * si

            # Naive 10 % confidence interval
            margin = abs(pred) * 0.10
            results.append({
                "step":              i,
                "predicted_revenue": round(pred, 2),
                "lower":             round(pred - margin, 2),
                "upper":             round(pred + margin, 2),
            })
        return results


# ── Quick smoke-test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    np.random.seed(0)
    dates  = pd.date_range("2023-01", periods=12, freq="MS").strftime("%Y-%m")
    values = 50000 + np.arange(12) * 1500 + np.random.randn(12) * 3000
    series = pd.Series(values, index=dates)

    model = SalesForecastModel()
    model.fit(series)
    preds = model.predict(steps=3)

    print("=== Forecast Results ===")
    for p in preds:
        print(f"  Step {p['step']}: ${p['predicted_revenue']:>10,.2f}  "
              f"[{p['lower']:,.2f} – {p['upper']:,.2f}]")
