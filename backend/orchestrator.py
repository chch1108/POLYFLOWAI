# simple orchestration wrappers to combine agents
from predictor import batch_predict
from uncertainty import compute_uncertainty
from acquisition import rank_acquisition

def analyze_batch(samples, model=None, costs=None, candidates_meta=None):
    """
    samples: list of dicts (feature vectors)
    candidates_meta: list of meta dict for acquisition ranking
    returns dict with probs, uncertainty, ranked suggestions
    """
    probs = batch_predict(samples, model=model)
    uncert = compute_uncertainty(probs)
    ranked = rank_acquisition(candidates_meta or samples, probs, costs)
    return {"probs":probs, "uncertainty":uncert, "ranked":ranked}
