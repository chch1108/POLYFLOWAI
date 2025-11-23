from models import load_model, predict_proba_single, FEATURE_COLUMNS
import pandas as pd

def batch_predict(samples_list, model=None):
    """
    samples_list: list of dicts containing FEATURE_COLUMNS
    returns: list of probs
    """
    if model is None:
        model = load_model()
    probs = []
    for s in samples_list:
        p = predict_proba_single(s, model=model)
        probs.append(p)
    return probs
