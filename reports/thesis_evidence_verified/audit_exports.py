"""Verify exported numbers against saved artifacts without changing artifacts."""
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'pyproject.toml').exists())
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
from verify_thesis_evidence import table


def main():
    d=pd.read_csv(OUT/'07_test_predictions.csv')
    art=json.loads((ROOT/'models/conformal_artifacts.json').read_text())
    b=json.loads((ROOT/'reports/metrics_baseline.json').read_text())
    c=json.loads((ROOT/'reports/metrics_conformal.json').read_text())
    run=json.loads((OUT/'computed_results.json').read_text(encoding='utf8'))
    p=d.probability.to_numpy(); y=d.label.to_numpy()
    actual={'TN':int(np.sum((y==0)&(p<.5))),'FP':int(np.sum((y==0)&(p>=.5))),
            'FN':int(np.sum((y==1)&(p<.5))),'TP':int(np.sum((y==1)&(p>=.5)))}
    decisions=d.decision.value_counts().to_dict()
    coverage=[float(np.mean(p[y==0]<=run['q0'])),float(np.mean(1-p[y==1]<=run['q1']))]
    checks={'confusion_matches_saved':actual==b['confusion_matrix'],
            'quantiles_match_saved':run['q0']==art['q_hat_0'] and run['q1']==art['q_hat_1'],
            'decisions_match_saved':decisions=={'APPROVE':c['triage_summary']['auto_approved'],
                'STEP_UP_2FA':c['triage_summary']['step_up_2fa'],'BLOCK':c['triage_summary']['blocked']},
            'coverage_matches_rounded_saved':round(coverage[0],4)==c['calibration']['empirical_coverage_legit'] and
                round(coverage[1],4)==c['calibration']['empirical_coverage_fraud']}
    assert all(checks.values()),checks
    details={'checks':checks,'confusion':actual,'decisions':decisions,'coverage':coverage}
    (OUT/'artifact_comparison.json').write_text(json.dumps(details,indent=2),encoding='utf8')
    # Correct only the table presentation in a separate figure.
    src=pd.read_csv(OUT/'04_features_head_440.csv')
    cols=['TransactionAmt','hour_of_day','card_freq','card1_amt_mean','amt_to_mean_card1','log_TransactionAmt','V45']
    frame=src[cols].rename(columns={'hour_of_day':'hour_of_day','card1_amt_mean':'card1_amt_mean',
        'amt_to_mean_card1':'amt_to_mean\n_card1','log_TransactionAmt':'log_\nTransactionAmt'})
    fig,ax=plt.subplots(figsize=(16,4))
    table(ax,frame,'Sau tiền xử lý · 7 trong 440 đầu vào mô hình')
    for cell in ax.tables[0].get_celld().values():
        cell.set_height(.13)
    fig.text(.02,.02,'Năm dòng thực từ pipeline · Tên đầy đủ và 440 cột nằm trong CSV đính kèm.',fontsize=10)
    for ext in ['png','svg']:
        target=OUT/('04_features_reviewed.'+ext)
        if target.exists(): raise FileExistsError(target)
        fig.savefig(target,dpi=300,bbox_inches='tight')
    plt.close(fig)
    print(json.dumps(details))


if __name__=='__main__':main()
