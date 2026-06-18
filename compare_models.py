"""
Train multiple classifiers on the German Credit dataset and save
a comparison summary as JSON for the Streamlit dashboard.
"""

import json
import pandas as pd
import numpy as np
from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
)

# ── Classifiers ──────────────────────────────────────────────────────────────
from sklearn.ensemble import (
    RandomForestClassifier,
    GradientBoostingClassifier,
    AdaBoostClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier

# ── Load data (same as training notebook) ────────────────────────────────────
columns = [
    "Status", "Duration", "Credit_History", "Purpose",
    "Credit_Amount", "Savings", "Employment_Duration",
    "Installment_Rate", "Personal_Status_Sex", "Other_Debtors",
    "Residence_Since", "Property", "Age",
    "Other_Installment_Plans", "Housing",
    "Existing_Credits", "Job", "People_Liable",
    "Telephone", "Foreign_Worker", "Risk",
]

df = pd.read_csv("data/german.data", sep=r"\s+", header=None, names=columns)
df["Risk"] = df["Risk"].map({1: 1, 2: 0})  # 1 = good, 0 = bad

X = df.drop("Risk", axis=1)
y = df["Risk"]

categorical_cols = X.select_dtypes(include="object").columns.tolist()
numerical_cols = X.select_dtypes(exclude="object").columns.tolist()

preprocessor = ColumnTransformer(
    transformers=[
        ("num", StandardScaler(), numerical_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_cols),
    ]
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y,
)

# ── Models to compare ───────────────────────────────────────────────────────
models = {
    "Random Forest": RandomForestClassifier(
        n_estimators=300, max_depth=12, min_samples_split=5,
        class_weight="balanced", random_state=42,
    ),
    "Gradient Boosting": GradientBoostingClassifier(
        n_estimators=200, max_depth=5, learning_rate=0.1, random_state=42,
    ),
    "Logistic Regression": LogisticRegression(
        max_iter=1000, class_weight="balanced", random_state=42,
    ),
    "SVM (RBF)": SVC(
        kernel="rbf", probability=True, class_weight="balanced", random_state=42,
    ),
    "K-Nearest Neighbors": KNeighborsClassifier(n_neighbors=7),
    "Decision Tree": DecisionTreeClassifier(
        max_depth=8, class_weight="balanced", random_state=42,
    ),
    "AdaBoost": AdaBoostClassifier(
        n_estimators=150, learning_rate=0.8, random_state=42,
    ),
}

results = []

for name, clf in models.items():
    pipe = Pipeline([("preprocessor", preprocessor), ("classifier", clf)])
    pipe.fit(X_train, y_train)

    y_pred = pipe.predict(X_test)
    y_prob = pipe.predict_proba(X_test)[:, 1]

    results.append({
        "model": name,
        "accuracy": round(accuracy_score(y_test, y_pred), 4),
        "precision": round(precision_score(y_test, y_pred), 4),
        "recall": round(recall_score(y_test, y_pred), 4),
        "f1": round(f1_score(y_test, y_pred), 4),
        "roc_auc": round(roc_auc_score(y_test, y_prob), 4),
    })
    print(f"  [OK] {name:25s}  acc={results[-1]['accuracy']:.4f}  auc={results[-1]['roc_auc']:.4f}")

# ── Save ─────────────────────────────────────────────────────────────────────
out_path = Path("models/model_comparison.json")
out_path.parent.mkdir(parents=True, exist_ok=True)
with open(out_path, "w") as f:
    json.dump(results, f, indent=2)

print(f"\n[DONE] Saved comparison results to {out_path}")
