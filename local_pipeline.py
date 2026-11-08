"""Fast local pandas reference implementation for tests; NOT Delta/Unity Catalog."""
from pathlib import Path
import json
import pandas as pd

KEYS={'participants':'participant_id','visits':'visit_id','labs':'lab_id','adverse_events':'event_id'}
DATE_COLS={'participants':['enrollment_date'],'visits':['scheduled_date','recorded_date'], 'labs':['collected_date'],'adverse_events':['reported_date']}

def process(raw_dir, output_dir):
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    raw={k:pd.read_csv(Path(raw_dir)/f'{k}.csv') for k in KEYS}
    clean={}; rejected={}; reasons={}
    for name,df in raw.items():
        df=df.copy(); key=KEYS[name]
        errors=pd.Series('',index=df.index,dtype='object')
        def flag(mask,why):
            nonlocal errors
            errors.loc[mask] = errors.loc[mask].map(lambda s: (s+';' if s else '')+why)
        flag(df[key].isna(),'missing_key')
        flag(df[key].duplicated(keep='first'),'duplicate_key')
        for c in DATE_COLS[name]:
            parsed=pd.to_datetime(df[c],format='%Y-%m-%d',errors='coerce')
            flag(parsed.isna(),'invalid_'+c)
            df[c]=parsed
        if name=='participants':
            flag(~df.site_id.isin(['S01','S02','S03','S04','S05']),'invalid_site')
        elif name=='visits':
            flag(~df.visit_status.isin(['missed','completed']),'invalid_status')
            flag(~df.participant_id.isin(clean['participants'].participant_id),'orphan_participant')
            flag(df.recorded_date < df.scheduled_date,'invalid_recorded_date')
        elif name=='labs':
            flag(~df.visit_id.isin(clean['visits'].visit_id),'orphan_visit')
            lookup=clean['visits'].set_index('visit_id').participant_id
            match=df.visit_id.map(lookup)
            flag(match.notna() & (match != df.participant_id),'participant_visit_mismatch')
            flag(~df.participant_id.isin(clean['participants'].participant_id),'orphan_participant')
            flag(df.result_value.isna() | ~df.result_value.between(0,50),'invalid_result')
        else:
            flag(~df.participant_id.isin(clean['participants'].participant_id),'orphan_participant')
            flag(~df.severity.isin(['mild','moderate','severe']),'invalid_severity')
        good=errors.eq(''); clean[name]=df[good].copy()
        bad=df[~good].copy(); bad['rejection_reason']=errors[~good]
        rejected[name]=bad
        clean[name].to_csv(out/f'silver_{name}.csv',index=False)
        bad.to_csv(out/f'rejected_{name}.csv',index=False)
        reasons[name]={'bronze':len(df),'silver':int(good.sum()),'rejected':int((~good).sum())}
    p=clean['participants']; v=clean['visits']; labs=clean['labs']; ae=clean['adverse_events']
    enrollment=p.groupby('site_id').agg(enrolled=('participant_id','nunique')).reset_index()
    visit_summary=v.groupby('visit_status').agg(visits=('visit_id','count')).reset_index()
    lab_summary=labs.groupby('test_name').agg(tests=('lab_id','count'),avg_result=('result_value','mean')).reset_index()
    ae_summary=ae.groupby('severity').agg(events=('event_id','count')).reset_index()
    for name,df in {'enrollment_by_site':enrollment,'visit_status_summary':visit_summary,'lab_summary':lab_summary,'adverse_event_summary':ae_summary}.items():
        df.to_csv(out/f'gold_{name}.csv',index=False)
    # Pre-visit-only features: participant baseline and prior visit outcomes (recorded before current scheduled date).
    sorted_v=v.sort_values(['participant_id','scheduled_date','visit_id']).copy()
    prior_count=[]; prior_missed=[]
    for pid,grp in sorted_v.groupby('participant_id',sort=False):
        history=[]
        for idx,row in grp.iterrows():
            known=[x for x in history if x[0] < row.scheduled_date]
            prior_count.append((idx,len(known))); prior_missed.append((idx,sum(x[1]=='missed' for x in known)))
            history.append((row.recorded_date,row.visit_status))
    sorted_v['prior_visits']=sorted_v.index.map(dict(prior_count))
    sorted_v['prior_missed']=sorted_v.index.map(dict(prior_missed))
    model=sorted_v.merge(p[['participant_id','site_id','age_group','travel_burden','enrollment_channel']],on='participant_id',validate='many_to_one')
    model['missed_visit']=model.visit_status.eq('missed').astype(int)
    model['scheduled_month']=model.scheduled_date.dt.month
    cols=['participant_id','visit_id','site_id','age_group','travel_burden','enrollment_channel','visit_number','scheduled_month','prior_visits','prior_missed','missed_visit']
    model[cols].to_csv(out/'gold_ml_features.csv',index=False)
    if sum(x['silver']+x['rejected'] for x in reasons.values()) != sum(x['bronze'] for x in reasons.values()):
        raise AssertionError('row reconciliation failed')
    (out/'quality_summary.json').write_text(json.dumps(reasons,indent=2))
    return reasons
