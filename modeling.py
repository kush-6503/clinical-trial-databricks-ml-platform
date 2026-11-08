"""Participant-disjoint holdout for simulated pre-visit risk prediction."""
import json, time, os
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score,recall_score,f1_score,roc_auc_score,accuracy_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder,StandardScaler
import joblib

CATEGORICAL=['site_id','age_group','enrollment_channel']
NUMERIC=['travel_burden','visit_number','scheduled_month','prior_visits','prior_missed']

def train(data,output_dir,seed=42,tracking_uri=None):
    df=pd.read_csv(data) if not isinstance(data,pd.DataFrame) else data.copy()
    if df.participant_id.nunique()<15: raise ValueError('Need >=15 participants')
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    groups=df.participant_id
    split=GroupShuffleSplit(n_splits=1,test_size=.2,random_state=seed)
    train_i,test_i=next(split.split(df,df.missed_visit,groups))
    train_df,test_df=df.iloc[train_i],df.iloc[test_i]
    assert set(train_df.participant_id).isdisjoint(test_df.participant_id)
    processor=ColumnTransformer([('cat',OneHotEncoder(handle_unknown='ignore'),CATEGORICAL),('num',StandardScaler(),NUMERIC)])
    models={'logistic_regression':LogisticRegression(max_iter=600,class_weight='balanced',random_state=seed),
            'random_forest':RandomForestClassifier(n_estimators=100,max_depth=8,min_samples_leaf=5,n_jobs=-1,random_state=seed,class_weight='balanced')}
    results=[]
    mlflow=None
    try:
        import mlflow
        if tracking_uri: mlflow.set_tracking_uri(tracking_uri)
        # Databricks experiment paths are workspace-specific. When this variable is
        # unset, MLflow uses the notebook's default experiment.
        experiment = os.environ.get('MLFLOW_EXPERIMENT_PATH')
        if experiment:
            if not experiment.startswith('/'):
                raise ValueError('MLFLOW_EXPERIMENT_PATH must be an absolute workspace path')
            mlflow.set_experiment(experiment)
    except ImportError: pass
    for name,estimator in models.items():
        pipeline=Pipeline([('features',processor),('model',estimator)])
        start=time.perf_counter(); pipeline.fit(train_df[CATEGORICAL+NUMERIC],train_df.missed_visit)
        duration=time.perf_counter()-start
        score=pipeline.predict_proba(test_df[CATEGORICAL+NUMERIC])[:,1]
        pred=(score>=.5).astype(int); truth=test_df.missed_visit
        metrics={'model':name,'train_rows':len(train_df),'test_rows':len(test_df),'train_participants':int(train_df.participant_id.nunique()),'test_participants':int(test_df.participant_id.nunique()),
          'precision':float(precision_score(truth,pred,zero_division=0)), 'recall':float(recall_score(truth,pred,zero_division=0)),
          'f1':float(f1_score(truth,pred,zero_division=0)), 'roc_auc':float(roc_auc_score(truth,score)) if truth.nunique()==2 else None,
          'accuracy':float(accuracy_score(truth,pred)),'fit_seconds':round(duration,4)}
        joblib.dump(pipeline,out/f'{name}.joblib')
        pd.DataFrame({'participant_id':test_df.participant_id,'visit_id':test_df.visit_id,'label':truth,'predicted_probability':score}).to_csv(out/f'{name}_predictions.csv',index=False)
        if mlflow:
            with mlflow.start_run(run_name=name):
                mlflow.log_params({'seed':seed,'split':'participant-disjoint','estimator':name})
                mlflow.log_metrics({k:v for k,v in metrics.items() if k not in ('model',) and v is not None})
                mlflow.sklearn.log_model(pipeline,artifact_path='model')
        results.append(metrics)
    (out/'model_metrics.json').write_text(json.dumps(results,indent=2))
    return results
