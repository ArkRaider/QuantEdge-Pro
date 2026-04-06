import numpy as np

class EnsembleVoter:
    def __init__(self, models: list, weights: list[float]):
        assert abs(sum(weights) - 1.0) < 1e-6
        self.models  = models
        self.weights = weights

    def predict(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        weighted_probs = np.zeros((len(X), 3))
        for model, weight in zip(self.models, self.weights):
            weighted_probs += weight * model.predict_proba(X)
        predictions = np.argmax(weighted_probs, axis=1)
        confidence  = np.max(weighted_probs, axis=1)
        return predictions, confidence
