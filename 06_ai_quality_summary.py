# Databricks notebook source
# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE
# MAGIC   workspace.clinical_trial_portfolio.ai_quality_summary
# MAGIC USING DELTA
# MAGIC AS
# MAGIC
# MAGIC WITH quality_totals AS (
# MAGIC   SELECT
# MAGIC     SUM(bronze) AS total_raw,
# MAGIC     SUM(silver) AS total_clean,
# MAGIC     SUM(rejected) AS total_rejected,
# MAGIC     SUM(CASE WHEN passed THEN 0 ELSE 1 END)
# MAGIC       AS failed_dataset_checks
# MAGIC   FROM workspace.clinical_trial_portfolio.data_quality_report
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC   current_timestamp() AS generated_at,
# MAGIC   total_raw,
# MAGIC   total_clean,
# MAGIC   total_rejected,
# MAGIC   failed_dataset_checks,
# MAGIC
# MAGIC   ai_query(
# MAGIC     'system.ai.gpt-oss-120b',
# MAGIC     CONCAT(
# MAGIC       'You are a clinical trial data-quality analyst. ',
# MAGIC       'All records are SYNTHETIC, not real patient data. ',
# MAGIC       'Write a short professional data-quality summary ',
# MAGIC       'using only the following metrics. ',
# MAGIC       'Do not invent additional numbers or causes. ',
# MAGIC       'Raw records: ', CAST(total_raw AS STRING),
# MAGIC       '. Clean records: ', CAST(total_clean AS STRING),
# MAGIC       '. Rejected records: ', CAST(total_rejected AS STRING),
# MAGIC       '. Failed dataset checks: ',
# MAGIC       CAST(failed_dataset_checks AS STRING),
# MAGIC       '. Suggest one appropriate data-quality follow-up.'
# MAGIC     )
# MAGIC   ) AS ai_summary
# MAGIC
# MAGIC FROM quality_totals;
# MAGIC

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT
# MAGIC     generated_at,
# MAGIC     total_raw,
# MAGIC     total_clean,
# MAGIC     total_rejected,
# MAGIC     failed_dataset_checks,
# MAGIC     ai_summary
# MAGIC FROM workspace.clinical_trial_portfolio.ai_quality_summary;