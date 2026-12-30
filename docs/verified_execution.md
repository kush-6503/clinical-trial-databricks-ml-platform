# Databricks execution evidence (November 8, 2026)

**Evidence:** User-shared screenshots of the real Databricks workspace and execution results, reviewed in conversation. These screenshots are **not included** in this source archive. The numbers below were transcribed from those screenshots, not independently queried by this packaged code.

## Environment
- Databricks Free Edition with Serverless notebooks and Unity Catalog schema `workspace.clinical_trial_portfolio`.
- Source data is **100% synthetic**; no patient data, clinical validation, or production deployment is represented.

## Source datasets and validation
| Table | Bronze | Silver | Rejected |
|---|---:|---:|---:|
| participants | 2,000 | 1,998 | 2 |
| visits | 12,001 | 11,988 | 13 |
| labs | 20,001 | 19,975 | 26 |
| adverse_events | 3,000 | 2,997 | 3 |
| **Total** | **37,002** | **36,958** | **44** |

The four quality-report rows had `passed=true`, `duplicate_keys=0`, and `missing_keys=0`. Bronze, Silver, quarantine, Gold, and quality-report tables were shown in Unity Catalog. Reconciliation and duplicate/null-key checks were verified; this does not imply every possible data-quality rule was tested.

## MLflow, screenshot-verified run metrics
| Metric | Logistic Regression | Random Forest |
|---|---:|---:|
| train rows | 9,588 | 9,588 |
| test rows | 2,400 | 2,400 |
| accuracy | 0.618 | 0.627 |
| precision | 0.384 | 0.388 |
| recall | 0.642 | 0.623 |
| F1 | 0.480 | 0.478 |
| ROC-AUC | 0.676 | 0.669 |

Two experiment runs appeared in the notebook's MLflow view; model logging links appeared, with warnings about deprecated `artifact_path` and missing signatures. Scores concern synthetic held-out samples only.

## Lakeflow six-task run
- **Date:** November 8, 2026
- **Status:** Succeeded, all 6 tasks green
- **Duration:** **2 minutes 35 seconds** (job run screen)
- **Order:** `generate_data` → `bronze_ingestion` → `silver_transformations` → `data_quality_checks` → `gold_analytics` → `ai_quality_summary`
- Manually launched. Does not establish recurring scheduled operation.

## Mosaic AI reporting
- A call to `ai_query('system.ai.gpt-oss-120b', ...)` succeeded.
- `workspace.clinical_trial_portfolio.ai_quality_summary` contained **one row** with `total_raw=37002`, `total_clean=36958`, `total_rejected=44`, `failed_dataset_checks=0` and an AI-generated narrative.
- The user-shared full-text output was manually reviewed and matched the source counts. The AI summary recommends auditing rejected records; this does not prove the rejection rules are defective.
- The sixth Lakeflow task also succeeded in the later end-to-end run.

## Evidence still worth saving
Export the Lakeflow run graph (six green tasks), MLflow experiment run list, Unity Catalog tables, and expanded AI summary as screenshots in `docs/screenshots/` (avoid account email or sensitive workspace identifiers). Exported source ZIP contains neither cloud table contents nor MLflow run metadata nor job configuration.

## Source versus deployment caveat
This repository contains the **exported source** from the successful workspace notebooks, with one GitHub-specific change: the user-specific MLflow experiment path was replaced with the optional `MLFLOW_EXPERIMENT_PATH` environment variable. This publication-oriented change has not yet been reexecuted on Databricks. Exploratory debug cells were also removed from notebooks 00, 01, 02 and 04 after the run; the edited notebooks have not been reexecuted. The original six-task job was configured through the UI; a declarative bundle equivalent has not been verified in the workspace.
