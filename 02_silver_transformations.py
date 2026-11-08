# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
import importlib
import clinical_trial.spark_pipeline as pipeline

importlib.invalidate_caches()
importlib.reload(pipeline)

print("Updated spark_pipeline.py loaded successfully!")

# COMMAND ----------

# This file is a Databricks source notebook; execute in workspace with a serverless environment.
import os, sys
from pathlib import Path
for candidate in [Path.cwd(), Path.cwd().parent, Path.cwd().parent.parent]:
    if (candidate / 'clinical_trial').is_dir():
        sys.path.insert(0,str(candidate)); break

import clinical_trial.spark_pipeline as pipeline
dbutils.widgets.text('catalog','workspace'); dbutils.widgets.text('schema','clinical_trial_portfolio')
pipeline.silver(
    spark,
    dbutils.widgets.get('catalog'),
    dbutils.widgets.get('schema')
)
print('Silver and quarantine Delta tables created')

# COMMAND ----------

spark.sql("""
SHOW TABLES IN workspace.clinical_trial_portfolio
""").show(truncate=False)

# COMMAND ----------

tables = [
    "participants",
    "visits",
    "labs",
    "adverse_events"
]

for name in tables:
    print(f"\n{name.upper()}")

    for layer in ["bronze", "silver", "rejected"]:
        table = f"workspace.clinical_trial_portfolio.{layer}_{name}"

        count = spark.table(table).count()

        print(f"{layer}: {count}")