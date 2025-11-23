import os
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from data_curator import load_dataset, save_model_artifact

MODEL_PATH = os.path.join("model_artifacts", "dlp_reflow_model.joblib")
FEATURE_COLUMNS = [
    '材料黏度 (cps)',
    '抬升高度(μm)',
    '抬升速度(μm/s)',
    '等待時間(s)',
    '下降速度((μm)/s)',
    '面積(mm?)',
    '周長(mm)',
    '水力直徑(mm)'
]
LABEL_COLUMN = '回流（完全是0不完全是1）'

def train_and_save():
    df = load_dataset()
    if LABEL_COLUMN not in df.columns:
        raise ValueError(f"Label column {LABEL_COLUMN} not found in data.csv")
    X = df[FEATURE_COLUMNS].copy()
    y = df[LABEL_COLUMN].copy().astype(int)
    rf = RandomForestClassifier(n_estimators=300, random_state=42)
    rf.fit(X, y)
    save_model_artifact(rf, os.path.basename(MODEL_PATH))
    return rf

def load_model(path=None):
    p = path or MODEL_PATH
    if not os.path.exists(p):
        raise FileNotFoundError(f"Model not found: {p}")
    model = joblib.load(p)
    return model

def predict_proba_single(input_dict, model=None, path=None):
    if model is None:
        model = load_model(path)
    # build DataFrame row with FEATURE_COLUMNS
    X = pd.DataFrame([{k: input_dict.get(k, 0.0) for k in FEATURE_COLUMNS}])
    if hasattr(model, "predict_proba"):
        probs = model.predict_proba(X)[:,1]
        return float(probs[0])
    elif hasattr(model, "decision_function"):
        score = model.decision_function(X)
        # sigmoid
        p = 1.0/(1.0+np.exp(-score[0]))
        return float(p)
    else:
        pred = model.predict(X)[0]
        return float(pred)
