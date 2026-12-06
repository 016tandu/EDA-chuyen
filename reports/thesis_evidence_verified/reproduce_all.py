"""Render auditable figures from the local IEEE-CIS data and saved model."""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
import json
import hashlib
import logging
import inspect
import time
from datetime import datetime, timezone

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import numpy as np
import pandas as pd

ROOT = next(path for path in Path(__file__).resolve().parents if (path / "pyproject.toml").exists())
sys.path.insert(0, str(ROOT))
from src.usecase.feature_engineering import load_raw_parquet, engineer_magic_uid, engineer_group_aggregations, prepare_time_splits
from src.adapter.model_repository import ModelRepository

OUT = ROOT / "reports/thesis_evidence_verified"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.facecolor": "white"})


def save(fig, name, note):
    fig.text(.025, .015, note, fontsize=9, color="#45535c", va="bottom")
    fig.savefig(OUT / (name + ".png"), dpi=300, bbox_inches="tight")
    fig.savefig(OUT / (name + ".svg"), bbox_inches="tight")
    plt.close(fig)


def table(ax, frame, title):
    ax.axis("off")
    ax.set_title(title, loc="left", fontsize=15, pad=18, weight="bold")
    values = frame.fillna("Thiếu").map(lambda x: f"{x:,.5g}" if isinstance(x, float) else str(x))
    t = ax.table(cellText=values.values, colLabels=frame.columns, loc="center", cellLoc="left")
    t.auto_set_font_size(False)
    t.set_fontsize(10)
    t.scale(1, 1.8)
    for (r, c), cell in t.get_celld().items():
        cell.set_edgecolor("#d1ddd9")
        if r == 0:
            cell.set_facecolor("#dcece5")
            cell.set_text_props(weight="bold")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "execution.log").exists():
        raise RuntimeError("Output already exists. Preserve this run before rerunning.")
    logging.basicConfig(filename=OUT / "execution.log", level=logging.INFO, format="%(asctime)s %(message)s")
    manifest = {}
    for name in ["data/raw/train_transaction.csv", "data/raw/train_identity.csv",
                 "data/processed/train_transaction.parquet", "data/processed/train_identity.parquet",
                 "models/baseline_lightgbm/model.joblib", "models/baseline_lightgbm/metadata.json",
                 "models/conformal_artifacts.json", "src/usecase/feature_engineering.py",
                 "src/usecase/conformal_engine.py", "src/domain/cost_matrix.py"]:
        path = ROOT / name
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024*1024), b""):
                digest.update(block)
        manifest[name] = {"bytes":path.stat().st_size, "sha256":digest.hexdigest()}
    (OUT/"sources.json").write_text(json.dumps(manifest,indent=2),encoding="utf8")
    tx = pd.read_csv(ROOT / "data/raw/train_transaction.csv", low_memory=False)
    identity = pd.read_csv(ROOT / "data/raw/train_identity.csv", low_memory=False)
    for name, frame in [("transaction",tx),("identity",identity)]:
        parquet = pd.read_parquet(ROOT / f"data/processed/train_{name}.parquet")
        pd.testing.assert_frame_equal(frame,parquet,check_dtype=False,check_exact=False,rtol=1e-12,atol=1e-12)
        frame.head().to_csv(OUT/f"01_{name}_head_all_columns.csv",index=False)
        logging.info("%s CSV shape=%s; parquet equivalent at tolerance 1e-12",name,frame.shape)
    (OUT/"01_shapes.json").write_text(json.dumps({"transaction":list(tx.shape),"identity":list(identity.shape)}))
    fig, axes = plt.subplots(2, 1, figsize=(15, 7))
    table(axes[0], tx[["TransactionID", "isFraud", "TransactionDT", "TransactionAmt", "ProductCD", "card1"]].head(),
          f"Bảng giao dịch · {len(tx):,} dòng × {len(tx.columns)} cột")
    table(axes[1], identity[["TransactionID", "id_01", "id_02", "DeviceType", "DeviceInfo"]].head(),
          f"Bảng định danh · {len(identity):,} dòng × {len(identity.columns)} cột")
    fig.tight_layout(rect=(0,.07,1,1))
    save(fig, "01_du_lieu_goc", "Đọc trực tiếp CSV gốc · Hiển thị một số cột; CSV đính kèm giữ toàn bộ cột của 5 dòng đầu.")
    counts = tx.isFraud.value_counts().sort_index()
    counts.rename("count").to_csv(OUT/"02_label_counts.csv")
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(["Hợp lệ (0)", "Gian lận (1)"], counts, color=["#21836b", "#b73d4e"])
    for i, n in enumerate(counts):
        ax.text(i, n+6000, f"{n:,}\n{100*n/len(tx):.3f}%", ha="center")
    ax.set_ylim(0, counts.max()*1.18)
    ax.set_ylabel("Số giao dịch")
    ax.set_title(f"Phân bố nhãn isFraud · {len(tx):,} giao dịch", loc="left", weight="bold")
    save(fig, "02_phan_bo_nhan", "Đếm trực tiếp trên toàn bộ bảng giao dịch gốc.")
    del tx, identity
    data = engineer_group_aggregations(engineer_magic_uid(load_raw_parquet(str(ROOT / "data/processed"))))
    train, calib, test = prepare_time_splits(data)
    splits = pd.DataFrame([[name, period, len(part), int(part["isFraud"].sum()), 100*part["isFraud"].mean()]
                            for name, period, part in [("Huấn luyện", "Day < 120", train),
                                ("Hiệu chuẩn", "120 ≤ Day < 150", calib), ("Kiểm thử OOT", "Day ≥ 150", test)]],
                           columns=["Tập", "Khoảng thời gian", "Giao dịch", "Gian lận", "Gian lận (%)"])
    splits.to_csv(OUT/"03_splits.csv",index=False)
    assert splits["Giao dịch"].tolist() == [410601,85303,94636]
    assert splits["Gian lận"].tolist() == [14419,2962,3282]
    fig, ax = plt.subplots(figsize=(13, 3.8))
    table(ax, splits, "Chia tập theo thời gian · đối chiếu Bảng 3.2")
    save(fig, "03_chia_tap", "Tổng ba tập = 590.540 · Tính từ TransactionDT / 86.400 bằng prepare_time_splits().")
    model, meta = ModelRepository(str(ROOT / "models")).load_model("baseline_lightgbm")
    features = meta["features"]
    from src.usecase.baseline_model import get_feature_columns
    assert features == get_feature_columns(data) and len(features) == 440
    data.select(features).head().to_pandas().to_csv(OUT/"04_features_head_440.csv",index=False)
    (OUT/"04_feature_names.json").write_text(json.dumps(features,indent=2))
    fig, ax = plt.subplots(figsize=(16, 4))
    table(ax, data.select(["TransactionID", "TransactionAmt", "hour_of_day", "card_freq",
                          "card1_amt_mean", "amt_to_mean_card1", "log_TransactionAmt", "V45"]).head().to_pandas(),
          f"Sau tiền xử lý · {len(data):,} dòng · {len(features)} đầu vào mô hình")
    save(fig, "04_sau_tien_xu_ly", "TransactionID chỉ để đối chiếu dòng. Tái lập pipeline hiện hành, gồm thống kê nhóm trước khi chia tập.")
    def score(part):
        frame = part.select(features).to_pandas()
        for c in meta["metadata"]["categorical_features"]:
            frame[c] = frame[c].astype("category")
        return model.predict(frame, num_threads=2)
    p = score(calib)
    y = calib["isFraud"].to_numpy()
    amt = calib["TransactionAmt"].to_numpy()
    pd.DataFrame({"TransactionID":calib["TransactionID"].to_numpy(),"label":y,"amount":amt,
                  "probability":p,"nonconformity":np.where(y==0,p,1-p)}).to_csv(OUT/"05_calibration_predictions.csv",index=False)
    q = []
    for label, scores in [(0,p[y==0]),(1,1-p[y==1])]:
        level = min(1,np.ceil((len(scores)+1)*.95)/len(scores))
        q.append(float(np.quantile(scores,level)))
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.2))
    for label,color in [(0,"#21836b"),(1,"#b73d4e")]:
        axes[0].hist(p[y==label], bins=np.linspace(0,1,81), alpha=.65, label=f"isFraud={label}",color=color)
    axes[0].set_yscale("log")
    axes[0].axvline(q[0],label=f"Q₀ = {q[0]:.7f}",color="black",ls="--")
    axes[0].axvline(1-q[1],label=f"1 − Q₁ = {1-q[1]:.7f}",color="black",ls=":")
    axes[0].set_title("Xác suất p(x) trên tập hiệu chuẩn")
    axes[0].set_xlabel("p(x)"); axes[0].set_ylabel("Số mẫu (log)"); axes[0].legend(fontsize=9)
    axes[1].hist(1-p[y==1],bins=70,color="#b73d4e",alpha=.7)
    axes[1].axvline(q[1],color="black",ls="--",label=f"Q₁ = {q[1]:.7f}")
    axes[1].set_title("Điểm bất tương thích lớp gian lận")
    axes[1].set_xlabel("s₁(x) = 1 − p(x)"); axes[1].set_ylabel("Số mẫu"); axes[1].legend()
    fig.tight_layout(rect=(0,.08,1,1))
    save(fig, "05_phan_vi_hieu_chuan", "α₀ = α₁ = 0,05 · Q₀ tính trên p(x)|y=0, Q₁ tính trên 1−p(x)|y=1 · Cùng phép nội suy np.quantile của pipeline.")
    lows = np.unique(np.r_[np.linspace(0,.15,301), .005])
    highs = np.unique(np.r_[np.linspace(.3,1,141), .9])
    from src.usecase.conformal_engine import ConformalEngine
    engine = ConformalEngine()
    original = engine._find_optimal_cost_thresholds(p,y,amt,*q)
    # Execute the original implementation with only the candidate arrays replaced.
    class ExpandedNumpy:
        def __getattr__(self, name):
            return getattr(np,name)
        def linspace(self,start,stop,num):
            return lows if start == .005 else highs
    import types
    method = ConformalEngine._find_optimal_cost_thresholds
    namespace = dict(method.__globals__, np=ExpandedNumpy())
    expanded = types.FunctionType(method.__code__,namespace)(engine,p,y,amt,*q)
    cm = engine.cost_matrix
    def cost(a,b):
        return (np.sum(amt[(y==1)&(p<a)]) + cm.cost_step_up_fraud*np.sum((y==1)&(p>=a)&(p<b)) +
                cm.cost_tp*np.sum((y==1)&(p>=b)) + cm.cost_fp*np.sum((y==0)&(p>=b)) +
                cm.cost_step_up_legit*np.sum((y==0)&(p>=a)&(p<b)))
    costs = np.array([[cost(a,b) for b in highs] for a in lows])
    assert abs(expanded[2]-costs.min()) < 1e-7
    i,j = np.unravel_index(np.argmin(costs), costs.shape)
    best = {"t_approve":float(lows[i]),"t_block":float(highs[j]),"cost":float(costs[i,j]),
            "on_boundary": bool(i in (0,len(lows)-1) or j in (0,len(highs)-1)),
            "q0":q[0],"q1":q[1], "splits":splits.to_dict("records")}
    best["original_grid"] = list(original)
    best["expanded_original_function"] = list(expanded)
    best["otp_2_percent"] = "BLOCKED: no source specifies whether 2% denotes escape, failure, abandonment or workload."
    (OUT/"computed_results.json").write_text(json.dumps(best,ensure_ascii=False,indent=2),encoding="utf8")
    pd.DataFrame(costs,index=lows,columns=highs).to_csv(OUT/"grid_costs.csv")
    fig, axes = plt.subplots(1,2,figsize=(15,5.5))
    m=axes[0].pcolormesh(highs,lows,costs,shading="nearest",norm=LogNorm(),cmap="Greys")
    fig.colorbar(m,ax=axes[0],label="Tổng chi phí giả định (USD, thang log)")
    axes[0].scatter(highs[j],lows[i],marker="*",s=160,color="#21836b")
    axes[0].set_xlabel("Ngưỡng chặn t₂"); axes[0].set_ylabel("Ngưỡng duyệt t₁")
    axes[0].set_title("Lưới mở rộng trên toàn miền ngưỡng")
    table(axes[1],pd.DataFrame([["t₁",lows[i]],["t₂",highs[j]],["Chi phí (USD)",costs[i,j]],
          ["Cực tiểu tại biên","Có" if best["on_boundary"] else "Không"]],columns=["Chỉ tiêu","Kết quả"]),
          "Kết quả tính trên tập hiệu chuẩn")
    fig.tight_layout(rect=(0,.09,1,1))
    save(fig,"06_luoi_mo_rong","Thí nghiệm bổ sung · mô hình đang phục vụ giữ ngưỡng đã lưu · Chi phí giả định OTP chặn được gian lận.")
    pt=score(test); yt=test["isFraud"].to_numpy()
    art=json.loads((ROOT/"models/conformal_artifacts.json").read_text())
    a,b=art["optimal_cost_thresholds"]["t_approve"],art["optimal_cost_thresholds"]["t_block"]
    binary=pt>=.5
    matrix=[[int(np.sum((yt==r)&(binary==c))) for c in (0,1)] for r in (0,1)]
    pd.DataFrame({"TransactionID":test["TransactionID"].to_numpy(),"label":yt,"probability":pt,
                  "decision":np.where(pt<a,"APPROVE",np.where(pt>=b,"BLOCK","STEP_UP_2FA"))}).to_csv(OUT/"07_test_predictions.csv",index=False)
    latency=json.loads((ROOT/"test_script_log/stage3_summary.json").read_text(encoding="utf8"))["criteria"]["AC-6"]
    fig, axes=plt.subplots(2,2,figsize=(15,8))
    table(axes[0,0],pd.DataFrame(matrix,index=["Hợp lệ","Gian lận"],columns=["Dự đoán 0","Dự đoán 1"]).reset_index(names="Nhãn thật"),
          "Ma trận nhầm lẫn · baseline t=0,5")
    table(axes[0,1],pd.DataFrame([["Hợp lệ",.95,float(np.mean(pt[yt==0]<=q[0]))],
          ["Gian lận",.95,float(np.mean(1-pt[yt==1]<=q[1]))]],columns=["Lớp","Danh định","Thực nghiệm"]),
          "Độ phủ Conformal · kiểm thử OOT")
    table(axes[1,0],pd.DataFrame([["Duyệt",int(np.sum(pt<a))],["OTP",int(np.sum((pt>=a)&(pt<b)))],
          ["Chặn",int(np.sum(pt>=b))]],columns=["Quyết định","Số giao dịch"]),f"Chính sách đã lưu · t₁={a}, t₂={b}")
    table(axes[1,1],pd.DataFrame([[k,latency[k]] for k in ["total_requests","mean_latency_ms","p50_ms","p90_ms","p99_ms"]],
          columns=["Phép đo đã lưu","Giá trị"]), "Độ trễ API · Stage 3, 60 yêu cầu")
    fig.tight_layout(rect=(0,.09,1,1))
    save(fig,"07_ket_qua_cuoi","Ma trận/coverage/quyết định tính lại trên OOT · Độ trễ trích log Stage 3 đã lưu, khác thời gian dựng SHAP và giao diện.")
    result_frames = [
        ("07a_confusion",pd.DataFrame(matrix,columns=["Dự đoán 0","Dự đoán 1"]).assign(label=["Hợp lệ","Gian lận"]),"Ma trận nhầm lẫn · ngưỡng 0,5"),
        ("07b_coverage",pd.DataFrame({"Lớp":["Hợp lệ","Gian lận"],"Danh định":[.95,.95],
          "Thực nghiệm":[np.mean(pt[yt==0]<=q[0]),np.mean(1-pt[yt==1]<=q[1])]}),"Độ phủ Conformal trên OOT"),
        ("07c_decisions",pd.DataFrame({"Quyết định":["Duyệt","Chuyển OTP","Chặn trực tiếp"],
          "Hợp lệ":[np.sum((yt==0)&(pt<a)),np.sum((yt==0)&(pt>=a)&(pt<b)),np.sum((yt==0)&(pt>=b))],
          "Gian lận":[np.sum((yt==1)&(pt<a)),np.sum((yt==1)&(pt>=a)&(pt<b)),np.sum((yt==1)&(pt>=b))]}),"Quyết định theo nhãn thực · ngưỡng đã lưu"),
    ]
    from fastapi.testclient import TestClient
    import tempfile, os
    from src.entrypoint.api.app import app
    with tempfile.TemporaryDirectory() as temp:
        previous = os.environ.get("FRAUD_DATABASE_URL")
        os.environ["FRAUD_DATABASE_URL"] = "sqlite:///" + (Path(temp)/"latency.db").as_posix()
        try:
            timings=[]
            with TestClient(app) as client:
                for i in range(65):
                    start=time.perf_counter()
                    response=client.post("/api/v1/simulation/triage",json={"source_id":3482916})
                    elapsed=(time.perf_counter()-start)*1000
                    response.raise_for_status()
                    if i>=5:
                        timings.append({"request":i-4,"wall_ms":elapsed,"core_ms":response.json()["latency_ms"]})
                    # Preserve the real velocity window while keeping all timed requests scored.
                    time.sleep(2.1)
            pd.DataFrame(timings).to_csv(OUT/"07d_latency_requests.csv",index=False)
        finally:
            if previous is None: os.environ.pop("FRAUD_DATABASE_URL",None)
            else: os.environ["FRAUD_DATABASE_URL"]=previous
    result_frames.append(("07d_latency",pd.DataFrame([[field,float(np.mean([t[field] for t in timings])),
        *np.percentile([t[field] for t in timings],[50,90,99])] for field in ["wall_ms","core_ms"]],
        columns=["Phạm vi","Mean ms","P50 ms","P90 ms","P99 ms"]),"Đo lại 60 yêu cầu · bỏ 5 yêu cầu làm nóng"))
    for name,frame,title in result_frames:
        frame.to_csv(OUT/(name+".csv"),index=False)
        fig,ax=plt.subplots(figsize=(12,3.6))
        table(ax,frame,title)
        save(fig,name,"Chạy lại trong lần kiểm định này · Wall gồm ASGI TestClient + suy luận + SHAP + lưu hồ sơ; core là latency_ms của API."
             if name.endswith("latency") else "Tính lại từ mô hình đã lưu và tập kiểm thử OOT · Chuyển OTP là quyết định yêu cầu xác thực.")
    logging.info("Run finished: %s",best)
    print(json.dumps(best,ensure_ascii=False),flush=True)


if __name__ == "__main__":
    main()
