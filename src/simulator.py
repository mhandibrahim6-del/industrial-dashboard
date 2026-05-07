"""
Industrial Production Line Data Simulator
Generates realistic machine data with shifts, anomalies, and trends.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta


MACHINES = ["CNC-01", "CNC-02", "PRESS-01", "WELD-01", "ROBOT-01"]

SHIFT_PROFILES = {
    "morning":   {"start": 6,  "end": 14, "efficiency": 1.00},
    "afternoon": {"start": 14, "end": 22, "efficiency": 0.95},
    "night":     {"start": 22, "end": 6,  "efficiency": 0.85},
}

MACHINE_PARAMS = {
    "CNC-01":   {"temp_base": 68,  "speed_base": 2800, "energy_base": 45},
    "CNC-02":   {"temp_base": 72,  "speed_base": 2750, "energy_base": 47},
    "PRESS-01": {"temp_base": 55,  "speed_base": 1200, "energy_base": 62},
    "WELD-01":  {"temp_base": 180, "speed_base": 800,  "energy_base": 85},
    "ROBOT-01": {"temp_base": 42,  "speed_base": 3200, "energy_base": 30},
}


def _get_shift(hour: int) -> str:
    if 6 <= hour < 14:
        return "morning"
    elif 14 <= hour < 22:
        return "afternoon"
    return "night"


def _inject_anomaly(row: dict, rng: np.random.Generator) -> dict:
    """Randomly inject realistic failure patterns."""
    anomaly_type = rng.choice(
        ["overheating", "speed_drop", "quality_spike", "none"],
        p=[0.03, 0.03, 0.04, 0.90],
    )
    row["anomaly"] = anomaly_type if anomaly_type != "none" else None

    if anomaly_type == "overheating":
        row["temperature"] *= rng.uniform(1.15, 1.35)
        row["defect_rate"] += rng.uniform(2, 5)
    elif anomaly_type == "speed_drop":
        row["speed_rpm"] *= rng.uniform(0.55, 0.75)
        row["production_count"] = int(row["production_count"] * 0.65)
    elif anomaly_type == "quality_spike":
        row["defect_rate"] += rng.uniform(5, 12)
    return row


def simulate(
    days: int = 30,
    freq_minutes: int = 15,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate a synthetic production dataset.

    Returns a DataFrame with columns:
    timestamp, machine_id, shift, temperature, speed_rpm,
    production_count, defect_rate, energy_kwh, downtime_min, anomaly
    """
    rng = np.random.default_rng(seed)
    start = datetime(2026, 4, 1, 6, 0, 0)
    periods = int(days * 24 * 60 / freq_minutes)
    timestamps = [start + timedelta(minutes=i * freq_minutes) for i in range(periods)]

    records = []
    for ts in timestamps:
        hour = ts.hour
        shift = _get_shift(hour)
        efficiency = SHIFT_PROFILES[shift]["efficiency"]

        for machine in MACHINES:
            p = MACHINE_PARAMS[machine]

            # Simulate correlated noise
            noise_temp  = rng.normal(0, 2.5)
            noise_speed = rng.normal(0, 80)
            noise_prod  = rng.normal(0, 4)

            # Gradual wear trend: temperature creeps up over the month
            wear_factor = 1 + (ts - start).days * 0.002

            production_count = max(
                0,
                int((p["speed_base"] * freq_minutes / 60) * efficiency
                    + noise_prod * efficiency),
            )
            defect_rate = max(0.0, round(
                rng.uniform(0.5, 2.5) * (2 - efficiency) + abs(noise_temp) * 0.05, 2
            ))
            downtime = max(0, int(rng.exponential(1.5) if rng.random() < 0.08 else 0))

            row = {
                "timestamp":        ts,
                "machine_id":       machine,
                "shift":            shift,
                "temperature":      round(p["temp_base"] * wear_factor + noise_temp, 1),
                "speed_rpm":        max(0, round(p["speed_base"] * efficiency + noise_speed, 0)),
                "production_count": production_count,
                "defect_rate":      defect_rate,
                "energy_kwh":       round(p["energy_base"] * efficiency + rng.normal(0, 2), 2),
                "downtime_min":     downtime,
                "anomaly":          None,
            }
            row = _inject_anomaly(row, rng)
            records.append(row)

    df = pd.DataFrame(records)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


def compute_oee(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute OEE (Overall Equipment Effectiveness) per machine per day.

    OEE = Availability × Performance × Quality
    """
    daily = df.groupby(["machine_id", df["timestamp"].dt.date]).agg(
        total_minutes=("timestamp", lambda x: len(x) * 15),
        downtime_min=("downtime_min", "sum"),
        actual_production=("production_count", "sum"),
        defect_rate_mean=("defect_rate", "mean"),
    ).reset_index()
    daily.rename(columns={"timestamp": "date"}, inplace=True)

    planned_minutes = 8 * 60  # 8-hour shift reference
    theoretical_rate = 10  # pieces per minute theoretical

    daily["availability"]  = ((daily["total_minutes"] - daily["downtime_min"]) / daily["total_minutes"]).clip(0, 1)
    daily["performance"]   = (daily["actual_production"] / (theoretical_rate * daily["total_minutes"])).clip(0, 1)
    daily["quality"]       = (1 - daily["defect_rate_mean"] / 100).clip(0, 1)
    daily["oee"]           = (daily["availability"] * daily["performance"] * daily["quality"] * 100).round(2)

    return daily


if __name__ == "__main__":
    print("Simulating 30 days of production data...")
    df = simulate(days=30)
    df.to_csv("data/production_data.csv", index=False)
    print(f"  -> {len(df):,} records saved to data/production_data.csv")

    oee = compute_oee(df)
    oee.to_csv("data/oee_data.csv", index=False)
    print(f"  -> OEE computed for {len(oee)} machine-days")
    print("\nSample data:")
    print(df.head(3).to_string(index=False))
    print(f"\nOverall OEE mean: {oee['oee'].mean():.1f}%")
