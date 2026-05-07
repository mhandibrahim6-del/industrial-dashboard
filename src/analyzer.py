"""
Anomaly Detection & Predictive Analytics Module
Uses Isolation Forest to detect multivariate sensor anomalies.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


FEATURES = ["temperature", "speed_rpm", "defect_rate", "energy_kwh"]


def detect_anomalies(df: pd.DataFrame, contamination: float = 0.05) -> pd.DataFrame:
    """
    Run Isolation Forest anomaly detection per machine.
    Adds columns: anomaly_score, is_anomaly (bool), risk_level.
    """
    results = []
    for machine, group in df.groupby("machine_id"):
        g = group.copy()
        X = g[FEATURES].fillna(g[FEATURES].median())

        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        model = IsolationForest(
            n_estimators=100,
            contamination=contamination,
            random_state=42,
        )
        g["anomaly_score"] = -model.fit(X_scaled).score_samples(X_scaled)
        g["is_anomaly"]    = model.predict(X_scaled) == -1

        # Risk level from score percentile
        p33 = g["anomaly_score"].quantile(0.33)
        p66 = g["anomaly_score"].quantile(0.66)
        g["risk_level"] = g["anomaly_score"].apply(
            lambda s: "HIGH" if s > p66 else ("MEDIUM" if s > p33 else "LOW")
        )
        results.append(g)

    return pd.concat(results).sort_values("timestamp").reset_index(drop=True)


def compute_kpis(df: pd.DataFrame) -> dict:
    """Return a dict of summary KPIs for the dashboard header cards."""
    total_production = int(df["production_count"].sum())
    total_defects    = int((df["production_count"] * df["defect_rate"] / 100).sum())
    avg_defect_rate  = round(df["defect_rate"].mean(), 2)
    avg_temp         = round(df["temperature"].mean(), 1)
    total_downtime   = int(df["downtime_min"].sum())
    anomaly_count    = int(df["is_anomaly"].sum()) if "is_anomaly" in df.columns else 0
    energy_total     = round(df["energy_kwh"].sum(), 1)

    return {
        "total_production": total_production,
        "total_defects":    total_defects,
        "defect_rate_pct":  avg_defect_rate,
        "avg_temperature":  avg_temp,
        "downtime_hours":   round(total_downtime / 60, 1),
        "anomaly_alerts":   anomaly_count,
        "energy_kwh":       energy_total,
        "quality_rate":     round(100 - avg_defect_rate, 2),
    }


def rolling_health_score(df: pd.DataFrame, window: int = 8) -> pd.DataFrame:
    """
    Compute a composite machine health score (0–100) using rolling windows.
    Higher = healthier.
    """
    out = []
    for machine, g in df.groupby("machine_id"):
        g = g.sort_values("timestamp").copy()
        # Normalize each indicator to [0, 1] range (lower is worse)
        temp_norm    = 1 - (g["temperature"]   / g["temperature"].max())
        defect_norm  = 1 - (g["defect_rate"]   / max(g["defect_rate"].max(), 1))
        energy_norm  = 1 - (g["energy_kwh"]    / g["energy_kwh"].max())
        downtime_norm= 1 - (g["downtime_min"]  / max(g["downtime_min"].max(), 1))

        g["health_score"] = (
            (temp_norm * 0.30 + defect_norm * 0.35 + energy_norm * 0.20 + downtime_norm * 0.15)
            .rolling(window, min_periods=1).mean() * 100
        ).round(1)
        out.append(g)
    return pd.concat(out).reset_index(drop=True)


if __name__ == "__main__":
    from simulator import simulate
    print("Running anomaly detection on simulated data...")
    df = simulate(days=7)
    df = detect_anomalies(df)
    df = rolling_health_score(df)
    kpis = compute_kpis(df)

    print(f"\nKPIs:")
    for k, v in kpis.items():
        print(f"  {k:20s}: {v}")

    print(f"\nAnomalies detected: {df['is_anomaly'].sum()} / {len(df)}")
    print(df[df["is_anomaly"]][["timestamp","machine_id","temperature","defect_rate","risk_level"]].head(10))
