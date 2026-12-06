"""Compare independently recorded arrays with delivery, and recalculate every grid cell."""
from pathlib import Path
import json, hashlib, re
import numpy as np
import pandas as pd
from PIL import Image
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2]; OUT=Path(__file__).resolve().parent
SRC=ROOT/'reports/thesis_evidence_verified'
blind=json.loads((OUT/'BLIND_RESULTS.json').read_text(encoding='utf-8'))
checks={}
def check(name,expected,observed,ok):
    checks[name]={'expected':expected,'observed':observed,'pass':bool(ok)}
for fn in ['sources.json','provenance_additional.json']:
    for name,record in json.loads((SRC/fn).read_text(encoding='utf-8')).items():
        if 'sha256' in record:
            path=ROOT/name
            h=hashlib.sha256(path.read_bytes()).hexdigest()
            check('hash:'+name,record['sha256'],h,h==record['sha256'])
for kind in ['transaction','identity']:
    expected=pd.DataFrame(blind['raw'][kind]['head'])
    observed=pd.read_csv(SRC/f'01_{kind}_head_all_columns.csv')
    pd.testing.assert_frame_equal(expected,observed,check_dtype=False,check_exact=False,rtol=1e-12,atol=1e-12)
    check('raw_head:'+kind,'all cells within 1e-12','all cells within 1e-12',True)
counts=pd.read_csv(SRC/'02_label_counts.csv',index_col=0)['count'].to_dict()
check('labels',blind['labels'],counts,all(counts[int(k)]==v for k,v in blind['labels'].items()))
splits=pd.read_csv(SRC/'03_splits.csv')
check('splits',[v['n'] for v in blind['splits'].values()],splits.iloc[:,2].tolist(),splits.iloc[:,2].tolist()==[v['n'] for v in blind['splits'].values()])
expected=pd.read_csv(OUT/'independent_feature_head.csv').drop(columns='TransactionID').head(5)
observed=pd.read_csv(SRC/'04_features_head_440.csv')
pd.testing.assert_frame_equal(expected,observed,check_dtype=False,check_exact=False,rtol=1e-12,atol=1e-12)
check('features_head','5 x 440 cells reconstructed independently','match',True)
check('feature_names',blind['features']['count'],len(json.loads((SRC/'04_feature_names.json').read_text())),json.loads((SRC/'04_feature_names.json').read_text())==blind['features']['columns'])
for name,file in [('calib','05_calibration_predictions.csv'),('test','07_test_predictions.csv')]:
    a=np.load(OUT/f'independent_{name}.npz'); b=pd.read_csv(SRC/file).set_index('TransactionID').loc[a['id']]
    delta=float(np.max(np.abs(a['p']-b.probability.to_numpy())))
    check('prediction:'+name,0,delta,delta<1e-14)
    check('label:'+name,0,int((a['y']!=b.label).sum()),np.array_equal(a['y'],b.label))
    if name=='calib':
        delta=float(np.max(np.abs(np.where(a['y']==0,a['p'],1-a['p'])-b.nonconformity)))
        check('nonconformity',0,delta,delta<1e-14)
        check('amount',0,float(np.max(np.abs(a['amt']-b.amount))),np.allclose(a['amt'],b.amount,rtol=1e-12,atol=1e-12))
    else:
        decisions=np.where(a['p']<.005,'APPROVE',np.where(a['p']>=.9,'BLOCK','STEP_UP_2FA'))
        check('test_decisions',0,int((decisions!=b.decision).sum()),np.array_equal(decisions,b.decision))
grid=pd.read_csv(SRC/'grid_costs.csv',index_col=0)
a=np.load(OUT/'independent_calib.npz'); p,y,amt=a['p'],a['y'],a['amt']
# Independent sorted prefix sums reduce 42,884 full passes to a search per threshold.
order=np.argsort(p); sp=p[order]; sy=y[order]; sa=amt[order]
base=np.where(sy==1,sa,0.)
step=np.where(sy==1,.5,.2); block=np.where(sy==1,1.,5.)
prefix=lambda v:np.r_[0.,np.cumsum(v,dtype=np.float64)]
pa,ps,pb=prefix(base),prefix(step),prefix(block)
lows=grid.index.to_numpy(float); highs=grid.columns.to_numpy(float)
il=np.searchsorted(sp,lows,side='left'); ih=np.searchsorted(sp,highs,side='left')
computed=pa[il,None]+ps[ih][None,:]-ps[il,None]+pb[-1]-pb[ih][None,:]
pd.DataFrame(computed,index=lows,columns=highs).to_csv(OUT/'independent_expanded_grid.csv')
delta=float(np.max(np.abs(computed-grid.to_numpy())))
check('grid_every_cell',0,delta,delta<1e-6)
i,j=np.unravel_index(np.argmin(computed),computed.shape)
best={'low':float(lows[i]),'high':float(highs[j]),'cost':float(computed[i,j]),'shape':computed.shape}
check('expanded_minimum',[.003,1.,15498.864],best,abs(lows[i]-.003)<1e-15 and highs[j]==1 and abs(computed[i,j]-15498.864)<1e-6)
summary=pd.read_csv(SRC/'07d_latency.csv').set_index('Phạm vi'); req=pd.read_csv(SRC/'07d_latency_requests.csv')
for c in ['wall_ms','core_ms']:
    vals=np.r_[req[c].mean(),np.percentile(req[c],[50,90,99])]
    check('latency_aggregation:'+c,vals.tolist(),summary.loc[c].tolist(),np.allclose(vals,summary.loc[c],rtol=1e-12,atol=1e-12))
e=blind['evaluation']
f='07a_confusion.csv'; obs=pd.read_csv(SRC/f).iloc[:,:2].to_numpy()
check('export:'+f,e['confusion_matrix'],obs.tolist(),np.array_equal(obs,e['confusion_matrix']))
f='07b_coverage.csv'; obs=pd.read_csv(SRC/f).iloc[:,2].to_numpy(); exp=[e['coverage_legit'],e['coverage_fraud']]
check('export:'+f,exp,obs.tolist(),np.allclose(obs,exp,rtol=1e-14,atol=1e-14))
f='07c_decisions.csv'; obs=pd.read_csv(SRC/f).iloc[:,1:].to_numpy(); exp=np.array([e['by_class']['0'],e['by_class']['1']]).T
check('export:'+f,exp.tolist(),obs.tolist(),np.array_equal(obs,exp))
visual=[]
(OUT/'visual').mkdir(exist_ok=True)
for path in sorted(SRC.rglob('*.png')):
    im=Image.open(path)
    resized=im.resize((605,round(im.height*605/im.width)),Image.Resampling.LANCZOS)
    target=OUT/'visual'/(path.parent.name+'_'+path.name)
    resized.save(target)
    svg=path.with_suffix('.svg'); tree=ET.parse(svg); w=float(re.match(r'[\d.]+',tree.getroot().attrib['width']).group())
    text=svg.read_text(encoding='utf-8'); font_sizes=[float(x) for x in re.findall(r'scale\(0\.(\d+) -0\.\1\)',text)]
    # Matplotlib glyph scale 0.1 corresponds to 10 pt before scaling the full figure.
    scales=[float(x) for x in re.findall(r'transform="translate\([^"\n]+?\) scale\(([0-9.]+) -[0-9.]+\)"',text)]
    visual.append({'file':str(path.relative_to(SRC)),'pixels':im.size,'dpi':im.info.get('dpi'),'svg_width_pt':w,'at_160mm_width_px':605,'smallest_font_pt_at_160mm':min(scales)*100*(160/25.4*72)/w if scales else None,'preview':str(target.relative_to(OUT))})
result={'checks':checks,'all_numeric_checks_pass':all(c['pass'] for c in checks.values()),'expanded_best':best,'visual_metadata':visual}
(OUT/'COMPARISON_RESULTS.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
pd.DataFrame([{'check':k,**v} for k,v in checks.items()]).to_csv(OUT/'comparison.csv',index=False)
print(json.dumps(result,indent=2,ensure_ascii=True))
