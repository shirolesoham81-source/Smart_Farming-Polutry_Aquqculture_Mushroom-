"""
Training Script: Freshwater Fishpond Multiclass Degradation Classifier
Target: Multiclass Water Degradation (Normal, Caution, Warning, Severe)
Dataset: Zenodo 19210095 (2,153 rows)
"""
import os
import json
import joblib
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    balanced_accuracy_score,
)

from ai.preprocessing.aquaculture_preprocessor import load_and_preprocess_fishpond_data


def train():
    print("Loading Zenodo Fishpond 2153 dataset...")
    X, y, meta = load_and_preprocess_fishpond_data()
    print(f"Loaded {len(X)} rows with features: {meta['features']}")

    # 80/20 train/test split with stratification
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    # 1. Baseline: DummyClassifier (stratified)
    dummy = DummyClassifier(strategy="stratified", random_state=42)
    dummy.fit(X_train, y_train)
    dummy_pred = dummy.predict(X_test)
    dummy_bal_acc = balanced_accuracy_score(y_test, dummy_pred)

    # 2. Production Model: RandomForest Pipeline
    rf_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=4,
            random_state=42,
        )),
    ])
    rf_pipeline.fit(X_train, y_train)
    rf_pred = rf_pipeline.predict(X_test)

    rf_bal_acc = balanced_accuracy_score(y_test, rf_pred)
    conf_matrix = confusion_matrix(y_test, rf_pred, labels=["Normal", "Caution", "Warning", "Severe"]).tolist()
    class_report = classification_report(y_test, rf_pred, output_dict=True)

    feat_importances = dict(zip(
        meta["features"],
        [round(float(v), 4) for v in rf_pipeline.named_steps["classifier"].feature_importances_],
    ))

    eval_report = {
        "model_id": "aqua_fishpond_degradation",
        "version": "1.0.0",
        "domain": "aquaculture",
        "species": "freshwater_fishpond_multispecies",
        "dataset": meta["dataset_name"],
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "features": meta["features"],
        "feature_importances": feat_importances,
        "classes": ["Normal", "Caution", "Warning", "Severe"],
        "metrics": {
            "balanced_accuracy": round(float(rf_bal_acc), 4),
            "confusion_matrix": conf_matrix,
            "classification_report": class_report,
        },
        "baseline_comparison": {
            "dummy_stratified": {
                "balanced_accuracy": round(float(dummy_bal_acc), 4),
            },
        },
    }

    os.makedirs("ai/models", exist_ok=True)
    os.makedirs("ai/evaluation", exist_ok=True)

    model_path = "ai/models/aqua_fishpond_degradation.joblib"
    joblib.dump(rf_pipeline, model_path)

    eval_path = "ai/evaluation/aqua_fishpond_degradation_eval.json"
    with open(eval_path, "w") as f:
        json.dump(eval_report, f, indent=2)

    print(f"Model saved to {model_path}")
    print(f"Evaluation report saved to {eval_path}")
    print(f"Balanced Accuracy: {rf_bal_acc:.4f} (vs Dummy: {dummy_bal_acc:.4f})")
    return eval_report


if __name__ == "__main__":
    train()
