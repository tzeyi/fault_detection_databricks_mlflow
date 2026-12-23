"""Simulate a fleet of industrial pumps, including the mess real sensors make.

How a pump behaves here:
  * Each component has a random lifetime. If the scheduled service comes first,
    the component is replaced in time. Otherwise the pump fails.
  * Most failures announce themselves: vibration and temperature climb for
    3 to 14 days. About 15% are sudden and give no warning.
  * Healthy pumps sometimes vibrate and warm up for a day or two for harmless
    reasons.

The last two points matter. Without them any model would look perfect.
"""

from pathlib import Path

import numpy as np
import pandas as pd

START = pd.Timestamp("2026-01-01")
SENSORS = ["temperature_c", "vibration_mm_s", "pressure_bar", "rpm", "power_kw"]
# model name: (normal rpm, typical component life in days)
PUMP_MODELS = {"PX-100": (1450, 85), "PX-200": (1750, 75), "HD-500": (2900, 60)}


def simulate_fleet(n_machines: int = 120, n_days: int = 240, seed: int = 42):
    """Return three clean DataFrames: machines, readings, maintenance events."""
    rng = np.random.default_rng(seed)
    machines, readings, events = [], [], []

    for i in range(1, n_machines + 1):
        model = str(rng.choice(list(PUMP_MODELS)))
        machine = {
            "machine_id": f"M-{i:03d}",
            "model": model,
            "site": str(rng.choice(["Penang", "Johor", "Klang"])),
            "install_date": (START - pd.Timedelta(days=int(rng.integers(200, 2500)))).date(),
        }
        machines.append(machine)
        machine_readings, machine_events = _simulate_machine(machine, n_days, rng)
        readings.append(machine_readings)
        events.extend(machine_events)

    events = pd.DataFrame(events).sort_values("event_ts", ignore_index=True)
    events.insert(0, "event_id", [f"E-{n:05d}" for n in range(1, len(events) + 1)])
    return pd.DataFrame(machines), pd.concat(readings, ignore_index=True), events


def _simulate_machine(machine: dict, n_days: int, rng: np.random.Generator):
    normal_rpm, typical_life = PUMP_MODELS[machine["model"]]
    hours = np.arange(n_days * 24)
    n = len(hours)

    # Extra vibration and heat on top of normal, hour by hour.
    wear_vibration, wear_heat = np.zeros(n), np.zeros(n)
    running = np.ones(n, dtype=bool)
    events = []

    # The first component is already part-way through its life on day one.
    component_start = -int(rng.integers(0, 40 * 24))
    while component_start < n:
        life = int(max(10, typical_life * rng.weibull(2.5)) * 24)
        service_due = int(rng.uniform(60, 90) * 24)
        failed = life < service_due
        end = component_start + min(life, service_due)

        if failed and rng.random() < 0.85:  # the other 15% fail without warning
            warning_hours = int(rng.uniform(3, 14) * 24)
            progress = np.clip((hours - (end - warning_hours)) / warning_hours, 0, 1)
            progress[hours >= end] = 0
            wear_vibration += rng.uniform(1.2, 3.5) * progress**2
            wear_heat += rng.uniform(3, 14) * progress**2

        downtime = int(rng.integers(12, 37)) if failed else 4
        if 0 <= end < n:
            running[end : end + downtime] = False
            events.append(
                {
                    "machine_id": machine["machine_id"],
                    "event_ts": START + pd.Timedelta(hours=end),
                    "event_type": "failure" if failed else "scheduled_service",
                    "component": str(rng.choice(["bearing", "seal", "impeller"])),
                    "downtime_hours": downtime,
                }
            )
        component_start = max(end, component_start) + downtime

    # Harmless episodes, such as a hard day's work: these cause false alarms.
    for _ in range(rng.poisson(n_days / 40)):
        begin = int(rng.integers(0, n))
        length = int(rng.integers(6, 49))
        wear_vibration[begin : begin + length] += rng.uniform(0.5, 2.0)
        wear_heat[begin : begin + length] += rng.uniform(0, 7)

    # Every pump has its own normal level, and load follows a daily cycle.
    load = 1 + 0.05 * np.sin(2 * np.pi * hours / 24) + rng.normal(0, 0.02, n)
    rpm = normal_rpm * load
    readings = pd.DataFrame(
        {
            "machine_id": machine["machine_id"],
            "reading_ts": START + pd.to_timedelta(hours, unit="h"),
            "temperature_c": rng.normal(65, 4) + 20 * (load - 1) + wear_heat + rng.normal(0, 1.5, n),
            "vibration_mm_s": rng.normal(2.5, 0.4) + wear_vibration + rng.normal(0, 0.25, n),
            "pressure_bar": rng.normal(6, 0.3) - 0.1 * wear_vibration + rng.normal(0, 0.1, n),
            "rpm": rpm,
            "power_kw": 0.02 * rpm * (1 + 0.02 * wear_vibration) + rng.normal(0, 0.8, n),
        }
    )
    readings[SENSORS] = readings[SENSORS].round(3)
    return readings[running], events


def add_mess(readings: pd.DataFrame, seed: int = 7) -> pd.DataFrame:
    """Break the readings the way real systems do. Phase 3 has to repair this.

    Also adds `arrival_week`, the weekly file each row lands in.
    """
    rng = np.random.default_rng(seed)
    df = readings.copy()
    df["arrival_week"] = (df["reading_ts"] - START).dt.days // 7
    df["reading_ts"] = df["reading_ts"].dt.strftime("%Y-%m-%d %H:%M:%S")

    def some(fraction: float) -> np.ndarray:
        return rng.random(len(df)) < fraction

    for sensor in SENSORS:
        df.loc[some(0.005), sensor] = np.nan  # dropped value
        df.loc[some(0.003), sensor] = -999.0  # the sensor's own error code
    df.loc[some(0.001), "machine_id"] = "M-999"  # unknown machine
    df.loc[some(0.0005), "reading_ts"] = "N/A"  # broken clock

    late = some(0.01)  # arrives one file late
    df.loc[late, "arrival_week"] = np.minimum(df.loc[late, "arrival_week"] + 1, df["arrival_week"].max())
    return pd.concat([df, df[some(0.01)]], ignore_index=True)  # sent twice


def write_landing_files(machines, readings, events, folder: str) -> int:
    """Write the raw files. Returns the number of weekly sensor files."""
    root = Path(folder)
    for name in ("machines", "maintenance", "readings"):
        (root / name).mkdir(parents=True, exist_ok=True)

    machines.to_csv(root / "machines" / "machines.csv", index=False)
    events.to_csv(root / "maintenance" / "maintenance.csv", index=False)
    weeks = readings.groupby("arrival_week")
    for week, rows in weeks:
        rows.drop(columns="arrival_week").to_json(
            root / "readings" / f"week_{week:03d}.json.gz", orient="records", lines=True
        )
    return weeks.ngroups
