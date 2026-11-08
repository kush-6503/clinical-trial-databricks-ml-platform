# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
import sys
from pathlib import Path

print("Current directory:", Path.cwd())

for candidate in [Path.cwd(), Path.cwd().parent, Path.cwd().parent.parent]:
    if (candidate / "clinical_trial").is_dir():
        sys.path.insert(0, str(candidate))
        print("Package found!")
        break

from clinical_trial.generator import generate

print("SUCCESS: Python import working!")

# COMMAND ----------

# Check available Unity Catalog catalogs
spark.sql("SHOW CATALOGS").show(truncate=False)

# COMMAND ----------

spark.sql("""
CREATE SCHEMA IF NOT EXISTS workspace.clinical_trial_portfolio
""")

print("SUCCESS: Clinical trial schema created!")

# COMMAND ----------

spark.sql("SHOW SCHEMAS IN workspace").show(truncate=False)

# COMMAND ----------

# This file is a Databricks source notebook; execute in workspace with a serverless environment.
import os, sys
from pathlib import Path
for candidate in [Path.cwd(), Path.cwd().parent, Path.cwd().parent.parent]:
    if (candidate / 'clinical_trial').is_dir():
        sys.path.insert(0,str(candidate)); break

from clinical_trial.generator import generate
# Source CSVs in a Unity Catalog volume, shared by serverless notebook tasks.
dbutils.widgets.text('catalog','workspace')
dbutils.widgets.text('schema','clinical_trial_portfolio')
catalog=dbutils.widgets.get('catalog'); schema=dbutils.widgets.get('schema')
from clinical_trial.spark_pipeline import ensure_schema,qualified
ensure_schema(spark,catalog,schema)
spark.sql(f'CREATE VOLUME IF NOT EXISTS {qualified(catalog,schema,"raw_data")}')
path=f'/Volumes/{catalog}/{schema}/raw_data'
print(generate(path,seed=42))

# COMMAND ----------

files = dbutils.fs.ls(
    "/Volumes/workspace/clinical_trial_portfolio/raw_data"
)

for file in files:
    print(file.name, file.size, "bytes")