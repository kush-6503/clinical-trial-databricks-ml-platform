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

import clinical_trial.spark_pipeline as pipeline
dbutils.widgets.text('catalog','workspace'); dbutils.widgets.text('schema','clinical_trial_portfolio')
pipeline.silver(
    spark,
    dbutils.widgets.get('catalog'),
    dbutils.widgets.get('schema')
)
print('Silver and quarantine Delta tables created')
