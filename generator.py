"""Deterministic synthetic data; deliberately injects controlled quality defects."""
from pathlib import Path
import numpy as np
import pandas as pd

TABLES = ('participants', 'visits', 'labs', 'adverse_events')

def generate(output_dir, seed=42, n_participants=2000, visits_per_participant=6, n_labs=20000, n_events=3000, inject_errors=True):
    rng = np.random.default_rng(seed)
    root = Path(output_dir); root.mkdir(parents=True, exist_ok=True)
    pids = np.array([f'P{i:05d}' for i in range(1, n_participants + 1)])
    enrollment = pd.Timestamp('2025-01-01') + pd.to_timedelta(rng.integers(0, 120, n_participants), unit='D')
    participants = pd.DataFrame({'participant_id':pids,'site_id':rng.choice(['S01','S02','S03','S04','S05'], n_participants),
        'enrollment_date':enrollment.strftime('%Y-%m-%d'),'age_group':rng.choice(['18-34','35-49','50-64','65+'], n_participants),
        'travel_burden':rng.integers(0,4,n_participants),'enrollment_channel':rng.choice(['referral','digital','clinic'], n_participants)})
    v_idx=np.arange(n_participants*visits_per_participant)
    p_idx=v_idx//visits_per_participant
    ordinal=v_idx%visits_per_participant+1
    scheduled = enrollment.to_numpy()[p_idx] + (ordinal*28).astype('timedelta64[D]')
    risks = -2.2 + .45*participants.travel_burden.to_numpy()[p_idx] + .17*(ordinal-1) + .35*(participants.enrollment_channel.to_numpy()[p_idx]=='digital')
    missed = rng.random(len(v_idx)) < 1/(1+np.exp(-risks))
    visits = pd.DataFrame({'visit_id':[f'V{i:06d}' for i in range(1,len(v_idx)+1)], 'participant_id':pids[p_idx],
       'visit_number':ordinal,'scheduled_date':pd.to_datetime(scheduled).strftime('%Y-%m-%d'),
       'visit_status':np.where(missed,'missed','completed'), 'recorded_date':(pd.to_datetime(scheduled)+pd.to_timedelta(1,unit='D')).strftime('%Y-%m-%d')})
    sampled_v=rng.integers(0,len(visits),n_labs)
    labs=pd.DataFrame({'lab_id':[f'L{i:06d}' for i in range(1,n_labs+1)], 'participant_id':pids[p_idx[sampled_v]],
      'visit_id':visits.visit_id.to_numpy()[sampled_v], 'test_name':rng.choice(['hemoglobin','glucose','creatinine'],n_labs),
      'result_value':rng.uniform(0.2,18,n_labs).round(2), 'collected_date':visits.scheduled_date.to_numpy()[sampled_v]})
    events=pd.DataFrame({'event_id':[f'E{i:06d}' for i in range(1,n_events+1)],'participant_id':rng.choice(pids,n_events),
      'severity':rng.choice(['mild','moderate','severe'],n_events,p=[.6,.3,.1]),
      'reported_date':(pd.Timestamp('2025-02-01')+pd.to_timedelta(rng.integers(0,350,n_events),unit='D')).strftime('%Y-%m-%d')})
    frames={'participants':participants,'visits':visits,'labs':labs,'adverse_events':events}
    if inject_errors:
        frames['participants'].loc[0,'site_id']='UNKNOWN_SITE'
        frames['participants'].loc[1,'participant_id']=None
        frames['visits'].loc[0,'scheduled_date']='not-a-date'
        frames['visits'].loc[1,'visit_status']='unknown'
        frames['visits'].loc[2,'participant_id']='P999999'
        frames['labs'].loc[0,'result_value']=-999
        frames['labs'].loc[1,'visit_id']='V999999'
        frames['adverse_events'].loc[0,'severity']='impossible'
        frames['visits']=pd.concat([frames['visits'],frames['visits'].iloc[[5]]],ignore_index=True)
        frames['labs']=pd.concat([frames['labs'],frames['labs'].iloc[[5]]],ignore_index=True)
    for name,df in frames.items(): df.to_csv(root/f'{name}.csv',index=False)
    return {name:len(df) for name,df in frames.items()}
