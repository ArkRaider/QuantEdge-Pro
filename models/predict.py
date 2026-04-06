import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import pickle
import torch
import numpy as np
import pandas as pd
from models.xgb_model import train_xgb
from models.lstm_model import LSTMPredictor
from models.ensemble import EnsembleVoter
import quantedge_engine as qe

class PyTorchWrapper:
    def __init__(self, model_path, input_size):
        self.model = LSTMPredictor(input_size=input_size, hidden_size=32)
        try:
            self.model.load_state_dict(torch.load(model_path, weights_only=True))
        except:
            pass
        self.model.eval()

    def predict_proba(self, X):
        if len(X.shape) == 2:
            # Fake sequence for 2D inputs
            X = np.expand_dims(X, axis=1)
        with torch.no_grad():
            t = torch.tensor(X, dtype=torch.float32)
            out = self.model(t).numpy()
        return out

class XGBWrapper:
    def __init__(self, model_path):
        try:
            with open(model_path, 'rb') as f:
                self.model = pickle.load(f)
        except:
            self.model = None

    def predict_proba(self, X):
        if self.model:
            return self.model.predict_proba(X)
        return np.ones((len(X), 3)) / 3.0

_voter = None
def init_ensemble(input_size=13):
    global _voter
    if _voter is None:
        xgb_w = XGBWrapper('models/xgb_model.pkl')
        lstm_w = PyTorchWrapper('models/lstm_model.pth', input_size)
        _voter = EnsembleVoter([xgb_w, lstm_w], [0.6, 0.4])
    return _voter

def predict_future_prices(last_price, latest_features):
    """
    Returns (List of 5 future prices, Confidence Margin Size, Signal String)
    Takes latest_features (1D array)
    """
    voter = init_ensemble(len(latest_features))
    X = np.array([latest_features])
    predictions, confidence = voter.predict(X)
    
    label = predictions[0]
    conf = confidence[0]
    
    # 0=BUY, 1=SELL, 2=HOLD
    if label == 0:
        signal = "BUY"
        slope = 0.005 # +0.5% per tick
    elif label == 1:
        signal = "SELL"
        slope = -0.005
    else:
        signal = "HOLD"
        slope = 0.00

    future_prices = []
    base = last_price
    for i in range(5):
        base = base * (1 + slope)
        future_prices.append(base)
        
    error_margin = last_price * (1.0 - conf) * 0.02 # margin scales inversely with confidence
    
    return future_prices, error_margin, signal, conf
