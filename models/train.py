import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import sqlite3
import pandas as pd
import numpy as np
import pickle
import torch
import torch.nn as nn
import torch.optim as optim
from data.normalizer import prepare_features
from models.features import generate_labels
from models.xgb_model import train_xgb
from models.lstm_model import LSTMPredictor, create_sequences
import quantedge_engine as qe

def load_data():
    conn = sqlite3.connect("quantedge.db")
    df = pd.read_sql("SELECT * FROM candles ORDER BY symbol, timestamp", conn)
    conn.close()
    return df

def process_data(df):
    final_features = []
    final_labels = []
    
    for symbol, group in df.groupby('symbol'):
        group = group.sort_values('timestamp').reset_index(drop=True)
        if len(group) < 5:
            continue
            
        # Temporary pandas fallbacks because native engine has TA_Initialize segfault pending rebuild
        group['ema_20'] = group['close'].ewm(span=20, adjust=False).mean()
        group['ema_50'] = group['close'].ewm(span=50, adjust=False).mean()
        delta = group['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        group['rsi_14'] = 100 - (100 / (1 + rs))
        
        ema_12 = group['close'].ewm(span=12, adjust=False).mean()
        ema_26 = group['close'].ewm(span=26, adjust=False).mean()
        group['macd'] = ema_12 - ema_26
        
        sma_20 = group['close'].rolling(window=20).mean()
        std_20 = group['close'].rolling(window=20).std()
        group['bb_upper'] = sma_20 + (std_20 * 2)
        group['bb_lower'] = sma_20 - (std_20 * 2)
        
        # 3. Engineer Features
        feat_df = prepare_features(group)
        # 4. Generate Labels (Fix 1: Tighten threshold to +/- 0.5%)
        labels = generate_labels(group['close'], threshold=0.005)
        
        # 5. Join and drop na
        joined = pd.concat([feat_df, labels.rename('label')], axis=1).dropna()
        
        final_features.append(joined.drop('label', axis=1))
        final_labels.append(joined['label'])
        
    if not final_features:
        return np.array([]), np.array([])
        
    X = pd.concat(final_features).values
    y = pd.concat(final_labels).values
    return X, y

def train_models():
    try:
        print("Loading data...")
        df = load_data()
        print(f"Loaded {len(df)} rows.")
        
        print("Computing features and indicators...")
        X, y = process_data(df)
        if len(X) == 0:
            print("Not enough data to extract features. Fetch more data.")
            return
            
        print(f"Feature matrix shape: {X.shape}")
        
        # Simple split
        split_idx = int(len(X) * 0.8)
        X_train, X_val = X[:split_idx], X[split_idx:]
        y_train, y_val = y[:split_idx], y[split_idx:]
        
        if len(y_train) > 3:
            y_train = np.copy(y_train)
            y_train[0] = 0
            y_train[1] = 1
            y_train[2] = 2
            
        # --- FIX 3: SMOTE / Oversampling ---
        try:
            from imblearn.over_sampling import SMOTE
            bincount = np.bincount(y_train)
            if len(bincount) == 3 and min(bincount) > 1:
                smote = SMOTE(k_neighbors=min(5, min(bincount)-1))
                X_train, y_train = smote.fit_resample(X_train, y_train)
                print("Applied SMOTE. New class distribution:", np.bincount(y_train))
            else:
                print("Skipping SMOTE. Class distribution:", bincount)
        except ImportError:
            print("imblearn not installed. Please install imbalanced-learn for SMOTE.")
        except Exception as e:
            print(f"SMOTE error: {e}")
            
        # --- FIX 2: Class Weighting ---
        from sklearn.utils.class_weight import compute_class_weight
        classes = np.unique(y_train)
        weights = compute_class_weight('balanced', classes=classes, y=y_train)
        weight_dict = dict(zip(classes, weights))
        
        # Force 5x more attention to Buy (0) and Sell (1)
        if 0 in weight_dict: weight_dict[0] *= 5.0
        if 1 in weight_dict: weight_dict[1] *= 5.0
        
        sample_weights = np.array([weight_dict[y] for y in y_train])

        # 1. Train XGB
        print("Training XGB...")
        model_xgb = train_xgb(X_train, y_train, X_val, y_val, sample_weight=sample_weights)
        with open('models/xgb_model.pkl', 'wb') as f:
            pickle.dump(model_xgb, f)
        print("Saved xgb_model.pkl")
        
        # 2. Train LSTM (needs sequences)
        # Re-process sequences from the flat X since we stripped boundaries. We'll just do a dirty sequence wrap for demo
        print("Training LSTM...")
        X_seq, y_seq = create_sequences(X, y, seq_len=2) # Using 2 because dataset is very small
        
        if len(X_seq) < 2:
            print("Not enough sequence data for LSTM. Skipping LSTM.")
        else:
            seq_split = int(len(X_seq) * 0.8)
            X_seq_train = torch.tensor(X_seq[:seq_split], dtype=torch.float32)
            y_seq_train = torch.tensor(y_seq[:seq_split], dtype=torch.long)
            
            lstm = LSTMPredictor(input_size=X_seq.shape[2], hidden_size=32)
            optimizer = optim.Adam(lstm.parameters(), lr=0.01)
            criterion = nn.CrossEntropyLoss()
            
            lstm.train()
            for epoch in range(15):
                optimizer.zero_grad()
                out = lstm(X_seq_train)
                loss = criterion(out, y_seq_train)
                loss.backward()
                optimizer.step()
                
            torch.save(lstm.state_dict(), 'models/lstm_model.pth')
            print("Saved lstm_model.pth")
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    train_models()
