# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# This file is a Databricks source notebook; execute in workspace with a serverless environment.
import os, sys
from pathlib import Path
for candidate in [Path.cwd(), Path.cwd().parent, Path.cwd().parent.parent]:
    if (candidate / 'clinical_trial').is_dir():
        sys.path.insert(0,str(candidate)); break

from clinical_trial.spark_pipeline import bronze
dbutils.widgets.text('catalog','workspace'); dbutils.widgets.text('schema','clinical_trial_portfolio')
catalog=dbutils.widgets.get('catalog'); schema=dbutils.widgets.get('schema')
bronze(spark,f'/Volumes/{catalog}/{schema}/raw_data',catalog,schema)
print('Bronze Delta tables created')

# COMMAND ----------

spark.sql("""
SHOW TABLES IN workspace.clinical_trial_portfolio
""").show(truncate=False)