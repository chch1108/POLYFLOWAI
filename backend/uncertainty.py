import numpy as np

def entropy(p):
    p = np.clip(p, 1e-6, 1-1e-6)
    return -(p*np.log(p) + (1-p)*np.log(1-p))

def compute_uncertainty(probs):
    # use entropy as uncertainty measure
    import numpy as np
    return [float(entropy(p)) for p in probs]
