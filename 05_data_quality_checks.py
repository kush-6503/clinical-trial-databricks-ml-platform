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

from clinical_trial.spark_pipeline import quality
dbutils.widgets.text('catalog','workspace'); dbutils.widgets.text('schema','clinical_trial_portfolio')
print(quality(spark,dbutils.widgets.get('catalog'),dbutils.widgets.get('schema')))

# COMMAND ----------

spark.sql("""
SELECT *
FROM workspace.clinical_trial_portfolio.data_quality_report
""").show(truncate=False)