-- Replace workspace.clinical_trial_portfolio if you configured another catalog/schema.
SELECT site_id, enrolled FROM workspace.clinical_trial_portfolio.gold_enrollment_by_site ORDER BY enrolled DESC;
SELECT visit_status, visits FROM workspace.clinical_trial_portfolio.gold_visit_status_summary;
SELECT test_name, tests, ROUND(avg_result,2) AS avg_result FROM workspace.clinical_trial_portfolio.gold_lab_summary;
SELECT severity, events FROM workspace.clinical_trial_portfolio.gold_adverse_event_summary;
SELECT * FROM workspace.clinical_trial_portfolio.data_quality_report;
-- KPI reconciliation
SELECT (SELECT SUM(visits) FROM workspace.clinical_trial_portfolio.gold_visit_status_summary) AS gold_visits,
       (SELECT COUNT(*) FROM workspace.clinical_trial_portfolio.silver_visits) AS silver_visits;
