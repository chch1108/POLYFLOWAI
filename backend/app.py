import os, io, zipfile, base64, random
from datetime import datetime
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from data_curator import extract_geometry_from_pil, load_dataset, save_model_artifact
from models import train_and_save, load_model, predict_proba_single, FEATURE_COLUMNS, LABEL_COLUMN
from synthesizer import flow_simulation_overlay_pil, heuristic_patch_modify
from recommender import get_llm_recommendation, get_low_risk_message
from orchestrator import analyze_batch
from PIL import Image
import pandas as pd
import json
import re
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    accuracy_score,
    f1_score,
    brier_score_loss
)
from predictor import batch_predict
from uncertainty import compute_uncertainty
from utils import ensure_dir

FEEDBACK_DIR = "feedback_logs"
FEEDBACK_FILE = os.path.join(FEEDBACK_DIR, "entries.json")

app = FastAPI(title="LayerAI Multi-agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
def health():
    return {"status":"ok"}

@app.post("/api/train")
def api_train():
    try:
        model = train_and_save()
        return {"status":"trained"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/predict-zip")
async def predict_zip(file: UploadFile = File(...), viscosity: float = Form(...), lift_height: float = Form(...),
                      lift_speed: float = Form(...), wait_time: float = Form(...), down_speed: float = Form(...)):
    """
    Upload a ZIP of slice images. Returns per-layer probs + overlays for high risk.
    """
    contents = await file.read()
    # read zip in memory
    zf = zipfile.ZipFile(io.BytesIO(contents))
    
    def extract_number(filename):
        match = re.search(r'\d+', filename)
        return int(match.group()) if match else 0

    def parse_layer_number(filename):
        matches = re.findall(r'\d+', os.path.basename(filename))
        if matches:
            try:
                return int(matches[-1])
            except ValueError:
                return None
        return None

    image_names = [n for n in zf.namelist() if n.lower().endswith((".png",".jpg",".jpeg",".bmp"))]
    annotated = []
    for idx, name in enumerate(image_names):
        layer_number = parse_layer_number(name)
        annotated.append({
            "name": name,
            "layer_number": layer_number,
            "original_index": idx
        })
    annotated.sort(key=lambda item: (item["layer_number"] is None, item["layer_number"] if item["layer_number"] is not None else item["original_index"]))
    names = [item["name"] for item in annotated]
    layer_numbers = [item["layer_number"] for item in annotated]
    
    samples = []
    images = []
    for seq_idx, (name, layer_num) in enumerate(zip(names, layer_numbers), start=1):
        data = zf.read(name)
        pil = Image.open(io.BytesIO(data)).convert("L")
        area, peri, hd = extract_geometry_from_pil(pil)
        input_row = {
            '材料黏度 (cps)': viscosity,
            '抬升高度(μm)': lift_height,
            '抬升速度(μm/s)': lift_speed,
            '等待時間(s)': wait_time,
            '下降速度((μm)/s)': down_speed,
            '面積(mm?)': area,
            '周長(mm)': peri,
            '水力直徑(mm)': hd
        }
        samples.append(input_row)
        images.append(pil)

    # predict
    model = load_model()
    probs = batch_predict(samples, model=model)
    # build response entries
    entries = []
    overlays = []
    for seq_idx, (p, pil, fname, s, layer_num) in enumerate(zip(probs, images, names, samples, layer_numbers), start=1):
        display_layer = layer_num if layer_num is not None else seq_idx
        overlay_b64 = None
        try:
            ov = flow_simulation_overlay_pil(pil, alpha=0.55)
            buf = io.BytesIO()
            ov.save(buf, format="PNG")
            overlay_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        except Exception:
            overlay_b64 = None
        entry = {
            "layer": display_layer,
            "sequence": seq_idx,
            "filename": fname,
            "prob": p,
            "top3_features": [],
            "overlay": overlay_b64
        }
        entries.append(entry)
    return {"results": entries}

class PredictSamplesRequest(BaseModel):
    samples: List[Dict[str, float]]

@app.post("/api/predict-samples")
def predict_samples(payload: PredictSamplesRequest):
    """
    Predict given JSON samples (list of feature dicts)
    """
    model = load_model()
    probs = batch_predict(payload.samples, model=model)
    return {"probs": probs}

class SuggestionRequest(BaseModel):
    layer: int
    params: Optional[Dict[str, Any]] = None

@app.post("/api/generate-suggestions")
def generate_suggestions(payload: SuggestionRequest):
    """
    returns suggested params (heuristic) and LLM suggestions
    """
    layer = payload.layer
    params = payload.params or {}
    # heuristic auto-tune suggestion
    sug = {}
    if params.get("等待時間(s)") is not None:
        sug["wait_time"] = round(params["等待時間(s)"] + 0.4, 3)
    if params.get("抬升速度(μm/s)") is not None:
        sug["lift_speed"] = max(50, int(params["抬升速度(μm/s)"] - 80))
    llm = get_llm_recommendation(params, [])  # top features not passed here
    return {"layer": layer, "suggested_params": sug, "llm_text": llm}

@app.get("/api/overlay/{layer_idx}")
def get_overlay_example(layer_idx: int):
    # in this prototype we don't persist overlays; synthesize demo overlay
    # just generate a blank sample for demonstration
    demo = Image.new("L", (256,256), color=255)
    ov = flow_simulation_overlay_pil(demo, alpha=0.55)
    buf = io.BytesIO()
    ov.save(buf, format="PNG")
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")

@app.get("/api/coverage-map")
def coverage_map():
    df = load_dataset()
    if df.empty:
        return {"points": [], "summary": {"total_samples": 0, "clusters": []}}
    feats = df[FEATURE_COLUMNS].copy()
    feats = feats.fillna(feats.mean())
    arr = feats.to_numpy(dtype=float)
    arr_norm = (arr - arr.mean(axis=0)) / (arr.std(axis=0) + 1e-6)
    if arr_norm.shape[0] == 1:
        coords = [[float(arr_norm[0][0]), 0.0]]
        explained = [1.0, 0.0]
    else:
        pca = PCA(n_components=2)
        coords = pca.fit_transform(arr_norm)
        explained = pca.explained_variance_ratio_.tolist()
    cluster_count = min(5, len(df))
    if cluster_count < 1:
        cluster_count = 1
    kmeans = KMeans(n_clusters=cluster_count, n_init=10, random_state=42)
    labels = kmeans.fit_predict(coords)
    label_series = df[LABEL_COLUMN] if LABEL_COLUMN in df.columns else pd.Series([0] * len(df))
    filename_series = df["filename"] if "filename" in df.columns else pd.Series([f"sample-{i+1}" for i in range(len(df))])
    points = []
    for idx, (x_val, y_val) in enumerate(coords):
        params = {col: float(feats.iloc[idx][col]) for col in FEATURE_COLUMNS}
        points.append({
            "id": int(idx),
            "layer": int(df["layer"].iloc[idx]) if "layer" in df.columns else idx + 1,
            "x": float(x_val),
            "y": float(y_val),
            "cluster": int(labels[idx]),
            "label": int(label_series.iloc[idx]) if not pd.isna(label_series.iloc[idx]) else 0,
            "filename": str(filename_series.iloc[idx]),
            "params": params
        })
    cluster_stats = []
    total_samples = len(df)
    threshold = max(3, int(total_samples * 0.15))
    for cluster_idx in range(cluster_count):
        mask = labels == cluster_idx
        count = int(mask.sum())
        fail_ratio = float(label_series[mask].mean()) if count else 0.0
        coverage = "dense" if count >= threshold else "sparse"
        cluster_stats.append({
            "cluster": int(cluster_idx),
            "count": count,
            "coverage": coverage,
            "fail_ratio": round(fail_ratio, 3)
        })
    sparse_clusters = [c["cluster"] for c in cluster_stats if c["coverage"] == "sparse"]
    summary = {
        "total_samples": total_samples,
        "explained_variance": explained,
        "clusters": cluster_stats,
        "sparse_clusters": sparse_clusters,
        "recommendation": "建議在稀疏群集收集更多樣本。" if sparse_clusters else "覆蓋狀態均衡。"
    }
    return {"points": points, "summary": summary}

@app.get("/api/active-learning")
def active_learning(limit: int = 5):
    df = load_dataset()
    if df.empty:
        return {"candidates": []}
    feats = df[FEATURE_COLUMNS].fillna(0)
    samples = feats.to_dict(orient="records")
    try:
        model = load_model()
        probs = batch_predict(samples, model=model)
    except Exception:
        probs = [0.5] * len(samples)
    uncertainties = compute_uncertainty(probs)
    if "cost" in df.columns:
        cost_series = df["cost"].fillna(1.0).tolist()
    else:
        cost_series = [round(random.uniform(0.6, 1.6), 3) for _ in range(len(samples))]
    strategies = ["uncertainty", "margin", "expected-change"]
    candidates = []
    for idx, (params, prob, uncert, cost) in enumerate(zip(samples, probs, uncertainties, cost_series)):
        expected_gain = float((uncert + 1e-6) / (float(cost) + 1e-6))
        candidates.append({
            "id": idx,
            "params": params,
            "prob": prob,
            "uncertainty": uncert,
            "cost": float(cost),
            "expected_gain": expected_gain,
            "strategy": random.choice(strategies)
        })
    ranked = sorted(candidates, key=lambda item: item["expected_gain"], reverse=True)[:limit]
    return {"candidates": ranked}

@app.post("/api/synthesize")
async def synthesize_layer(file: UploadFile = File(...), mode: str = Form("widen"), factor: float = Form(1.2)):
    if factor <= 0:
        raise HTTPException(status_code=400, detail="factor must be positive")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty image payload")
    pil = Image.open(io.BytesIO(data)).convert("L")
    patched = heuristic_patch_modify(pil, mode=mode, factor=factor)
    overlay = flow_simulation_overlay_pil(patched, alpha=0.55)
    buf = io.BytesIO()
    overlay.convert("RGB").save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("utf-8")
    suggested = {
        "wait_time_delta": round(0.2 * factor, 3),
        "lift_speed_delta": round((-60 if mode == "widen" else 40) * factor, 2),
        "mode": mode
    }
    summary = "已加強薄弱區域並估算參數調整。" if mode == "widen" else "已收斂尖銳邊並提供建議。"
    return {"image": encoded, "suggested_params": suggested, "factor": factor, "summary": summary}

class FeedbackEntry(BaseModel):
    model_id: str
    filename: Optional[str] = None
    layer: Optional[int] = None
    params: Optional[Dict[str, Any]] = None
    outcome: int
    operator: Optional[str] = None
    notes: Optional[str] = None

@app.post("/api/feedback")
def submit_feedback(entry: FeedbackEntry):
    ensure_dir(FEEDBACK_DIR)
    payload = entry.dict()
    payload["timestamp"] = datetime.utcnow().isoformat() + "Z"
    existing = []
    if os.path.exists(FEEDBACK_FILE):
        try:
            with open(FEEDBACK_FILE, "r", encoding="utf8") as f:
                existing = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            existing = []
    existing.append(payload)
    with open(FEEDBACK_FILE, "w", encoding="utf8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)
    return {"status": "logged", "total": len(existing)}

def _compute_ece(probs, labels, bins=10):
    if len(probs) == 0:
        return 0.0
    probs = pd.Series(probs).clip(1e-6, 1-1e-6).to_numpy()
    labels = pd.Series(labels).to_numpy()
    bin_edges = pd.cut(probs, bins, retbins=True)[1]
    bin_ids = pd.cut(probs, bin_edges, labels=False, include_lowest=True)
    total = len(probs)
    ece = 0.0
    for b in range(len(bin_edges) - 1):
        mask = bin_ids == b
        if mask.sum() == 0:
            continue
        avg_conf = probs[mask].mean()
        avg_acc = labels[mask].mean()
        ece += abs(avg_conf - avg_acc) * (mask.sum() / total)
    return float(round(ece, 4))

@app.get("/api/evaluation-metrics")
def evaluation_metrics():
    df = load_dataset()
    if df.empty or LABEL_COLUMN not in df.columns:
        return {"metrics": None, "detail": "Dataset is empty or missing labels."}
    feats = df[FEATURE_COLUMNS].fillna(0)
    labels = df[LABEL_COLUMN].fillna(0).astype(int).tolist()
    samples = feats.to_dict(orient="records")
    try:
        model = load_model()
        probs = batch_predict(samples, model=model)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to evaluate model: {exc}")
    preds = [1 if p >= 0.5 else 0 for p in probs]
    metrics = {}
    try:
        metrics["roc_auc"] = float(roc_auc_score(labels, probs))
    except ValueError:
        metrics["roc_auc"] = None
    try:
        metrics["avg_precision"] = float(average_precision_score(labels, probs))
    except ValueError:
        metrics["avg_precision"] = None
    metrics["accuracy"] = float(accuracy_score(labels, preds))
    metrics["f1"] = float(f1_score(labels, preds))
    metrics["brier"] = float(brier_score_loss(labels, probs))
    metrics["ece"] = _compute_ece(probs, labels)
    metrics["positive_rate"] = float(sum(labels) / len(labels))
    confusion = {
        "tp": int(sum(1 for y, p in zip(labels, preds) if y == 1 and p == 1)),
        "tn": int(sum(1 for y, p in zip(labels, preds) if y == 0 and p == 0)),
        "fp": int(sum(1 for y, p in zip(labels, preds) if y == 0 and p == 1)),
        "fn": int(sum(1 for y, p in zip(labels, preds) if y == 1 and p == 0))
    }
    return {"metrics": metrics, "confusion": confusion, "total": len(labels)}
