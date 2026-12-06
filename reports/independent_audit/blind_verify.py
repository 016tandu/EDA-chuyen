"""Independent reconstruction; never imports evidence-generation or research helpers."""
from pathlib import Path
import sys, json, hashlib, time, platform
import numpy as np
import pandas as pd
import polars as pl
import joblib
from sklearn.metrics import confusion_matrix, roc_auc_score, average_precision_score, brier_score_loss

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
def save(name, value):
    (OUT/name).write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str), encoding='utf-8')
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024), b''): h.update(block)
    return h.hexdigest()
def log(s): print(s, flush=True)
def run():
    start=time.perf_counter()
    result={'phase':'blind, before opening delivered evidence', 'environment':{'python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'pandas':pd.__version__,'polars':pl.__version__},'input_hashes':{}}
    for folder in ['data/raw','data/processed','models','src','report/chapters']:
        for path in sorted((ROOT/folder).rglob('*')):
            if path.is_file() and '__pycache__' not in str(path): result['input_hashes'][str(path.relative_to(ROOT))]=sha(path)
    tables=[]
    result['raw']={}
    for name in ['transaction','identity']:
        path=ROOT/f'data/raw/train_{name}.csv'
        raw=pl.read_csv(path,infer_schema_length=10000)
        processed=pl.read_parquet(ROOT/f'data/processed/train_{name}.parquet')
        unequal=[]
        for c in raw.columns:
            a,b=raw[c],processed[c]
            if a.dtype.is_numeric() and b.dtype.is_numeric():
                equal=np.isclose(a.to_numpy(),b.to_numpy(),rtol=1e-12,atol=1e-12,equal_nan=True).all()
            else: equal=a.equals(b,check_dtypes=False)
            if not equal: unequal.append(c)
        result['raw'][name]={'shape':raw.shape,'bytes':path.stat().st_size,'head':raw.head(5).to_dicts(),'processed_shape':processed.shape,'different_columns':unequal,'unique_ids':raw['TransactionID'].n_unique()}
        # Preserve processed types for exact identifier string construction after checking raw values.
        tables.append(processed)
        log(f'raw {name}: {raw.shape}, different columns vs parquet: {unequal}')
        del raw
    tx,ident=tables
    result['labels']={str(k):v for k,v in tx.group_by('isFraud').len().iter_rows()}
    df=tx.join(ident,on='TransactionID',how='left',maintain_order='left')
    result['joined_shape']=df.shape
    df=df.with_columns((pl.col('TransactionDT')/86400).alias('Day'),((pl.col('TransactionDT')%86400)//3600).cast(pl.Int32).alias('hour_of_day'),((pl.col('TransactionDT')//86400)%7).cast(pl.Int32).alias('day_of_week'))
    parts=[pl.col('card1').cast(pl.String)]
    for c,fill in [('card2','0'),('card3','0'),('card4','na'),('card6','na'),('addr1','0')]: parts.append(pl.col(c).cast(pl.String).fill_null(fill))
    df=df.with_columns(pl.concat_str(parts,separator='_').alias('Card_ID'),(pl.col('Day')-pl.col('D1').fill_null(0)).round(1).cast(pl.String).alias('Card_Birth_Day'))
    df=df.with_columns(pl.concat_str(['Card_ID','Card_Birth_Day'],separator='_').alias('Client_UID'))
    df=df.with_columns(pl.len().over('Card_ID').alias('card_freq'),pl.len().over('Client_UID').alias('client_freq'),pl.col('TransactionAmt').mean().over('card1').alias('card1_amt_mean'),pl.col('TransactionAmt').std(ddof=1).over('card1').alias('card1_amt_std'))
    df=df.with_columns((pl.col('TransactionAmt')/(pl.col('card1_amt_mean')+1e-5)).alias('amt_to_mean_card1'),((pl.col('TransactionAmt')-pl.col('card1_amt_mean'))/(pl.col('card1_amt_std')+1e-5)).alias('amt_to_std_card1'),pl.col('TransactionAmt').log1p().alias('log_TransactionAmt'))
    excluded={'TransactionID','isFraud','TransactionDT','Day','Card_ID','Client_UID','Card_Birth_Day'}
    features=[c for c in df.columns if c not in excluded and (df[c].dtype.is_numeric() or df[c].dtype==pl.String)]
    meta=json.loads((ROOT/'models/baseline_lightgbm/metadata.json').read_text(encoding='utf-8'))
    model=joblib.load(ROOT/'models/baseline_lightgbm/model.joblib')
    result['features']={'count':len(features),'columns':features,'matches_metadata':features==meta['features'],'model_count':model.num_feature(),'categorical_count':sum(df[c].dtype==pl.String for c in features),'engineered_shape':df.shape}
    df.select(['TransactionID']+features).head(10).write_csv(OUT/'independent_feature_head.csv')
    masks={'train':pl.col('Day')<120,'calib':(pl.col('Day')>=120)&(pl.col('Day')<150),'test':pl.col('Day')>=150}
    result['splits']={}
    arrays={}
    for name,mask in masks.items():
        sub=df.filter(mask)
        result['splits'][name]={'n':sub.height,'fraud':int(sub['isFraud'].sum()),'day_min':sub['Day'].min(),'day_max':sub['Day'].max()}
        if name=='train': continue
        pdf=sub.select(features).to_pandas()
        for c in pdf.select_dtypes('object').columns: pdf[c]=pdf[c].astype('category')
        t=time.perf_counter(); p=model.predict(pdf,num_threads=4); elapsed=time.perf_counter()-t
        y=sub['isFraud'].to_numpy(); amt=sub['TransactionAmt'].to_numpy()
        arrays[name]=(p,y,amt)
        np.savez_compressed(OUT/f'independent_{name}.npz',id=sub['TransactionID'].to_numpy(),p=p,y=y,amt=amt)
        log(f'{name}: {result["splits"][name]}, prediction seconds={elapsed}')
    p,y,amt=arrays['calib']
    qs=[]; result['conformal']={}
    for label in [0,1]:
        scores=p[y==0] if label==0 else 1-p[y==1]
        n=len(scores); k=int(np.ceil((n+1)*.95)); level=min(k/n,1)
        q=float(np.quantile(scores,level)); qs.append(q)
        result['conformal'][str(label)]={'n':n,'rank':k,'level':level,'q_linear':q,'q_order_statistic':float(np.sort(scores)[k-1]),'score_min':float(scores.min()),'score_max':float(scores.max())}
    def cost(p,y,amt,lo,hi,legit=.2,fraud=.5):
        d=np.where(p<lo,0,np.where(p>=hi,2,1))
        c=np.where(y==1,np.where(d==0,amt,np.where(d==1,fraud,1)),np.where(d==0,0,np.where(d==1,legit,5)))
        return float(c.sum()),d
    rows=[]
    for lo in np.linspace(.005,.15,30):
        for hi in np.linspace(.3,.9,30): rows.append((lo,hi,cost(p,y,amt,lo,hi)[0]))
    grid=pd.DataFrame(rows,columns=['t_low','t_high','cost']); grid.to_csv(OUT/'independent_original_grid.csv',index=False)
    best=grid.loc[grid.cost.idxmin()]; result['grid_original']=best.to_dict()
    pt,yt,at=arrays['test']; value,d=cost(pt,yt,at,best.t_low,best.t_high)
    binary=pt>=.5
    result['evaluation']={'confusion_matrix':confusion_matrix(yt,binary).tolist(),'roc_auc':roc_auc_score(yt,pt),'pr_auc':average_precision_score(yt,pt),'brier':brier_score_loss(yt,pt),'baseline_cost':float(np.where(yt==1,np.where(binary,1,at),np.where(binary,5,0)).sum()),'triage_cost':value,'decisions':{str(j):int((d==j).sum()) for j in range(3)},'by_class':{str(k):[int(((yt==k)&(d==j)).sum()) for j in range(3)] for k in range(2)},'coverage_legit':float((pt[yt==0]<=qs[0]).mean()),'coverage_fraud':float(((1-pt[yt==1])<=qs[1]).mean())}
    # Timing scope: warmed model.predict on a complete one-row feature vector, no HTTP.
    sub=df.filter(masks['test']).select(features).head(200).to_pandas()
    for c in sub.select_dtypes('object').columns: sub[c]=sub[c].astype('category')
    for _ in range(5): model.predict(sub.iloc[:1],num_threads=1)
    times=[]
    for i in range(200):
        row=sub.iloc[i:i+1]; t=time.perf_counter(); model.predict(row,num_threads=1); times.append((time.perf_counter()-t)*1000)
    pd.DataFrame({'latency_ms':times}).to_csv(OUT/'independent_predict_latency.csv',index=False)
    result['latency']={'scope':'warm model.predict only; complete row; num_threads=1; no HTTP/preparation/SHAP','n':len(times),'p50':float(np.quantile(times,.5)),'p95':float(np.quantile(times,.95)),'p99':float(np.quantile(times,.99))}
    result['elapsed_s']=time.perf_counter()-start
    save('BLIND_RESULTS.json',result)
    log(json.dumps({k:v for k,v in result.items() if k not in ['input_hashes','raw','features']},indent=2))
if __name__=='__main__': run()
