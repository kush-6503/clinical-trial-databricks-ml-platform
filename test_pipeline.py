import json
from pathlib import Path
import pandas as pd
import pytest
from clinical_trial.generator import generate
from clinical_trial.local_pipeline import process
from clinical_trial.modeling import train
from clinical_trial.spark_pipeline import qualified

@pytest.fixture(scope='module')
def sample(tmp_path_factory):
    path=tmp_path_factory.mktemp('raw');out=tmp_path_factory.mktemp('clean')
    counts=generate(path,seed=7,n_participants=100,visits_per_participant=6,n_labs=1000,n_events=200)
    quality=process(path,out)
    return path,out,counts,quality

def test_expected_raw_sizes(sample):
    _,_,counts,_=sample
    assert counts=={'participants':100,'visits':601,'labs':1001,'adverse_events':200}

@pytest.mark.parametrize('table', ['participants','visits','labs','adverse_events'])
def test_reconciliation(sample,table):
    _,_,_,q=sample
    assert q[table]['bronze']==q[table]['silver']+q[table]['rejected']

@pytest.mark.parametrize('table', ['participants','visits','labs','adverse_events'])
def test_injected_defects_captured(sample,table):
    _,out,_,q=sample
    assert q[table]['rejected']>0
    assert 'rejection_reason' in pd.read_csv(out/f'rejected_{table}.csv').columns

@pytest.mark.parametrize('table,key', [('participants','participant_id'),('visits','visit_id'),('labs','lab_id'),('adverse_events','event_id')])
def test_clean_primary_keys(sample,table,key):
    _,out,_,_=sample
    df=pd.read_csv(out/f'silver_{table}.csv')
    assert df[key].notna().all() and df[key].is_unique

def test_foreign_keys(sample):
    _,out,_,_=sample
    p=pd.read_csv(out/'silver_participants.csv')
    v=pd.read_csv(out/'silver_visits.csv')
    labs=pd.read_csv(out/'silver_labs.csv')
    assert set(v.participant_id)<=set(p.participant_id)
    assert set(labs.visit_id)<=set(v.visit_id)
    assert all(labs.merge(v[['visit_id','participant_id']],on='visit_id',suffixes=('','_visit')).eval('participant_id == participant_id_visit'))

def test_gold_reconciles(sample):
    _,out,_,_=sample
    visits=pd.read_csv(out/'silver_visits.csv')
    gold=pd.read_csv(out/'gold_visit_status_summary.csv')
    assert len(visits)==gold.visits.sum()

def test_ml_has_no_current_outcome_columns(sample):
    _,out,_,_=sample
    df=pd.read_csv(out/'gold_ml_features.csv')
    assert {'missed_visit','prior_visits','prior_missed'}<=set(df.columns)
    assert not {'visit_status','recorded_date','result_value'} & set(df.columns)

def test_models_train_and_save(sample,tmp_path):
    _,out,_,_=sample
    result=train(out/'gold_ml_features.csv',tmp_path/'models',seed=3)
    assert len(result)==2
    assert all(0<=m['f1']<=1 for m in result)
    assert (tmp_path/'models'/'random_forest.joblib').exists()

def test_qualified_rejects_injection():
    with pytest.raises(ValueError): qualified('workspace;DROP','schema','table')
