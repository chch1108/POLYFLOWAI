import numpy as np

def rank_acquisition(candidates, probs, costs=None):
    """
    candidates: list of dict (meta)
    probs: model failure probs (higher means more uncertain/valuable)
    costs: optional list of cost floats
    returns ranked list of candidates indices by score = uncertainty/cost
    """
    if costs is None:
        costs = [1.0]*len(candidates)
    # use score = entropy(probs) / cost as simple proxy
    from uncertainty import entropy
    scores = []
    for p,c in zip(probs, costs):
        s = entropy(p) / (c + 1e-6)
        scores.append(s)
    order = np.argsort(scores)[::-1]  # descending
    ranked = [candidates[int(i)] for i in order]
    return ranked
