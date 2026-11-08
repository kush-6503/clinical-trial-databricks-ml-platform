# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
import importlib
import clinical_trial.modeling as modeling

importlib.invalidate_caches()
importlib.reload(modeling)

print("Updated MLflow training code loaded successfully!")

# COMMAND ----------

# This file is a Databricks source notebook; execute in workspace with a serverless environment.
import os, sys
from pathlib import Path
for candidate in [Path.cwd(), Path.cwd().parent, Path.cwd().parent.parent]:
    if (candidate / 'clinical_trial').is_dir():
        sys.path.insert(0,str(candidate)); break

# ML training is intentionally a separately triggered job; does not run for every ETL.
import clinical_trial.modeling as modeling
from clinical_trial.spark_pipeline import qualified
dbutils.widgets.text('catalog','workspace'); dbutils.widgets.text('schema','clinical_trial_portfolio')
catalog=dbutils.widgets.get('catalog'); schema=dbutils.widgets.get('schema')
frame=spark.table(qualified(catalog,schema,'gold_ml_features')).toPandas()
# Output to workspace volume; MLflow experiment tracking is active when installed.
path=f'/Volumes/{catalog}/{schema}/raw_data/ml_artifacts'
print(modeling.train(frame, path, seed=42))