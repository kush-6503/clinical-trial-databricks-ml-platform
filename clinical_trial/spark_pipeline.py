"""Databricks Spark/Delta implementation. Imports PySpark only inside functions."""
TABLE_KEYS={'participants':'participant_id','visits':'visit_id','labs':'lab_id','adverse_events':'event_id'}
DATE_COLS={'participants':['enrollment_date'],'visits':['scheduled_date','recorded_date'], 'labs':['collected_date'],'adverse_events':['reported_date']}

def qualified(catalog,schema,table):
    for value in (catalog,schema,table):
        if not value.replace('_','').isalnum() or value[0].isdigit():
            raise ValueError('Invalid SQL identifier')
    return f'`{catalog}`.`{schema}`.`{table}`'

def ensure_schema(spark,catalog,schema):
    spark.sql(f'CREATE SCHEMA IF NOT EXISTS {qualified(catalog,schema,"placeholder").rsplit(".",1)[0]}')

def bronze(spark,volume_path,catalog,schema):
    from pyspark.sql import functions as F
    ensure_schema(spark,catalog,schema)
    for name in TABLE_KEYS:
        frame=(spark.read.option('header','true').option('inferSchema','false').csv(f'{volume_path.rstrip("/")}/{name}.csv')
            .withColumn('_ingested_at',F.current_timestamp()).withColumn('_source_file',F.lit(name)))
        frame.write.format('delta').mode('overwrite').option('overwriteSchema','true').saveAsTable(qualified(catalog,schema,f'bronze_{name}'))

def silver(spark,catalog,schema):
    from pyspark.sql import functions as F, Window
    for name,key in TABLE_KEYS.items():
        source=spark.table(qualified(catalog,schema,f'bronze_{name}'))
        df=source
        issues=[]
        issues.append(F.when(F.col(key).isNull() | (F.trim(F.col(key))==''),F.lit('missing_key')))
        w=Window.partitionBy(key).orderBy(F.col('_source_file'),F.col('_ingested_at'))
        df=df.withColumn('_rn',F.row_number().over(w))
        issues.append(F.when(F.col('_rn')>1,F.lit('duplicate_key')))
        for col in DATE_COLS[name]:
            df=df.withColumn(col, F.expr(f"try_cast(`{col}` AS DATE)"))
            issues.append(F.when(F.col(col).isNull(),F.lit('invalid_'+col)))
        if name=='participants':
            issues.append(F.when(~F.col('site_id').isin(['S01','S02','S03','S04','S05']),F.lit('invalid_site')))
        if name=='visits':
            issues.append(F.when(~F.col('visit_status').isin('completed','missed'),F.lit('invalid_status')))
            issues.append(F.when(F.col('recorded_date')<F.col('scheduled_date'),F.lit('invalid_recorded_date')))
            valid=spark.table(qualified(catalog,schema,'silver_participants')).select('participant_id').withColumn('_parent_exists',F.lit(True))
            df=df.join(valid,'participant_id','left')
            issues.append(F.when(F.col('_parent_exists').isNull(),F.lit('orphan_participant')))
        if name=='labs':
            parent=spark.table(qualified(catalog,schema,'silver_visits')).select('visit_id',F.col('participant_id').alias('_expected_participant'))
            df=df.join(parent,'visit_id','left')
            issues.append(F.when(F.col('_expected_participant').isNull(),F.lit('orphan_visit')))
            issues.append(F.when(F.col('_expected_participant').isNotNull() & (F.col('participant_id') != F.col('_expected_participant')),F.lit('participant_visit_mismatch')))
            df=df.withColumn('result_value',F.col('result_value').cast('double'))
            issues.append(F.when(F.col('result_value').isNull() | (~F.col('result_value').between(0,50)),F.lit('invalid_result')))
        if name=='adverse_events':
            issues.append(F.when(~F.col('severity').isin('mild','moderate','severe'),F.lit('invalid_severity')))
            valid=spark.table(qualified(catalog,schema,'silver_participants')).select('participant_id').withColumn('_parent_exists',F.lit(True))
            df=df.join(valid,'participant_id','left')
            issues.append(F.when(F.col('_parent_exists').isNull(),F.lit('orphan_participant')))
        df=df.withColumn('_reasons',F.array(*issues)).withColumn('rejection_reason',F.concat_ws(';',F.array_compact('_reasons')))
        public=[c for c in df.columns if not c.startswith('_') and c!='rejection_reason']
        df.filter(F.col('rejection_reason')=='').select(*public).write.format('delta').mode('overwrite').option('overwriteSchema','true').saveAsTable(qualified(catalog,schema,f'silver_{name}'))
        df.filter(F.col('rejection_reason')!='').select(*public,'rejection_reason').write.format('delta').mode('overwrite').option('overwriteSchema','true').saveAsTable(qualified(catalog,schema,f'rejected_{name}'))

def gold(spark,catalog,schema):
    from pyspark.sql import functions as F, Window
    p=spark.table(qualified(catalog,schema,'silver_participants'))
    v=spark.table(qualified(catalog,schema,'silver_visits'))
    l=spark.table(qualified(catalog,schema,'silver_labs'))
    a=spark.table(qualified(catalog,schema,'silver_adverse_events'))
    tables={
      'enrollment_by_site':p.groupBy('site_id').agg(F.countDistinct('participant_id').alias('enrolled')),
      'visit_status_summary':v.groupBy('visit_status').agg(F.count('visit_id').alias('visits')),
      'lab_summary':l.groupBy('test_name').agg(F.count('lab_id').alias('tests'),F.avg('result_value').alias('avg_result')),
      'adverse_event_summary':a.groupBy('severity').agg(F.count('event_id').alias('events'))}
    # Enforce chronological availability: prior visit outcomes only if their recorded_date is BEFORE this visit's scheduled_date.
    history=v.alias('cur').join(v.alias('prev'),
      (F.col('cur.participant_id')==F.col('prev.participant_id')) &
      (F.col('prev.recorded_date')<F.col('cur.scheduled_date')) &
      (F.col('prev.scheduled_date')<F.col('cur.scheduled_date')),'left')
    hist=history.groupBy(F.col('cur.visit_id').alias('visit_id')).agg(
      F.count(F.col('prev.visit_id')).alias('prior_visits'),
      F.sum(F.when(F.col('prev.visit_status')=='missed',1).otherwise(0)).cast('long').alias('prior_missed'))
    ml=(v.join(hist,'visit_id','left').join(p.select('participant_id','site_id','age_group','travel_burden','enrollment_channel'),'participant_id')
      .withColumn('missed_visit',F.when(F.col('visit_status')=='missed',1).otherwise(0))
      .withColumn('scheduled_month',F.month('scheduled_date'))
      .withColumn('travel_burden',F.col('travel_burden').cast('int'))
      .withColumn('visit_number',F.col('visit_number').cast('int'))
      .select('participant_id','visit_id','site_id','age_group','travel_burden','enrollment_channel','visit_number','scheduled_month','prior_visits','prior_missed','missed_visit'))
    tables['ml_features']=ml
    for name,frame in tables.items():
        frame.write.format('delta').mode('overwrite').option('overwriteSchema','true').saveAsTable(qualified(catalog,schema,f'gold_{name}'))

def quality(spark,catalog,schema):
    from pyspark.sql import functions as F
    checks=[]
    for name,key in TABLE_KEYS.items():
        b=spark.table(qualified(catalog,schema,f'bronze_{name}'))
        s=spark.table(qualified(catalog,schema,f'silver_{name}'))
        r=spark.table(qualified(catalog,schema,f'rejected_{name}'))
        bc,sc,rc=b.count(),s.count(),r.count()
        dup=s.groupBy(key).count().filter('count > 1').count()
        nulls=s.filter(F.col(key).isNull()).count()
        checks.append((name,bc,sc,rc,dup,nulls,bc==sc+rc and dup==0 and nulls==0))
    report=spark.createDataFrame(checks,'table string, bronze long, silver long, rejected long, duplicate_keys long, missing_keys long, passed boolean')
    report.write.format('delta').mode('overwrite').option('overwriteSchema','true').saveAsTable(qualified(catalog,schema,'data_quality_report'))
    if any(not c[-1] for c in checks): raise AssertionError('data quality checks failed: '+str(checks))
    return checks
