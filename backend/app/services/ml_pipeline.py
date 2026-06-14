import os
import pickle
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer

class MLPipelineService:
    def __init__(self):
        self.models_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
        self.vectorizer = None
        self.quality_model = None
        self.gap_model = None
        self.risk_model = None
        self.metrics = {}
        
        # Load models if they exist
        self.load_models()

    def load_models(self):
        try:
            vectorizer_path = os.path.join(self.models_dir, "vectorizer.pkl")
            quality_path = os.path.join(self.models_dir, "quality_model.pkl")
            gap_path = os.path.join(self.models_dir, "gap_model.pkl")
            risk_path = os.path.join(self.models_dir, "risk_model.pkl")
            metrics_path = os.path.join(self.models_dir, "metrics.json")

            if os.path.exists(vectorizer_path):
                with open(vectorizer_path, 'rb') as f:
                    self.vectorizer = pickle.load(f)
            if os.path.exists(quality_path):
                with open(quality_path, 'rb') as f:
                    self.quality_model = pickle.load(f)
            if os.path.exists(gap_path):
                with open(gap_path, 'rb') as f:
                    self.gap_model = pickle.load(f)
            if os.path.exists(risk_path):
                with open(risk_path, 'rb') as f:
                    self.risk_model = pickle.load(f)
            if os.path.exists(metrics_path):
                import json
                with open(metrics_path, 'r') as f:
                    self.metrics = json.load(f)
        except Exception as e:
            print(f"Warning: Models could not be loaded ({e}). Run train_models.py to create them.")

    def extract_features(self, text: str, entities: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, float]]:
        """
        Engineers features from transcript text and extracted entities.
        Returns:
          - feature_vector (numpy array)
          - feature_dict (dictionary of named features for SHAP explainability)
        """
        # Text statistics
        char_count = len(text)
        word_count = len(text.split())
        num_symptoms = len(entities.get("symptom", []))
        num_diseases = len(entities.get("disease", []))
        num_medications = len(entities.get("medication", []))
        
        has_duration = 1 if entities.get("duration") else 0
        has_severity = 1 if entities.get("severity") else 0
        has_radiation = 1 if entities.get("radiation") else 0
        has_history = 1 if entities.get("family_history") or entities.get("medical_history") else 0

        features = {
            "char_count": char_count,
            "word_count": word_count,
            "num_symptoms": num_symptoms,
            "num_diseases": num_diseases,
            "num_medications": num_medications,
            "has_duration": has_duration,
            "has_severity": has_severity,
            "has_radiation": has_radiation,
            "has_history": has_history,
        }

        # TF-IDF vectorization
        tfidf_feats = np.zeros(20) # Fallback dimension if vectorizer is not trained
        if self.vectorizer is not None:
            tfidf_sparse = self.vectorizer.transform([text])
            tfidf_feats = tfidf_sparse.toarray()[0]
            for idx, val in enumerate(tfidf_feats):
                features[f"tfidf_{idx}"] = val
        else:
            for idx in range(20):
                features[f"tfidf_{idx}"] = 0.0

        # Create sorted features array to keep alignment stable
        sorted_keys = sorted(features.keys())
        feat_vector = np.array([features[k] for k in sorted_keys]).reshape(1, -1)
        
        return feat_vector, features

    def predict_quality(self, text: str, entities: Dict[str, Any], rule_quality: int) -> Tuple[float, str]:
        """
        Predicts documentation quality score (0-100) and category.
        """
        if self.quality_model is None:
            # Fallback to rules if ML model not trained
            category = "Good" if rule_quality > 70 else "Average" if rule_quality > 40 else "Poor"
            return float(rule_quality), category

        try:
            feat_vector, _ = self.extract_features(text, entities)
            pred_score = self.quality_model.predict(feat_vector)[0]
            pred_score = max(0.0, min(100.0, float(pred_score)))
            
            if pred_score <= 40:
                category = "Poor"
            elif pred_score <= 70:
                category = "Average"
            else:
                category = "Good"
                
            return round(pred_score, 1), category
        except Exception as e:
            print(f"Quality model prediction failed: {e}")
            category = "Good" if rule_quality > 70 else "Average" if rule_quality > 40 else "Poor"
            return float(rule_quality), category

    def predict_gaps(self, text: str, entities: Dict[str, Any], rule_gaps: Dict[str, int]) -> Dict[str, Any]:
        """
        Predicts which clinical fields are missing, with confidence scores.
        """
        all_possible_fields = [
            "duration", "severity", "radiation", "associated_symptoms", "trigger_factors", 
            "medical_history", "temperature", "travel_history", "medication_history", 
            "frequency", "smoking_history", "family_history", "symptom", "medications"
        ]

        if self.gap_model is None:
            # Fallback to rule-based gaps with dummy confidence
            predictions = {}
            for field in all_possible_fields:
                flag_key = f"{field}_missing"
                is_missing = rule_gaps.get(flag_key, 0)
                predictions[flag_key] = {
                    "is_missing": int(is_missing),
                    "confidence": 0.95 if is_missing else 0.05
                }
            return predictions

        try:
            feat_vector, _ = self.extract_features(text, entities)
            
            # Multi-output classifier returns a list/array of predictions
            preds = self.gap_model.predict(feat_vector) # Binary 0/1 array of shape (1, num_classes)
            
            # Predict probabilities if available
            try:
                probs = self.gap_model.predict_proba(feat_vector)
            except:
                probs = None
                
            predictions = {}
            for idx, field in enumerate(all_possible_fields):
                flag_key = f"{field}_missing"
                
                # If model multi-output class is trained, extract prediction
                # If output indices match, use them
                if idx < preds.shape[1]:
                    is_missing = int(preds[0, idx])
                    # If probs is list of arrays (standard for MultiOutputClassifier)
                    if probs is not None and len(probs) > idx:
                        # prob shape is usually (1, 2) representing [prob_0, prob_1]
                        conf = float(probs[idx][0][1])
                    else:
                        conf = 0.9 if is_missing else 0.1
                else:
                    is_missing = rule_gaps.get(flag_key, 0)
                    conf = 0.95 if is_missing else 0.05
                
                predictions[flag_key] = {
                    "is_missing": is_missing,
                    "confidence": round(conf, 2)
                }
            return predictions
        except Exception as e:
            print(f"Gap detection model prediction failed: {e}")
            predictions = {}
            for field in all_possible_fields:
                flag_key = f"{field}_missing"
                is_missing = rule_gaps.get(flag_key, 0)
                predictions[flag_key] = {
                    "is_missing": int(is_missing),
                    "confidence": 0.95 if is_missing else 0.05
                }
            return predictions

    def predict_risk(self, text: str, entities: Dict[str, Any], rule_risk: str, rule_prob: float) -> Dict[str, Any]:
        """
        Predicts documentation-related diagnostic risk.
        Classes: Low Risk (0), Moderate Risk (1), High Risk (2)
        """
        class_mapping = {0: "Low", 1: "Moderate", 2: "High"}
        
        if self.risk_model is None:
            return {
                "risk_level": rule_risk,
                "probability": rule_prob
            }

        try:
            feat_vector, _ = self.extract_features(text, entities)
            
            pred_class = int(self.risk_model.predict(feat_vector)[0])
            pred_level = class_mapping.get(pred_class, "Moderate")
            
            try:
                pred_probs = self.risk_model.predict_proba(feat_vector)[0]
                prob = float(pred_probs[pred_class])
            except:
                prob = rule_prob
                
            return {
                "risk_level": pred_level,
                "probability": round(prob, 2)
            }
        except Exception as e:
            print(f"Risk model prediction failed: {e}")
            return {
                "risk_level": rule_risk,
                "probability": rule_prob
            }

ml_pipeline = MLPipelineService()
