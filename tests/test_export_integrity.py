from pathlib import Path
import ast

ROOT = Path(__file__).resolve().parents[1]

def test_all_seven_notebooks_present():
    files = [p for p in ROOT.glob('*.py') if p.name[:2].isdigit()]
    assert len(files) == 7

def test_safe_date_cast_in_export():
    content = (ROOT/'clinical_trial'/'spark_pipeline.py').read_text()
    assert 'try_cast(`{col}` AS DATE)' in content

def test_ai_summary_sources_quality_report_and_saves_delta():
    source = (ROOT/'06_ai_quality_summary.py').read_text()
    assert 'FROM workspace.clinical_trial_portfolio.data_quality_report' in source
    assert 'ai_query(' in source
    assert 'workspace.clinical_trial_portfolio.ai_quality_summary' in source

def test_no_personal_email_hardcoded_in_model_code():
    src = (ROOT/'clinical_trial'/'modeling.py').read_text()
    assert '@gmail.com' not in src
    assert 'MLFLOW_EXPERIMENT_PATH' in src
