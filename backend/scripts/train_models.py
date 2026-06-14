import os
import sys
import json
import pickle
import pandas as pd
import numpy as np
from typing import Dict, List, Any

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.multioutput import MultiOutputClassifier
from sklearn.metrics import mean_absolute_error, accuracy_score, precision_score, recall_score, F1_score, roc_auc_score
import xgboost as xgb
import lightgbm as lgb

# Add backend directory to sys.path so we can import services
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.services.nlp_engine import nlp_engine
from app.services.ml_pipeline import MLPipelineService

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
DATASET_PATH = os.path.join(DATA_DIR, "preprocessed_dataset.csv")

def evaluate_regression(y_true, y_pred) -> Dict[str, float]:
    mae = mean_absolute_error(y_true, y_pred)
    # Simple F1-like threshold score: fraction of predictions within 10 points
    accuracy_within_margin = np.mean(np.abs(y_true - y_pred) <= 10.0)
    return {
        "mae": float(mae),
        "f1_surrogate": float(accuracy_within_margin)
    }

def evaluate_classification(y_true, y_pred, y_prob=None, average='weighted') -> Dict[str, float]:
    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, average=average, zero_division=0)
    rec = recall_score(y_true, y_pred, average=average, zero_division=0)
    f1 = F1_score(y_true, y_pred, average=average, zero_division=0)
    
    metrics = {
        "accuracy": float(acc),
        "precision": float(prec),
        "recall": float(rec),
        "f1_score": float(f1)
    }
    
    if y_prob is not None:
        try:
            # Handle multi-class ROC-AUC
            if len(np.unique(y_true)) > 2:
                auc = roc_auc_score(y_true, y_prob, multi_class='ovr', average=average)
            else:
                auc = roc_auc_score(y_true, y_prob[:, 1])
            metrics["roc_auc"] = float(auc)
        except Exception as e:
            print(f"ROC-AUC calculation failed: {e}")
            metrics["roc_auc"] = 0.5
            
    return metrics

def main():
    os.makedirs(MODELS_DIR, exist_ok=True)
    
    if not os.path.exists(DATASET_PATH):
        print(f"Dataset not found at {DATASET_PATH}. Please run download_datasets.py first.")
        sys.exit(1)

    df = pd.read_csv(DATASET_PATH)
    print(f"Loaded dataset containing {len(df)} records.")

    # 1. Fit Vectorizer on transcript text
    print("Fitting TF-IDF Vectorizer...")
    vectorizer = TfidfVectorizer(max_features=20, stop_words='english')
    vectorizer.fit(df['text'])
    
    # Save vectorizer
    with open(os.path.join(MODELS_DIR, "vectorizer.pkl"), 'wb') as f:
        pickle.dump(vectorizer, f)
    print("Saved TF-IDF Vectorizer.")

    # 2. Feature Extraction
    print("Extracting features for training...")
    X_list = []
    
    # Initialize service to use its feature extraction logic
    pipeline_service = MLPipelineService()
    pipeline_service.vectorizer = vectorizer
    
    for idx, row in df.iterrows():
        entities = nlp_engine.extract_entities(row['text'])
        feat_vector, _ = pipeline_service.extract_features(row['text'], entities)
        X_list.append(feat_vector[0])
        
    X = np.array(X_list)
    print(f"Feature matrix shape: {X.shape}")

    # Set up performance comparison metrics registry
    metrics_report = {
        "quality_model": {},
        "gap_model": {},
        "risk_model": {}
    }

    # ----------------------------------------------------
    # MODEL 1: Transcript Quality Regressor
    # ----------------------------------------------------
    print("\n--- Training Model 1: Transcript Quality Regressor ---")
    y_quality = df['quality_score'].values
    X_train, X_test, y_train, y_test = train_test_split(X, y_quality, test_size=0.2, random_state=42)

    # 1. Random Forest
    rf_reg = RandomForestRegressor(n_estimators=100, random_state=42)
    rf_reg.fit(X_train, y_train)
    rf_preds = rf_reg.predict(X_test)
    rf_quality_metrics = evaluate_regression(y_test, rf_preds)
    metrics_report["quality_model"]["RandomForest"] = rf_quality_metrics
    print(f"Random Forest MAE: {rf_quality_metrics['mae']:.2f}")

    # 2. XGBoost
    xgb_reg = xgb.XGBRegressor(n_estimators=100, max_depth=4, learning_rate=0.05, random_state=42)
    xgb_reg.fit(X_train, y_train)
    xgb_preds = xgb_reg.predict(X_test)
    xgb_quality_metrics = evaluate_regression(y_test, xgb_preds)
    metrics_report["quality_model"]["XGBoost"] = xgb_quality_metrics
    print(f"XGBoost MAE: {xgb_quality_metrics['mae']:.2f}")

    # 3. LightGBM
    lgb_reg = lgb.LGBMRegressor(n_estimators=100, max_depth=4, learning_rate=0.05, random_state=42, verbose=-1)
    lgb_reg.fit(X_train, y_train)
    lgb_preds = lgb_reg.predict(X_test)
    lgb_quality_metrics = evaluate_regression(y_test, lgb_preds)
    metrics_report["quality_model"]["LightGBM"] = lgb_quality_metrics
    print(f"LightGBM MAE: {lgb_quality_metrics['mae']:.2f}")

    # Save best quality model (default to Random Forest / XGBoost depending on MAE)
    best_quality_algo = min(
        [("RandomForest", rf_reg, rf_quality_metrics["mae"]), 
         ("XGBoost", xgb_reg, xgb_quality_metrics["mae"]), 
         ("LightGBM", lgb_reg, lgb_quality_metrics["mae"])],
        key=lambda x: x[2]
    )
    print(f"Best Quality Model: {best_quality_algo[0]} with MAE={best_quality_algo[2]:.2f}")
    with open(os.path.join(MODELS_DIR, "quality_model.pkl"), 'wb') as f:
        pickle.dump(best_quality_algo[1], f)

    # ----------------------------------------------------
    # MODEL 2: Clinical Information Gap Multi-label Classifier
    # ----------------------------------------------------
    print("\n--- Training Model 2: Clinical Information Gap Classifier ---")
    all_possible_fields = [
        "duration", "severity", "radiation", "associated_symptoms", "trigger_factors", 
        "medical_history", "temperature", "travel_history", "medication_history", 
        "frequency", "smoking_history", "family_history", "symptom", "medications"
    ]
    missing_cols = [f"{field}_missing" for field in all_possible_fields]
    y_gaps = df[missing_cols].values
    
    X_train_g, X_test_g, y_train_g, y_test_g = train_test_split(X, y_gaps, test_size=0.2, random_state=42)

    # 1. MultiOutput Random Forest
    rf_clf_g = MultiOutputClassifier(RandomForestClassifier(n_estimators=100, random_state=42))
    rf_clf_g.fit(X_train_g, y_train_g)
    rf_g_preds = rf_clf_g.predict(X_test_g)
    
    # Calculate macro F1-score across all labels
    f1s = []
    precs = []
    recs = []
    for idx in range(y_test_g.shape[1]):
        f1s.append(F1_score(y_test_g[:, idx], rf_g_preds[:, idx], zero_division=0))
        precs.append(precision_score(y_test_g[:, idx], rf_g_preds[:, idx], zero_division=0))
        recs.append(recall_score(y_test_g[:, idx], rf_g_preds[:, idx], zero_division=0))
        
    metrics_report["gap_model"]["RandomForest"] = {
        "precision": float(np.mean(precs)),
        "recall": float(np.mean(recs)),
        "f1_score": float(np.mean(f1s))
    }
    print(f"Random Forest Gap Classifier F1: {np.mean(f1s):.2f}")

    # 2. MultiOutput XGBoost
    xgb_clf_g = MultiOutputClassifier(xgb.XGBClassifier(n_estimators=100, max_depth=4, random_state=42))
    xgb_clf_g.fit(X_train_g, y_train_g)
    xgb_g_preds = xgb_clf_g.predict(X_test_g)
    
    f1s_xgb = []
    precs_xgb = []
    recs_xgb = []
    for idx in range(y_test_g.shape[1]):
        f1s_xgb.append(F1_score(y_test_g[:, idx], xgb_g_preds[:, idx], zero_division=0))
        precs_xgb.append(precision_score(y_test_g[:, idx], xgb_g_preds[:, idx], zero_division=0))
        recs_xgb.append(recall_score(y_test_g[:, idx], xgb_g_preds[:, idx], zero_division=0))
        
    metrics_report["gap_model"]["XGBoost"] = {
        "precision": float(np.mean(precs_xgb)),
        "recall": float(np.mean(recs_xgb)),
        "f1_score": float(np.mean(f1s_xgb))
    }
    print(f"XGBoost Gap Classifier F1: {np.mean(f1s_xgb):.2f}")

    # Save best gap model (XGBoost / RF depending on F1)
    best_gap_algo = max(
        [("RandomForest", rf_clf_g, np.mean(f1s)), 
         ("XGBoost", xgb_clf_g, np.mean(f1s_xgb))],
        key=lambda x: x[2]
    )
    print(f"Best Gap Model: {best_gap_algo[0]} with F1={best_gap_algo[2]:.2f}")
    with open(os.path.join(MODELS_DIR, "gap_model.pkl"), 'wb') as f:
        pickle.dump(best_gap_algo[1], f)


    # ----------------------------------------------------
    # MODEL 3: Diagnostic Risk Predictor
    # ----------------------------------------------------
    print("\n--- Training Model 3: Diagnostic Risk Predictor ---")
    risk_mapping = {"Low": 0, "Moderate": 1, "High": 2}
    y_risk = df['risk_level'].map(risk_mapping).values
    
    # Handle classes if class balance is off
    X_train_r, X_test_r, y_train_r, y_test_r = train_test_split(X, y_risk, test_size=0.2, random_state=42)

    # 1. Random Forest Classifier
    rf_clf_r = RandomForestClassifier(n_estimators=100, max_depth=6, random_state=42)
    rf_clf_r.fit(X_train_r, y_train_r)
    rf_r_preds = rf_clf_r.predict(X_test_r)
    rf_r_probs = rf_clf_r.predict_proba(X_test_r)
    
    rf_risk_metrics = evaluate_classification(y_test_r, rf_r_preds, rf_r_probs)
    metrics_report["risk_model"]["RandomForest"] = rf_risk_metrics
    print(f"Random Forest Risk Accuracy: {rf_risk_metrics['accuracy']:.2f}, F1: {rf_risk_metrics['f1_score']:.2f}")

    # 2. XGBoost Classifier
    xgb_clf_r = xgb.XGBClassifier(n_estimators=100, max_depth=5, learning_rate=0.05, random_state=42)
    xgb_clf_r.fit(X_train_r, y_train_r)
    xgb_r_preds = xgb_clf_r.predict(X_test_r)
    xgb_r_probs = xgb_clf_r.predict_proba(X_test_r)
    
    xgb_risk_metrics = evaluate_classification(y_test_r, xgb_r_preds, xgb_r_probs)
    metrics_report["risk_model"]["XGBoost"] = xgb_risk_metrics
    print(f"XGBoost Risk Accuracy: {xgb_risk_metrics['accuracy']:.2f}, F1: {xgb_risk_metrics['f1_score']:.2f}")

    # Save best risk model (XGBoost / RF depending on F1)
    best_risk_algo = max(
        [("RandomForest", rf_clf_r, rf_risk_metrics["f1_score"]), 
         ("XGBoost", xgb_clf_r, xgb_risk_metrics["f1_score"])],
        key=lambda x: x[2]
    )
    print(f"Best Risk Model: {best_risk_algo[0]} with F1={best_risk_algo[2]:.2f}")
    with open(os.path.join(MODELS_DIR, "risk_model.pkl"), 'wb') as f:
        pickle.dump(best_risk_algo[1], f)

    # Save metrics report JSON
    with open(os.path.join(MODELS_DIR, "metrics.json"), 'w') as f:
        json.dump(metrics_report, f, indent=2)
    print("\nTraining complete! Serialized metrics registry report.")

if __name__ == "__main__":
    main()
