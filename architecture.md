# Architecture

```mermaid
flowchart LR
  A[Deterministic synthetic CSVs] --> V[Unity Catalog Volume: raw_data]
  V --> B[Bronze Delta tables]
  B --> C[Silver validated tables]
  B --> Q[Rejected / quarantine Delta tables]
  C --> D[Data quality report]
  C --> E[Gold KPI and pre-visit feature tables]
  E --> M[sklearn models + MLflow runs]
  D --> F[ai_query foundation-model inference]
  F --> G[ai_quality_summary Delta table]
```

## Orchestration

Six manually configured Lakeflow notebook tasks run in dependency order: generate → bronze → silver → quality → gold → AI report. MLflow training is a **separate manually triggered notebook** and is not part of the six-task job.

## Storage and governance

Tables and a Volume are in Unity Catalog schema `workspace.clinical_trial_portfolio`. Bronze preserves raw CSVs; Silver separates accepted and rejected records; Gold provides operational aggregates and pre-visit model features. The AI summary stores grounded aggregate source counts and model-written text in Delta Lake.

## Constraints and limitations

This is simulated data. The pipeline intentionally overwrites demo Delta tables for reproducibility, so do not point it at production schemas. The synthetic missing-visit labels are not clinically validated; metrics cannot be extrapolated to patients. The LLM output needs review because generation is not a deterministic data-quality guarantee. Notebook path/experiment permissions and model endpoint quota can differ across workspaces.
