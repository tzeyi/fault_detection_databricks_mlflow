"""Run the notebooks on a laptop, without Databricks.

    python local/run_local.py            # all phases
    python local/run_local.py 4 5        # only phases 4 and 5

It runs the real notebook files on local Spark and swaps out what only exists
on Databricks: Auto Loader becomes a plain file stream, the volume becomes a
folder, and Unity Catalog models go to a local MLflow database. A pass here
checks the logic, not those three services.

Needs Java 17 or 21 and: pip install -r local/requirements.txt
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / ".local"
CATALOG, SCHEMA = "spark_catalog", "predictive_maintenance"


class Widgets:
    values = {"catalog": CATALOG, "schema": SCHEMA}

    def text(self, name, default):
        self.values.setdefault(name, default)

    def get(self, name):
        return self.values[name]


class DBUtils:
    widgets = Widgets()


def display(data):
    if hasattr(data, "toPandas"):
        data = data.limit(20).toPandas()
    print(data.head(20).to_string(index=False))


def start_spark():
    from pyspark.sql import SparkSession
    from pyspark.sql.connect.streaming.readwriter import DataStreamReader

    # Spark Connect is what Databricks serverless uses, so unsupported calls fail here too.
    spark = (
        SparkSession.builder.remote("local[*]")
        .config("spark.jars.packages", "io.delta:delta-spark_2.13:4.0.1")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.sources.default", "delta")
        .config("spark.sql.shuffle.partitions", "8")
        .getOrCreate()
    )

    real_format, real_option, real_sql = DataStreamReader.format, DataStreamReader.option, spark.sql
    DataStreamReader.format = lambda self, f: real_format(self, "json" if f == "cloudFiles" else f)
    DataStreamReader.option = lambda self, k, v: (
        self if k.startswith("cloudFiles.") else real_option(self, k, v)
    )

    def sql(query, *args, **kwargs):
        if query.strip().upper().startswith("CREATE VOLUME"):
            query = "SELECT 1"
        return real_sql(query, *args, **kwargs)

    spark.sql = sql

    # Local Spark forgets table names when it stops, but the files remain. Register them again.
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.{SCHEMA}")
    for folder in (WORK / "spark-warehouse" / f"{SCHEMA}.db").glob("*/_delta_log"):
        table = folder.parent
        spark.sql(
            f"CREATE TABLE IF NOT EXISTS {CATALOG}.{SCHEMA}.{table.name} USING DELTA LOCATION '{table}'"
        )
    return spark


def main(phases):
    WORK.mkdir(exist_ok=True)
    os.chdir(WORK)  # Spark keeps its tables in the folder it starts in
    os.environ["PDM_VOLUME_ROOT"] = str(WORK / "volumes")

    import mlflow

    mlflow.set_tracking_uri(f"sqlite:///{WORK}/mlflow.db")
    mlflow.set_registry_uri(f"sqlite:///{WORK}/mlflow.db")
    mlflow.set_registry_uri = lambda uri: None  # ignore the notebooks' "databricks-uc"

    spark = start_spark()
    for notebook in sorted(ROOT.glob("phase_*/*.py")):
        if phases and notebook.name[1] not in phases:
            continue
        print(f"\n===== {notebook.relative_to(ROOT)} =====", flush=True)
        os.chdir(notebook.parent)
        names = {"__name__": "__main__", "spark": spark, "dbutils": DBUtils(), "display": display}
        exec(compile(notebook.read_text(), str(notebook), "exec"), names)


if __name__ == "__main__":
    main(sys.argv[1:])
