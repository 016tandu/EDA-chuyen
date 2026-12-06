"""Independent HTTP-in-process measurement; isolated database; preserves real rules."""
from pathlib import Path
import sys, os, time, json
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
os.environ['FRAUD_DATABASE_URL']='sqlite:///'+(OUT/'audit_latency.sqlite3').as_posix()
from fastapi.testclient import TestClient
from src.entrypoint.api.app import app
import pandas as pd
import numpy as np
rows=[]
with TestClient(app) as client:
    for i in range(65):
        t=time.perf_counter()
        response=client.post('/api/v1/simulation/triage',json={'source_id':3482916})
        ms=(time.perf_counter()-t)*1000
        body=response.json()
        rows.append({'iteration':i,'warmup':i<5,'status':response.status_code,'wall_ms':ms,'core_ms':body.get('latency_ms'),'cache_hit':body.get('cache_hit'),'decision':body.get('decision'),'transaction_id':body.get('transaction_id')})
        print(json.dumps(rows[-1]),flush=True)
        if response.status_code!=200: raise RuntimeError(body)
        time.sleep(2.1)
pd.DataFrame(rows).to_csv(OUT/'independent_api_requests.csv',index=False)
measured=pd.DataFrame(rows[5:])
summary={c:{'mean':float(measured[c].mean()),'p50':float(measured[c].quantile(.5)),'p90':float(measured[c].quantile(.9)),'p99':float(measured[c].quantile(.99))} for c in ['wall_ms','core_ms']}
summary.update(n=60,source_id=3482916,scope='FastAPI TestClient; simulation/triage; SHAP and persistence; sequential, 5 warmup, spacing 2.1s; no network')
(OUT/'API_LATENCY_RESULTS.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary),flush=True)
