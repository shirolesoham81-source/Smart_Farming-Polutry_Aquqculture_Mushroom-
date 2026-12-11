"""
Training Script: Tilapia Health Risk Classifier
Target: Binary Health Risk (0: Stable, 1: At Risk)
Dataset: Colombia Tilapia IoT Monitoring 2024 (4,383 rows)
"""
import os
import json
import joblib
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    balanced_accuracy_score,
    roc_auc_score,
    f1_score,
)

from ai.preprocessing.aquaculture_preprocessor import load_and_preprocess_tilapia_data


def train():
    print("Loading verified Tilapia dataset...")
    X, y, meta = load_and_preprocess_tilapia_data()
    print(f"Loaded {len(X)} rows with features: {meta['features']}")

    # 80/20 train/test split with stratification
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    # 1. Baseline: DummyClassifier (most frequent)
    dummy = DummyClassifier(strategy="most_frequent")
    dummy.fit(X_train, y_train)
    dummy_pred = dummy.predict(X_test)
    dummy_bal_acc = balanced_accuracy_score(y_test, dummy_pred)
    dummy_f1 = f1_score(y_test, dummy_pred, zero_division=0)

    # 2. Linear Baseline: LogisticRegression Pipeline
    logreg = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", LogisticRegression(random_state=42, max_iter=1000)),
    ])
    logreg.fit(X_train, y_train)
    logreg_pred = logreg.predict(X_test)
    logreg_bal_acc = balanced_accuracy_score(y_test, logreg_pred)
    logreg_f1 = f1_score(y_test, logreg_pred)

    # 3. Production Model: RandomForest Pipeline
    rf_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", RandomForestClassifier(
            n_estimators=100,
            max_depth=8,
            min_samples_split=4,
            random_state=42,
        )),
    ])
    rf_pipeline.fit(X_train, y_train)
    rf_pred = rf_pipeline.predict(X_test)
    rf_proba = rf_pipeline.predict_proba(X_test)[:, 1]

    rf_bal_acc = balanced_accuracy_score(y_test, rf_pred)
    rf_f1 = f1_score(y_test, rf_pred)
    rf_roc_auc = roc_auc_score(y_test, rf_proba)
    conf_matrix = confusion_matrix(y_test, rf_pred).tolist()
    class_report = classification_report(y_test, rf_pred, output_dict=True)

    # Feature Importances
    feat_importances = dict(zip(
        meta["features"],
        [round(float(v), 4) for v in rf_pipeline.named_steps["classifier"].feature_importances_],
    ))

    # Evaluation summary
    eval_report = {
        "model_id": "aqua_tilapia_health_risk",
        "version": "1.0.0",
        "domain": "aquaculture",
        "species": "tilapia",
        "dataset": meta["dataset_name"],
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "features": meta["features"],
        "feature_importances": feat_importances,
        "metrics": {
            "balanced_accuracy": round(float(rf_bal_acc), 4),
            "f1_score": round(float(rf_f1), 4),
            "roc_auc": round(float(rf_roc_auc), 4),
            "confusion_matrix": conf_matrix,
            "classification_report": class_report,
        },
        "baseline_comparison": {
            "dummy_most_frequent": {
                "balanced_accuracy": round(float(dummy_bal_acc), 4),
                "f1_score": round(float(dummy_f1), 4),
            },
            "logistic_regression": {
                "balanced_accuracy": round(float(logreg_bal_acc), 4),
                "f1_score": round(float(logreg_f1), 4),
            },
        },
    }

    # Save artifact & evaluation
    os.makedirs("ai/models", exist_ok=True)
    os.makedirs("ai/evaluation", exist_ok=True)

    model_path = "ai/models/aqua_tilapia_health_risk.joblib"
    joblib.dump(rf_pipeline, model_path)

    eval_path = "ai/evaluation/aqua_tilapia_health_risk_eval.json"
    with open(eval_path, "w") as f:
        json.dump(eval_report, f, indent=2)

    print(f"Model saved to {model_path}")
    print(f"Evaluation report saved to {eval_path}")
    print(f"Balanced Accuracy: {rf_bal_acc:.4f} (vs Dummy: {dummy_bal_acc:.4f})")
    print(f"F1 Score: {rf_f1:.4f} (vs LogReg: {logreg_f1:.4f})")
    return eval_report


if __name__ == "__main__":
    train()
