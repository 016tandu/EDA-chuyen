"""Re-render one evidence figure from the verified numeric exports."""
import argparse
from pathlib import Path
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parent))
try:
    from verify_thesis_evidence import table
except ModuleNotFoundError:
    from reproduce_all import table


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("figure",choices=["1","2","3","4","5","6","7a","7b","7c","7d"])
    parser.add_argument("--source",type=Path,default=Path("reports/thesis_evidence_verified"))
    args=parser.parse_args()
    src=args.source
    target=src/"rerendered"
    target.mkdir(exist_ok=True)
    if (target/f"{args.figure}.png").exists():
        raise FileExistsError("Keep prior outputs. Choose a fresh output directory before rerendering.")
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10})
    fig,ax=plt.subplots(figsize=(13,5))
    n=args.figure
    if n=="1":
        plt.close(fig)
        fig,axes=plt.subplots(2,1,figsize=(15,7))
        for axis,kind in zip(axes,["transaction","identity"]):
            frame=pd.read_csv(src/f"01_{kind}_head_all_columns.csv")
            table(axis,frame.iloc[:,:6],kind+" · 5 dòng CSV gốc")
    elif n=="2":
        d=pd.read_csv(src/"02_label_counts.csv")
        ax.bar(d.iloc[:,0].astype(str),d["count"],color=["#21836b","#b73d4e"])
        for i,v in enumerate(d["count"]):
            ax.text(i,v,f"{v:,} ({v/d['count'].sum():.3%})",ha="center",va="bottom")
        ax.set_ylim(0,d["count"].max()*1.15)
        ax.set_xlabel("isFraud"); ax.set_ylabel("Số giao dịch")
    elif n in ["3","4"]:
        d=pd.read_csv(src/("03_splits.csv" if n=="3" else "04_features_head_440.csv"))
        table(ax,d if n=="3" else d.iloc[:,:8],"Chia tập" if n=="3" else "Một số đầu vào đã tiền xử lý")
    elif n=="5":
        d=pd.read_csv(src/"05_calibration_predictions.csv")
        q=json.loads((src/"computed_results.json").read_text(encoding="utf8"))
        for label,color in [(0,"#21836b"),(1,"#b73d4e")]:
            ax.hist(d.loc[d.label==label,"probability"],bins=np.linspace(0,1,81),alpha=.65,color=color,label=f"y={label}")
        ax.axvline(q["q0"],color="black",ls="--",label=f'Q0={q["q0"]:.7f}')
        ax.axvline(1-q["q1"],color="black",ls=":",label=f'1-Q1={1-q["q1"]:.7f}')
        ax.set_yscale("log");ax.legend();ax.set_xlabel("p(x)");ax.set_ylabel("Số mẫu (log)")
    elif n=="6":
        d=pd.read_csv(src/"grid_costs.csv",index_col=0)
        m=ax.pcolormesh(d.columns.astype(float),d.index,d.values,shading="nearest",cmap="Greys")
        fig.colorbar(m,ax=ax,label="Chi phí USD")
        ax.set_xlabel("Ngưỡng chặn");ax.set_ylabel("Ngưỡng duyệt")
    else:
        names={"7a":"07a_confusion","7b":"07b_coverage","7c":"07c_decisions","7d":"07d_latency"}
        table(ax,pd.read_csv(src/(names[n]+".csv")),"Kết quả "+n)
    fig.tight_layout()
    for extension in ["png","svg"]:
        fig.savefig(target/(n+"."+extension),dpi=300,bbox_inches="tight")
    plt.close(fig)


if __name__=="__main__":
    main()
