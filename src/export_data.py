"""
Export production data to Excel for Power BI import.
Run: python src/export_data.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import pandas as pd
from simulator import simulate, compute_oee
from analyzer import detect_anomalies, compute_kpis, rolling_health_score

print("Generating full dataset...")
df = simulate(days=30)
df = detect_anomalies(df)
df = rolling_health_score(df)
oee = compute_oee(df)
kpis = compute_kpis(df)

output_path = "exports/industrial_data.xlsx"
os.makedirs("exports", exist_ok=True)

with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    df.to_excel(writer, sheet_name="Production_Data", index=False)
    oee.to_excel(writer, sheet_name="OEE_Daily", index=False)

    anomalies = df[df["is_anomaly"]].copy()
    anomalies.to_excel(writer, sheet_name="Anomaly_Alerts", index=False)

    kpi_df = pd.DataFrame([kpis])
    kpi_df.to_excel(writer, sheet_name="KPI_Summary", index=False)

    shift_perf = df.groupby("shift").agg(
        avg_production=("production_count", "mean"),
        avg_defect_rate=("defect_rate", "mean"),
        avg_energy=("energy_kwh", "mean"),
        total_downtime=("downtime_min", "sum"),
    ).reset_index()
    shift_perf.to_excel(writer, sheet_name="Shift_Performance", index=False)

print(f"Exported to: {output_path}")
print(f"  Sheets: Production_Data ({len(df)} rows), OEE_Daily ({len(oee)} rows),")
print(f"          Anomaly_Alerts ({len(anomalies)} rows), KPI_Summary, Shift_Performance")
