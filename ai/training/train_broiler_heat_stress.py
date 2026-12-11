"""
Training Script: Broiler Chicken Heat Stress Risk Classifier
Target: Bioclimatic Heat Stress Category (Comfort, Mild Stress, Moderate Stress, Severe Stress)
Dataset: Mendeley Broiler Environmental Monitoring (1,920 rows)
"""
import os
import json
import joblib
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.dummy import DummyClassifier
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    balanced_accuracy_score,
)

from ai.preprocessing.poultry_preprocessor import load_and_preprocess_broiler_data


def train():
    print("Loading Mendeley Broiler Chicken dataset...")
    X, y, meta = load_and_preprocess_broiler_data()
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

    # 2. Production Model: GradientBoosting Pipeline
    gb_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", GradientBoostingClassifier(
            n_estimators=100,
            max_depth=4,
            random_state=42,
        )),
    ])
    gb_pipeline.fit(X_train, y_train)
    gb_pred = gb_pipeline.predict(X_test)

    gb_bal_acc = balanced_accuracy_score(y_test, gb_pred)
    classes_list = sorted(list(y.unique()))
    conf_matrix = confusion_matrix(y_test, gb_pred, labels=classes_list).tolist()
    class_report = classification_report(y_test, gb_pred, output_dict=True)

    feat_importances = dict(zip(
        meta["features"],
        [round(float(v), 4) for v in gb_pipeline.named_steps["classifier"].feature_importances_],
    ))

    eval_report = {
        "model_id": "poultry_broiler_heat_stress",
        "version": "1.0.0",
        "domain": "poultry",
        "species": "broiler_chicken",
        "dataset": meta["dataset_name"],
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "features": meta["features"],
        "feature_importances": feat_importances,
        "classes": classes_list,
        "metrics": {
            "balanced_accuracy": round(float(gb_bal_acc), 4),
            "confusion_matrix": conf_matrix,
            "classification_report": class_report,
        },
        "baseline_comparison": {
            "dummy_most_frequent": {
                "balanced_accuracy": round(float(dummy_bal_acc), 4),
            },
        },
    }

    os.makedirs("ai/models", exist_ok=True)
    os.makedirs("ai/evaluation", exist_ok=True)

    model_path = "ai/models/poultry_broiler_heat_stress.joblib"
    joblib.dump(gb_pipeline, model_path)

    eval_path = "ai/evaluation/poultry_broiler_heat_stress_eval.json"
    with open(eval_path, "w") as f:
        json.dump(eval_report, f, indent=2)

    print(f"Model saved to {model_path}")
    print(f"Evaluation report saved to {eval_path}")
    print(f"Balanced Accuracy: {gb_bal_acc:.4f} (vs Dummy: {dummy_bal_acc:.4f})")
    return eval_report


if __name__ == "__main__":
    train()
