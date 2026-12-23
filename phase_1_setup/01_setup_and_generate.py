# Databricks notebook source
# MAGIC %md
# MAGIC # Phase 1: Setup and sensor data
# MAGIC Create a place for the project in Unity Catalog, then write raw files into it,
# MAGIC as if 120 pumps had been sending readings for eight months.
# MAGIC
# MAGIC Unity Catalog names have three parts: `catalog.schema.table`. Files live next to the
# MAGIC tables in a **volume**, which you can read with an ordinary path like `/Volumes/...`.

# COMMAND ----------

import os
import sys

# Notebooks start in their own folder. Adding the project root lets us import `pdm`.
sys.path.append(os.path.abspath(".."))

from pdm.config import Config
from pdm.simulate import add_mess, simulate_fleet, write_landing_files

# COMMAND ----------

# Widgets are notebook parameters. The scheduled job in phase 6 fills them in too.
dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema", "predictive_maintenance")
cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema"))

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {cfg.catalog}.{cfg.schema}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {cfg.table('landing')}")

# COMMAND ----------

# The random seed is fixed, so everyone gets the same fleet and the same results.
machines, readings, events = simulate_fleet()
messy_readings = add_mess(readings)
n_files = write_landing_files(machines, messy_readings, events, cfg.volume)

print(f"{len(machines)} machines, {len(messy_readings):,} readings in {n_files} weekly files")
print(events["event_type"].value_counts().to_string())

# COMMAND ----------

# MAGIC %md
# MAGIC Look at one pump in the two weeks before a failure. On Databricks, use the **+** next to
# MAGIC the result table to turn it into a line chart of `vibration_mm_s`.

# COMMAND ----------

first_failure = events[(events["event_type"] == "failure") & (events["event_ts"] > "2026-02-01")].iloc[0]
before = readings[
    (readings["machine_id"] == first_failure["machine_id"])
    & (readings["reading_ts"] < first_failure["event_ts"])
].tail(14 * 24)
print(f"{first_failure['machine_id']} failed at {first_failure['event_ts']}")
display(before)
