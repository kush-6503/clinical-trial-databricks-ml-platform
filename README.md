# Clinical Trial Data Engineering & Mosaic AI Analytics Platform

![Local checks](https://github.com/kush-6503/clinical-trial-databricks-ml-platform/actions/workflows/local-ci.yml/badge.svg)

**Databricks Free Edition · Python · PySpark · Delta Lake · Unity Catalog · Lakeflow Jobs · MLflow · Mosaic AI**

> Portfolio / learning project built with **synthetic data only**. No real patient records, actual clinical operations, medical predictions, or production compliance claims.

## Part of the AI-Powered Clinical Data Product & MCP Integration Platform

This repository is the **data engineering and ML** component. The other component is [Clinical Data MCP Server](https://github.com/kush-6503/clinical-data-mcp).

The two are complementary. Each runs its own pipeline and writes its own tables (`clinical_trial_portfolio` and `clinical_demo`). The MCP server does not read the data platform's Gold tables. MCP evidence: [verification evidence](https://github.com/kush-6503/clinical-data-mcp/blob/main/docs/verification_evidence.md).

## Overview

Builds a Medallion data pipeline from synthetic participant, study-visit, lab, and adverse-event records; quarantines malformed or duplicate rows; publishes Gold analytics and pre-visit ML features; tracks two classical ML models; and generates a grounded data-quality report with Databricks `ai_query()`.

**Verified in Databricks:** A screenshot-documented, manually launched six-task Lakeflow run succeeded on November 8, 2026 in **2m 35s**. The exported repository is the source from that workspace with a small privacy-oriented change to MLflow experiment configuration. See [verified execution evidence](docs/verified_execution.md) for scope and caveats.

## Verified metrics

| Data source | Raw | Accepted | Quarantined |
|---|---:|---:|---:|
| Participants | 2,000 | 1,998 | 2 |
| Visits | 12,001 | 11,988 | 13 |
| Labs | 20,001 | 19,975 | 26 |
| Adverse events | 3,000 | 2,997 | 3 |
| **Total** | **37,002** | **36,958** | **44** |

All four data-quality checks reported pass with zero duplicate and missing keys in cleaned records.

| Held-out synthetic metric | Logistic Regression | Random Forest |
|---|---:|---:|
| Precision | 0.384 | 0.388 |
| Recall | 0.642 | 0.623 |
| F1 | 0.480 | 0.478 |
| ROC-AUC | 0.676 | 0.669 |

The split uses distinct participants in training and test sets. These are simulation metrics, **not clinical performance**. Predictive power is modest (ROC-AUC about 0.67); the project demonstrates the pipeline and evaluation method, not a strong model. The values above come from the Databricks run. The local Pandas run gives slightly different Random Forest precision, recall and F1.

## Architecture

See [architecture](docs/architecture.md) for a Mermaid diagram. The six Lakeflow tasks execute in this order:

1. `00_generate_synthetic_data.py`: create synthetic CSVs in a Unity Catalog Volume.
2. `01_bronze_ingestion.py`: create four Bronze Delta tables.
3. `02_silver_transformations.py`: validate and write Silver and quarantined tables.
4. `05_data_quality_checks.py`: check reconciliation, duplicate keys and null keys, save report.
5. `03_gold_analytics.py`: create five Gold tables, including leakage-aware pre-visit features.
6. `06_ai_quality_summary.py`: summarize quality counts with `ai_query('system.ai.gpt-oss-120b', ...)` and save to Delta.

The `04_mlflow_training.py` notebook was run **separately**, logging Logistic Regression and Random Forest models. Do not include it in scheduled ETL retraining without explicit controls.

## Repository structure

```text
clinical-trial-databricks-ml-platform/
├── 00_generate_synthetic_data.py
├── 01_bronze_ingestion.py
├── 02_silver_transformations.py
├── 03_gold_analytics.py
├── 04_mlflow_training.py
├── 05_data_quality_checks.py
├── 06_ai_quality_summary.py
├── clinical_trial/
│   ├── generator.py
│   ├── spark_pipeline.py
│   ├── modeling.py
│   ├── local_pipeline.py
│   └── cli.py
├── sql/clinical_kpis.sql
├── tests/
│   ├── test_pipeline.py
│   └── test_export_integrity.py
├── docs/architecture.md
├── docs/verified_execution.md
└── .github/workflows/local-ci.yml
```

## Reproduce in Databricks

1. Create a Free Edition workspace with serverless notebook access and a writable Unity Catalog catalog (`workspace` was used in the verified run). Use the schema `clinical_trial_portfolio`.
2. Upload all root-level `*.py` notebooks **as Databricks source notebooks**, and the `clinical_trial/` Python package as workspace files at the same folder level.
3. Keep each notebook's `catalog=workspace` and `schema=clinical_trial_portfolio` widgets. Run notebooks 00 → 01 → 02 → 05 → 03. Then run notebook 04 separately to train and track models.
4. For MLflow experiment path portability, set `MLFLOW_EXPERIMENT_PATH` to an absolute Databricks workspace experiment path if you need a named experiment, for example `/Users/YOUR_WORKSPACE_USER/synthetic_clinical_visit_miss_risk`. If unset, MLflow uses its notebook default experiment. The **original deployed code** used a specific user path; the current version has not been cloud-reverified.
5. Run 06 to use `ai_query()`. Inference requires access to `system.ai.gpt-oss-120b`; model endpoints, quotas, costs and permissions vary. Inspect and verify the generated text.
6. In **Jobs & Pipelines**, create six notebook tasks with the dependency order above; choose Serverless compute and set `catalog`/`schema` notebook task parameters for tasks 00–05. Notebook 06 uses fully qualified names and requires no parameters in this implementation. Manually run the job and inspect all six statuses.

The export contains **source files only**. It does not include the manually created Lakeflow job definition, Delta table data, MLflow experiment history, or screenshot evidence. Do not assume uploading this ZIP recreates the job automatically.

## Local tests (not a replacement for Databricks execution)

```bash
python -m pip install -r requirements.txt
pytest -q
python -m clinical_trial.cli all-local --output data/raw
```

The Pandas local pipeline provides an independently executable reference simulation, not actual Spark/Delta execution. Generated CSVs and model artifacts are excluded from Git by `.gitignore`.

## Security, reproducibility and limits

- Only synthetic records are generated. No PHI or real patient data.
- Bronze/Silver/Gold use overwrite mode for **demo-only deterministic reruns**; do not use in a real clinical environment.
- Date parsing uses `try_cast` so malformed dates can be quarantined without aborting the pipeline.
- The model targets missed visits in simulated participants; careful feature timing avoids directly using the target visit's outcome as a predictor.
- `ai_query` is an introductory Mosaic AI-related extension, not a deployed autonomous clinical agent.
- A previously saved Databricks-specific MLflow experiment path was replaced with `MLFLOW_EXPERIMENT_PATH` for GitHub portability; revalidate the public version in your workspace if you deploy it.

## Execution evidence

See [Databricks evidence](docs/verified_execution.md) for actual observed counts, two MLflow experiment runs, the six-task workflow status, and the AI summary.

## License
MIT. See [LICENSE](LICENSE).
