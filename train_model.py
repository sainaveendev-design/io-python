# train_model.py
# Run this file ONCE to train and save the ML model
# Command: python train_model.py

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib

# -----------------------------------------------
# Generate Synthetic Training Data
# (Based on your CLI formula logic)
# -----------------------------------------------

np.random.seed(42)
n_samples = 1000

data = {
    "cognitive_load":       np.random.uniform(0, 100, n_samples),
    "capability_score":     np.random.uniform(1, 10, n_samples),
    "performance_rating":   np.random.uniform(1, 10, n_samples),
    "delay_history_score":  np.random.uniform(0, 10, n_samples),
    "active_task_count":    np.random.randint(0, 10, n_samples),
    "average_complexity":   np.random.uniform(1, 10, n_samples),
    "emergency_tasks":      np.random.randint(0, 5, n_samples),
}

df = pd.DataFrame(data)

# -----------------------------------------------
# Label Generation Logic (matches your CLI rules)
# -----------------------------------------------
# 0 = Low Load, 1 = Moderate Load, 2 = High Overload Risk

def assign_label(row):
    score = row["cognitive_load"]

    # Capability reduces risk
    if row["capability_score"] >= 8 and score < 90:
        score -= 10

    # Low performance increases risk
    if row["performance_rating"] < 4:
        score += 10

    # High delay history increases risk
    if row["delay_history_score"] > 7:
        score += 8

    score = min(score, 100)

    if score >= 80:
        return 2   # High Overload Risk
    elif score >= 50:
        return 1   # Moderate Load
    else:
        return 0   # Low Load

df["label"] = df.apply(assign_label, axis=1)

print("📊 Label Distribution:")
print(df["label"].value_counts())
print()

# -----------------------------------------------
# Train Model
# -----------------------------------------------

X = df.drop("label", axis=1)
y = df["label"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

model = RandomForestClassifier(
    n_estimators=100,
    max_depth=8,
    random_state=42
)

model.fit(X_train, y_train)

# -----------------------------------------------
# Evaluate
# -----------------------------------------------

y_pred = model.predict(X_test)

print("✅ Model Evaluation:")
print(classification_report(
    y_test, y_pred,
    target_names=["Low Load", "Moderate Load", "High Risk"]
))

# -----------------------------------------------
# Save Model
# -----------------------------------------------

joblib.dump(model, "taskiq_model.pkl")
print("💾 Model saved as taskiq_model.pkl")