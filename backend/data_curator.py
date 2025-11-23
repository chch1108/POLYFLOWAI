import pandas as pd
import os
from PIL import Image
import io
import cv2
import numpy as np
from utils import ensure_dir

DATA_CSV = "data.csv"

def load_dataset():
    """
    Load the CSV dataset. Returns DataFrame.
    The CSV you provided has columns (Chinese); use label column name below.
    """
    df = pd.read_csv(os.path.join(os.getcwd(), DATA_CSV))
    return df

def extract_geometry_from_pil(pil_img):
    arr = np.array(pil_img.convert("L"))
    _, binary = cv2.threshold(arr, 127, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return 0.0, 0.0, 0.0
    cnt = max(contours, key=cv2.contourArea)
    area = float(cv2.contourArea(cnt))
    peri = float(cv2.arcLength(cnt, True))
    hydraulic = float((4.0 * area / peri) if peri > 0 else 0.0)
    return area, peri, hydraulic

def save_model_artifact(model, fname="dlp_reflow_model.joblib"):
    from joblib import dump
    ensure_dir("model_artifacts")
    path = os.path.join("model_artifacts", fname)
    dump(model, path)
    return path
