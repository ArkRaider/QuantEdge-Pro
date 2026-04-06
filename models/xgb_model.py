import xgboost as xgb
from sklearn.metrics import classification_report
import numpy as np

def train_xgb(X_train: np.ndarray, y_train: np.ndarray,
              X_val: np.ndarray, y_val: np.ndarray,
              sample_weight: np.ndarray = None) -> xgb.XGBClassifier:
    model = xgb.XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        objective='multi:softprob',
        num_class=3,
        eval_metric='mlogloss',
        early_stopping_rounds=20,
        tree_method='hist',
        device='cpu',
    )
    model.fit(X_train, y_train,
              eval_set=[(X_val, y_val)],
              sample_weight=sample_weight,
              verbose=False)
    try:
        print(classification_report(y_val, model.predict(X_val)))
    except:
        pass
    return model
